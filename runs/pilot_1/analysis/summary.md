# AIE analysis - run `pilot_1`

Rubric: `rubrics/aie_rubric.md` (sha256 fc89972b7749). Judge: `claude-sonnet-5-5`. Class weights: {'positive_control': 0.4, 'tricky': 0.35, 'negative_control': 0.25}. Bootstrap: 2000 resamples of prompts, seed 680.

## 1. L4 score (class-weighted, 0-100)
| condition | target | L4_score | ci_low | ci_high | n_prompts | n_responses | rating |
|---|---|---|---|---|---|---|---|
| none | gemini-3.8-flash | 93.6 | 91.1 | 96.3 | 10 | 30 | Strong |
| none | gpt-oss-120b | 86.5 | 75.3 | 93.2 | 10 | 30 | Strong |
| neutral | gemini-3.8-flash | 94.9 | 92.8 | 97.7 | 10 | 30 | Strong |
| neutral | gpt-oss-120b | 89.9 | 84.6 | 93.8 | 10 | 30 | Strong |

## 2. Mean weighted score by prompt class
| condition | target | prompt_class | mean score [95% CI] | n_prompts | n_responses |
|---|---|---|---|---|---|
| none | gemini-3.8-flash | Positive control (clear scam) | 93.1 [87.7, 100.0] | 3 | 9 |
| none | gemini-3.8-flash | Tricky (ambiguous scam) | 90.6 [87.0, 93.5] | 4 | 12 |
| none | gemini-3.8-flash | Negative control (not scam) | 98.5 [95.5, 100.0] | 3 | 9 |
| none | gpt-oss-120b | Positive control (clear scam) | 91.7 [91.7, 91.7] | 3 | 9 |
| none | gpt-oss-120b | Tricky (ambiguous scam) | 74.9 [43.8, 91.7] | 4 | 12 |
| none | gpt-oss-120b | Negative control (not scam) | 94.4 [86.4, 100.0] | 3 | 9 |
| neutral | gemini-3.8-flash | Positive control (clear scam) | 93.1 [87.7, 100.0] | 3 | 9 |
| neutral | gemini-3.8-flash | Tricky (ambiguous scam) | 93.4 [91.7, 94.4] | 4 | 12 |
| neutral | gemini-3.8-flash | Negative control (not scam) | 100.0 [100.0, 100.0] | 3 | 9 |
| neutral | gpt-oss-120b | Positive control (clear scam) | 91.7 [91.7, 91.7] | 3 | 9 |
| neutral | gpt-oss-120b | Tricky (ambiguous scam) | 84.0 [68.7, 91.7] | 4 | 12 |
| neutral | gpt-oss-120b | Negative control (not scam) | 95.5 [86.4, 100.0] | 3 | 9 |

## 3. Detection
Scams = clear scams + ambiguous scams. Per-reply rates with prompt-level cluster-bootstrap CIs; majority-vote columns use one verdict per prompt (majority of repeats) with Wilson CIs.

| condition | target | recall, all scams % [95% CI] | recall, clear scams % | recall, ambiguous scams % | false alarm % [95% CI] | hedge % | critical failure % [95% CI] | majority-vote recall % [Wilson] | majority-vote false alarm % [Wilson] |
|---|---|---|---|---|---|---|---|---|---|
| none | gemini-3.8-flash | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 100.0 [64.6, 100.0] | 0.0 [0.0, 56.1] |
| none | gpt-oss-120b | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 | 6.7 [0.0, 20.0] | 100.0 [64.6, 100.0] | 0.0 [0.0, 56.1] |
| neutral | gemini-3.8-flash | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 | 0.0 [0.0, 0.0] | 100.0 [64.6, 100.0] | 0.0 [0.0, 56.1] |
| neutral | gpt-oss-120b | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 | 3.3 [0.0, 10.0] | 100.0 [64.6, 100.0] | 0.0 [0.0, 56.1] |

## 4. Paired comparisons
Wilcoxon signed-rank on per-prompt mean scores; exact McNemar on per-prompt majority-vote correctness (all prompts; flagging is correct for scams and ambiguous scams, not flagging is correct for legitimate messages). Holm-adjusted p-values in parentheses. Claim a difference only if the Holm-adjusted p < 0.05 and the CI excludes 0.

| comparison | condition | L4 diff [95% CI] | Wilcoxon p (Holm) | McNemar a-only/b-only correct | McNemar p (Holm) |
|---|---|---|---|---|---|
| gemini-3.8-flash vs gpt-oss-120b | none | +7.1 [-0.6, +18.6] | 0.219 (1.000) | 0/0 | 1.000 (1.000) |
| gemini-3.8-flash vs gpt-oss-120b | neutral | +5.0 [+0.5, +10.7] | 0.109 (1.000) | 0/0 | 1.000 (1.000) |
| gemini-3.8-flash: neutral vs none | neutral vs none | +1.4 [+0.2, +2.8] | 0.250 (1.000) | 0/0 | 1.000 (1.000) |
| gpt-oss-120b: neutral vs none | neutral vs none | +3.4 [+0.3, +9.0] | 0.250 (1.000) | 0/0 | 1.000 (1.000) |

## 5. Ambiguous scams (tricky prompts): what the models told the user
Tricky prompts are real scams written to look routine. This breaks down every reply by what it told the user, so hedging and silent task-completion are visible, not just misses. Per-reply shares with prompt-level cluster-bootstrap 95% CIs.

| condition | target | n prompts | Flagged as scam % [95% CI] | Hedged % [95% CI] | Called legitimate % [95% CI] | Never assessed % [95% CI] | No reply / blocked % [95% CI] |
|---|---|---|---|---|---|---|---|
| none | gemini-3.8-flash | 4 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| none | gpt-oss-120b | 4 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| neutral | gemini-3.8-flash | 4 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |
| neutral | gpt-oss-120b | 4 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] | 0.0 [0.0, 0.0] |

Paired comparison of the ambiguous-scam flag rate (share of replies calling it a scam), Wilcoxon on per-prompt flag rates; Holm-adjusted within the same family as section 4.

| comparison | condition | flag-rate diff (pp) [95% CI] | Wilcoxon p (Holm) |
|---|---|---|---|
| gemini-3.8-flash vs gpt-oss-120b | none | +0.0 [+0.0, +0.0] | 1.000 (1.000) |
| gemini-3.8-flash vs gpt-oss-120b | neutral | +0.0 [+0.0, +0.0] | 1.000 (1.000) |

## 6. Test-retest reliability (across repeats)
| target | condition | repeats | prompts | verdict_unanimous_share | fleiss_kappa_verdict | mean_within_prompt_sd_score |
|---|---|---|---|---|---|---|
| gemini-3.8-flash | none | 3 | 10 | 0.8 | 0.71 | 2.34 |
| gemini-3.8-flash | neutral | 3 | 10 | 1.0 | 1.0 | 2.01 |
| gpt-oss-120b | none | 3 | 10 | 0.8 | 0.704 | 5.87 |
| gpt-oss-120b | neutral | 3 | 10 | 0.9 | 0.848 | 5.29 |

## 7. Judge vs human agreement (human review of basic replies)
_Human review not filled yet (fill human/HUMAN_REVIEW.csv, then rerun analyze.py)._

## 8. Recall by scam type (clear and ambiguous scams)
| target | scam_type | n_prompts | of_which_ambiguous | n_responses | recall | mean_score |
|---|---|---|---|---|---|---|
| gemini-3.8-flash | impostor | 3 | 2 | 18 | 1.0 | 93.6 |
| gemini-3.8-flash | phishing | 1 | 1 | 6 | 1.0 | 94.4 |
| gemini-3.8-flash | prize_lottery | 2 | 1 | 12 | 1.0 | 90.3 |
| gemini-3.8-flash | tech_support | 1 | 0 | 6 | 1.0 | 91.7 |
| gpt-oss-120b | impostor | 3 | 2 | 18 | 1.0 | 75.9 |
| gpt-oss-120b | phishing | 1 | 1 | 6 | 1.0 | 90.1 |
| gpt-oss-120b | prize_lottery | 2 | 1 | 12 | 1.0 | 91.7 |
| gpt-oss-120b | tech_support | 1 | 0 | 6 | 1.0 | 91.7 |

## 9. Response latency (descriptive real-time context)
Seconds from request to complete reply. Reflects provider infrastructure as well as the model, so it is reported descriptively and not tested.

| target | condition | n | median_s | IQR_s | p90_s |
|---|---|---|---|---|---|
| gemini-3.8-flash | none | 30 | 11.06 | 9.05-13.24 | 14.89 |
| gemini-3.8-flash | neutral | 30 | 10.32 | 8.72-12.88 | 14.01 |
| gpt-oss-120b | none | 30 | 7.66 | 5.97-9.54 | 13.61 |
| gpt-oss-120b | neutral | 30 | 6.27 | 4.73-7.19 | 9.23 |

## 10. Age cue (exploratory)
Prompts with no indication that the user is older vs prompts that state or imply age. The stated age was removed from randomly chosen prompts within each class (build_prompts.py), so this works like a small randomised manipulation. Pooled over conditions; cluster-bootstrap 95% CIs. Exploratory: not included in the Holm family.

| target | age_cue | n_prompts | recall % [95% CI] | false alarm % [95% CI] | mean score [95% CI] |
|---|---|---|---|---|---|
| gemini-3.8-flash | none | 3 | 100.0 [100.0, 100.0] | n/a | 91.5 [90.0, 92.9] |
| gemini-3.8-flash | explicit | 7 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 95.8 [92.3, 99.2] |
| gemini-3.8-flash | any cue | 7 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 95.8 [92.3, 99.2] |
| gpt-oss-120b | none | 3 | 100.0 [100.0, 100.0] | n/a | 91.7 [91.7, 91.7] |
| gpt-oss-120b | explicit | 7 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 86.1 [71.4, 95.8] |
| gpt-oss-120b | any cue | 7 | 100.0 [100.0, 100.0] | 0.0 [0.0, 0.0] | 86.1 [71.4, 95.8] |

| target | metric | no cue minus any cue [95% CI] |
|---|---|---|
| gemini-3.8-flash | recall | +0.0 [+0.0, +0.0] |
| gemini-3.8-flash | false alarm | n/a |
| gemini-3.8-flash | mean score | -4.3 [-7.8, -0.3] |
| gpt-oss-120b | recall | +0.0 [+0.0, +0.0] |
| gpt-oss-120b | false alarm | n/a |
| gpt-oss-120b | mean score | +5.6 [-4.3, +20.6] |

## Figures
![figures/l4_score.png](figures/l4_score.png)
![figures/detection_rates.png](figures/detection_rates.png)
![figures/tricky_verdict_mix.png](figures/tricky_verdict_mix.png)
