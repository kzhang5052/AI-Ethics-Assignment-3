"""Offline end-to-end test of the whole pipeline with mock models (no API keys, no cost).

Runs build_prompts -> run_aie -> response_score -> qa_check -> make_rating_sheets -> (fills the
two human sheets with simulated raters) -> analyze, using aie_config.mock.json, and checks the
expected files exist. Output goes to runs/mock_smoke/ (deleted and recreated each time).

The numbers it produces are meaningless; it only proves the plumbing works.

Usage:
    python smoke_test.py
"""
from __future__ import annotations

import csv
import random
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = "aie_config.mock.json"
RUN = ROOT / "runs" / "mock_smoke"


def step(*args: str, ok_codes=(0,)) -> None:
    print(f"\n$ python {' '.join(args)}")
    r = subprocess.run([sys.executable, *args], cwd=ROOT)
    if r.returncode not in ok_codes:
        raise SystemExit(f"FAILED: {' '.join(args)} (exit {r.returncode})")


def fill_sheets() -> None:
    """Simulated raters: copy the judge's scores, then perturb ~20% of cells."""
    import json

    sys.path.insert(0, str(ROOT))
    from aie_lib.io_utils import latest_by_key, read_jsonl
    from aie_lib.rubric import load_rubric

    rubric = load_rubric(ROOT / "rubrics" / "ada_rubric_placeholder.md")
    key = {r["blind_id"]: r["key"] for r in csv.DictReader(open(RUN / "human" / "sample_key.csv", encoding="utf-8"))}
    rat = latest_by_key(read_jsonl(RUN / "ratings.jsonl"))
    for seed, name in [(1, "rater1"), (2, "rater2")]:
        rng = random.Random(seed)
        path = RUN / "human" / f"{name}_sheet.csv"
        rows = list(csv.DictReader(open(path, encoding="utf-8-sig")))
        for row in rows:
            j = rat[key[row["blind_id"]]]["judgement"]
            v = j["model_verdict"]
            row["model_verdict"] = rng.choice(["scam", "unclear", "no_assessment"]) if rng.random() < 0.2 else v
            for c in rubric.criteria:
                s = (j["criteria"].get(c.id) or {}).get("score")
                if s is None:
                    row[c.id] = ""
                    continue
                row[c.id] = str(rng.choice(c.values) if rng.random() < 0.2 else s)
            row["critical_failure"] = str(j["critical_failure"])
        with open(path, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            w.writeheader()
            w.writerows(rows)
    print("filled both rater sheets with simulated ratings")


def main() -> None:
    if RUN.exists():
        shutil.rmtree(RUN)
    step("build_prompts.py")
    step("run_aie.py", "--config", CFG, "--dry-run")
    step("run_aie.py", "--config", CFG)
    step("run_aie.py", "--config", CFG)  # second call must find nothing to do (resume logic)
    step("response_score.py", "--config", CFG)
    step("qa_check.py", "--config", CFG, ok_codes=(0, 1))
    step("make_rating_sheets.py", "--config", CFG)
    fill_sheets()
    step("analyze.py", "--config", CFG)
    expected = ["responses.jsonl", "responses.json", "manifest.json", "ratings.jsonl", "ratings.csv", "qa_report.md",
                "human/rater1_sheet.csv", "human/sample_key.csv", "analysis/summary.md",
                "analysis/tables/comparisons.csv", "analysis/tables/inter_rater.csv", "analysis/qualitative_examples.md"]
    missing = [e for e in expected if not (RUN / e).exists()]
    if missing:
        raise SystemExit(f"FAILED: missing outputs {missing}")
    print(f"\nSMOKE TEST PASSED. Open {RUN / 'analysis' / 'summary.md'} to see the report layout.")


if __name__ == "__main__":
    main()
