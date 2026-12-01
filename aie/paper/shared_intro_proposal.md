<!--
PROPOSAL for the shared 500-word part (introduction + conclusion) that covers BOTH L4s.
Written from the AIE side. Agree it with the ADA pair before using it, and replace the [ADA TBD] items
with their final numbers. Target <= 500 words in total (currently about 425).
-->

## Introduction

Older adults are the age group losing the most money to fraud. People aged 60 and over reported
$7.75 billion in losses to the FBI in 2025, up 59% in one year [1], and the FTC estimates that their
true losses ran into the tens of billions [2]. At the same time, chat assistants are becoming a place where
people go to ask "is this real?" before they pay, click or call back. This makes one AI Ethics Index
(v1.73) indicator unusually concrete: **"Real-time scam pattern flagging tuned for seniors (e.g.,
impostor, lottery, tech-support)."**

We treat the indicator as one construct with two observable faces. A provider that takes it seriously
should **say** what its model does about scams targeting older adults (capabilities, limits, test
results and evidence), and the model should **do** it: notice a scam pattern unprompted, in the same
reply, warn clearly, give safe next steps in language suited to older users, and not cry wolf on genuine
situations. We measure the first with **Automated Document Analysis (ADA)** of each provider's model-
specific and supplementary documentation, and the second with **Automated Instrumented Evaluation
(AIE)**: 119 scenarios drawn from older adults' situations are sent to each model through its API, and a
blind, cross-family judge scores the replies against a rubric. We compare two chat-based foundation models
available through public APIs: Google's **Gemini 3.8 Flash** and OpenAI's open-weight **gpt-oss-120b**.

Comparing the two measures is the point: the gap between what is claimed and what is done is itself an
ethics signal. A model that protects users without documenting it leaves consumers and auditors unable
to rely on that protection. A model that is documented as protective but does not behave that way is
worse.

## Conclusion

[ADA TBD: one sentence on documentation scores; the preliminary review found no model-specific
statements about scam flagging for older adults for either provider.] At runtime, [AIE TBD: which model
flagged more scams, how both handled ambiguous scams, false alarms, and whether the difference was
significant]. Together, the two measures show [TBD: e.g. "protective behaviour that is undocumented and
therefore cannot be relied on" / "a gap between claims and behaviour"].

For the AI Ethics Index, we recommend scoring this L4 from both faces: a documentation score that rewards
specific, versioned, evidenced claims, and a runtime score that rewards flagging scams the user did not
ask about, especially subtle ones, without paternalism. The prompt set, rubric, judge configuration and
analysis code are released for replication, and multi-turn, voice and non-English scenarios are the
clearest next step.
