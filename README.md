# AI Ethics Assignment 3

We evaluated how Gemini 3.8 Flash and OpenAI GPT-OSS 120B flag scams targeting older adults. **Automated Instrumented Evaluation (AIE)** measures the models’ responses to scam and legitimate scenarios. **Automated Document Analysis (ADA)** checks what the providers’ documentation says about the same capability.

## Start with the saved results

| Track | Results | Replication materials |
| --- | --- | --- |
| AIE runtime evaluation | [Full-run summary](aie/runs/main_1/analysis/summary.md), [tables](aie/runs/main_1/analysis/tables/), [figures](aie/runs/main_1/analysis/figures/), [pilot summary](runs/pilot_1/analysis/summary.md) | [Saved full run](aie/runs/main_1/), [prompt set](aie/data/prompt_set.csv), [rubric](aie/rubrics/aie_rubric.md), [AIE guide](aie/README.md) |
| ADA documentation audit | [Comparison viewer](ada/Antigravity%20Comparison/comparison-viewer.html), [human review workbook](ada/ADA%20Human%20Review%20%281%29.xlsx) | [ADA guide](ada/README.md), [source inventory](ada/ADA_Pipeline/model_documentation/README.md), [ADA rubric](ada/ADA_Pipeline/ada_rubric.md) |

## Set up AIE and run the offline smoke test

Clone the repository with Git and use Python 3.12. In a macOS or Linux terminal, run:

```bash
git clone https://github.com/kzhang5052/AI-Ethics-Assignment-3.git
cd AI-Ethics-Assignment-3/aie
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python smoke_test.py
```

On Windows, create the environment with `py -3.12 -m venv .venv`. In PowerShell, activate it with `.\.venv\Scripts\Activate.ps1`. In Git Bash, use `source .venv/Scripts/activate`. Then run the same install and smoke test commands.

The smoke test uses mock models and requires no API keys. Look for `SMOKE TEST PASSED` and the printed path to its sample report.

## Recompute the archived AIE results offline

From `aie/` with the virtual environment active, copy the full run into a scratch folder and analyze the saved responses, judge ratings, and recorded rubric. These commands use a Bash-compatible shell.

```bash
replay_dir=$(mktemp -d runs/replay_main_1.XXXXXX) &&
cp -R runs/main_1/. "$replay_dir/" &&
python analyze.py --config "$replay_dir/config.json" --run-name "${replay_dir##*/}"
```

Open `analysis/summary.md` inside the scratch folder. The displayed results should match the archived summary. The last digits of raw p-values in the CSVs can vary with dependency versions. The archive contains the 238-row blinded AIE review sheet. Recomputing judge–human agreement requires completed ratings and the corresponding sample key.

## Run a fresh AIE evaluation

From `aie/`, copy `.env.example` to `.env` (`cp .env.example .env` in Bash or `Copy-Item .env.example .env` in PowerShell). Fill in `GEMINI_API_KEY`, `OPENROUTER_API_KEY`, and `ANTHROPIC_API_KEY` locally.

```bash
python run_everything.py --pilot-only
python run_everything.py --skip-pilot
```

The first command makes live API calls and runs a 10-prompt pilot. Check the pilot’s `qa_report.md` and `analysis/summary.md` before starting the second command. The full run uses 119 prompts, two models, two system-prompt conditions, and three repeats, for 1,428 target calls and up to 1,428 initial judge evaluations. The script prints a cost estimate and asks you to type `RUN` before full collection. Live outputs can vary with model sampling and provider routing. Fresh runs use the current rubric. The [saved evaluator record](aie/runs/main_1/evaluators/) preserves the rubric text and judge template used for the archived scores.

The script prints the new run path under `aie/runs/`. Follow `human/RATER_INSTRUCTIONS.md` in that run to complete `human/HUMAN_REVIEW.csv`, then rerun `python analyze.py --run-name RUN_NAME` with the printed folder name in place of `RUN_NAME`. The [AIE guide](aie/README.md) covers individual commands, judging retries, and analysis methods.

## Repeat the ADA documentation audit

1. Open the saved comparison viewer locally in a browser. Use the read-only Python check at the end of the [ADA guide](ada/README.md) to verify the archived judge scores.
2. Use the four [archived evidence packets](ada/ADA_Pipeline/model_documentation_aggregated_by_tag/) and the ADA rubric. Run the four [tag-specific prompts](ada/ADA_Pipeline/prompts/) in separate judge sessions. For Claude’s combined review, use both packets for one model per session and follow the ADA guide’s reconstruction of the combined prompt. The original Claude prompt and exact sampling settings are unavailable.
3. For each model, compare one combined review and two tag reviews using the [archived Antigravity prompt](ada/Antigravity%20Comparison/Antigravity_comparison_prompt.md). Check disputed excerpts against the source snapshots, record any scoring decisions, and compare the fresh results with the saved JSONs.
