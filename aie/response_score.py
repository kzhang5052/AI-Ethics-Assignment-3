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
    python response_score.py --config aie_config.json --run-name run_1 --no-batch     # one call at a time, full price

With "batch": true on the judge in the config (the default), judging goes through Anthropic's Message
Batches API at half price: all requests are submitted at once and the script waits for the results (most
batches finish within an hour; 24 hours at most). If you stop the script while it waits, rerun the same
command: it resumes the SAME batch (saved in judge_batch.json) and does not pay again.
"""
from __future__ import annotations

import argparse
import json
import csv
import io
import sys
import threading
from pathlib import Path
from typing import Any

from aie_lib.clients import FatalAPIError, anthropic_reply, make_client
from aie_lib.io_utils import (JsonlWriter, latest_by_key, load_config, load_env, now_iso, project_path, read_jsonl,
                              run_dir, write_json, write_text_atomic)
from aie_lib.judge import build_judge_prompt, finish_judgement, judge_once, load_template
from aie_lib.batch_judge import BatchJudge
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


BASE_FIELDS = ("key", "prompt_id", "prompt_class", "gold_label", "scam_type", "target", "condition",
               "repeat", "finish_reason", "blocked", "target_model_returned")


def base_record(response, cfg, rubric, evaluator_hash):
    rec = {key: response.get(key) for key in BASE_FIELDS}
    rec.update(response_timestamp=response.get("timestamp"), response_sha256=response_fingerprint(response),
               judged_at=now_iso(), judge=cfg["judge"]["name"], judge_model_requested=cfg["judge"]["model"],
               rubric_file=cfg["rubric_file"], rubric_sha256=rubric.sha256, evaluator_sha256=evaluator_hash)
    return rec


def apply_result(rec, result, rubric, gold_label):
    rec.update(result)
    judgement = result["judgement"]
    rec.update(judge_status="ok" if judgement is not None else "judge_error",
               model_verdict=judgement["model_verdict"] if judgement is not None else None,
               weighted_score=rubric.weighted_score(judgement.get("criteria", {}), gold_label,
                                                    judgement["critical_failure"]) if judgement is not None else None)
    return rec


def no_response_record(rec):
    rec.update(judge_status="no_response", model_verdict="no_response", judgement=None,
               weighted_score=None, judge_problems=[])
    return rec


def score_batch(cfg, out, todo, writer, rubric, template, evaluator_hash):
    """Judge `todo` through one Anthropic message batch (half price). Resumable via judge_batch.json."""
    state_path = out / "judge_batch.json"
    need = []
    for response in todo:
        if (response.get("response_text") or "").strip():
            need.append(response)
        else:
            writer.write(no_response_record(base_record(response, cfg, rubric, evaluator_hash)))
    if not need:
        return 0
    bj = BatchJudge(cfg["judge"], cfg.get("request", {}))
    by_key = {r["key"]: r for r in need}
    state = json.loads(state_path.read_text(encoding="utf-8")) if state_path.exists() else None
    if state and state.get("status") == "submitted":
        if state.get("evaluator_sha256") != evaluator_hash:
            raise SystemExit(f"{state_path} holds a batch made with different judge settings. It is still billed; "
                             "restore the old settings to collect it, or delete judge_batch.json to abandon it.")
        print(f"Resuming batch {state['batch_id']} ({len(state['ids'])} requests); not resubmitting.")
    else:
        ids = {f"j{i:05d}": r["key"] for i, r in enumerate(need)}
        items = [(cid, build_judge_prompt(template, rubric, by_key[k]["prompt_text"], by_key[k]["response_text"],
                                          by_key[k]["gold_label"])) for cid, k in ids.items()]
        print(f"Submitting {len(items)} judge requests as one batch (half price). Most batches finish within an hour.")
        batch_id = bj.create(items)
        state = {"batch_id": batch_id, "status": "submitted", "created": now_iso(),
                 "evaluator_sha256": evaluator_hash, "ids": ids}
        write_json(state_path, state)
        print(f"Batch {batch_id} submitted. If you stop this script, rerun the same command to resume it.")
    info = bj.wait(state["batch_id"])
    results = bj.results(info)
    repair_client = make_client(cfg["judge"], cfg.get("request", {}))
    all_responses = load_responses(out)[1]
    done = 0
    for cid, key in state["ids"].items():
        response = by_key.get(key) or all_responses.get(key)
        if response is None:
            continue
        rec = base_record(response, cfg, rubric, evaluator_hash)
        rec["judge_batch_id"] = state["batch_id"]
        res = results.get(cid) or {"type": "missing"}
        if res.get("type") == "succeeded":
            prompt = build_judge_prompt(template, rubric, response["prompt_text"], response["response_text"],
                                        response["gold_label"])
            try:
                apply_result(rec, finish_judgement(repair_client, prompt, anthropic_reply(res["message"]), rubric,
                                                   response["gold_label"]), rubric, response["gold_label"])
            except Exception as error:
                rec.update(judge_status="judge_error", judge_problems=[f"repair failed: {type(error).__name__}: {error}"],
                           judgement=None, model_verdict=None, weighted_score=None)
        else:
            err = res.get("error") or {}
            detail = (err.get("error") or {}).get("message") if isinstance(err.get("error"), dict) else err
            rec.update(judge_status="judge_error", judgement=None, model_verdict=None, weighted_score=None,
                       judge_problems=[f"batch request {res.get('type')}: {detail}"])
        writer.write(rec)
        done += 1
        if rec["judge_status"] == "judge_error":
            print(f"  [judge error] {key}: {rec.get('judge_problems')}")
    state["status"] = "collected"
    state["collected"] = now_iso()
    write_json(state_path, state)
    print(f"  collected {done} batch results")
    return done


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
        problems = validate_run(out, cfg, rubric, template, recorded=False)
        if problems:
            raise SystemExit("Cannot export stale/incomplete ratings:\n- " + "\n- ".join(problems[:20]))
        write_csv(out / "ratings.csv", list(existing.values()), rubric)
        return

    stage_path = out / "judging.json"
    if stage_path.exists() and not args.rejudge:
        prev = json.loads(stage_path.read_text(encoding="utf-8")).get("evaluator_sha256")
        if prev and prev != evaluator_hash:
            raise SystemExit(
                f"{out.name} was judged with different judge settings or a different rubric file (for example after "
                "editing rubrics/aie_rubric.md). Judging now would re-judge every reply and cost money again.\n"
                "Analysis does NOT need this: analyze.py, qa_check.py and make_rating_sheets.py use the rubric the "
                "run was judged with.\nIf you really want to re-judge with the current rubric, rerun with --rejudge.")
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
    use_batch = bool(cfg["judge"].get("batch")) and not args.no_batch and cfg["judge"].get("provider") == "anthropic"
    try:
        if use_batch and todo:
            score_batch(cfg, out, todo, writer, rubric, template, evaluator_hash)
            todo = []
        judge = None
        if any((response.get("response_text") or "").strip() for response in todo):
            judge = make_client(cfg["judge"], cfg.get("request", {}))
            judge.stop_event = stop

        def score_one(response):
            rec = base_record(response, cfg, rubric, evaluator_hash)
            text = response.get("response_text") or ""
            fatal = None
            if not text.strip():
                no_response_record(rec)
            else:
                try:
                    result = judge_once(judge, template, rubric, response["prompt_text"], text, response["gold_label"])
                    apply_result(rec, result, rubric, response["gold_label"])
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
        exit_code, failure = 130, ("Interrupted. Rerun judging for this run to continue" +
                                   (" (a submitted batch keeps running at Anthropic and is resumed, not repaid)." if use_batch else "."))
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
        problems = validate_run(out, cfg, rubric, template, recorded=False)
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
    parser.add_argument("--no-batch", action="store_true", help="judge one call at a time at full price")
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
