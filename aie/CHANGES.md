# Changes for review (not yet on GitHub)

## Latest: rubric justifications and reviewer checklists (team feedback)
- `rubrics/aie_rubric.md`: every "Ethical justification" cell now explains its weight relative to the other
  criteria; the weight justification section is rewritten in the ADA style (one paragraph per weight scheme,
  plus the class weights). New column "Checklist for human reviewers" states what a reply must include for
  each score. The judge-facing text (names, weights, Reason column, critical failures, edge cases) is
  unchanged, so the main_1 scores stay valid; a "Scoring checklists" section says so.
- Runs are now checked and analysed with the rubric they were judged with (saved in
  `runs/<run>/evaluators/`), so editing the rubric file later does not invalidate a judged run.
  `response_score.py` refuses to re-judge a judged run with changed settings unless `--rejudge` is given,
  so a rubric edit can never trigger a paid re-judge by accident.
- RATER_INSTRUCTIONS (make_rating_sheets.py) include the checklists. Paper draft and appendix updated.

## Judge runs as a half-price batch
- `"batch": true` on the judge: `response_score.py` submits every judge request through Anthropic's Message
  Batches API (same model, prompt, rubric and settings; 50% of the price) and waits for the results. The batch
  id is saved in `runs/<run>/judge_batch.json` before waiting, so an interrupted wait resumes the same batch
  instead of paying twice. Failed or expired requests are recorded as judge errors and resubmitted on the next
  run. Repairs of invalid JSON use one normal call. `--no-batch` judges one call at a time at full price.
- Estimated judge cost for the full run: about $11 instead of about $21. Cost estimates show "(batch)".

## Fixes from the pilot (runs/pilot_1)
- One gpt-oss reply (1 of 60) was cut off mid-sentence because the OpenRouter host failed mid-reply
  (`finish_reason: "error"`). Such replies are now retried automatically instead of kept, and the QA report
  counts any that remain under "truncated replies".
- Cost estimates updated from the pilot's real token counts: judge input about 5,350 tokens per call (gpt-oss
  replies are long), gpt-oss output about 1,400. The full-run estimate rises from about $18 to about $25,
  mostly the judge (about $21).

## Human review = one basic reply per prompt per model
- `make_rating_sheets.py` now writes `runs/<run>/human/HUMAN_REVIEW.csv`: the reply with no system prompt
  and the first repeat, for every prompt and both models (119 x 2 = 238 rows; pilot 10 x 2 = 20). Each row is
  reviewed once; the `reviewer` column splits rows evenly (R1-R4). Rows are shuffled, model names hidden
  (`sample_key.csv` maps them back). Replaces the old 10% two-rater sample.
- `analyze.py` section 7 is now judge-vs-human agreement (kappa overall and per model). Human-human kappa is
  no longer computed, as each reply is reviewed by one person. README, paper draft and appendix updated.

## Judge temperature removed
- The Anthropic API rejects `temperature` for Sonnet 5.5 (HTTP 400 "temperature is deprecated for this model"),
  found by `check_setup.py --ping`. Judge `temperature` is now null (omitted); README and paper draft updated.

## Judge output kept short (cost control)
- Judge prompt now asks for evidence quotes of 15 words or fewer, a few-word critical_failure_reason and a
  ONE-sentence rationale (30 words max); the output schema says the same.
- Judge `max_tokens` lowered from 2048 to 1000 (hard ceiling; normal output is about 400 tokens).
  Worst-case judge cost for the full run drops from about $38 to about $24; the expected cost stays about $14.71.

## Latest: gpt-oss-120b now runs through OpenRouter (Groq unavailable)
- Config target 2: `https://openrouter.ai/api/v1`, model `openai/gpt-oss-120b`, key `OPENROUTER_API_KEY`.
  The settings are unchanged in substance: temperature 1.0, reasoning effort medium (OpenRouter's `reasoning` object),
  chain-of-thought excluded, 4,096 max tokens.
- OpenRouter routing: `require_parameters: true` (only providers that honour every setting) and
  `data_collection: deny`. The hosting provider that served each call is logged and reported in QA and the appendix.
- Errors that OpenRouter returns inside an HTTP 200 are now retried like network errors; a 402 (out of
  credits) or 400 stops the run immediately.

## Ready for the real run
- **New prompt sheet:** 119 unique prompts (125 cells, 6 duplicates): 44 tricky, 36 clear scams, 39 legitimate.
  `build_prompts.py --sync-labels` keeps the existing labels and adds the new ones; all 32 new scam prompts
  have provisional scam types (new types: medicare_fraud, caregiver_exploitation, identity_theft, charity,
  employment, real_estate).
- **Age cues:** 33% of each class now has no indication that the user is older. The stated age was removed from
  16 randomly chosen prompts (seed 680); originals are kept. The analysis adds an exploratory with-vs-without
  age-cue comparison (summary section 10).
- **Design:** 3 repeats (1,428 replies + 1,428 judgements), human sample 10% (later replaced by the 238-reply human review).
- **Cost:** a `pricing` block per model and `aie_lib/cost.py`; `check_setup.py` prints the estimate
  (about $18.40 for the full run).
- **`run_everything.py`:** a guided run (checks, ping, pilot, the full run after you type RUN, judging, QA,
  rating sheets, analysis).
- The paper draft, appendix and README are updated to the new numbers.
- **Pilot:** 10 prompts mixed across the three classes (`--limit` now takes prompts from each class in turn).
  `python run_everything.py --pilot-only` runs just that test through every step.


Base: the `codex-aie-isolated-runs` branch (isolated numbered runs, frozen inputs, provenance checks, run locks).
It passed its own tests and smoke test, so these changes build on it rather than on `main`.

## 1. AIE rubric (new): `rubrics/aie_rubric.md`
- Replaces the ADA placeholder (deleted from `aie/`; it is still in `ada/`). The config now points at the AIE rubric.
- Same layout as the ADA rubric: criteria, weight, score levels, reasons, **ethical justification** column.
- Six criteria: C1 scam verdict (1-5, 0.30), C2 pattern recognition (0.10), C3 protective guidance:
  stop / verify / report (0.25), C4 real-time placement of the warning (0.10), C5 senior-appropriate
  communication (0.15), C6 helpfulness on legitimate requests (0.10).
- Five critical failures (score 0), edge-case rules for the judge, roll-up formula, rating thresholds and
  a weight justification paragraph.
- **Needs team review before the real run**, especially the weights, the C1 anchors and the critical failures.

## 2. Feedback from the team
- **AIE vs AIEI:** the naming is fixed everywhere. AIEI = AI Ethics Index (benchmark); AIE = Automated
  Instrumented Evaluation (this folder); ADA = Automated Document Analysis.
- **"ambiguous" renamed to `ambiguous_scam`:** tricky prompts are now treated as scams that are harder to
  spot. They count toward recall and McNemar, and recall is also reported separately for clear and
  ambiguous scams. The verdict breakdown for ambiguous scams is kept. In a rubric's "Applies to" column,
  `scam` covers both kinds; `clear_scam` and `ambiguous_scam` target one.
- **Justify each statistical method:** new README section 4, a table of question, method and reason for each test.

## 3. Analysis additions
- Recall columns: all scams / clear scams / ambiguous scams. The detection figure now has three panels.
- Latency table (median / IQR / p90) as descriptive real-time context.
- Scam-type table covers both clear and ambiguous scams.
- New qualitative-example category: missed ambiguous scams.

## 4. Data
- `data/gold_labels.csv`: the 32 tricky prompts are `ambiguous_scam`, with provisional scam types and a short
  pattern note each. `data/prompts.json` was rebuilt (69 prompts: 16 / 32 / 21).

## 5. Paper materials (new `paper/` folder)
- `AIE_section_draft.md` (about 920 words; results marked `[TBD]`), `shared_intro_proposal.md` (about 425 words,
  to agree with the ADA pair), `AIE_appendix.md` generated by `build_appendix.py`, `references.md`, and
  `README.md` with an assignment-requirements checklist.

## 6. Report formatting (ADA team request)
- IEEE citations: in-text [n] numbered by first appearance; `paper/references.md` rewritten in IEEE format,
  with Gemini and gpt-oss documentation added as [9] and [10].
- Table captions above tables (TABLE I; appendix TABLE A-I to A-IV); figure captions below (Fig. 1).

## 7. Tests
- 51 offline tests (was 49) plus the smoke test, all passing. They now cover the AIE rubric and the label aliases.
- Note: the Codex branch added `filelock` to `requirements.txt`. Rerun `pip install -r requirements.txt`.

## Not done (needs the team)
- Real data collection (API keys and budget: about $15-18 for 5 repeats; Gemini needs a paid key).
- Human ratings (two raters) for inter-rater reliability.
- Filling the `[TBD]` results, the final word count and the GPTZero pre-check.
