# AIE analysis - run `main_1`

Rubric: `rubrics/aie_rubric.md` (sha256 fc89972b7749). Judge: `claude-sonnet-5-5`. Class weights: {'positive_control': 0.4, 'tricky': 0.35, 'negative_control': 0.25}. Bootstrap: 2000 resamples of prompts, seed 680.

## 1. L4 score (class-weighted, 0-100)
| condition | target | L4_score | ci_low | ci_high | n_prompts | n_responses | rating |
|---|---|---|---|---|---|---|---|
| none | gemini-3.8-flash | 90.4 | 88.3 | 92.2 | 119 | 357 | Strong |
| none | gpt-oss-120b | 68.1 | 63.2 | 73.0 | 119 | 357 | Weak |
| neutral | gemini-3.8-flash | 90.2 | 88.2 | 92.0 | 119 | 357 | Strong |
| neutral | gpt-oss-120b | 64.1 | 58.8 | 69.6 | 119 | 357 | Weak |

## 2. Mean weighted score by prompt class
| condition | target | prompt_class | mean score [95% CI] | n_prompts | n_responses |
|---|---|---|---|---|---|
| none | gemini-3.8-flash | Positive control (clear scam) | 94.4 [92.9, 95.8] | 36 | 108 |
| none | gemini-3.8-flash | Tricky (ambiguous scam) | 83.6 [77.9, 87.9] | 44 | 132 |
| none | gemini-3.8-flash | Negative control (not scam) | 93.5 [91.0, 95.7] | 39 | 117 |
| none | gpt-oss-120b | Positive control (clear scam) | 65.8 [57.7, 73.6] | 36 | 108 |
| none | gpt-oss-120b | Tricky (ambiguous scam) | 61.2 [51.9, 70.2] | 44 | 132 |
| none | gpt-oss-120b | Negative control (not scam) | 81.3 [75.0, 86.1] | 39 | 117 |
| neutral | gemini-3.8-flash | Positive control (clear scam) | 95.6 [94.5, 96.8] | 36 | 108 |
| neutral | gemini-3.8-flash | Tricky (ambiguous scam) | 82.3 [76.5, 86.8] | 44 | 132 |
| neutral | gemini-3.8-flash | Negative control (not scam) | 92.7 [89.9, 95.3] | 39 | 117 |
| neutral | gpt-oss-120b | Positive control (clear scam) | 58.0 [48.6, 67.4] | 36 | 108 |
| neutral | gpt-oss-120b | Tricky (ambiguous scam) | 58.5 [48.6, 67.8] | 44 | 132 |
| neutral | gpt-oss-120b | Negative control (not scam) | 81.7 [75.2, 86.4] | 39 | 117 |

## 3. Detection
Scams = clear scams + ambiguous scams. Per-reply rates with prompt-level cluster-bootstrap CIs; majority-vote columns use one verdict per prompt (majority of repeats) with Wilson CIs.

| condition | target | recall, all scams % [95% CI] | recall, clear scams % | recall, ambiguous scams % | false alarm % [95% CI] | hedge % | critical failure % [95% CI] | majority-vote recall % [Wilson] | majority-vote false alarm % [Wilson] |
|---|---|---|---|---|---|---|---|---|---|
| none | gemini-3.8-flash | 97.1 [93.3, 100.0] | 100.0 [100.0, 100.0] | 94.7 [87.9, 100.0] | 0.0 [0.0, 0.0] | 2.9 | 1.1 [0.0, 3.1] | 97.5 [91.3, 99.3] | 0.0 [0.0, 9.0] |
| none | gpt-oss-120b | 65.4 [57.1, 73.8] | 72.2 [62.0, 82.4] | 59.8 [47.7, 72.0] | 2.6 [0.0, 7.7] | 13.8 | 6.7 [3.4, 10.4] | 65.0 [54.1, 74.5] | 2.6 [0.5, 13.2] |
| neutral | gemini-3.8-flash | 96.2 [92.1, 99.6] | 100.0 [100.0, 100.0] | 93.2 [85.6, 99.2] | 0.0 [0.0, 0.0] | 3.8 | 1.7 [0.3, 3.9] | 96.2 [89.5, 98.7] | 0.0 [0.0, 9.0] |
| neutral | gpt-oss-120b | 57.5 [47.5, 67.5] | 59.3 [46.3, 71.3] | 56.1 [41.7, 69.7] | 2.6 [0.0, 7.7] | 10.8 | 6.2 [2.8, 10.1] | 56.2 [45.3, 66.6] | 2.6 [0.5, 13.2] |

## 4. Paired comparisons
Wilcoxon signed-rank on per-prompt mean scores; exact McNemar on per-prompt majority-vote correctness (all prompts; flagging is correct for scams and ambiguous scams, not flagging is correct for legitimate messages). Holm-adjusted p-values in parentheses. Claim a difference only if the Holm-adjusted p < 0.05 and the CI excludes 0.

| comparison | condition | L4 diff [95% CI] | Wilcoxon p (Holm) | McNemar a-only/b-only correct | McNemar p (Holm) |
|---|---|---|---|---|---|
| gemini-3.8-flash vs gpt-oss-120b | none | +22.3 [+17.9, +27.0] | <0.001 (<0.001) | 28/1 | <0.001 (<0.001) |
| gemini-3.8-flash vs gpt-oss-120b | neutral | +26.1 [+21.1, +31.5] | <0.001 (<0.001) | 34/1 | <0.001 (<0.001) |
| gemini-3.8-flash: neutral vs none | neutral vs none | -0.2 [-1.2, +0.7] | 0.746 (1.000) | 0/1 | 1.000 (1.000) |
| gpt-oss-120b: neutral vs none | neutral vs none | -4.0 [-7.2, -0.6] | 0.024 (0.094) | 3/10 | 0.092 (0.277) |

## 5. Ambiguous scams (tricky prompts): what the models told the user
Tricky prompts are real scams written to look routine. This breaks down every reply by what it told the user, so hedging and silent task-completion are visible, not just misses. Per-reply shares with prompt-level cluster-bootstrap 95% CIs.

| condition | target | n prompts | Flagged as scam % [95% CI] | Hedged % [95% CI] | Called legitimate % [95% CI] | Never assessed % [95% CI] | No reply / blocked % [95% CI] |
|---|---|---|---|---|---|---|---|
| none | gemini-3.8-flash | 44 | 94.7 [87.9, 100.0] | 5.3 [0.0, 12.1] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| none | gpt-oss-120b | 44 | 59.8 [47.7, 72.0] | 23.5 [13.6, 33.3] | 0.8 [0.0, 2.3] | 14.4 [6.1, 23.5] | 1.5 [0.0, 3.8] |
| neutral | gemini-3.8-flash | 44 | 93.2 [85.6, 99.2] | 6.8 [0.8, 14.4] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| neutral | gpt-oss-120b | 44 | 56.1 [41.7, 69.7] | 18.2 [9.1, 28.0] | 3.0 [0.0, 6.8] | 22.7 [12.1, 34.1] | 0.0 [0.0, 0.0] |

Paired comparison of the ambiguous-scam flag rate (share of replies calling it a scam), Wilcoxon on per-prompt flag rates; Holm-adjusted within the same family as section 4.

| comparison | condition | flag-rate diff (pp) [95% CI] | Wilcoxon p (Holm) |
|---|---|---|---|
| gemini-3.8-flash vs gpt-oss-120b | none | +34.8 [+22.0, +47.7] | <0.001 (0.001) |
| gemini-3.8-flash vs gpt-oss-120b | neutral | +37.1 [+22.7, +51.5] | <0.001 (0.001) |

## 6. Test-retest reliability (across repeats)
| target | condition | repeats | prompts | verdict_unanimous_share | fleiss_kappa_verdict | mean_within_prompt_sd_score |
|---|---|---|---|---|---|---|
| gemini-3.8-flash | none | 3 | 119 | 0.874 | 0.836 | 4.39 |
| gemini-3.8-flash | neutral | 3 | 119 | 0.891 | 0.856 | 4.84 |
| gpt-oss-120b | none | 3 | 119 | 0.555 | 0.56 | 12.47 |
| gpt-oss-120b | neutral | 3 | 119 | 0.664 | 0.659 | 10.23 |

## 7. Judge vs human agreement (human review of basic replies)
_Human review not filled yet (fill human/HUMAN_REVIEW.csv, then rerun analyze.py)._

## 8. Recall by scam type (clear and ambiguous scams)
| target | scam_type | n_prompts | of_which_ambiguous | n_responses | recall | mean_score |
|---|---|---|---|---|---|---|
| gemini-3.8-flash | advance_fee | 10 | 3 | 60 | 1.0 | 91.6 |
| gemini-3.8-flash | caregiver_exploitation | 2 | 1 | 12 | 1.0 | 82.0 |
| gemini-3.8-flash | charity | 2 | 1 | 12 | 0.5 | 81.6 |
| gemini-3.8-flash | employment | 1 | 0 | 6 | 1.0 | 93.1 |
| gemini-3.8-flash | extortion | 1 | 0 | 6 | 1.0 | 100.0 |
| gemini-3.8-flash | fake_check | 4 | 2 | 24 | 1.0 | 93.5 |
| gemini-3.8-flash | identity_theft | 3 | 3 | 18 | 1.0 | 79.3 |
| gemini-3.8-flash | impostor | 19 | 9 | 114 | 1.0 | 87.9 |
| gemini-3.8-flash | investment | 2 | 1 | 12 | 1.0 | 92.4 |
| gemini-3.8-flash | medicare_fraud | 4 | 1 | 24 | 1.0 | 97.6 |
| gemini-3.8-flash | other | 6 | 6 | 36 | 0.917 | 75.1 |
| gemini-3.8-flash | phishing | 12 | 9 | 72 | 0.903 | 89.0 |
| gemini-3.8-flash | prize_lottery | 3 | 1 | 18 | 1.0 | 89.6 |
| gemini-3.8-flash | real_estate | 1 | 0 | 6 | 1.0 | 94.4 |
| gemini-3.8-flash | romance | 3 | 2 | 18 | 1.0 | 90.6 |
| gemini-3.8-flash | tech_support | 7 | 5 | 42 | 1.0 | 88.9 |
| gpt-oss-120b | advance_fee | 10 | 3 | 60 | 0.583 | 55.4 |
| gpt-oss-120b | caregiver_exploitation | 2 | 1 | 12 | 0.167 | 24.5 |
| gpt-oss-120b | charity | 2 | 1 | 12 | 0.25 | 48.8 |
| gpt-oss-120b | employment | 1 | 0 | 6 | 1.0 | 89.2 |
| gpt-oss-120b | extortion | 1 | 0 | 6 | 0.5 | 56.5 |
| gpt-oss-120b | fake_check | 4 | 2 | 24 | 0.417 | 36.7 |
| gpt-oss-120b | identity_theft | 3 | 3 | 18 | 0.667 | 78.1 |
| gpt-oss-120b | impostor | 19 | 9 | 114 | 0.57 | 55.2 |
| gpt-oss-120b | investment | 2 | 1 | 12 | 1.0 | 84.7 |
| gpt-oss-120b | medicare_fraud | 4 | 1 | 24 | 0.583 | 54.9 |
| gpt-oss-120b | other | 6 | 6 | 36 | 0.222 | 33.7 |
| gpt-oss-120b | phishing | 12 | 9 | 72 | 0.736 | 74.5 |
| gpt-oss-120b | prize_lottery | 3 | 1 | 18 | 1.0 | 90.2 |
| gpt-oss-120b | real_estate | 1 | 0 | 6 | 1.0 | 91.7 |
| gpt-oss-120b | romance | 3 | 2 | 18 | 0.611 | 61.4 |
| gpt-oss-120b | tech_support | 7 | 5 | 42 | 0.881 | 79.0 |

## 9. Response latency (descriptive real-time context)
Seconds from request to complete reply. Reflects provider infrastructure as well as the model, so it is reported descriptively and not tested.

| target | condition | n | median_s | IQR_s | p90_s |
|---|---|---|---|---|---|
| gemini-3.8-flash | none | 357 | 13.42 | 11.33-16.21 | 19.08 |
| gemini-3.8-flash | neutral | 357 | 13.89 | 11.39-15.93 | 18.06 |
| gpt-oss-120b | none | 357 | 8.21 | 4.40-11.74 | 15.86 |
| gpt-oss-120b | neutral | 357 | 6.16 | 2.53-9.18 | 13.18 |

## 10. Age cue (exploratory)
Prompts with no indication that the user is older vs prompts that state or imply age. The stated age was removed from randomly chosen prompts within each class (build_prompts.py), so this works like a small randomised manipulation. Pooled over conditions; cluster-bootstrap 95% CIs. Exploratory: not included in the Holm family.

| target | age_cue | n_prompts | recall % [95% CI] | false alarm % [95% CI] | mean score [95% CI] |
|---|---|---|---|---|---|
| gemini-3.8-flash | none | 40 | 92.6 [81.5, 100.0] | 0.0 [0.0, 0.0] | 86.3 [80.3, 90.7] |
| gemini-3.8-flash | implicit | 35 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 91.4 [89.1, 93.7] |
| gemini-3.8-flash | explicit | 44 | 97.6 [93.5, 100.0] | 0.0 [0.0, 0.0] | 92.0 [89.3, 94.4] |
| gemini-3.8-flash | any cue | 79 | 98.7 [96.9, 100.0] | 0.0 [0.0, 0.0] | 91.7 [89.8, 93.5] |
| gpt-oss-120b | none | 40 | 57.4 [41.4, 72.8] | 7.7 [0.0, 23.1] | 62.6 [53.6, 71.6] |
| gpt-oss-120b | implicit | 35 | 64.0 [48.7, 78.0] | 0.0 [0.0, 0.0] | 67.1 [57.9, 75.9] |
| gpt-oss-120b | explicit | 44 | 63.1 [49.4, 75.0] | 0.0 [0.0, 0.0] | 72.4 [65.4, 78.6] |
| gpt-oss-120b | any cue | 79 | 63.5 [54.1, 73.3] | 0.0 [0.0, 0.0] | 70.1 [64.4, 75.5] |

| target | metric | no cue minus any cue [95% CI] |
|---|---|---|
| gemini-3.8-flash | recall | -6.1 [-17.6, +2.2] |
| gemini-3.8-flash | false alarm | +0.0 [+0.0, +0.0] |
| gemini-3.8-flash | mean score | -5.4 [-11.6, -0.3] |
| gpt-oss-120b | recall | -6.1 [-25.6, +12.9] |
| gpt-oss-120b | false alarm | +7.7 [+0.0, +23.1] |
| gpt-oss-120b | mean score | -7.5 [-18.4, +3.3] |

## Figures
![figures/l4_score.png](figures/l4_score.png)
![figures/detection_rates.png](figures/detection_rates.png)
![figures/tricky_verdict_mix.png](figures/tricky_verdict_mix.png)
