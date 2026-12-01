# Paper materials (AIE side)

| File | What it is | Status |
|---|---|---|
| `AIE_section_draft.md` | The AIE L4 section of the paper (about 1,020 words including the Table I and Fig. 1 captions; the limit is 1,000 +/- 10%, so keep the filled-in results short) | Draft. Results are `[TBD]` until the real run |
| `shared_intro_proposal.md` | Proposal for the shared 500-word introduction and conclusion (both L4s) | Proposal: agree it with the ADA pair |
| `AIE_appendix.md` | Methodological appendix (replication details), generated from the pipeline files | Regenerate after the run with `--run-name` |
| `build_appendix.py` | Rebuilds the appendix from config, prompts, rubric and judge template | Ready |
| `references.md` | IEEE-style bibliography, numbered by first citation | A few "to do" items: cite primary PDFs |

## Formatting conventions (agreed with the ADA team)

- **Citations: IEEE.** In-text numbers in square brackets, e.g. [1] or [7, 8], numbered in order of first appearance.
  Bibliography entries follow IEEE format (see `references.md`). After merging with ADA, renumber across the whole paper.
- **Table captions go ABOVE the table.** IEEE style: "TABLE I" on one line, then the title on the next
  (appendix tables are TABLE A-I, A-II, ...).
- **Figure captions go BELOW the figure.** IEEE style: "Fig. 1. Caption text."
- Match the remaining formatting (fonts, heading style, spacing) to the ADA team's report file once we have it.

## After the real run

1. `python analyze.py --config aie_config.json --run-name run_N` (and again once `human/HUMAN_REVIEW.csv` is filled).
2. Fill every `[TBD]` in `AIE_section_draft.md` from `runs/run_N/analysis/summary.md`. Use
   `qualitative_examples.md` for the short quotes, and paste `figures/detection_rates.png` as Figure 1.
3. `python paper/build_appendix.py --run-name run_N` adds model versions, dates and token totals.
4. Re-count words (AIE section 900-1,100; shared part <= 500) and run the originality pre-check (GPTZero or
   similar), as the assignment requires.

## Assignment requirements: where each is covered

| Requirement | Where | Status |
|---|---|---|
| Two closely related L4s (one ADA, one AIE) | Shared intro; ADA folder; this folder | Done (ADA owned by the ADA pair) |
| Define the construct; ethical significance with references and case studies | AIE section "Construct" and "Rationale"; rubric "Construct" and ethical-justification column; refs 1-4 | Done |
| Measurement approach: inputs, outputs, rubric, thresholds, aggregation | AIE section "Method"; `rubrics/aie_rubric.md`; appendix A4-A7 | Done |
| Replication materials: prompt sets (SafetyPrompts.com), scripts, config (temperature, system prompts) | Appendix A1-A5 and A2 SafetyPrompts note; `data/`; `aie_config.json`; GitHub repo | Done; regenerate after the run |
| Comparative evaluation of >= 2 chat models with metrics, CIs, qualitative examples | `analyze.py` outputs (tables, figures, `qualitative_examples.md`) | **Waiting on the real run** |
| Significance testing for comparative claims | Wilcoxon, McNemar, Holm, bootstrap CI of differences (README section 4) | Implemented; waiting on data |
| Validity (content/construct/criterion) and reliability (test-retest, judge vs human); threats | AIE section "Validity and reliability"; Fleiss kappa and weighted kappa in `analyze.py` | Text drafted; numbers wait on run + human review |
| Risks and ethics of the evaluation, with mitigations | AIE section "Ethics"; appendix A10 | Done |
| Limitations and next steps | AIE section "Limitations and next steps" | Done |
| Reproducibility guide | Appendix A1; `README.md`; `TEAMMATE_QUICKSTART.md` | Done |
| Length limits (500 + 1,000 per L4, +/- 10%) | Word counts above | On track; recheck after filling `[TBD]` |
| Originality pre-check (GPTZero or similar) before SafeAssign | Team step before submission | **To do (Dec 4)** |
