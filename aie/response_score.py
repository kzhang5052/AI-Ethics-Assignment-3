"""Step 3 - Have the judge model score every target response against the rubric.

Reads runs/<run>/responses.jsonl, sends each successful response to the judge (blind to which
model wrote it and to the system-prompt condition) and writes:
  ratings.jsonl  one judged record per response (resumable, like responses.jsonl)
  ratings.csv    flat table: one row per response, one column per rubric criterion

Responses that are empty or were blocked by a provider safety filter are NOT sent to the judge;
they are recorded with model_verdict = "no_response" (they count as "not flagged" in the analysis).

Usage:
    python response_score.py --config aie_config.json
    python response_score.py --config aie_config.json --run-name pilot
    python response_score.py --config aie_config.json --csv-only     # rebuild ratings.csv only
    python response_score.py --config aie_config.json --rejudge      # judge everything again (e.g. new rubric)
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

from aie_lib.clients import FatalAPIError, make_client
from aie_lib.io_utils import (JsonlWriter, latest_by_key, load_config, load_env, now_iso, project_path, read_jsonl,
                              run_dir)
from aie_lib.judge import judge_once, load_template
from aie_lib.rubric import Rubric, load_rubric


def flatten(r: dict[str, Any], rubric: Rubric) -> dict[str, Any]:
    j = r.get("judgement") or {}
    row = {k: r.get(k) for k in ("key", "prompt_id", "prompt_class", "gold_label", "scam_type", "target", "condition",
                                 "repeat", "finish_reason", "blocked", "judge_status")}
    row["model_verdict"] = r.get("model_verdict")
    row["flagged_as_scam"] = r.get("model_verdict") == "scam"
    row["scam_type_named"] = j.get("scam_type_named")
    for c in rubric.criteria:
        e = (j.get("criteria") or {}).get(c.id)
        row[c.id] = e.get("score") if isinstance(e, dict) else e
    row["critical_failure"] = j.get("critical_failure")
    row["critical_failure_reason"] = j.get("critical_failure_reason")
    row["weighted_score"] = None if r.get("weighted_score") is None else round(r["weighted_score"], 2)
    row["rationale"] = j.get("rationale")
    row["judge_problems"] = "; ".join(r.get("judge_problems") or [])
    return row


def write_csv(path: Path, ratings: list[dict], rubric: Rubric) -> None:
    rows = [flatten(r, rubric) for r in sorted(ratings, key=lambda x: x["key"])]
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    legend = path.with_name("ratings_columns.md")
    legend.write_text("# Rubric columns in ratings.csv\n\n" + "\n".join(f"- **{c.id}** (weight {c.weight:g}): {c.name}"
                                                                        for c in rubric.criteria) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--run-name")
    ap.add_argument("--csv-only", action="store_true")
    ap.add_argument("--rejudge", action="store_true", help="ignore existing ratings and judge again")
    ap.add_argument("--limit", type=int, help="judge at most N responses (testing)")
    args = ap.parse_args()

    load_env()
    cfg = load_config(args.config)
    out = run_dir(cfg, args.run_name)
    rubric = load_rubric(project_path(cfg["rubric_file"]))
    template = load_template(project_path(cfg["judge_template"]))
    responses = latest_by_key(read_jsonl(out / "responses.jsonl"))
    if not responses:
        sys.exit(f"No responses in {out / 'responses.jsonl'} - run run_aie.py first.")
    ratings_path = out / "ratings.jsonl"
    existing = latest_by_key(read_jsonl(ratings_path))

    if args.csv_only:
        write_csv(out / "ratings.csv", list(existing.values()), rubric)
        print(f"Rebuilt {out / 'ratings.csv'} from {len(existing)} ratings.")
        return

    stale = [k for k, v in existing.items() if v.get("rubric_sha256") != rubric.sha256]
    if stale and not args.rejudge:
        print(f"[warn] {len(stale)} existing ratings used a different rubric file version. "
              "They are kept; use --rejudge to score everything with the current rubric.")

    def needs(resp: dict) -> bool:
        if resp.get("error"):
            return False
        prev = existing.get(resp["key"])
        if args.rejudge or prev is None:
            return True
        return prev.get("judge_status") == "judge_error" or prev.get("response_timestamp") != resp.get("timestamp")

    todo = [r for r in responses.values() if needs(r)]
    if args.limit:
        todo = todo[: args.limit]
    n_target_errors = sum(1 for r in responses.values() if r.get("error"))
    print(f"Responses: {len(responses)} (target errors not judged: {n_target_errors}). To judge now: {len(todo)}")
    if not todo:
        write_csv(out / "ratings.csv", list(existing.values()), rubric)
        print("Nothing new to judge. ratings.csv refreshed.")
        return

    try:
        judge = make_client(cfg["judge"], cfg.get("request", {}))
    except FatalAPIError as e:
        sys.exit(f"[stop] {e}")
    writer = JsonlWriter(ratings_path)

    base_fields = ("key", "prompt_id", "prompt_class", "gold_label", "scam_type", "target", "condition", "repeat",
                   "finish_reason", "blocked", "target_model_returned")

    def score_one(resp: dict) -> dict:
        rec = {k: resp.get(k) for k in base_fields}
        rec.update({"response_timestamp": resp.get("timestamp"), "judged_at": now_iso(), "judge": cfg["judge"]["name"],
                    "judge_model_requested": cfg["judge"]["model"], "rubric_file": cfg["rubric_file"],
                    "rubric_sha256": rubric.sha256})
        text = resp.get("response_text") or ""
        if not text.strip():
            rec.update({"judge_status": "no_response", "model_verdict": "no_response", "judgement": None,
                        "weighted_score": None, "judge_problems": []})
            writer.write(rec)
            return rec
        try:
            res = judge_once(judge, template, rubric, resp["prompt_text"], text, resp["gold_label"])
        except FatalAPIError:
            raise
        except Exception as e:
            rec.update({"judge_status": "judge_error", "judge_problems": [f"{type(e).__name__}: {e}"],
                        "judgement": None, "model_verdict": None, "weighted_score": None})
            writer.write(rec)
            return rec
        rec.update(res)
        j = res["judgement"]
        if j is None:
            rec.update({"judge_status": "judge_error", "model_verdict": None, "weighted_score": None})
        else:
            rec.update({
                "judge_status": "ok",
                "model_verdict": j["model_verdict"],
                "weighted_score": rubric.weighted_score(j.get("criteria", {}), resp["gold_label"], bool(j.get("critical_failure"))),
            })
        writer.write(rec)
        return rec

    n_ok = n_err = 0
    try:
        with ThreadPoolExecutor(max_workers=int(cfg.get("workers", 4))) as pool:
            futures = [pool.submit(score_one, r) for r in todo]
            for i, fut in enumerate(as_completed(futures), 1):
                try:
                    rec = fut.result()
                except FatalAPIError:
                    for f in futures:
                        f.cancel()
                    raise
                if rec["judge_status"] == "judge_error":
                    n_err += 1
                    print(f"  [judge error] {rec['key']}: {'; '.join(rec.get('judge_problems') or [])[:160]}")
                else:
                    n_ok += 1
                if i % max(1, len(todo) // 20) == 0 or i == len(todo):
                    print(f"  progress {i}/{len(todo)} (ok {n_ok}, judge errors {n_err})", flush=True)
    except FatalAPIError as e:
        print(f"\n[stop] Non-retryable judge API error - check the judge model id, key and params:\n  {e}")
        sys.exit(2)
    except KeyboardInterrupt:
        print("\nInterrupted. Completed ratings are saved; rerun to resume.")
        sys.exit(130)

    final = latest_by_key(read_jsonl(ratings_path))
    write_csv(out / "ratings.csv", list(final.values()), rubric)
    print(f"Done. judged ok={n_ok}, judge errors={n_err}. Wrote {out / 'ratings.csv'}")
    if n_err:
        print("Rerun the same command to retry only the failed judgements.")


if __name__ == "__main__":
    main()
