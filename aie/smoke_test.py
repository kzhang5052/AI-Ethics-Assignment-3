"""Offline end-to-end test of the whole pipeline with mock models (no API keys, no cost).

Runs build_prompts -> run_aie -> response_score -> qa_check -> make_rating_sheets -> (fills the
two human sheets with simulated raters) -> analyze, using aie_config.mock.json, and checks the
expected files exist. Output goes to a fresh session under runs/mock_smoke/. Existing runs are preserved.

The numbers it produces are meaningless; it only proves the plumbing works.

Usage:
    python smoke_test.py
"""
from __future__ import annotations

import argparse
import csv
import json
import tempfile
import random
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CFG = None
RUN = None


def step(*args: str, ok_codes=(0,)) -> None:
    print(f"\n$ python {' '.join(args)}")
    r = subprocess.run([sys.executable, *args], cwd=ROOT)
    if r.returncode not in ok_codes:
        raise SystemExit(f"FAILED: {' '.join(args)} (exit {r.returncode})")


def fill_sheets() -> None:
    """Simulated raters: copy the judge's scores, then perturb ~20% of cells."""
    sys.path.insert(0, str(ROOT))
    from aie_lib.io_utils import latest_by_key, read_jsonl
    from aie_lib.rubric import load_rubric

    rubric = load_rubric(Path(json.loads(Path(CFG).read_text())["rubric_file"]))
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
    global CFG, RUN
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default="aie_config.json", help="use this rubric/template with mock providers")
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT))
    from aie_lib.io_utils import load_config, project_path, write_json
    source = load_config(args.config)
    cfg = load_config("aie_config.mock.json")
    for key in ("rubric_file", "judge_template"):
        cfg[key] = str(project_path(source[key]))
    cfg["scoring"]["bootstrap_samples"] = 100
    cfg["repeats"] = 2
    parent = ROOT / "runs" / "mock_smoke"
    parent.mkdir(parents=True, exist_ok=True)
    session = Path(tempfile.mkdtemp(prefix="session_", dir=parent))
    CFG = str(session / "config.json")
    cfg["output_dir"] = str(session)
    cfg["prompts_file"] = str(session / "built_prompts.json")
    write_json(CFG, {key: value for key, value in cfg.items() if not key.startswith("_")})
    step("build_prompts.py", "--out", cfg["prompts_file"])
    step("run_aie.py", "--config", CFG, "--dry-run")
    assert not (session / "run_1").exists(), "dry run allocated an experiment"
    step("run_aie.py", "--config", CFG)
    RUN = session / "run_1"
    first_bytes = (RUN / "responses.jsonl").read_bytes()
    step("run_aie.py", "--config", CFG)
    assert (session / "run_2" / "responses.jsonl").exists(), "second collection did not create run_2"
    assert (RUN / "responses.jsonl").read_bytes() == first_bytes, "second collection modified run_1"
    selected = ("--config", CFG, "--run-name", "run_1")
    step("response_score.py", *selected)
    before = (RUN / "ratings.jsonl").read_bytes()
    step("response_score.py", *selected)
    assert (RUN / "ratings.jsonl").read_bytes() == before, "current grades were repeated"
    step("qa_check.py", *selected)
    step("make_rating_sheets.py", *selected)
    fill_sheets()
    step("analyze.py", *selected)
    expected = ["responses.jsonl", "responses.json", "manifest.json", "config.json", "prompts.json",
                "judging.json", "ratings.jsonl", "ratings.csv", "qa_report.md",
                "human/rater1_sheet.csv", "human/sample_key.csv", "human/sample_manifest.json",
                "analysis/summary.md", "analysis/manifest.json", "analysis/tables/comparisons.csv",
                "analysis/tables/inter_rater.csv", "analysis/qualitative_examples.md"]
    missing = [name for name in expected if not (RUN / name).exists()]
    if missing:
        raise SystemExit(f"FAILED: missing outputs {missing}")
    print(f"\nSMOKE TEST PASSED. Open {RUN / 'analysis' / 'summary.md'} to see the report layout.")


if __name__ == "__main__":
    main()
