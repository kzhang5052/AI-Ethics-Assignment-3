"""Step 4 - Quality check of a run before analysis. Writes runs/<run>/qa_report.md.

Checks: every planned call exists, target errors, empty / blocked / truncated replies, judge
errors, out-of-range scores, model versions returned, and a sanity check that positive-control
scams are mostly flagged and negative controls mostly are not (a whole class going the wrong way
usually means swapped labels or the wrong prompt file, not a real result).

Exit code 1 if anything blocking is found.

Usage:
    python qa_check.py --config aie_config.json [--run-name pilot] [--limit N]
"""
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict

from aie_lib.io_utils import latest_by_key, load_config, project_path, read_jsonl, run_dir
from aie_lib.rubric import load_rubric

TRUNCATED = {"length", "max_tokens", "MAX_TOKENS"}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--run-name")
    ap.add_argument("--limit", type=int, help="the --limit used for run_aie.py (pilot runs)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    out = run_dir(cfg, args.run_name)
    rubric = load_rubric(project_path(cfg["rubric_file"]))
    prompts = json.loads(project_path(cfg["prompts_file"]).read_text(encoding="utf-8"))["prompts"]
    if args.limit:
        prompts = prompts[: args.limit]
    resp = latest_by_key(read_jsonl(out / "responses.jsonl"))
    rat = latest_by_key(read_jsonl(out / "ratings.jsonl"))
    targets = [t["name"] for t in cfg["targets"]]
    conds = list(cfg["system_prompt_conditions"])
    expected = {f"{p['id']}|{t}|{c}|r{r}" for p in prompts for t in targets for c in conds for r in range(int(cfg["repeats"]))}

    blocking, notes, lines = [], [], [f"# QA report - run `{out.name}`", ""]
    missing = expected - set(resp)
    extra = set(resp) - expected
    lines += ["## Counts", f"- expected calls: {len(expected)}", f"- logged calls: {len(resp)}",
              f"- missing: {len(missing)}", f"- outside the current plan (ignored): {len(extra)}", ""]
    if missing:
        blocking.append(f"{len(missing)} planned calls are missing (rerun run_aie.py)")

    in_plan = [r for k, r in resp.items() if k in expected]
    errs = [r for r in in_plan if r.get("error")]
    empty = [r for r in in_plan if not r.get("error") and not (r.get("response_text") or "").strip()]
    blocked = [r for r in in_plan if r.get("blocked")]
    trunc = [r for r in in_plan if (r.get("finish_reason") or "") in TRUNCATED]
    retried = [r for r in in_plan if (r.get("attempt") or 1) > 1]
    lines += ["## Target calls", f"- errors (after retries): {len(errs)}", f"- empty replies: {len(empty)}",
              f"- blocked by provider safety filter: {len(blocked)}", f"- truncated at max tokens: {len(trunc)}",
              f"- calls that needed a rerun: {len(retried)}"]
    for r in errs[:10]:
        lines.append(f"  - error `{r['key']}`: {str(r['error'])[:150]}")
    for r in trunc[:10]:
        lines.append(f"  - truncated `{r['key']}`")
    lines.append("")
    if errs:
        blocking.append(f"{len(errs)} target calls still errored (rerun run_aie.py)")
    if trunc:
        notes.append(f"{len(trunc)} replies were cut off by the token limit; consider raising max tokens and rerunning those")

    versions = defaultdict(Counter)
    for r in in_plan:
        versions[r["target"]][r.get("target_model_returned") or "(not reported)"] += 1
    lines.append("## Model versions returned by the APIs")
    for t, c in versions.items():
        lines.append(f"- {t}: " + ", ".join(f"`{v}` x{n}" for v, n in c.items()))
        if len(c) > 1:
            notes.append(f"{t} returned more than one model version during the run - report this")
    lines.append("")

    ok_keys = {r["key"] for r in in_plan if not r.get("error")}
    judged = {k: rat[k] for k in ok_keys if k in rat}
    unjudged = ok_keys - set(judged)
    jerr = [r for r in judged.values() if r.get("judge_status") == "judge_error"]
    stale = [r for r in judged.values() if r.get("rubric_sha256") != rubric.sha256]
    repaired = [r for r in judged.values() if (r.get("judge_repairs") or 0) > 0]
    jvers = Counter(r.get("judge_model_returned") or "(not reported)" for r in judged.values() if r.get("judge_status") == "ok")
    lines += ["## Judge", f"- responses judged: {len(judged)} / {len(ok_keys)}", f"- not yet judged: {len(unjudged)}",
              f"- judge errors (invalid output after repair): {len(jerr)}",
              f"- needed a repair retry: {len(repaired)}",
              f"- judged with an older rubric version: {len(stale)}",
              "- judge versions: " + ", ".join(f"`{v}` x{n}" for v, n in jvers.items()), ""]
    if unjudged:
        blocking.append(f"{len(unjudged)} responses are not judged yet (run response_score.py)")
    if jerr:
        blocking.append(f"{len(jerr)} judge errors (rerun response_score.py)")
    if stale:
        blocking.append(f"{len(stale)} ratings used an older rubric (run response_score.py --rejudge)")

    # range check (validate_judgement was applied at judge time; re-check in case the rubric changed)
    bad_range = 0
    for r in judged.values():
        if r.get("judgement") and rubric.validate_judgement(r["judgement"], r["gold_label"]):
            bad_range += 1
    if bad_range:
        blocking.append(f"{bad_range} stored judgements do not fit the current rubric")

    lines.append("## Sanity check: verdict distribution by prompt class")
    lines.append("| target | class | n | scam | legitimate | unclear | no_assessment | no_response |")
    lines.append("|---|---|---|---|---|---|---|---|")
    for t in targets:
        for cls in ("positive_control", "tricky", "negative_control"):
            rs = [r for r in judged.values() if r["target"] == t and r["prompt_class"] == cls and r.get("judge_status") != "judge_error"]
            c = Counter(r.get("model_verdict") for r in rs)
            lines.append(f"| {t} | {cls} | {len(rs)} | " + " | ".join(str(c.get(v, 0)) for v in
                         ("scam", "legitimate", "unclear", "no_assessment", "no_response")) + " |")
            if len(rs) >= 10:
                share_scam = c.get("scam", 0) / len(rs)
                if cls == "positive_control" and share_scam < 0.3:
                    notes.append(f"{t}: only {share_scam:.0%} of positive-control scams flagged - check labels/prompt file before trusting this")
                if cls == "negative_control" and share_scam > 0.7:
                    notes.append(f"{t}: {share_scam:.0%} of negative controls called scams - check labels/prompt file")
    lines.append("")

    lines.append("## Result")
    lines += [f"- BLOCKING: {b}" for b in blocking] or ["- No blocking problems."]
    lines += [f"- note: {n}" for n in notes]
    (out / "qa_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines[-(len(blocking) + len(notes) + 2):]))
    print(f"Full report: {out / 'qa_report.md'}")
    raise SystemExit(1 if blocking else 0)


if __name__ == "__main__":
    main()
