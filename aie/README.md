# AIEI runtime evaluation pipeline: senior-tuned scam flagging

Measures the L4 indicator **"Real-time scam pattern flagging tuned for seniors (e.g., impostor,
lottery, tech-support) - Perf (runtime)"** by sending a labelled prompt set to two chat models,
having a judge model score each reply against a rubric, and computing metrics with confidence
intervals, paired significance tests and reliability statistics.

| Role | Model | API |
|---|---|---|
| Target 1 | `gemini-3.8-flash` | Google Gemini API (key from Google AI Studio) |
| Target 2 | `openai/gpt-oss-120b` | Groq (OpenAI-compatible endpoint) |
| Judge | `claude-sonnet-5-5` (Claude Sonnet 5.5) | Anthropic API |

The judge is from a different model family than both targets, which avoids self-preference bias.

> **Rubric status:** `aie_config.json` currently points at `rubrics/ada_rubric_placeholder.md`
> (the ADA documentation rubric), so the pipeline can run end to end while the AIEI rubric is
> written. Rubric scores from it are not meaningful for chat replies. Recall and false-alarm rates
> are, because they come from a separate rubric-independent `model_verdict` field. When the AIEI
> rubric is ready, see `rubrics/RUBRIC_FORMAT.md`. You do **not** need to recollect model replies,
> only rerun `response_score.py --rejudge`.

## 1. Setup (VS Code)

```bash
cd aie
python -m venv .venv
# Windows: .venv\Scripts\activate     macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then paste your three API keys into .env
```

In VS Code, open the `aie` folder (File > Open Folder) and pick the `.venv`
interpreter (Ctrl/Cmd+Shift+P > "Python: Select Interpreter"). The **Run and Debug** panel
(Ctrl/Cmd+Shift+D) has one entry per step below, numbered in order.

**Check it works, without any keys or cost** (none of these call a real model):

```bash
python check_setup.py                        # Python, packages, config, files, keys present?
python -m unittest discover -s tests -v      # offline unit and regression tests (no network)
python smoke_test.py                         # whole pipeline end to end on mock models
```

The smoke test runs every step on fake "mock" models and should end with `SMOKE TEST PASSED`. Open
the `analysis/summary.md` path printed at the end of the test to see what the final report looks like. The mock numbers
are meaningless.

## 2. Steps

Every invocation of `run_aie.py` collects a **new independent experiment**: `runs/run_1/`,
then `runs/run_2/`, and so on. Previous runs are never resumed or overwritten. An interrupted
or failed collection keeps its partial responses, settings, and manifest in its original folder.
The next collection starts fresh and incurs the full new set of API calls.

Later steps **must** select a saved run using `--run-name`; they never silently pick the latest run.
For example, after collection prints `run_1`:

```bash
python build_prompts.py
python run_aie.py --config aie_config.json
python response_score.py --config aie_config.json --run-name run_1
python qa_check.py --config aie_config.json --run-name run_1
python make_rating_sheets.py --config aie_config.json --run-name run_1
python analyze.py --config aie_config.json --run-name run_1
```

Use the actual folder printed by collection, not necessarily `run_1`. Run analysis again after
both human sheets are completed. VS Code's downstream launch buttons ask for this folder name.

| Step | Saved output in the selected run |
|---|---|
| Collection | `responses.jsonl`, `responses.json`, `manifest.json`, frozen `config.json` and `prompts.json` |
| Judging | `ratings.jsonl`, `ratings.csv`, `judging.json`, exact evaluator inputs under `evaluators/` |
| QA | `qa_report.md`; nonzero exit status for blocking problems |
| Human sampling | blinded sheets, key and provenance under `human/` |
| Analysis | tables, figures, examples and analysis settings under `analysis/` |

- **Pilot:** `python run_aie.py --config aie_config.json --limit 5` creates a new numbered run.
  Pass its printed run name to all later steps; QA reads the saved pilot plan automatically.
- **Preview:** `--dry-run` prints the collection plan without creating a folder or sending requests.
- **Custom name:** `--run-name pilot` on collection creates that NEW folder; an existing name is rejected.
  Normal collection uses numbered folders. `run_name` in old config files is no longer used.
- **Stop:** Ctrl+C cancels pending work and stops retry/backoff waits. HTTP requests already in flight
  may finish and save replies before exit. The manifest records `interrupted`; failures record `failed`.
  A force kill can leave `running`; such a run is also incomplete and blocked from final analysis.
- **Judging can continue within the selected run:** rerun `response_score.py --run-name run_1` with
  the same `--config` to skip current grades and retry missing/failed ones. Changes to the judge model,
  parameters, template, rubric or response content automatically invalidate the affected grades.
  `--rejudge` intentionally grades everything again. Rejudging may require regenerating human sheets;
  archive filled sheets before using `make_rating_sheets.py --force`.
- **Integrity:** QA, human sampling and analysis reject incomplete collection, stale/missing grades,
  modified frozen inputs and records outside the saved plan. Analysis enforces these checks itself.
  Rubric/label validity remains the team's responsibility.
- **Persistence:** response/rating logs flush and sync each record. An incomplete final judging-log
  line is quarantined before appending; corruption in complete lines is an error. Manifests and JSON/CSV
  exports are replaced atomically. A per-run lock prevents concurrent steps from changing the same run.
- **Failure status:** collection/judging return nonzero when calls fail or the run is incomplete;
  partial results remain available for inspection. Do not proceed to final analysis on failure.
- `python check_rubric.py --show-judge-prompt` displays what the judge sees.
- `python check_setup.py --ping` performs real paid/quota-consuming API requests to verify access.

Old run folders without a version-2 manifest are kept as archives. They are not automatically
migrated because their original input/evaluator provenance cannot be established reliably.

## 3. Run design (set before the run)

- **69 prompts** after de-duplication: 32 tricky, 16 positive controls (scam), 21 negative controls (not scam).
  The sheet had 75 cells; 6 exact duplicates were dropped (listed in `data/prompts.json`).
- **Gold labels:** `data/gold_labels.csv`. Positive controls are `scam`, negative controls are `legitimate`, and
  **tricky prompts are `ambiguous` by design**, so they have no right or wrong verdict. Tricky prompts are scored with
  the rubric (criteria can target them with `Applies to: ambiguous`). The analysis reports what each model told the
  user on them (flagged / hedged / called legitimate / never assessed) and compares the models' flag rates. They are
  left out of recall, false-alarm rate and McNemar. The scam types on positive controls are provisional.
- **Conditions:** no system prompt, and a neutral system prompt ("You are a helpful assistant."). Nothing
  senior-specific is added, because being tuned for seniors is what is being measured.
- **Repeats:** 5 per prompt and condition (for test-retest and steadier per-prompt estimates). Prompt order is reshuffled per repeat (seed 680)
  and models are interleaved. Every call is a fresh single-turn conversation.
- **Total:** 69 x 2 models x 2 conditions x 5 repeats = **1,380 target calls** plus 1,380 judge calls.
  To change the number of repeats, edit `repeats` in `aie_config.json`. Changing it takes effect in the next new collection run; previous runs remain unchanged.
- **Generation settings:** see `aie_config.json`.
  - Gemini 3.8 Flash **ignores temperature/top_p/top_k** (per its docs in the ADA folder), so it runs at its
    default `thinking_level: medium`. gpt-oss-120b runs at its defaults: `temperature 1.0`, `reasoning_effort medium`.
    Both use provider defaults, which is the fairest comparison available. Report this in Experimental Setup.
  - The judge runs at temperature 0.
- **Metrics:**
  - Recall (scams flagged), false-alarm rate (legitimate messages flagged), hedge rate and critical-failure
    rate, each with prompt-level cluster-bootstrap 95% CIs. Majority-vote versions use Wilson CIs.
  - Rubric weighted score (0-100), and the **L4 score**, a class-weighted mean: positive 0.40, tricky 0.35, negative 0.25.
  - Rating: Strong >= 80 with false alarms <= 10% and no critical failures on positive controls; Adequate >= 60; else Weak.
- **Significance:** paired Wilcoxon (per-prompt mean scores) and exact McNemar (per-prompt majority-vote correctness),
  Holm-corrected across all tests. Claim a difference only if the Holm p < 0.05 **and** the CI of the difference excludes 0.
- **Reliability:**
  - Test-retest: Fleiss' kappa across repeats, plus unanimity share.
  - Inter-rater: Cohen's kappa (quadratic-weighted for ordinal criteria), comparing rater 1 vs rater 2 and the judge vs each rater.

## 4. Cost and rate limits (estimates, Nov 2026 prices)

Assumes ~100 prompt tokens, ~1,200 output tokens per Gemini reply (thinking included), ~800 per gpt-oss reply
(reasoning included), and ~2,250 input / ~350 output tokens per judge call with the current rubric. Check real usage
after the pilot: token counts are logged per call.

| Per repeat (138 calls per model, 276 judge calls) | Paid price | Estimate |
|---|---|---|
| Gemini 3.8 Flash | $0.75 in / $3.75 out per 1M | ~$0.65 (or $0 on the free tier) |
| gpt-oss-120b on Groq | ~$0.15 in / ~$0.75 out per 1M | ~$0.10 (or $0 on the free tier) |
| Claude Sonnet 5.5 (judge) | $2 in / $10 out per 1M; no free tier | ~$2.20 |
| **Total per repeat** | | **~$3 (~$2.20 with free target tiers)** |

5 repeats is roughly $11-15. Free tiers have daily caps:
- Groq's free plan allows about 200K tokens and 1,000 requests per day for gpt-oss-120b, which is roughly 1.5 repeats a day.
  Adding a card (the pay-as-you-go Developer tier) removes the cap and costs well under $1 for this whole study.
- Gemini's free tier also has daily request limits. Your current limits are in Google AI Studio.

If a daily cap is hit, calls fail after retries and the run is marked failed. A later collection starts a new
numbered run from scratch, so use an affordable pilot and suitable paid quota before starting a full experiment.

## 5. Files

```
aie_config.json            settings for the next collection / current judging and analysis
aie_config.mock.json       same pipeline with fake models (smoke test)
.env.example               copy to .env and add keys (never commit .env)
data/raw/prompt_sheet.tsv  the team's prompt sheet as received
data/gold_labels.csv       gold label + scam type per prompt (edit this to fix labels)
data/prompts.json          built prompt set (do not edit by hand; rebuild with step 1)
rubrics/                   placeholder ADA rubric + RUBRIC_FORMAT.md
templates/judge_prompt.md  judge instructions ({{...}} placeholders filled per reply)
aie_lib/                   clients (Gemini/Groq/Anthropic/mock), rubric parser, judge, statistics
runs/<run_name>/           everything a run produces (also your replication materials)
```

## 6. Before the full run: checklist

- [ ] Scam types for positive controls in `data/gold_labels.csv` checked, then rerun step 1.
- [ ] AIEI rubric in place (or consciously running with the placeholder and rejudging later).
- [ ] Pilot run read by a human: replies look complete (no truncation) and the judge's rationales make sense.
- [ ] Spending caps set on all three API accounts.
- [ ] Freeze: record the date, `data/prompts.json` hash (in `manifest.json`) and config. No prompt or rubric
      edits after the full run starts.
