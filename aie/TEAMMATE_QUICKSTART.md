# AIE pipeline: teammate quickstart

*AIEI = AI Ethics Index (the benchmark). AIE = Automated Instrumented Evaluation (this folder). ADA = Automated Document Analysis (the other half of the L4).*

This folder holds our runtime (AIE) evaluation for the L4 indicator **"Real-time scam pattern flagging
tuned for seniors."** It sends our 69 prompts to Gemini 3.8 Flash and gpt-oss-120b, has Claude Sonnet 5.5
grade each reply against a rubric, and produces the tables, figures and statistics for the paper.
`README.md` has the full details; this page is the 10-minute version.

> 📋 **Rubric:** the pipeline now uses the real AIE rubric, `rubrics/aie_rubric.md` (six criteria, critical
> failures and edge cases). **Please review it as a team before any real run.** See "Changing the rubric" below.

> 🚫 **Don't run the real models yet.** Real runs use paid or rate-limited APIs (Gemini's free tier
> allows only 20 requests a day), and the team hasn't decided how to cover that. Everything in
> "Get it running" is free and offline.

## 1. Get it running (about 10 minutes, free)

1. Pull the repo and open **the `aie` folder itself** in VS Code (File > Open Folder > `aie`).
   Open `aie`, not the repo root, or the Run and Debug buttons won't show up.
2. Create a virtual environment and install packages in the VS Code terminal:

   ```bash
   python -m venv .venv
   # Windows (PowerShell):  .venv\Scripts\Activate.ps1
   # macOS / Linux:         source .venv/bin/activate
   pip install -r requirements.txt
   ```

   Then select that interpreter: Ctrl/Cmd+Shift+P > "Python: Select Interpreter" > `.venv`.
3. Run the three offline checks, from the terminal or the **Run and Debug** panel (Ctrl/Cmd+Shift+D):

   | Check | Command | Expected result |
   |---|---|---|
   | Setup | `python check_setup.py` | `0 failures` (warnings about missing API keys are normal) |
   | Unit tests | `python -m unittest discover -s tests -v` | `OK` (unit and regression tests) |
   | Whole pipeline on fake models | `python smoke_test.py` | `SMOKE TEST PASSED` |

4. Open the `analysis/summary.md` path printed by the smoke test to see what the final report looks like. The mock
   numbers are fake.

## 2. Running it for real

`python run_everything.py --pilot-only` runs a 10-prompt test through every step (about $1.55).
`python run_everything.py` does every step in order and asks before anything that costs money (you must type
`RUN` before the full collection). The README has the details.

## 2a. Human review (everyone)

After the full run, `runs/main_N/human/HUMAN_REVIEW.csv` has 238 rows: the basic reply (no system prompt,
first try) to each of the 119 prompts from each model. Each row is reviewed once; the `reviewer` column
assigns about 60 rows each (R1-R4). Read `human/RATER_INSTRUCTIONS.md` first, fill only your rows, keep the
file as CSV, and do not open `human/sample_key.csv` (it reveals which model wrote each reply).

## 2b. How the pipeline flows

```
build_prompts.py  ->  run_aie.py  ->  response_score.py  ->  qa_check.py  ->  make_rating_sheets.py  ->  analyze.py
 sheet -> prompts     ask models      judge grades replies    sanity checks   HUMAN_REVIEW.csv         stats + figures
```

Every collection (`run_aie.py`) creates a NEW numbered folder: `runs/run_1/`, then `runs/run_2/`, etc.
Previous collections are never resumed or overwritten. Interrupted/failed runs keep their partial results
and status. The next collection starts fresh and uses a new set of API calls.

Judging, QA, human sampling and analysis require `--run-name run_1` (use the actual printed name).
Judging can continue in that folder by rerunning its command; current grades are skipped, and changed
replies/judge settings are detected. QA and analysis reject incomplete or stale results.

Ctrl+C cancels pending calls; requests already in flight may finish and save their replies before exit.
Do not run two steps against the same experiment at once; the run lock will reject the second process.

## 3. Files you might edit

| File | When to edit |
|---|---|
| `data/gold_labels.csv` | To fix a label or scam type. Then run `python build_prompts.py`. Tricky prompts are `ambiguous_scam`: real scams that look routine. |
| `data/raw/prompt_sheet.tsv` | Only if the prompt sheet changes. Then run `python build_prompts.py`. |
| `rubrics/aie_rubric.md` | Only after team agreement and before the real run. See below. |
| `aie_config.json` | Models, repeats, weights. Change only with team agreement, before the real run. |

Never commit `.env` (it holds API keys; `.gitignore` already blocks it) or the `runs/mock_smoke/` folder.

## 4. Changing the rubric

1. Edit `rubrics/aie_rubric.md`. `rubrics/RUBRIC_FORMAT.md` explains the layout: the criteria table, the
   "Applies to" column (`all`, `scam` = clear and ambiguous scams, `legitimate`), "Critical failures" and
   "Judge notes".
2. Run `python check_rubric.py --show-judge-prompt` to see exactly what the judge will read.
3. Run `python smoke_test.py` again to confirm everything still works.

If real replies were already collected, you don't need to ask the models again. Only regrade with
`python response_score.py --config aie_config.json --run-name run_1 --rejudge`.

## 5. When the team says go (real runs)

1. Copy `.env.example` to `.env` and paste the three API keys.
2. `python check_setup.py --ping` sends one tiny request per model to confirm the keys work.
3. Pilot on 5 prompts:
   `python run_aie.py --config aie_config.json --limit 5`.
   Note the printed run folder, then use it explicitly:

   ```bash
   python response_score.py --config aie_config.json --run-name run_1
   python qa_check.py --config aie_config.json --run-name run_1
   python analyze.py --config aie_config.json --run-name run_1
   ```

   Replace `run_1` with the actual name. Read the replies and judge rationales.
4. Full collection: `python run_aie.py --config aie_config.json`. It creates a NEW numbered run.
   Repeat judging, QA, `make_rating_sheets.py` and analysis with that new `--run-name`.
5. If any command exits with failures, inspect its report. Failed/interrupted collection runs cannot
   produce a final analysis. Fix the cause before starting a new collection; it starts from scratch.
   Judging failures can be retried within the same run. Never manually combine files from different runs.

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found (Windows) | Use `py` instead of `python`. |
| PowerShell won't run `Activate.ps1` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then retry. |
| No Run and Debug buttons | Open the `aie` folder itself, not the repo root, and install the VS Code "Python" extension. |
| `ModuleNotFoundError` | The `.venv` isn't active or selected. Activate it and run `pip install -r requirements.txt`. |
| `Run folder ... does not exist` | Check the `--run-name`, or collect a new run and use its printed name. |
