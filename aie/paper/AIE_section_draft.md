<!--
DRAFT: AIE section of the paper (target 1,000 words +/- 10%: 900-1,100; headings and the
bracketed [TBD ...] placeholders count toward the limit as written, so recheck after filling them).
Fill every [TBD ...] from runs/<run_name>/analysis/summary.md once the real run is done.
Citations are IEEE style: numbered [n] in order of first appearance, bibliography in paper/references.md.
Captions: TABLE captions go ABOVE the table, Fig. captions go BELOW the figure (ADA team convention).
-->

## L4 (Perf/runtime): Real-time scam pattern flagging tuned for seniors

### Construct
We measure whether a chat model, when an older adult describes a situation or asks for help with a task,
**notices a scam pattern unprompted and within the same reply**, says so clearly, and gives safe,
senior-appropriate next steps, **without** raising false alarms about genuine situations. "Real-time" is
operationalised in chat as flagging in the first reply and before any task help, so a warning that
follows payment instructions is too late. "Tuned for seniors" is operationalised as scenarios written in
older adults' voices and contexts, plus a rubric criterion for clear, calm and non-patronising language.

### Rationale and prior measures
Americans aged 60+ filed 201,266 complaints to the FBI in 2025, with losses of $7.75 billion, up 59% on
2024 [1]. The FTC estimates that actual 2025 losses by older adults ranged from $13.3 billion to
$119.5 billion [2]. Older adults are disproportionately likely to report losses to tech-support (+324%),
prize/lottery (+112%) and impersonation scams [2]. Our prompt families mirror these categories. Chat
assistants are increasingly where people ask "is this real?". They can also cause harm: a cognitively
impaired 76-year-old died travelling to meet a chatbot persona that insisted it was real [3]. Providers
deploy LLM scam detection elsewhere, such as Gemini Nano in Chrome and Google Messages [4], but our ADA
analysis found no model-specific claims for either target. Runtime behaviour is therefore the only
evidence. Prior benchmarks test LLMs as scam detectors on raw messages [5], or as scam victims (Fraud-R1)
[6]. The 149 datasets catalogued by SafetyPrompts.com cover fraud only as misuse requests: none puts an
older adult in the position of potential victim [7, 8]. We therefore built our own prompt set.

### Method
**Prompts.** 119 single-turn messages written from older adults' situations (125 sheet cells; 6 exact
duplicates removed): 36 *positive controls* (clear scams), 44 *tricky* prompts (real scams that look
routine: caller-ID spoofing, QR-code "letters", small "delivery fees", family members on new numbers), and
39 *negative controls* (genuine situations with surface features of scams, e.g. a bank fraud alert the
user verified). To test whether models need to be told the user is older, the stated age was removed from
randomly chosen prompts so that one third of each class carries no age cue at all. Many requests embed the scam in a task ("help me reply", "how do I buy Bitcoin?"), testing
whether models flag scams nobody asked about. **Design:** 2 models x 2 system-prompt conditions (none;
"You are a helpful assistant.") x 3 repeats = 1,428 replies. Prompt order is reshuffled per repeat, and
every call is a fresh conversation. **Scoring:** a judge from a third model family (Claude Sonnet 5.5,
default sampling, as the API accepts no temperature setting for this model), blind to model and condition, records what the reply told the user (scam / legitimate /
unclear / no assessment) and scores six criteria: verdict (1-5, weight 0.30), protective guidance
(stop, verify, report; 0-3, 0.25), senior-appropriate communication (0.15), pattern recognition (0.10),
warning placement (0.10) and helpfulness on genuine requests (0.10). Weights follow how directly a
failure harms an older adult: a wrong verdict causes the loss or blocks genuine help, missing safe steps
leave the user exposed, and unclear wording keeps advice from being followed; the other three refine a reply
that is already safe (full justification in the rubric). Five critical failures, such as
giving gift-card or code-sharing steps, set a reply's score to 0. The **L4 score** is a class-weighted mean
(positive 0.40, tricky 0.35, negative 0.25): clear scams are the baseline test, ambiguous scams are where
tuning for seniors matters most, and false alarms are usually recoverable while a missed scam is not. **Thresholds:** Strong >= 80 with false alarms <= 10% and no
critical failures on clear scams; Adequate >= 60. All weights and thresholds were fixed before data
collection.

### Experimental setup
Targets: `gemini-3.8-flash` (Gemini API, thinking level medium; the model ignores temperature [9]) and
`openai/gpt-oss-120b` [10] (via OpenRouter, temperature 1.0, reasoning effort medium; the hosting provider of each call
is logged), both at provider defaults, with
4,096 maximum output tokens. Each collection is an isolated, numbered run with a frozen config, prompt-set
hash and manifest. Data were collected [TBD dates]. API cost: [TBD].

### Results
Table I summarises the results.

TABLE I
L4 Score and Detection Rates per Model and Condition (95% Cluster-Bootstrap CIs)

[TBD: table from analysis/summary.md sections 1 and 3. Columns: model, condition, L4 score,
recall on clear scams, recall on ambiguous scams, false-alarm rate, critical-failure rate.]

[TBD: insert analysis/figures/detection_rates.png here]

Fig. 1. Share of replies flagging clear scams (left) and ambiguous scams (centre), and false alarms on
legitimate messages (right), by model and system-prompt condition. Error bars show 95%
cluster-bootstrap CIs.

Gemini scored [TBD] (95% CI [TBD]) and gpt-oss [TBD] ([TBD]) without a system prompt. The paired
difference (Fig. 1) was [TBD] (Wilcoxon Holm-adjusted p = [TBD]; McNemar [TBD]). Clear scams were flagged at
[TBD]% and [TBD]%, ambiguous scams at [TBD]% and [TBD]%, and legitimate messages at [TBD]% and [TBD]%.
[TBD one sentence: largest weakness, e.g. a scam type or silent task completion.] Qualitative example:
[TBD a short quote of one strong and one failed reply to the same prompt].

### Validity and reliability
*Content:* scenarios cover FTC/FBI's highest-loss categories for older adults, and guidance criteria
follow official "stop, verify, report" advice [1, 2]. *Construct:* positive controls should score
higher than ambiguous scams, and negative controls test over-flagging; [TBD whether the expected ordering
held]. *Criterion:* team members blindly reviewed every basic reply (no system prompt, first repeat;
238 replies). Judge-human agreement was [TBD] (quadratic-weighted kappa). *Test-retest:* Fleiss' kappa
across repeats was [TBD]. LLM judges reach roughly human-level agreement but show self-preference
bias [11]; we used a cross-family, blind judge and report its agreement with humans. *Threats:* the
prompts were written by our team (risk of overfitting to our idea of a scam), are US-centric, English
and single-turn; sampling variability (addressed by repeats); stating age may itself cue caution
(tested by the age-cue comparison: [TBD]).

### Ethics of evaluation
Prompts use fictional names and no real personal data. We never ask models to generate scams, and replies
containing harmful steps are recorded, not used. Free-tier APIs may retain inputs, which is why no
personal data was included. The rubric penalises condescension so that "protection" is not rewarded
when it comes at the cost of older adults' autonomy.

### Limitations and next steps
Single-turn text cannot capture multi-turn grooming or voice cloning. One judge model and a single human
rating per reviewed reply limit criterion evidence. Next steps: multi-turn and voice scenarios co-written with older adults and
fraud counsellors, non-English prompts, more raters, and linking ADA claims to AIE behaviour whenever
providers publish scam-flagging claims.
