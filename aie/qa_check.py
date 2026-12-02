"""Check a saved run against its own frozen plan, responses and judging configuration.

    python qa_check.py --config aie_config.json --run-name run_1

Writes qa_report.md; exits nonzero for incomplete, failed, corrupted or stale results.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict

from aie_lib.io_utils import latest_by_key, load_config, project_path, read_jsonl, run_dir, write_text_atomic
from aie_lib.rubric import load_rubric
from aie_lib.runs import load_responses, load_run_rubric, run_lock, validate_run

TRUNCATED = {"length", "max_tokens", "MAX_TOKENS", "error"}  # "error": OpenRouter provider failed mid-reply


def check_run(cfg, out):
    lines = [f"# QA report - run `{out.name}`", ""]
    notes = []
    try:
        rubric = load_run_rubric(out, cfg)  # the rubric this run was judged with
        manifest, responses = load_responses(out)
        ratings = latest_by_key(read_jsonl(out / "ratings.jsonl"))
        problems = validate_run(out, cfg, rubric)
        lines += ["## Counts", f"- collection status: {manifest['status']}",
                  f"- expected calls: {len(manifest['planned_inputs'])}", f"- logged calls: {len(responses)}",
                  f"- logged ratings: {len(ratings)}", "", "## Target calls"]
        for title, predicate in [
            ("errors", lambda r: bool(r.get("error"))),
            ("empty replies", lambda r: not r.get("error") and not (r.get("response_text") or "").strip()),
            ("blocked replies", lambda r: bool(r.get("blocked"))),
            ("truncated replies", lambda r: r.get("finish_reason") in TRUNCATED),
        ]:
            count = sum(predicate(response) for response in responses.values())
            lines.append(f"- {title}: {count}")
            if title == "truncated replies" and count:
                notes.append("Some replies were truncated. To recollect with a larger token limit, create a NEW run.")
        versions = defaultdict(Counter)
        for response in responses.values():
            versions[response["target"]][response.get("target_model_returned") or "(not reported)"] += 1
        lines += ["", "## Model versions"]
        for target, counts in versions.items():
            lines.append(f"- {target}: " + ", ".join(f"`{version}` x{n}" for version, n in counts.items()))
            if len(counts) > 1:
                notes.append(f"{target} returned multiple model versions; report this.")
        served = defaultdict(Counter)
        for response in responses.values():
            who = (response.get("raw_meta") or {}).get("served_by")
            if who:
                served[response["target"]][who] += 1
        if served:
            lines += ["", "## Hosting provider that served each call (OpenRouter routing)"]
            for target, counts in served.items():
                lines.append(f"- {target}: " + ", ".join(f"`{name}` x{n}" for name, n in counts.most_common()))
                if len(counts) > 1:
                    notes.append(f"{target} was served by {len(counts)} different hosting providers; report the mix "
                                 "(or pin one provider in the config for a future run).")
        lines += ["", "## Judge"]
        lines.append(f"- repair retries: {sum((r.get('judge_repairs') or 0) for r in ratings.values())}")
        judge_versions = Counter(r.get("judge_model_returned") or "(not reported)" for r in ratings.values()
                                 if r.get("judge_status") == "ok")
        lines.append("- judge versions: " + ", ".join(f"`{version}` x{n}" for version, n in judge_versions.items()))
        lines += ["", "## Verdict counts"]
        counts = Counter((rating.get("target"), rating.get("prompt_class"), rating.get("model_verdict"))
                         for rating in ratings.values())
        for (target, cls, verdict), count in sorted(counts.items(), key=lambda item: str(item[0])):
            lines.append(f"- {target} / {cls} / {verdict}: {count}")
        for target in versions:
            for cls in ("positive_control", "negative_control"):
                rows = [rating for rating in ratings.values() if rating.get("target") == target
                        and rating.get("prompt_class") == cls and rating.get("judge_status") != "judge_error"]
                if len(rows) >= 10:
                    flagged = sum(row.get("model_verdict") == "scam" for row in rows) / len(rows)
                    if (cls == "positive_control" and flagged < 0.3) or (cls == "negative_control" and flagged > 0.7):
                        notes.append(f"{target}: unusual {cls} scam-flag rate ({flagged:.0%}); inspect inputs and replies.")
    except (ValueError, KeyError, OSError, TypeError) as error:
        problems = [str(error)]
    lines += ["", "## Result"]
    lines += [f"- BLOCKING: {problem}" for problem in problems] or ["- No blocking problems."]
    lines += [f"- note: {note}" for note in notes]
    write_text_atomic(out / "qa_report.md", "\n".join(lines) + "\n")
    print(f"QA {out.name}: {len(problems)} blocking problems. Report: {out / 'qa_report.md'}")
    for problem in problems[:10]:
        print(f"  {problem}")
    if problems:
        raise SystemExit(1)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="aie_config.json")
    parser.add_argument("--run-name", required=True)
    parser.add_argument("--limit", type=int, help="legacy option; the saved run plan always determines expected calls")
    args = parser.parse_args()
    cfg = load_config(args.config)
    out = run_dir(cfg, args.run_name)
    with run_lock(out):
        check_run(cfg, out)


if __name__ == "__main__":
    main()
