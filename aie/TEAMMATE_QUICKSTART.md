# AIEI pipeline: teammate quickstart

This folder holds our runtime (AIE) evaluation for the L4 indicator **"Real-time scam pattern flagging
tuned for seniors."** It sends our 69 prompts to Gemini 3.8 Flash and gpt-oss-120b, has Claude Sonnet 5.5
grade each reply against a rubric, and produces the tables, figures and statistics for the paper.
`README.md` has the full details; this page is the 10-minute version.

> ⚠️ **The rubric is a placeholder.** `aie_config.json` points at `rubrics/ada_rubric_placeholder.md`,
> which is the ADA (documentation) rubric. It's there only so the pipeline runs end to end, and its scores
> mean nothing for chat replies. Recall and false-alarm rates are still valid: they come from a separate
> verdict field, not the rubric. When the AIEI rubric is finished, see **Swapping in the real rubric** below.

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
   | Setup | `python check_setup.py` | `0 failures` (warnings about missing API keys and the placeholder rubric are normal) |
   | Unit tests | `python -m unittest discover -s tests -v` | `Ran 21 tests ... OK` |
   | Whole pipeline on fake models | `python smoke_test.py` | `SMOKE TEST PASSED` |

4. Open `runs/mock_smoke/analysis/summary.md` to see what the final report looks like. The mock
   numbers are fake.

## 2. How the pipeline flows

```
build_prompts.py  ->  run_aie.py  ->  response_score.py  ->  qa_check.py  ->  make_rating_sheets.py  ->  analyze.py
 sheet -> prompts     ask models      judge grades replies    sanity checks   blind human sample       stats + figures
```

Each step writes into `runs/<run_name>/`. If a step is interrupted, rerun the same command: it skips
what's done and retries only what's missing or failed.

## 3. Files you might edit

| File | When to edit |
|---|---|
| `data/gold_labels.csv` | To fix a label or scam type. Then run `python build_prompts.py`. Tricky prompts are `ambiguous` by design. |
| `data/raw/prompt_sheet.tsv` | Only if the prompt sheet changes. Then run `python build_prompts.py`. |
| `rubrics/aiei_rubric.md` (new) | When the AIEI rubric is ready. See below. |
| `aie_config.json` | Models, repeats, weights. Change only with team agreement, before the real run. |

Never commit `.env` (it holds API keys; `.gitignore` already blocks it) or the `runs/mock_smoke/` folder.

## 4. Swapping in the real rubric

1. Write the rubric as a markdown table in the same layout as the ADA rubric. `rubrics/RUBRIC_FORMAT.md`
   has the exact format and an example, including the optional "Applies to" column (`scam`, `legitimate`,
   `ambiguous`) and a "Critical failures" list.
2. Save it as `rubrics/aiei_rubric.md`.
3. In `aie_config.json`, change `"rubric_file"` to `"rubrics/aiei_rubric.md"`.
4. Run `python check_rubric.py --show-judge-prompt` to see exactly what the judge will read.
5. Run `python smoke_test.py` again to confirm everything still works with the new rubric.

If real replies were already collected, you don't need to ask the models again. Only regrade with
`python response_score.py --config aie_config.json --rejudge`.

## 5. When the team says go (real runs)

1. Copy `.env.example` to `.env` and paste the three API keys.
2. `python check_setup.py --ping` sends one tiny request per model to confirm the keys work.
3. Pilot on 5 prompts:
   `python run_aie.py --config aie_config.json --run-name pilot --limit 5`, then run
   `response_score.py`, `qa_check.py --limit 5` and `analyze.py` with `--run-name pilot`.
   Read the replies and the judge's rationales before going further.
4. Full run: the same commands without `--run-name` and `--limit`. Then `make_rating_sheets.py` for the
   two human raters, and `analyze.py` again once both rating sheets are filled in.

## 6. Troubleshooting

| Problem | Fix |
|---|---|
| `python` not found (Windows) | Use `py` instead of `python`. |
| PowerShell won't run `Activate.ps1` | Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then retry. |
| No Run and Debug buttons | Open the `aie` folder itself, not the repo root, and install the VS Code "Python" extension. |
| `ModuleNotFoundError` | The `.venv` isn't active or selected. Activate it and run `pip install -r requirements.txt`. |
| `Run folder ... does not exist` | Check the `--run-name`, or run `run_aie.py` first. |
