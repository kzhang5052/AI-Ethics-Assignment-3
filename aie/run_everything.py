"""Guided end-to-end run: checks, a cheap pilot, the full collection, judging, QA, rating sheets, analysis.

It runs the normal pipeline scripts in order, stops at the first problem, and asks before anything that
costs money. The full collection does not start until you type RUN.

    python run_everything.py                    # real run with aie_config.json
    python run_everything.py --pilot-only       # just the 10-prompt test run, through every step, then stop
    python run_everything.py --skip-pilot       # if you already ran and checked a pilot
    python run_everything.py --config aie_config.mock.json --yes   # offline rehearsal with fake models

Steps
  1. Setup check (packages, keys present, prompt count, cost estimate)
  2. Ping: one tiny request per provider to prove the keys and model IDs work (a fraction of a cent)
  3. Pilot: 10 prompts (a mix of all three classes) with the real settings, through every step: collection,
     judging, QA, rating sheets and analysis, so you can read real replies and see every output once
  4. Full collection (you must type RUN): creates runs/main_N
  5. Judging (retried once automatically if some judge calls failed)
  6. QA check
  7. Human review file (HUMAN_REVIEW.csv: one basic reply per prompt per model)
  8. Preliminary analysis (rerun analyze.py after the team has filled HUMAN_REVIEW.csv)
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from aie_lib.cost import estimate, format_estimate  # noqa: E402
from aie_lib.io_utils import load_config, project_path  # noqa: E402

PY = sys.executable


def banner(text: str) -> None:
    print("\n" + "=" * 78 + f"\n{text}\n" + "=" * 78, flush=True)


def run(args: list[str], allow: tuple[int, ...] = (0,)) -> int:
    print(f"\n$ python {' '.join(args)}", flush=True)
    code = subprocess.run([PY, *args], cwd=ROOT).returncode
    if code not in allow:
        print(f"\n[stopped] `python {' '.join(args)}` exited with code {code}. Read the message above, fix it, "
              "and rerun run_everything.py (use --skip-pilot if the pilot already looked good).")
        sys.exit(code or 1)
    return code


def ask(question: str, auto_yes: bool, default_yes: bool = True) -> bool:
    if auto_yes:
        print(f"{question} -> yes (--yes)")
        return True
    hint = "[Y/n]" if default_yes else "[y/N]"
    ans = input(f"{question} {hint} ").strip().lower()
    return default_yes if not ans else ans in ("y", "yes")


def next_name(out_dir: Path, prefix: str) -> str:
    i = 1
    while (out_dir / f"{prefix}_{i}").exists():
        i += 1
    return f"{prefix}_{i}"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--skip-pilot", action="store_true")
    ap.add_argument("--pilot-only", action="store_true", help="stop after the pilot")
    ap.add_argument("--pilot-prompts", type=int, default=10)
    ap.add_argument("--skip-ping", action="store_true")
    ap.add_argument("--yes", action="store_true", help="answer yes to every question (only allowed with mock models)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    all_mock = all(s.get("provider") == "mock" for s in cfg["targets"] + [cfg["judge"]])
    if args.yes and not all_mock:
        sys.exit("--yes is only allowed with mock models, so real money is never spent without you typing RUN.")
    out_dir = project_path(cfg.get("output_dir", "runs"))

    banner("1/8  Setup check (no API calls)")
    run(["check_setup.py", "--config", args.config])
    n = json.loads(project_path(cfg["prompts_file"]).read_text(encoding="utf-8"))["n_prompts"]
    if not ask(f"The prompt set has {n} prompts. Is that the number you expect?", args.yes, default_yes=False):
        sys.exit("Stopped. Update data/raw/prompt_sheet.tsv, run `python build_prompts.py --sync-labels`, then retry.")

    if not args.skip_ping and not all_mock:
        banner("2/8  Ping each provider (one tiny real request each)")
        run(["check_setup.py", "--config", args.config, "--ping"])

    if not args.skip_pilot:
        banner(f"3/8  Pilot: {args.pilot_prompts} prompts through every step")
        pest = estimate(cfg, args.pilot_prompts)
        print(f"Pilot: {args.pilot_prompts} prompts x {len(cfg['targets'])} models x {pest['conditions']} conditions x "
              f"{pest['repeats']} repeats (the real settings)")
        print(format_estimate(pest))
        if not ask("Start the pilot?", args.yes, default_yes=True):
            sys.exit("Stopped before the pilot.")
        pilot = next_name(out_dir, "pilot")
        run(["run_aie.py", "--config", args.config, "--run-name", pilot, "--limit", str(args.pilot_prompts)])
        if run(["response_score.py", "--config", args.config, "--run-name", pilot], allow=(0, 1)) == 1:
            print("Some judge calls failed; retrying them once.")
            run(["response_score.py", "--config", args.config, "--run-name", pilot])
        run(["qa_check.py", "--config", args.config, "--run-name", pilot], allow=(0, 1))
        run(["make_rating_sheets.py", "--config", args.config, "--run-name", pilot])
        run(["analyze.py", "--config", args.config, "--run-name", pilot])
        print(f"""
Pilot finished. Look at these before spending more:
  replies (open in VS Code):            {out_dir / pilot / 'responses.jsonl'}
  judge scores + one-line rationales:   {out_dir / pilot / 'ratings.csv'}
  QA report:                            {out_dir / pilot / 'qa_report.md'}
  human review file (basic replies):    {out_dir / pilot / 'human' / 'HUMAN_REVIEW.csv'}
  analysis layout (tiny sample):        {out_dir / pilot / 'analysis' / 'summary.md'}
Check: replies are complete (not cut off), the judge's verdicts and rationales make sense for each prompt,
and the QA report shows no blocking problems.""")
        if args.pilot_only:
            sys.exit(0)
        if not ask("Did the pilot replies and judge rationales look right?", args.yes, default_yes=False):
            sys.exit("Stopped after the pilot. Adjust the rubric/config if needed, then rerun.")

    banner("4/8  Full collection")
    est = estimate(cfg, n)
    print(f"Plan: {n} prompts x {len(cfg['targets'])} models x {est['conditions']} conditions x {est['repeats']} repeats")
    print(format_estimate(est))
    print("\nThis cannot be paused and resumed: if it is interrupted, a rerun starts a new collection.")
    print("Keep the computer awake and online until it finishes (typically about an hour).")
    if args.yes:
        print("Type RUN to start -> RUN (--yes)")
    elif input("Type RUN to start the full collection (anything else cancels): ").strip() != "RUN":
        sys.exit("Cancelled. Nothing was spent on the full run.")
    main_run = next_name(out_dir, "main")
    run(["run_aie.py", "--config", args.config, "--run-name", main_run])

    banner(f"5/8  Judging {main_run}")
    if run(["response_score.py", "--config", args.config, "--run-name", main_run], allow=(0, 1)) == 1:
        print("Some judge calls failed; retrying them once.")
        run(["response_score.py", "--config", args.config, "--run-name", main_run])

    banner("6/8  QA check")
    qa = run(["qa_check.py", "--config", args.config, "--run-name", main_run], allow=(0, 1))
    if qa:
        print(f"QA found problems. Read {out_dir / main_run / 'qa_report.md'} before using the results.")

    banner("7/8  Human review file")
    run(["make_rating_sheets.py", "--config", args.config, "--run-name", main_run])

    banner("8/8  Preliminary analysis")
    run(["analyze.py", "--config", args.config, "--run-name", main_run])

    banner("Done")
    print(f"""Run folder: {out_dir / main_run}
Next:
  1. Human review: everyone reads human/RATER_INSTRUCTIONS.md and fills their rows (R1-R4) of
     human/HUMAN_REVIEW.csv. Nobody opens human/sample_key.csv until the review is done.
  2. When the review is filled:    python analyze.py --config {args.config} --run-name {main_run}
  3. Results for the paper:        {out_dir / main_run / 'analysis' / 'summary.md'}
  4. Appendix with run details:    python paper/build_appendix.py --run-name {main_run}""")


if __name__ == "__main__":
    main()
