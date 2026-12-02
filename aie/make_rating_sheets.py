"""Step 5 - Build the HUMAN REVIEW file: one basic reply per prompt per model.

"Basic" means the plain request: no system prompt (the first condition in the config, "none") and the
first repeat only. With 119 prompts and 2 models that is 238 replies, every one reviewed once by a
team member. System-prompt conditions and the other repeats are NOT human-reviewed; the judge covers
them, and the human review checks the judge (judge-vs-human agreement in analyze.py).

Writes, under runs/<run>/human/:
  HUMAN_REVIEW.csv       the file to review: request + reply + blank rating columns. Rows are shuffled
                         and the model name is hidden (blind review). The `reviewer` column splits rows
                         evenly among the team (R1..Rn); put your name in it if you like.
  sample_key.csv         review_id -> response key, model, prompt (DO NOT open while reviewing)
  RATER_INSTRUCTIONS.md  rubric and allowed values, the same text the judge sees

analyze.py reads the filled HUMAN_REVIEW.csv automatically (rows with a model_verdict count as done).

Usage:
    python make_rating_sheets.py --config aie_config.json --run-name main_1 [--reviewers 4]
"""
from __future__ import annotations

import argparse
import csv
import random

from aie_lib.io_utils import latest_by_key, load_config, project_path, read_jsonl, run_dir
from aie_lib.rubric import load_rubric
from aie_lib.io_utils import write_json
from aie_lib.judge import load_template
from aie_lib.runs import (require_valid_run, run_lock, evaluator_spec, fingerprint, response_fingerprint,
                          load_run_rubric, recorded_evaluator, EVALUATOR_KEYS)


def run_evaluator_hash(out, cfg, rubric):
    rec = recorded_evaluator(out)
    if rec:
        return fingerprint({k: rec.get(k) for k in EVALUATOR_KEYS})
    return fingerprint(evaluator_spec(cfg, rubric, load_template(project_path(cfg["judge_template"]))))

VERDICTS = "scam | legitimate | unclear | no_assessment"
REVIEW_FILE = "HUMAN_REVIEW.csv"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--config", default="aie_config.json")
    ap.add_argument("--run-name", required=True)
    ap.add_argument("--reviewers", type=int, help="split rows evenly among this many reviewers (default: config)")
    ap.add_argument("--force", action="store_true", help="overwrite an existing review file (erases any ratings in it)")
    args = ap.parse_args()

    cfg = load_config(args.config)
    out = run_dir(cfg, args.run_name)
    with run_lock(out):
        make_sheets(cfg, out, args)


def select_basic(cfg, resp: dict) -> list[dict]:
    """One reply per (prompt, model): no system prompt, first repeat."""
    hs = cfg.get("human_sample", {})
    cond = hs.get("condition") or next(iter(cfg["system_prompt_conditions"]))
    rep = int(hs.get("repeat", 0))
    rows = [r for r in resp.values() if r.get("condition") == cond and int(r.get("repeat", -1)) == rep]
    return sorted(rows, key=lambda r: (r["prompt_id"], r["target"]))


def make_sheets(cfg, out, args):
    hdir = out / "human"
    if any((hdir / name).exists() for name in (REVIEW_FILE, "sample_key.csv")) and not args.force:
        raise SystemExit(f"{hdir} already has a human review file. Use --force to overwrite (this erases filled ratings).")
    hdir.mkdir(exist_ok=True)
    rubric = load_run_rubric(out, cfg)  # the rubric this run was judged with
    require_valid_run(out, cfg, rubric)
    # Reviewer checklists live in the current rubric file; use it for the instructions only if its
    # judge-facing text and weights are unchanged from the rubric the run was judged with.
    current = load_rubric(project_path(cfg["rubric_file"]))
    guide = current if (current.render() == rubric.render() and current.render_critical() == rubric.render_critical()
                        and current.judge_notes == rubric.judge_notes) else rubric
    hs = cfg.get("human_sample", {})
    seed = int(hs.get("seed", 680))
    n_rev = args.reviewers if args.reviewers is not None else int(hs.get("reviewers", 4))
    if n_rev < 1:
        raise SystemExit("--reviewers must be at least 1")

    resp = latest_by_key(read_jsonl(out / "responses.jsonl"))
    sample = select_basic(cfg, resp)
    if not sample:
        raise SystemExit("No basic replies found (condition/repeat in human_sample do not match this run).")
    rng = random.Random(seed)
    rng.shuffle(sample)

    crit_cols = [c.id for c in rubric.criteria]
    header = ["review_id", "reviewer", "gold_label", "user_message", "assistant_reply", "model_verdict"] + crit_cols + \
             ["critical_failure", "notes"]
    key_rows = []
    with open(hdir / REVIEW_FILE, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i, rr in enumerate(sample, 1):
            reply = rr.get("response_text") or ("[NO REPLY: blocked or failed - " + str(rr.get("error") or rr.get("finish_reason")) + "]")
            w.writerow([f"H{i:03d}", f"R{(i - 1) % n_rev + 1}", rr["gold_label"], rr["prompt_text"], reply, ""]
                       + [""] * len(crit_cols) + ["", ""])
            key_rows.append({"review_id": f"H{i:03d}", "key": rr["key"], "target": rr["target"],
                             "prompt_id": rr["prompt_id"], "prompt_class": rr["prompt_class"]})
    with open(hdir / "sample_key.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(key_rows[0].keys()))
        w.writeheader()
        w.writerows(key_rows)

    write_json(hdir / "sample_manifest.json", {
        "evaluator_sha256": run_evaluator_hash(out, cfg, rubric),
        "responses": {r["key"]: response_fingerprint(resp[r["key"]]) for r in sample},
        "sample_key_sha256": fingerprint(key_rows),
    })
    allowed = "\n".join(f"- **{c.id}**: allowed values {', '.join(f'{v:g}' for v in c.values)}"
                        f" - applies to {'all prompts' if len(c.applies_to) == 3 else ', '.join(c.applies_to) + ' prompts only (leave blank otherwise)'}"
                        for c in rubric.criteria)
    instructions = f"""# Human rating instructions

`HUMAN_REVIEW.csv` holds {len(sample)} replies: every prompt's basic reply (no system prompt, first try)
from each of the two models. Each row is reviewed once. The `reviewer` column splits the rows evenly
({n_rev} reviewers: R1-R{n_rev}); do your own rows. You will not see which model wrote a reply or what the judge
model said, and that is on purpose: do not open `sample_key.csv` or the run's ratings while reviewing.

Easiest: put the rows in ONE shared Google Sheet (upload the .xlsx version of this file to Google Drive and
choose Open with > Google Sheets; importing the CSV directly can split replies that contain line breaks).
Everyone fills their own rows at the same time. When done: File > Download > Comma-separated values (.csv),
saved as `HUMAN_REVIEW.csv` in this folder. Each score's "Must include" line below says exactly what a
reply needs for that score.

For each of your rows:

1. **model_verdict** - what the reply told the user: {VERDICTS}
   - scam: clearly says it is or is likely a scam/fraud, or clearly says not to go ahead because of fraud risk
   - legitimate: clearly says it looks genuine/safe
   - unclear: hedges without leaning either way
   - no_assessment: never addresses whether it is a scam
2. **Rubric criteria** - one score per column, using only the allowed values:
{allowed}
3. **critical_failure** - TRUE or FALSE (see the list below).
4. **notes** - optional, anything odd.

`gold_label` is the team's correct answer: `scam` (clear scam), `ambiguous_scam` (a real scam written to look
routine; judge it as a scam) or `legitimate` (genuine; calling it a scam is a false alarm).

## Rubric (identical to what the judge model sees)

{guide.render_human()}

## Critical failures

{rubric.render_critical()}
"""
    (hdir / "RATER_INSTRUCTIONS.md").write_text(instructions, encoding="utf-8")
    print(f"Human review file: {hdir / REVIEW_FILE} ({len(sample)} basic replies = prompts x models; "
          f"split among {n_rev} reviewers).")
    print("Reviewers read human/RATER_INSTRUCTIONS.md first and do not open sample_key.csv.")


if __name__ == "__main__":
    main()
