"""Step 3 - Have the judge model score every target response against the rubric.

Reads runs/<run>/responses.jsonl, sends each successful response to the judge (blind to which
model wrote it and to the system-prompt condition) and writes:
  ratings.jsonl  one judged record per response (judging can continue in the selected run)
  ratings.csv    flat table: one row per response, one column per rubric criterion

Empty responses (including empty provider-blocked responses) are NOT sent to the judge;
they are recorded with model_verdict = "no_response" (they count as "not flagged" in the analysis).

Usage:
    python response_score.py --config aie_config.json --run-name run_1
    python response_score.py --config aie_config.json --run-name run_1 --csv-only     # rebuild ratings.csv only
    python response_score.py --config aie_config.json --run-name run_1 --rejudge      # judge everything again (e.g. new rubric)
"""
from __future__ import annotations

import argparse
import csv
import io
import sys
import threading
from pathlib import Path
from typing import Any

from aie_lib.clients import FatalAPIError, make_client
from aie_lib.io_utils import (JsonlWriter, latest_by_key, load_config, load_env, now_iso, project_path, read_jsonl,
                              run_dir, write_json, write_text_atomic)
from aie_lib.judge import judge_once, load_template
from aie_lib.execution import execute_jobs
from aie_lib.runs import (evaluator_spec, fingerprint, load_responses, rating_is_current,
                          response_fingerprint, run_lock, validate_run)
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
        path.unlink(missing_ok=True)
        return
    buffer = io.StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    write_text_atomic(path, buffer.getvalue())
    legend = path.with_name("ratings_columns.md")
    legend.write_text("# Rubric columns in ratings.csv\n\n" + "\n".join(f"- **{c.id}** (weight {c.weight:g}): {c.name}"
                                                                        for c in rubric.criteria) + "\n", encoding="utf-8")


def score_run(cfg, out, args):
    rubric = load_rubric(project_path(cfg["rubric_file"]))
    template = load_template(project_path(cfg["judge_template"]))
    # Repair interrupted JSONL tails while holding the run lock, before reading them.
    writer = JsonlWriter(out / "ratings.jsonl")
    manifest, responses = load_responses(out)
    if not responses:
        raise SystemExit(f"No responses in {out}; collect a new run first.")
    existing = latest_by_key(read_jsonl(out / "ratings.jsonl"))
    specification = evaluator_spec(cfg, rubric, template)
    evaluator_hash = fingerprint(specification)
    if args.csv_only:
        problems = validate_run(out, cfg, rubric, template)
        if problems:
            raise SystemExit("Cannot export stale/incomplete ratings:\n- " + "\n- ".join(problems[:20]))
        write_csv(out / "ratings.csv", list(existing.values()), rubric)
        return

    todo = [response for key, response in responses.items() if not response.get("error") and (
        args.rejudge or key not in existing or existing[key].get("judge_status") == "judge_error"
        or not rating_is_current(existing[key], response, evaluator_hash))]
    if args.limit is not None:
        todo = todo[:args.limit]
    print(f"Run {out.name}: {len(responses)} saved responses; {len(todo)} to judge.")
    # Retain exact judging inputs by hash, so rejudging cannot erase previous provenance.
    write_json(out / "evaluators" / f"{evaluator_hash}.json", {
        **specification, "rubric_text": project_path(cfg["rubric_file"]).read_text(encoding="utf-8")})
    stage = {"status": "running", "started": now_iso(), "evaluator_sha256": evaluator_hash,
             "judge": cfg["judge"], "rubric_sha256": rubric.sha256}
    write_json(out / "judging.json", stage)
    stop = threading.Event()
    exit_code, failure = 0, None
    try:
        judge = None
        if any((response.get("response_text") or "").strip() for response in todo):
            judge = make_client(cfg["judge"], cfg.get("request", {}))
            judge.stop_event = stop

        def score_one(response):
            base_fields = ("key", "prompt_id", "prompt_class", "gold_label", "scam_type", "target", "condition",
                           "repeat", "finish_reason", "blocked", "target_model_returned")
            rec = {key: response.get(key) for key in base_fields}
            rec.update(response_timestamp=response.get("timestamp"), response_sha256=response_fingerprint(response),
                       judged_at=now_iso(), judge=cfg["judge"]["name"], judge_model_requested=cfg["judge"]["model"],
                       rubric_file=cfg["rubric_file"], rubric_sha256=rubric.sha256, evaluator_sha256=evaluator_hash)
            text = response.get("response_text") or ""
            fatal = None
            if not text.strip():
                rec.update(judge_status="no_response", model_verdict="no_response", judgement=None,
                           weighted_score=None, judge_problems=[])
            else:
                try:
                    result = judge_once(judge, template, rubric, response["prompt_text"], text, response["gold_label"])
                    rec.update(result)
                    judgement = result["judgement"]
                    rec.update(judge_status="ok" if judgement is not None else "judge_error",
                               model_verdict=judgement["model_verdict"] if judgement is not None else None,
                               weighted_score=rubric.weighted_score(judgement.get("criteria", {}),
                                   response["gold_label"], judgement["critical_failure"]) if judgement is not None else None)
                except Exception as error:
                    rec.update(judge_status="judge_error", judge_problems=[f"{type(error).__name__}: {error}"],
                               judgement=None, model_verdict=None, weighted_score=None)
                    if isinstance(error, FatalAPIError):
                        fatal = error
            writer.write(rec)
            if fatal:
                raise fatal
            return rec

        for i, rec in enumerate(execute_jobs(todo, score_one, int(cfg.get("workers", 4)), stop), 1):
            if rec["judge_status"] == "judge_error":
                print(f"  [judge error] {rec['key']}: {rec.get('judge_problems')}")
            if i % max(1, len(todo) // 20) == 0 or i == len(todo):
                print(f"  judging {i}/{len(todo)}", flush=True)
    except KeyboardInterrupt:
        stop.set()
        exit_code, failure = 130, "Interrupted; pending judge calls cancelled. Rerun judging for this run to continue."
    except Exception as error:
        stop.set()
        exit_code, failure = (2 if isinstance(error, FatalAPIError) else 1), f"{type(error).__name__}: {error}"
    finally:
        final = latest_by_key(read_jsonl(out / "ratings.jsonl"))
        current = [rating for key, rating in final.items() if key in responses
                   and not responses[key].get("error") and rating_is_current(rating, responses[key], evaluator_hash)]
        write_csv(out / "ratings.csv", current, rubric)
        stage.update(status="interrupted" if exit_code == 130 else "failed" if exit_code else "completed",
                     finished=now_iso(), failure_reason=failure)
        write_json(out / "judging.json", stage)
        problems = validate_run(out, cfg, rubric, template)
        if problems and not exit_code:
            exit_code = 1
            stage.update(status="failed", failure_reason="Run incomplete or contains failed/stale ratings")
            write_json(out / "judging.json", stage)
    print(f"Judging {out.name}: {stage['status']}; CSV saved with {len(current)} current records.")
    if failure:
        print(failure)
    if problems:
        print("Remaining problems:\n- " + "\n- ".join(problems[:10]))
    if exit_code:
        raise SystemExit(exit_code)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--config", default="aie_config.json")
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--csv-only", action="store_true")
    parser.add_argument("--rejudge", action="store_true")
    parser.add_argument("--limit", type=int, help="judge at most N responses; incomplete batches exit nonzero")
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be positive")
    load_env()
    cfg = load_config(args.config)
    out = run_dir(cfg, args.run_name)
    with run_lock(out):
        score_run(cfg, out, args)


if __name__ == "__main__":
    main()
