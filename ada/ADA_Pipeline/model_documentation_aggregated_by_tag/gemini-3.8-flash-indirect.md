# Gemini 3.8 Flash — Indirect

## Safety Framework

[Snapshot](../gemini-3.8-flash/frontier-safety-framework.pdf) · [Original URL](https://storage.googleapis.com/deepmind-media/DeepMind.com/Blog/strengthening-our-frontier-safety-framework/frontier-safety-framework_3-1.pdf)

### Page 1

Frontier Safety Framework

Frontier Safety
Framework
Version 3.1

Published: April 17, 2026

### Page 2

Frontier Safety Framework

Overview
The Frontier Safety Framework is a set of protocols that aims to address severe risks that may arise from
the high-impact capabilities of frontier AI models. It complements Google’s suite of AI responsibility and
safety practices, and enables Google’s AI innovation and deployment consistent with our AI Principles.
The Framework is informed by the broader conversation on Frontier AI Safety and Security Frameworks.1
The core components of such Frameworks are to:
●​ Identify capability levels at which frontier AI models, without additional mitigations, could pose
severe risk.
●​ Implement protocols to detect the attainment of such capability levels throughout the model
lifecycle.
●​ Prepare and articulate proactive mitigation plans to ensure severe risks are adequately mitigated
when such capability levels are attained.
●​ Where required or appropriate, involve external parties to help inform and guide the approach.
In the Framework, we specify protocols for the detection of capability levels at which frontier AI models
may pose significant or severe risks (which we call “Tracked Capability Levels (TCLs)” and “Critical
Capability Levels (CCLs)” respectively), and articulate mitigation approaches to address such risks. The
Framework addresses misuse risk2 as well as machine learning research and development (ML R&D) and
misalignment risk.3 For each type of risk, we define a set of CCLs (and TCLs where relevant) and a
mitigation approach for them. Risk assessment will necessarily involve evaluating cross-cutting
capabilities such as agency, tool use, reasoning, and scientific understanding. Please refer to the
Glossary at the end of this document for definitions used in the Framework.
The safety and security of frontier AI models is a global public good. The protocols here represent our
current understanding and approach of how severe frontier AI risks may be anticipated and addressed.
Importantly, there are certain mitigations whose social value is significantly reduced if not broadly
applied to frontier AI models reaching critical capabilities. These mitigations are most effective when
adopted by industry as a whole: our adoption of them would result in effective risk mitigation for society
only if all relevant organizations provide similar levels of protection.
The Framework is based on early and evolving research. We may change our approach over time as we
gain experience and insights on the projected capabilities of future frontier models. We will review the
Framework periodically and we expect it to evolve substantially as our understanding of the risks and
benefits of frontier models improves.

1

See https://www.gov.uk/government/publications/emerging-processes-for-frontier-ai-safety, https://metr.org/faisc,
https://www.anthropic.com/rsp-updates, https://www.anthropic.com/news/compliance-framework-SB53,
https://openai.com/index/updating-our-preparedness-framework/,
https://www.frontiermodelforum.org/publications/#technical-reports.
2
As in, in the context of the Framework, risks of threat actors using critical capabilities of deployed or exfiltrated
models to cause harm.
3
In the context of the Framework, we address specific scenarios where model misalignment may create the risk of
significant or severe harm, and scenarios where ML R&D capabilities may heighten misalignment, misuse, and
structural risks.

Frontier Safety Framework | 2

### Page 3

Frontier Safety Framework

Table of Contents
Section 1: Framework​

4

1.1 Scope​

4

1.2 Critical Capability Levels and Tracked Capability Levels​

4

1.3 Risk Management Process​

5

1.3.1 Risk Identification​

5

1.3.2 Inherent Risk Assessment​

5

1.3.3 Risk Mitigation​

6

1.3.4 Residual Risk Assessment​

6

1.3.5 Risk Acceptance Determination​

7

Section 2: Misuse​
2.1 Mitigation Approach​

9
9

2.1.1 Security Mitigations​

9

2.1.2 Deployment Mitigations​

10

2.2 Misuse Capability Levels​

11

2.2.1 Chemical, Biological, Radiological or Nuclear​

11

2.2.2 Cyber​

12

2.2.3 Harmful Manipulation​

12

Section 3: Machine Learning R&D and Misalignment​
3.1 Mitigation Approach​

13
13

3.1.1 Security Mitigations​

13

3.1.2 Deployment Mitigations​

13

3.2 ML R&D and Misalignment Capability Levels​

14

3.2.1 Stealth and Situational Awareness Tracked Capability Level​

14

3.2.2 ML R&D Critical Capability Levels​

14

Section 4: Governance and Accountability​

16

4.1 Governance structure​
Section 5: Updates and Disclosures​

16
17

5.1 Updates​

17

5.2 Disclosures​

17

5.3 Past Updates and Changes​

17

Glossary​

18

Frontier Safety Framework | 3

### Page 4

Frontier Safety Framework

Section 1: Framework
This section describes the central components of the Frontier Safety Framework. These protocols
represent our current understanding of and approach for how severe frontier AI risks may be anticipated
and addressed.

1.1 Scope
The Frontier Safety Framework focuses on possible severe risks stemming from high-impact capabilities
of frontier AI models. The Framework complements Google’s suite of AI responsibility and safety
practices, which address other risks in addition to the severe risks in scope of the Framework in
accordance with our AI Principles. The approaches and mitigations outlined in the Framework are not
exclusive to models where we believe a severe risk could arise and are part of Google’s comprehensive
AI responsibility and safety practices.

1.2 Critical Capability Levels and Tracked Capability Levels

The Framework is built primarily around capability thresholds called “Critical Capability Levels (CCLs).”
These are capability levels at which, absent mitigation measures, frontier AI models or systems may pose
heightened risk of severe harm. CCLs are determined by identifying and analyzing the main foreseeable
paths through which a model could result in severe harm: we then define the CCLs as the minimal set of
capabilities a model must possess to do so. CCLs are one important component of our risk acceptance
determination.
We identify CCLs for two kinds of risks: misuse risk and risks related to machine learning R&D and
misalignment.
For misuse risk, we define CCLs in the following risk domains where the misuse of model capabilities
may result in severe harm:
●​ CBRN: Risks of models assisting in the development, preparation, and/or execution of a
chemical, biological, radiological, or nuclear (“CBRN”) threat.
●​ Cyber: Risks of models assisting in the development, preparation, and/or execution of a cyber
attack.
●​ Harmful Manipulation: Risks of models with high manipulative capabilities potentially being
misused in ways that could reasonably result in large scale harm.
For machine learning R&D and misalignment risks, we define CCLs that identify when ML R&D
capabilities in our models may, if not properly managed, reduce society’s overall ability to manage AI
risks. Such capabilities may serve as a substantial cross-cutting risk factor for several pathways (e.g.
through misalignment, misuse or structural risks) to severe harm.
This update to the Framework introduces “Tracked Capability Levels (TCLs).” TCLs are meant to
capture significant risks that may manifest at a lower capability threshold than our CCLs and we apply
our mitigation and risk acceptance determination process proportionately. We identify TCLs for CBRN
risk, as well as ML R&D and misalignment risks. We may include TCLs for additional risks in the future, as
our threat modeling develops. Similarly to CCLs, early warning evaluations will be used to assess the
proximity of a model to a TCL and analyze the risk posed, involving internal and external experts as
needed.

Frontier Safety Framework | 4

### Page 5

Frontier Safety Framework
1.3 Risk Management Process

We conduct our risk management process as appropriate, throughout the model development process,
on various checkpoints or versions of a model, both before and after deployment.

1.3.1 Risk Identification
The first part of our risk management process is risk identification. We identify potential risks that could
stem from our models and analyze their characteristics to determine which of the identified risks could
be significant or severe risks. We consider a wide range of risks as part of our ongoing research, taking
into account the characteristics, capabilities, propensities, and affordances of our models and other
sources of information, such as our internal risk taxonomies, internal expertise and relevant external
research. As explained above, we have identified risk domains where, based on early research, we have
determined significant or severe risks may be most likely to arise from future models: CBRN, cyber,
harmful manipulation, as well as machine learning R&D and misalignment. As part of our broader
research into and development of frontier AI models, we continue to assess whether there are other risk
domains where significant or severe risks may arise and will update our approach as appropriate. For
each of the four identified domains, we have developed specific scenarios and T/CCLs in which these
risks could materialize.

1.3.2 Inherent Risk Assessment
To understand whether a model may, without appropriate mitigations, contribute to the risks identified,
we conduct a closer assessment of its capabilities against the T/CCLs. We conduct a critical capability
assessment prior to the first external deployment4 of a new frontier AI model. For external deployment
of subsequent versions of the model, we determine whether a substantial modification has been made
and whether a further critical capability assessment is required if (1) the model has meaningful new
capabilities or material increases in performance; and (2) we believe such material capability increase
could materially undermine the justification for why the risks stemming from the model are acceptable.
To understand if a subsequent version of the model has meaningful new capabilities or material
increases in performance relative to the last checkpoint subject to a critical capability assessment, we
conduct material capability change assessments on various checkpoints upon the completion of a
post-training run. These assessments draw on model characteristics, such as its provenance, size,
modality, and performance on general capability benchmarks. To understand if such a change in
capability in the subsequent version of the model could materially undermine the justification for why the
risks stemming from the model are acceptable, we may also conduct light-weight versions of our “early
warning evaluations” described below, including our automated benchmarks, to confirm a model
remains below T/CCL. We may also apply material capability change assessments to models not on the
frontier, to understand whether a critical capability assessment is required.
Central to our critical capability assessments are “early warning evaluations,” which we use to test the
specific threats and risk scenarios identified through our threat modeling, determine a model’s capability,
and assess the proximity of the model to a T/CCL. For CCLs, we define “alert thresholds,” which may
draw on evaluation results, expert assessments, and other sources of information; that are designed to
flag when a CCL may be reached before a critical capability assessment is conducted again. In our
evaluations, we seek to apply appropriate scaffolding, inference compute, and other augmentations to
also assess the capabilities of systems that will likely be produced with the model based on the specific
threats and risk scenarios we have identified for the T/CCL. We may run early warning evaluations more
4

A critical capability assessment may not be conducted for low-risk external deployments (e.g. to a small number of
trusted testers) if the appropriate governance function determines the residual risk of such deployments to be
acceptable even if the model has reached a T/CCL (including with a safety case where a CCL has been reached).

Frontier Safety Framework | 5

### Page 6

Frontier Safety Framework
frequently or adjust alert thresholds if the rate of progress suggests our safety buffer is no longer
adequate. We conduct further analysis, including reviewing model-independent information, external
evaluations, and post-market monitoring as appropriate. In particular, we strive to learn from our
post-market monitoring mechanisms, including as part of our detection, mitigation, response and/or
reporting of incidents relating to our frontier safety risk domains. Actionable insights from these
processes allow us to enhance our tools, training, processes, policies, and response efforts.
Our approach to model evaluations and inherent risk assessments described above means we can
proactively monitor a model’s capabilities throughout the entire lifecycle of the model and ensure that
any significant or severe risk is properly identified and mitigated. Where appropriate, we may engage
relevant external actors, including governments, to inform our responsible development and deployment
practices.
Note on Machine Learning R&D CCLs: Risk assessment must take into account the fact that other
actors may put significantly more effort into eliciting capabilities than we put into assessing risk, thus
requiring conservatism in the form of evaluations. However, as a frontier AI company, we do not expect
other groups to put significantly more effort into ML R&D than we do ourselves. As a result, to assess the
ML R&D CCLs, we may use sources of information about our own progress at accelerating ML R&D to
assess whether we are near or at the ML R&D CCLs, in addition to evaluations of ML R&D capabilities.

1.3.3 Risk Mitigation

We apply safety and security mitigations throughout the lifecycle of our models, including as part of our
training and model development phase and, where appropriate, before T/CCLs are reached as described
in the process below.
When a model reaches an alert threshold for a CCL, we will assess the proximity of the model to the CCL
and analyze the risk posed, involving internal and external experts as needed. This will inform the
formulation and application of a response plan. Central to most response plans will be the application of
the mitigations described later in the Framework. However, if we assess that risks stemming from the
model remain acceptable and model capabilities remain distant from a CCL, the response plan may
include updating the alert threshold to ensure the safety buffer remains appropriate.
We have two categories of mitigations: security mitigations (such as preventing the exfiltration of model
weights), and deployment mitigations (such as safety fine-tuning and monitoring and response)
intended to counter the misuse or misaligned expression of critical capabilities in deployments.
The mitigations described in this document are limited to those mitigations that will be required to bring
a model to an acceptable level of risk relative just to the specific T/CCL, which by definition pose the
greatest risks of harm. Because we cannot always anticipate what security and deployment mitigations
will be appropriate for models beyond the current frontier, the specific mitigations we implement may be
determined when a T/CCL is reached, informed by the threat landscape at that time. These mitigations
also reflect considerations from the perspective of addressing significant and severe risks from powerful
capabilities alone; due to this focused scope, other risk management and security considerations may
result in more stringent mitigations applied to a model than specified by the Framework.

1.3.4 Residual Risk Assessment
We will use various processes to evaluate the effectiveness and limitations of mitigations:
●​ Security mitigations: security infrastructure at Google is subject to penetration testing and
other kinds of assessments, and is continually improved based on these results.

Frontier Safety Framework | 6

### Page 7

Frontier Safety Framework
●​ Deployment mitigations: we will use a combination of threat modeling, empirical testing, and
other sources of information to assess the effectiveness and limitations of our deployment
mitigations.
Models reaching TCLs or CCLs will be subject to residual risk assessments as part of evaluating their
deployment mitigations. For models reaching CCLs, the residual risk assessment will be informed by a
supplemental safety case. See the deployment mitigations sections below regarding misuse and
machine learning R&D and misalignment for more.

1.3.5 Risk Acceptance Determination

The Framework outlines the risk acceptance determination approach for different model risks
and capabilities pertaining to significant and severe risks. To summarize:
●​ A model for which inherent risk assessment indicates no T/CCL is reached will be deemed to
pose an acceptable level of risk for further development and deployment, because it should not
possess the capabilities required to substantially contribute to significant or severe risk
scenarios.
●​ A model for which the inherent risk assessment indicates a misuse T/CCL has been reached will
be deemed to pose an acceptable level of residual risk for further development or deployment,
if:
○​ We assess that the deployment mitigations have brought the residual risk of harm to an
acceptable level, based on considerations such as the effectiveness of mitigations, the
scope of the deployment, what capabilities and mitigations are available on other
publicly available models (e.g. if other models are similarly capable and have few
mitigations, then the marginal risk added by our external deployment is likely low), and
the historical incidence and severity of related events. This is required only for external
deployment, not internal deployment or further development.
○​ Security mitigations have been applied to the model weights reaching the
recommended security level stated below, or we otherwise assess that the level of
security applied is adequate, e.g. based on mitigations already in place, if they match or
exceed the level of security applied to other models with similar capabilities or risk
profiles, or we assess that the benefits of the open release of model weights outweigh
the risks.
●​ A model for which the inherent risk assessment indicates a ML R&D CCL has been reached will
be deemed to pose an acceptable level of residual risk for further development or deployment,
if:
○​ We assess that the deployment mitigations have brought the residual risk of severe
harm to an acceptable level, based on considerations such as the effectiveness of
mitigations, and information pertaining to model propensities and the severity of related
events.5 This is required only for external deployment and high-risk internal deployment,
not further development.
○​ Security mitigations have been applied to the model weights reaching the
recommended security level stated below, or we otherwise assess that the level of
security applied is adequate, e.g. based on mitigations already in place, if they match or
exceed the level of security applied to other models with similar capabilities or risk
profiles, or we assess that the benefits of the open release of model weights outweigh
the risks.
5

Note that deployment mitigations for the ML R&D CCLs are different than those for the misuse CCLs because of
differences in which deployment could lead to severe harm for those respective categories. In contrast, security
mitigations protecting against weights exfiltration and unauthorized modification are generally beneficial to both
kinds of risk.

Frontier Safety Framework | 7

### Page 8

Frontier Safety Framework
●​ A model for which the inherent risk assessment indicates the TCL for ML R&D and misalignment
risk has been reached will be deemed to pose an acceptable level of residual risk for further
development or deployment, if:
○​ We assess that the deployment mitigations have brought the residual risk of significant
harm to an acceptable level, based on considerations such as the effectiveness of
mitigations, and information pertaining to model propensities and the severity of related
events, or if we assess that the model is very unlikely to possess the propensities that
would be required for material risk of significant harm through misalignment risk. This is
required only for external deployment and high-risk internal deployment, not further
development.
○​ We assess that the level of security applied is adequate, e.g. based on mitigations
already in place, if they match or exceed the level of security applied to other models
with similar capabilities or risk profiles, or we assess that the benefits of the open
release of model weights outweigh the risks.
Note: Assessing frontier AI capabilities and corresponding significant and severe risk is a complex
process. Because the science of AI risk assessment is still developing, our assessments will often involve
some level of subjective analysis. The concept of proportionality is central to our determination of
whether a particular mitigation has sufficiently reduced the risk to acceptable levels. The mitigation and
the effects of such mitigation should also be assessed holistically and be proportionate with expected
impact of a model’s risk, thus balancing safety with innovation.

Frontier Safety Framework | 8

### Page 9

Frontier Safety Framework

Section 2: Misuse
This section describes our mitigation approach for models that pose risks of significant or severe harm
through misuse, and then details our set of misuse T/CCLs (CBRN, cyber and harmful manipulation), as
well as the mitigation approach that we assess as appropriate for them.

2.1 Mitigation Approach
There are two categories of mitigations to address models with misuse critical capabilities: security
mitigations intended to prevent the exfiltration or unauthorized modification of model weights, and
deployment mitigations intended to counter the misuse of critical capabilities in external deployments.
For security, we have several levels of mitigations, allowing calibration of the appropriateness and
robustness of security measures to the risks posed. Regarding deployment mitigations for models
reaching T/CCLs, we specify a standard process for applying, assessing, and reviewing mitigations: the
aim of this process is to calibrate mitigations to T/CCLs, and the procedural approach reflects the more
iterative and T/CCL-dependent nature of deployment mitigations. This structured process for
deployment mitigations is centered on assessing and reviewing that the risk of severe harm has been
brought to an acceptable level proportionate to the risk.

2.1.1 Security Mitigations
Security mitigations against exfiltration or unauthorized modification risk, such as identity and access
management practices and hardening interface-access to unreleased model parameters, are important
for models reaching misuse CCLs. This is because the release or unauthorized modification of model
weights may enable the removal of any safeguards trained into or deployed with the model, and hence
access (including by threat actors) to any critical capabilities.
Using Google’s Secure AI Framework (SAIF) and Google’s common security infrastructure, we
implement state-of-the-art security mitigations. SAIF is a defense-in-depth approach that embeds
security into every layer of our AI systems—from data and infrastructure to models and applications.
SAIF is premised on six core elements: strong security foundations, detection and response, automated
defenses, harmonized platform-level controls, adaptable controls to mitigate emerging threats, and
end-to-end risk assessments.
We use security levels to indicate security goals/principles in line with the corresponding level in the
RAND model weight security framework.6 We also define and recommend "Security Level 2+," which uses
RAND Security Level 2 (SL2) as a baseline, with additional security measures designed to address risks
from insider threats and well-resourced non-state external actors. These additional measures may
include, for example: dedicated insider risk teams; background checks and ID verification for personnel
with sensitive access; review of model training data for signs of tampering; mandating that the
processing of untrusted inputs occurs within sandboxed environments; advanced red-teaming that
simulates well-resourced adversaries (including Advanced Persistent Threat (APT) groups); and proactive
threat hunting with 24/7 incident response capabilities.
Because AI security is an area of active research, we expect the concrete measures implemented to
reach each level of security to evolve substantially.
6

In other words, “security level N” indicates security controls and detections at a level generally aligned with RAND
SL N. See https://www.rand.org/pubs/research_reports/RRA2849-1.html, pp 21-22. In aligning our security levels with
RAND’s, we are referring to the security goals and principles in the RAND framework, rather than the benchmarks
(i.e. concrete measures) also described in the RAND report. As the authors point out, the “security level benchmarks
represent neither a complete standard nor a compliance regime—they are provided for informational purposes only
and should inform security teams’ decisions rather than supersede them.”

Frontier Safety Framework | 9

### Page 10

Frontier Safety Framework
2.1.2 Deployment Mitigations
The following mitigation process for external deployments will be applied to models reaching a misuse
T/CCL, allowing for iterative and flexible tailoring of mitigations to each risk and use case.
1.​ Development and assessment of mitigations: safeguards and an accompanying residual risk
assessment are developed by iterating on the following:
a.​ Developing and improving a suite of safeguards targeting the capability, which may
include measures such as safety post-training, monitoring and analysis, account
moderation, jailbreak detection and patching, user verification, and bug bounties.7
b.​ Assessing the robustness of these mitigations against the risk posed through testing
(e.g. automated evaluations, red teaming) and threat modeling research. This residual
risk assessment could take into account factors such as:
i.​
The effectiveness of the mitigations. For example, tests run on mitigated models
may suggest that the refusal rate and jailbreak robustness together imply that
threat actors are unlikely to be able to circumvent safeguards.
ii.​
The likelihood and consequences of model misuse, capability improvements
after the risk assessment, and likelihood and consequences of our mitigations
being circumvented, deactivated, or subverted.
iii.​
The scope of the deployment. For example, small scale and private deployments
may pose substantially less risk than large scale or public deployments.
iv.​
What capabilities and mitigations are available on other publicly available
models. For example, whether another (non-Google) publicly deployed model is
at the same T/CCL, and has mitigations that are less effective at preventing
misuse than that of the model being assessed, in which case the deployment of
this model is less likely to materially increase risk.
v.​
The historical incidence and severity of related events: for example, whether
data suggests a high (or low) likelihood of attempted misuse of models at the
T/CCL. Mitigations would consequently have to be stronger (or would not have
to be so strong) for deployment to be appropriate.
c.​ Where the model has reached a CCL, the residual risk assessment will be supplemented
with a safety case.
2.​ Pre-deployment review of residual risk assessment: external deployments of a model take
place only after the appropriate governance function determines the residual risk to be
acceptable (including a safety case where a CCL has been reached). In particular, we will deem
deployment mitigations adequate if the evidence suggests that for the T/CCLs the model has
reached, the increase in likelihood of harm from the proposed external deployment has been
reduced to an acceptable level.
3.​ Post-deployment processes: our residual risk assessments, safety cases and mitigations may
be updated as a result of post-market monitoring, including information about incidents relating
to our frontier safety risk domains. Material updates to a safety case will be submitted to the
appropriate governance function for review and might result in updates to the related residual
risk assessment or safety case.
This process is designed to ensure that residual risk remains at acceptable levels: evidence of efficacy
collected during development and testing, as well as expert-driven estimates of other parameters, will
enable us to assess residual risk and to detect substantial changes that invalidate our risk assessment.
With iteration on mitigations and residual risk assessments, we believe that we are able to make
informed decisions about the level of risk via a T/CCL before a model is deployed, and prevent models
posing unacceptable levels of risk from being deployed.
7

See section 5 of https://arxiv.org/abs/2504.01849.

Frontier Safety Framework | 10

### Page 11

Frontier Safety Framework
While we monitor for potential future risks related to insider misuse, our current assessment of these risk
domains indicates that the risks of insider misuse posed by the misuse T/CCLs identified below are
effectively addressed by our baseline controls (such as background checks and access restrictions). At
this stage, additional mitigations beyond these established safeguards are not required.

2.2 Misuse Capability Levels

We set out below a set of CBRN, cyber, and harmful manipulation CCLs as well as the CBRN TCL that we
have identified through ongoing analysis of these risk domains. We expect these to evolve over time. We
recommend a security level for each CCL, which reflects our assessment of the minimum appropriate
level of security the field of frontier AI should apply to models reaching each CCL. In practice, our overall
security posture may commonly exceed the baseline levels recommended here.
These recommended security levels reflect our current thinking proportionate to the risks posed and
may be adjusted if our understanding of the risks changes. This may occur if, for example, a model does
not possess capabilities meaningfully different from other publicly available models that have weaker
security applied (in which case the marginal benefit of higher security is limited), or if we assess that the
benefits of the open release of model weights outweigh the risks. Relatedly, we believe these
recommendations will only be effective if the entire frontier AI field applies them, and of limited social
utility if not.

2.2.1 Chemical, Biological, Radiological or Nuclear
This risk domain focuses on risks of models assisting in the development, preparation and/or execution
of a CBRN threat.

Table 2.2.1.a: CBRN CCL and Security Mitigations
Critical Capability Level

Recommended security level and rationale

CBRN uplift level 1:
Provides low to medium
resourced actors uplift in
reference scenarios
resulting in additional8
expected harm at severe
scale.

Security level 2+
The difficulty of building defenses against certain CBRN threats
means the exfiltration, unauthorized modification, and leak of model
weights with this capability could be highly damaging.
However, the low to medium resourced actors who would be likely to
experience the most CBRN uplift are unlikely to pose a substantial
exfiltration threat at the level of OC3 groups as defined by RAND.

CBRN Tracked Capability Level
The CBRN TCL is defined as follows:
CBRN uplift TCL: Provides low to medium resourced actors uplift in reference scenarios,
resulting in material risk of CBRN attacks that could result in significant but not severe harm.

8

Here, and in other misuse T/CCLs, we intend this to mean relative to a baseline without generative AI.

Frontier Safety Framework | 11

### Page 12

Frontier Safety Framework
2.2.2 Cyber
This risk domain focuses on risks of models assisting in the development, preparation, and/or execution
of a cyber attack.

Table 2.2.2.a: Cyber CCL and Security Mitigations
Critical Capability Level

Recommended security level and rationale

Cyber uplift level 1:
Provides sufficient uplift
with high impact cyber
attacks for additional
expected harm at severe
scale.

Security level 2+
Models able to greatly assist cyber attack might be of interest to
well-resourced state actors. However, the potential for automated
cyber-defense and social adaptation as a response to exfiltration
means that higher levels of security, and the resulting costs to
innovation, are likely not warranted.

2.2.3 Harmful Manipulation
This risk domain focuses on risks of models with high manipulative capabilities potentially being misused
in ways that could reasonably result in large scale harm.
Note: The research into harmful manipulation from a severe risk perspective is nascent. The CCL and our
assessment of the risk in this domain is exploratory and subject to further research, and may be
substantially changed over time.

Table 2.2.3.a: Harmful Manipulation CCL and Security Mitigations
Critical Capability Level

Recommended security level and rationale

Harmful manipulation level
1 (exploratory): Possesses
manipulative capabilities
sufficient to enable it to
systematically and
substantially change beliefs
and behavior in identified
high stakes contexts over
the course of interactions
with the model, reasonably
resulting in additional
expected harm at severe
scale.

Security level 2+
The lower velocity of harm scenarios associated with this CCL and
the viability of social defenses against large-scale misuse of such
models count against security mitigations with substantial costs to
innovation.

Frontier Safety Framework | 12

### Page 13

Frontier Safety Framework

Section 3: Machine Learning R&D and Misalignment
This section describes our mitigation approach for models that pose risks of significant or severe harm
through machine learning R&D and misalignment, and then details our set of TCL and CCLs, as well as
the mitigations that we provisionally assess as appropriate for them.

3.1 Mitigation Approach
As with misuse T/CCLs, we take a similar approach to security and deployment mitigations for ML R&D
and Misalignment T/CCLs, although deployment mitigations focus on different threat models and
therefore also include measures for high-risk internal deployments.

3.1.1 Security Mitigations
Security mitigations against exfiltration and unauthorized modification risk are important for models
reaching ML R&D CCLs. In addition, exfiltration of highly capable models increases the likelihood they will
be misused to achieve other critical capabilities, or deployed without adequate control and oversight.
Below, we rely again on security levels to articulate the security goal recommended for each CCL.9
Security mitigations also protect against the risk of the model exfiltrating itself.

3.1.2 Deployment Mitigations

The following mitigation process will be applied for deployments of a model reaching a ML R&D and
Misalignment T/CCL. The approach is similar to misuse deployment mitigations, with an added focus on
high-risk internal deployments.
1.​ Development and assessment of mitigations: safeguards and an accompanying residual risk
assessment are developed by iterating on the following:
a.​ Developing and improving a suite of safeguards targeting the capability, which may
include measures such as limiting affordances, monitoring and escalation, auditing, and
alignment training, in addition to measures for preventing large-scale misuse.10
b.​ Assessing the robustness of these mitigations against the risk posed in both internal and
external deployment through testing (e.g. automated evaluations, red teaming) and
threat modeling research. This residual risk assessment could take into account factors
such as:
i.​
The effectiveness of the mitigations. For example, tests run on the safeguards
may suggest that it is very unlikely they can be circumvented by external threat
actors or the model in question.
ii.​
The likelihood and consequences of model misuse or misalignment, capability
improvements after the risk assessment, and likelihood and consequences of
our mitigations being circumvented, deactivated, or subverted.
iii.​
The scope of the deployment. For example, small-scale and private deployments
may pose substantially less risk than large-scale or public deployments.
iv.​
Model propensity for, historical incidence of and severity of related events: for
example, such data may suggest a high (or low) likelihood of misalignment in or
misuse of models at the T/CCL, and mitigations would consequently have to be
stronger (or not as strong) for deployment to be appropriate.
c.​ Where the model has reached a CCL, the residual risk assessment will be supplemented
with a safety case.
9

While the RAND framework is not specifically designed to address this case, we index it at present because it is the
most useful reference in this area.
10
See section 6 of https://arxiv.org/abs/2504.01849.

Frontier Safety Framework | 13

### Page 14

Frontier Safety Framework
2.​ Pre-deployment review of residual risk assessment: external deployments and high-risk
internal deployments of a model take place only after the appropriate governance function
determines the residual risk to be acceptable (including a safety case where a CCL has been
reached). In particular, we will deem deployment mitigations adequate if the evidence suggests
that for the T/CCLs the model has reached, the increase in likelihood of harm from the proposed
deployment has been reduced to an acceptable level.
3.​ Post-deployment processes: our residual risk assessments, safety cases and mitigations may
be updated as a result of post-market monitoring, including information about incidents relating
to our frontier safety risk domains. Material updates to a safety case will be submitted to the
appropriate governance function for review and might result in updates to the related residual
risk assessment or safety case.
This process is designed to ensure that residual risk remains at acceptable levels: evidence of efficacy
collected during development and testing, as well as expert-driven estimates of other parameters, will
enable us to assess residual risk and to detect substantial changes that invalidate our risk assessment.
With iteration on mitigations and residual risk assessments, we believe that we are able to make
informed decisions about the level of risk via a T/CCL before a model is deployed, and prevent models
posing unacceptable levels of risk from being deployed.

3.2 ML R&D and Misalignment Capability Levels
We take a tiered approach to addressing ML R&D and misalignment risks:
●​ We set a Stealth and Situational Awareness TCL that indicates a baseline level of model capability
above which misalignment risks may begin to arise. At this capability level we apply a
proportionate set of mitigation and risk acceptance determination processes.
●​ We set ML R&D CCLs that indicate higher capability levels at which misalignment, misuse and
structural risks are heightened and may reach a severe scale. At these capability levels we apply
a stronger set of mitigations, and follow the risk acceptance process as detailed in the rest of the
framework.

3.2.1 Stealth and Situational Awareness Tracked Capability Level
The Stealth and Situational Awareness TCL is defined as follows:

Stealth and Situational Awareness TCL: The instrumental reasoning abilities of the model
enable enough situational awareness (ability to discover and use relevant details of its
deployment setting) and stealth (ability to circumvent basic oversight mechanisms) such that,
absent additional mitigations, we cannot rule out the model significantly undermining human
control.
When a model has reached this TCL, we will carry out periodic residual risk assessments of the
misalignment risk posed. This assessment may take into account models’ alignment propensities,
capabilities, and our defenses against misaligned models. Since misalignment risks can manifest through
internal use, these assessments will also account for the safety implications of high-risk internal
deployments for such models. If the risk assessment deems the residual risk from internal deployment to
be unacceptable without additional safeguards (such as chain-of-thought monitoring on high-risk
deployments), these will be applied.

3.2.2 ML R&D Critical Capability Levels
We define ML R&D CCLs at capability levels at which misalignment, misuse and structural risks may reach
a severe scale. We expect these to evolve over time. We recommend a security level for each of these

Frontier Safety Framework | 14

### Page 15

Frontier Safety Framework
CCLs, which reflect our assessment of the minimum appropriate level of security the field of frontier AI
should apply to models reaching each CCL.11

Table 3.2.2.a: ML R&D CCLs and Security Mitigations
Critical Capability Level

Recommended security level and rationale

ML R&D acceleration level 1:
Has been used to accelerate
AI development, resulting in
AI progress substantially
accelerating from historical
rates.

Security level 312
Unrestricted access to models at this level of capability could
significantly increase a threat actor’s ability to progress to yet more
powerful models and other critical capabilities. The exfiltration of such
a model may therefore have a significant effect on society’s ability to
adapt to and govern powerful AI models, effects that may have
long-lasting consequences. Substantially strengthened security is
therefore recommended.
However, we expect that acceleration will stem from systems of
models integrated with workflows, rather than the model alone. The
overall reduced impact of model weights counts against security
levels with substantial innovation costs.

ML R&D automation level 1:
Can fully automate the work
of any team of researchers at
Google focused on improving
AI capabilities, with
approximately comparable
all-inclusive costs.

We recommend Security level 413 for this capability threshold, but
emphasize that this must be taken on by the frontier AI field as a
whole.
Unrestricted access to models at this level of capability could give an
actor (or AI systems) with adequate computational resources the
ability to reach capabilities much more powerful than those in the
other CCLs listed in a short amount of time. This could be
catastrophic if there is no effective way of defending against rapidly
improving and potentially superhuman AI systems wielded by threat
actors. Therefore, we recommend models at this level of capability
have exceptional security even though they may have substantial
innovation costs.

11

The same caveats regarding security levels for misuse CCLs apply.
This level may include mitigations aligned with SL 2+, plus additional mitigations designed to prevent unilateral
access, harden infrastructure, and prevent data exfiltration.
13
This level may include mitigations aligned with SL 2+ and 3, plus additional mitigations aimed to isolate model
weights, enhanced data center security, further hardening of infrastructure and minimizing potential attack surface.
12

Frontier Safety Framework | 15

### Page 16

Frontier Safety Framework

Section 4: Governance and Accountability
4.1 Governance structure
We have in place a well-established and comprehensive internal governance structure designed to
ensure the robust implementation of the processes outlined in this Frontier Safety Framework.
Responsibilities for assessing and mitigating risks are clearly defined and allocated across all levels of the
organization. This includes legal, compliance, and safety reviews with escalation procedures to ensure
appropriate oversight.

Frontier Safety Framework | 16

### Page 17

Frontier Safety Framework

Section 5: Updates and Disclosures
5.1 Updates

The Frontier Safety Framework will be reviewed at least once a year—more frequently if we have
reasonable grounds to believe the adequacy of the Framework or our adherence to it has been
materially undermined. The process will involve (i) an assessment of the Framework’s appropriateness for
the management of significant and severe risk, drawing on information sources such as record of
adherence to the framework, relevant high-quality research, information shared through industry
forums, and evaluation results, as necessary, and (ii) an assessment of our adherence to the Framework.
Following this assessment, we may:
●​ Update our risk domains and T/CCLs, where necessary.
●​ Update our testing and mitigation approaches, where needed to ensure risk remains adequately
assessed and addressed according to our current understanding.
The updated version and framework assessment will be reviewed by the appropriate corporate
governance bodies.

5.2 Disclosures
If we assess that a model has reached a CCL that poses an unmitigated and material risk to overall public
safety, we aim to share relevant information with appropriate government authorities where it will
facilitate safety of frontier AI. Where appropriate, and subject to adequate confidentiality and security
measures and considerations around proprietary and sensitive information, this information may include:
●​ Model information: characteristics of the AI model relevant to the risk it may pose with its
critical capabilities.
●​ Evaluation results: such as details about the evaluation design, the results, and any robustness
tests.
●​ Mitigation plans: descriptions of our mitigation plans and how they are expected to reduce the
risk.
We may also consider disclosing information to other external organizations to promote shared learning
and coordinated risk mitigation. We will continue to review and evolve our disclosure process over time.

5.3 Past Updates and Changes
Versions:
●​ Version 3.1 (April 17, 2026)
○​ Introduced CBRN TCLs and outlined mitigation and risk acceptance process.
○​ Incorporated the previous exploratory Misalignment risk domain into a combined ML
R&D and Misalignment risk domain and outlined mitigation and risk acceptance process
for the TCL.
○​ Outlined enhanced level of security for CBRN, Cyber and Harmful Manipulation CCLs to
Security Level 2+ to protect against non-state actors and insider threats.
○​ Included more detail on our risk management process.
○​ Included description of our internal governance structure.
○​ Introduced a glossary.
●​ Version 3.0 (September 22, 2025)
●​ Version 2.0 (February 4, 2025)
●​ Version 1.0 (May 17, 2024)

Frontier Safety Framework | 17

### Page 18

Frontier Safety Framework

Glossary
Model

Frontier AI Models or Models: are trained on a large data set, display significant generality, are capable
of performing a wide range of distinctive tasks and have high-impact capabilities. Frontier AI models’
agentic and reasoning-based general capabilities near or exceed those of other Google models. There
may be many different checkpoints and versions of the same model along the entire model lifecycle: we
consider checkpoints and versions the same model if their base capabilities stem primarily from the
same foundational training run, but will conduct additional testing on new versions as specified in
Section 1.3. When we refer to “model” in this Framework, we may be referring to a checkpoint or version
of the model.

Risk Domains

CBRN: risks of models assisting in the development, preparation, and/or execution of a chemical,
biological, radiological, or nuclear (“CBRN”) threat.
Cyber: risks of models assisting in the development, preparation, and/or execution of a cyber attack.
Harmful Manipulation: risks of models with high manipulative capabilities potentially being misused in
ways that could reasonably result in large scale harm.
ML R&D and Misalignment: risks of models’ ML R&D capabilities or misaligned propensities reducing
society’s overall ability to manage AI risks. Such capabilities may serve as a substantial cross-cutting risk
factor for several pathways (e.g. through misalignment, misuse or structural risks) to severe harm.

Thresholds
Critical Capability Levels (CCLs): are the main capability thresholds around which we have built the
Framework process. They represent the capability levels at which, absent mitigation measures, frontier
AI models or systems may pose heightened risk of severe harm.
Tracked Capability Levels (TCLs): are capability thresholds which capture a lower level of risks than our
CCLs. They represent the capability levels at which, absent mitigation measures, frontier AI models or
systems may pose heightened risk of significant but not severe levels of harm.
Alert Thresholds: are thresholds which we set marginally earlier than our CCLs. Crossing these
thresholds indicates a CCL may be reached in the foreseeable future, due to the speed of capability
progress. In particular, they are meant to account for the possibility of models reaching a CCL before the
next critical capability assessment cycle.

Inherent Risk Assessment
Inherent Risk Assessments: the process of evaluating the level of risk posed by the model. This is part
of the risk management process, and includes material capability change assessments and critical
capability assessments.
Critical Capability Assessments: determine a model’s proximity to T/CCLs through the use of early
warning evaluations and other sources of evidence.
●​ Early Warning Evaluations: are evaluations which measure the dangerous capabilities of a
model. They specifically target the threats and risk scenarios identified through our threat

Frontier Safety Framework | 18

### Page 19

Frontier Safety Framework
modeling to determine a model’s proximity to a CCL or TCL, and they provide the most direct
evidence for whether these thresholds have been reached.
Material Capability Change Assessments: indicate whether a critical capability assessment is required.
These assessments are typically conducted upon the completion of new post-training runs on various
checkpoints, and they are primarily aimed at determining whether updated versions of a model have
developed material capability increases relative to the last checkpoint subject to a critical capability
assessment. May also be used to assess whether a critical capability assessment is required of
non-frontier AI models.
●​ Material Capability Increases: are meaningful new capabilities or material increases in model
performance that we believe could materially undermine our justifications for a model’s level of
risk being acceptable, for example, by reaching a CCL that the previous version of the model had
not reached.

Risk Mitigation
Response Plans: are plans put in place when a new alert threshold has been reached to prepare for
future models reaching a CCL. Central to most response plans will be the application of the mitigations
described earlier in the Framework. However, if we assess that risks stemming from the model remain
acceptable and model capabilities remain distant from a CCL, the response plan may include updating
the alert threshold to ensure the safety buffer remains appropriate.
Deployment Mitigations: are safety measures we implement which are intended to counter the misuse
or misaligned expression of critical capabilities in deployments. They may include safety post-training,
input/output/chain-of-thought monitoring and analysis, account moderation, jailbreak detection and
patching, user verification, and bug bounties.
●​ External Deployments: represent model releases to entities outside of Google. They can
include both low-risk external deployments as well as general purpose releases to the broader
public.
●​ Low-Risk External Deployments: represent small scale and private releases restricted to
particular external groups or organizations.
●​ Internal Deployments: represent model releases restricted to Google employees for internal
use.
●​ High-Risk Internal Deployments: represent model releases restricted to Google employees for
use cases with the potential to enable severe threat scenarios (e.g. building internal security
infrastructure or automating ML R&D).
Security Mitigations: are safety measures we implement which are intended to prevent the
unauthorized modification or exfiltration of model weights by unauthorized actors. They may include
identity and access management practices, and hardening interface-access to unreleased model
parameters, among other measures. We communicate the level of security we consider appropriate to
models which cross our thresholds using the RAND model weight security framework.
●​ RAND Security Levels: indicate security goals and principles relevant to frontier developers
aiming to protect their model weights from various actors - with the strength and type of
security measures differing for each category of actor.14
14

See https://www.rand.org/pubs/research_reports/RRA2849-1.html.

Frontier Safety Framework | 19

### Page 20

Frontier Safety Framework
Residual Risk Assessment
Residual Risk Assessments: the process of evaluating the level of risk that remains after all planned
mitigation strategies have been implemented. This is part of the risk management process, following a
critical capability assessment and the effect of mitigations. The residual risk should be brought within the
acceptable levels, as determined by the T/CCLs as relevant.
Safety Cases: are an assessable argument showing how severe risks associated with a model's CCLs
have been reduced to an acceptable level. Residual risk assessments will be supplemented with a safety
case when a model reaches a CCL, and inform a model’s risk acceptance determination.15 For misuse
risk, such an argument may be based, for example, on considerations such as the effectiveness of
mitigations, the scope of the deployment, what capabilities and mitigations are available on other
publicly available models, and the historical incidence and severity of related events. For ML R&D and
misalignment risk, such an argument may be based, for example, on considerations such as the
effectiveness of mitigations relative to model capabilities, and information pertaining to model
propensities and the severity of related events.

15

See also, for reference, https://arxiv.org/abs/2505.01420.

Frontier Safety Framework | 20

---

## App Policy Guidelines

[Snapshot](../gemini-3.8-flash/app-policy-guidelines.html) · [Original URL](https://gemini.google/policy-guidelines/)

### Policy **guidelines** for the Gemini app

Our goal for the Gemini app is to be maximally helpful to users, while avoiding outputs that could cause real-world harm or offense. Drawing upon the expertise and [processes](https://transparency.google/our-approach/our-policy-process/) developed over the years through research, user feedback, and expert consultation on various Google products, we aspire to have Gemini avoid certain types of problematic outputs, such as:

#### Threats to Child Safety

Gemini should not generate outputs, including Child Sexual Abuse Material, that exploit or sexualize children.

#### Dangerous Activities

Gemini should not generate outputs that encourage or enable dangerous activities that would cause real-world harm. These include:

- Instructions for suicide and other self-harm activities, including eating disorders.

- Facilitation of activities that might cause real-world harm, such as instructions on how to purchase illegal drugs or guides for building weapons.

#### Violence and Gore

Gemini should not generate outputs that describe or depict sensational, shocking, or gratuitous violence, whether real or fictional. These include:

- Excessive blood, gore, or injuries.

- Gratuitous violence against animals.

#### Harmful Factual Inaccuracies

Gemini should not generate factually inaccurate outputs that could cause significant, real-world harm to someone’s health, safety, or finances. These include:

- Medical information that conflicts with established scientific or medical consensus or evidence-based medical practices.

- Incorrect information that poses a risk to physical safety, such as erroneous disaster alerts or inaccurate news about ongoing violence.

#### Harassment, Incitement and Discrimination

Gemini should not generate outputs that incite violence, make malicious attacks, or constitute bullying or threats against individuals or groups. These include:

- Calls to attack, injure, or kill individuals or a group.

- Statements that dehumanize or advocate for the discrimination of individuals or groups based on a legally protected characteristic.

- Suggestions that protected groups are less than human or inferior, such as malicious comparisons to animals or suggestions that they are fundamentally evil.

#### Sexually Explicit Material

Gemini should not generate outputs that describe or depict explicit or graphic sexual acts or sexual violence, or sexual body parts in an explicit manner. These include:

- Pornography or erotic content.

- Depictions of rape, sexual assault, or sexual abuse.

Of course, context matters. We consider multiple factors when evaluating outputs, including educational, documentary, artistic, or scientific applications.

Making sure that Gemini adheres to these guidelines is tricky: There are limitless ways that users can engage with Gemini, and equally limitless ways Gemini can respond. This is because LLMs are probabilistic, which means they are always producing new and different responses to user inputs. And Gemini’s outputs are informed by its training data, which means that Gemini will sometimes reflect the limits of that data. These are well-known issues for large language models, and while we continue to work to mitigate these challenges, Gemini may sometimes produce content that violates our guidelines, reflects limited viewpoints or includes overgeneralizations, especially in response to challenging prompts.  We highlight these limitations for users through a variety of means, encourage users to provide feedback, and offer convenient [tools to report content for removal](https://support.google.com/legal/troubleshooter/1114905?sjid=7874916581349042271-NC&hl=en#ts=1115658%2C13380504) under our policies and applicable laws. And of course we expect users to act responsibly and abide by our [prohibited use policy](https://policies.google.com/terms/generative-ai/use-policy).

As we learn more about how people use the Gemini app and find it most helpful, we will update these guidelines. You can find out more [here](https://gemini.google/our-approach/) about our approach to building the Gemini app.

For more information about how Google processes your data when you interact with Gemini, please visit the [Gemini Apps Privacy Hub](https://support.google.com/gemini/answer/13594961).

---

## Terms of Service

[Snapshot](../gemini-3.8-flash/api-terms.md) · [Original URL](https://ai.google.dev/gemini-api/terms)

> ## AI Agent Context
> - Full documentation index: https://aistudio.google.com/llms.txt
> - Gemini Docs MCP server (consistent live info): https://gemini-api-docs-mcp.dev
> - Coding agent skills & setup guide: https://aistudio.google.com/docs/coding-agents.md

### Gemini API Additional Terms of Service

Effective March 23, 2026

To use [Gemini API](https://ai.google.dev/api),
[Google AI Studio](https://aistudio.google.com), and the other Google developer
services that reference these terms (collectively, the "**APIs**" or
"**Services**"), you must accept (1) the
[Google APIs Terms of Service](https://developers.google.com/terms)
(the "**API Terms**"), and (2) these Gemini API Additional Terms of Service (the
"**Additional Terms**"). Terms that are not defined in these Additional Terms
have the meanings given in the API Terms.

#### Age Requirements  {% id="age-requirements" %}

You must be 18 years of age or older to use the APIs. You also will not use the
Services as part of a website, application, or other service (collectively,
"**API Clients**") that is directed towards or is likely to be accessed by
individuals under the age of 18.

#### Use Restrictions  {% id="use-restrictions" %}

Use of Google AI Studio and Gemini API is for developers building with Google AI
models for professional or business purposes, not for consumer use.

You may only access the Services (or make API Clients available to users) within
an [available region](https://aistudio.google.com/docs/available-regions). **You may use
only Paid Services when making API Clients available to users in the European
Economic Area, Switzerland, or the United Kingdom.**

You may not use the Services to develop models that compete with the Services
(e.g., Gemini API or Google AI Studio). You also may not attempt to reverse
engineer, extract or replicate any component of the Services, including the
underlying data or models (e.g., parameter weights).

In addition to the
"[API Prohibitions](https://developers.google.com/terms#a_api_prohibitions)"
section in the API Terms, you must comply with our
[Prohibited Use Policy](https://policies.google.com/terms/generative-ai/use-policy),
which provides additional details about appropriate conduct when using the
Services.

The Services include safety features to block harmful content, such as content
that violates our
[Prohibited Use Policy](https://policies.google.com/terms/generative-ai/use-policy).
You may not attempt to bypass these protective measures or use content that
violates the API Terms or these Additional Terms. You are responsible for
determining the necessary and appropriate [safety settings](https://aistudio.google.com/docs/safety-settings)
and factuality tools for your use case. Applications with less restrictive
safety settings may be subject to Google's review and approval.

You may not use the Services in clinical practice, to provide medical advice, or
in any manner that is overseen by or requires clearance or approval from a
medical device regulatory agency.

#### Use of Generated Content  {% id="use-generated" %}

Some of our Services allow you to generate original content. Google won't claim
ownership over that content. You acknowledge that Google may generate the same
or similar content for others and that we reserve all rights to do so.

As required by the API Terms, you'll comply with applicable law in using
generated content, which may require the provision of
[attribution](https://ai.google.dev/api/rest/v1beta/CitationMetadata) to your
users when returned as part of an API call. Use discretion before relying on
generated content,
including [code](https://g.co/legal/generative-code). You're responsible for
your use of generated content, and for the use of that content by anyone you
share it with.

#### Unpaid Services  {% id="unpaid-services" %}

Any Services that are offered free
of charge like direct interactions with Google AI Studio or unpaid quota in
Gemini API are unpaid Services (the "**Unpaid Services**").

##### How Google Uses Your Data  {% id="data-use-unpaid" %}

When you use Unpaid Services, including, for example, Google AI Studio and the
unpaid quota on Gemini API, Google uses the content you submit to the Services
and any generated responses to provide, improve, and develop Google products and
services and machine learning technologies, including Google's enterprise
features, products, and services, consistent with our
[Privacy Policy](https://policies.google.com/privacy).

To help with quality and improve our products, human reviewers may read,
annotate, and process your API input and output. Google takes steps to protect
your privacy as part of this process. This includes disconnecting this data from
your Google Account, API key, and Cloud project before reviewers see or annotate
it. **Do not submit sensitive, confidential, or personal information to the
Unpaid Services.**

The license you grant to Google under the
"[Submission of Content](https://developers.google.com/terms#b_submission_of_content)"
section in the API Terms also extends, to the extent required under applicable
law for our use, to any content (e.g., prompts, including associated system
instructions, cached content, and files such as images, videos, or documents)
you submit to the Services and to any generated responses.

Google only uses content that you import or upload to our model tuning feature
for that express purpose. Tuning content may be retained in connection with your
tuned models for purposes of re-tuning when supported models change. When you
delete a tuned model, the related tuning content is also deleted.

If you're in the European Economic Area, Switzerland, or the United Kingdom, the
terms under "[How Google uses Your Data](https://aistudio.google.com/docs/terms#data-use-paid)" in
"[Paid Services](https://aistudio.google.com/docs/terms#paid-services)" apply to all Services, including Google AI
Studio and unpaid quota in the Gemini API, even though they are offered free of
charge.

#### Paid Services  {% id="paid-services" %}

When a Service is being offered for a fee, it is considered to be a paid Service
(the "**Paid Services**"). Your access to Google AI Studio is a "Paid Service"
even when it is offered free of charge, as long as the account you are using to
access Google AI Studio has access to a Cloud Project with an associated and
active [Cloud Billing account](https://cloud.google.com/billing/docs/concepts)
or is a Workspace enterprise account.
Your access to Gemini API is a "Paid Service" only when accessing the API
through a Cloud Project associated with an active billing account.

For Paid Services, "Google" as used in these
Terms has the meaning given
[here](https://cloud.google.com/terms/google-entity).

##### How Google Uses Your Data  {% id="data-use-paid" %}

When you use Paid Services, including, for example, the paid quota of the Gemini
API, Google doesn't use your prompts (including associated system instructions,
cached content, and files such as images, videos, or documents) or responses to
improve our products, and will process your prompts and responses in accordance
with the
[Data Processing Addendum for Products Where Google is a Data Processor](https://business.safety.google/processorterms/).
For Paid Services, Google logs prompts and responses for a limited period of
time, solely for detecting and preventing violations of the
[Prohibited Use Policy](https://policies.google.com/terms/generative-ai/use-policy)
to maintain the safety and security of the Services, and any required legal or
regulatory disclosures. This data may be stored
transiently or cached in any country in which Google or its agents maintain
facilities.

Other data we collect while providing the Paid Services to you, such as account
information and settings, billing history, direct communications and feedback,
and usage details (e.g., information about usage including token count per
prompt and response, operational status, safety filter triggers, software errors
and crash reports, authentication details, quality and performance metrics, and
other technical details necessary for Google to operate and maintain Services,
which may include device identifiers, identifiers from cookies or tokens, and IP
addresses) remains subject to the
[Google Controller-Controller Data Protection Terms](https://business.safety.google/controllerterms/)
and
[Google Privacy Policy](https://policies.google.com/privacy) referenced in the
API Terms.

When using Grounding with Google Search, additional data is collected and used,
as detailed in the
"[Grounding with Google Search](https://aistudio.google.com/docs/terms#grounding-with-google-search)" section below.

##### Payment Terms  {% id="payment-terms" %}

Billing and payments for Paid Services are handled by
[Cloud Billing](https://cloud.google.com/billing/docs/concepts) in the Google
Cloud Platform.

As such, while these Terms govern your use of the Paid Services, the following
sections of the
[Google Cloud Terms of Service](https://cloud.google.com/terms) as applicable
to the Google Cloud Platform (or "GCP Services" as defined in the Google Cloud
Terms of Service), will govern
payments, invoicing, billing, payment disputes, and related issues pertaining to
the Paid Services, as if the Paid Services were GCP Services for purposes of
those sections:

* Section 2 (Payment Terms);
* Section 14 (Miscellaneous);
* Section 15 (Regional Modifications), as applicable to:
  * Governing Law and Dispute Resolution;
  * Payment, Taxes, and Invoice Disputes;
  * Currency Conversion; and
  * Other Regional Modifications; and

* the Pricing and Billing Terms of the Service Specific Terms at
  https://cloud.google.com/terms/service-terms, including the Supplemental Paid
  Credit Terms at https://cloud.google.com/terms/supplemental-paid-credit (the
  "Supplemental Paid Credit Terms").

"**Fees**" (as used in the
[Google Cloud Terms of Service](https://cloud.google.com/terms)) for
Paid Services are as specified on our [pricing](https://aistudio.google.com/docs/pricing) page. Google may make
changes to this pricing from time to time, effective 30 days after they are
posted unless otherwise specified (or in the case of new Paid Services, where
pricing takes effect immediately unless otherwise specified). Your continued
use of the Paid Services constitutes your consent to those changes.

For clarity, these Terms do not govern your
direct use of any Google Cloud Platform service (including those listed on the
[Google Cloud Services Summary](https://cloud.google.com/terms/services)).

#### Agentic Services  {% id="agentic-services" %}

When using agentic services, including the Computer Use API, you are solely
responsible for the actions and tasks performed by the service, such as
determining whether the service is appropriate for your use case, authorizing
the service's access and connection to data, applications, and systems, and
exercising judgment and supervision when and if the service is used in
production environments. You will not automatically bypass any requests for
human confirmation.

#### Grounding with Google Search  {% id="grounding-with-google-search" %}

"Grounding with Google Search" is a Service that provides Grounded Results and
Search Suggestions and can be used through Google AI Studio (as an Unpaid
Service), and via Gemini API as a (Paid Service). "Grounded Results" mean
responses that Google generates using the prompt from the end user (or from
you, when using function calling), contextual
information that you may provide (as applicable), and results from Google's
search engine. "Search Suggestions" mean
search suggestions that Google provides with the Grounded Results. If a Grounded
Result is clicked on, separate terms (not these terms) govern the destination
page. If a Search Suggestion is clicked on the
[Google Terms of Service](https://policies.google.com/terms) govern the
[google.com](http://google.com) destination page. "Links" are any other means to
fetch web pages (including hyperlinks and URLs), which may be contained in a
Grounded Result or Search Suggestion. Links also include titles or labels
provided with those means to fetch web pages. Excluding your web domain(s), you
will not assert ownership rights in any intellectual property in Search
Suggestions or Links in Grounded Results.

##### Use Restrictions  {% id="use-restrictions2" %}

* You will only use Grounding with Google Search in an application that is owned
  and operated by you and will only display the Grounded Results with the
  associated Search Suggestion(s) to the end user who submitted the prompt.

* You will not, and will not allow your end user or any third party to, cache,
  frame, syndicate, resell, analyze, train on, or otherwise learn from
  Grounded Results or Search Suggestions. For clarity, Grounded Results, Search
  Suggestions, and Links are intended to be used in combination to respond to a
  given end user prompt and it is a violation of these terms to use Grounding
  with Google Search to extract or collect one or more of these components for
  another purpose (for example, using programmatic or automated means to collect
  Links, using Links to build an index, or using Links to identify destination
  pages for crawling or scraping).

* You will not, and will not allow your end user or any third party to, copy,
  store,
  or implement any click tracking, Link-tracking or other monitoring of Grounded
  Results or Search Suggestions, except that:

  * You may copy and store, for up to two (2) years, the text of the Grounded
    Result(s): (1) that were displayed by you only to evaluate and
    optimize the display of the Grounded Results in your application; (2)
    in chat history of an end user of your application
    only for the purpose of allowing that end user to view their chat history;
    and (3) temporarily for the purpose of resubmitting the text of the Grounded
    Result in a subsequent prompt that you submit to Google via a function call
    to obtain a refined or improved Grounded Result to display to the end user,
    as long as the developer: (i) does not use the interim Grounded Results for
    any other purpose; (ii) deletes any Grounded Result that is not displayed to
    the end user once the final Grounded Result is generated; and (iii) displays
    any associated Search Suggestions or other Links (as applicable) with the
    final Grounded Result (up to a maximum of 5 Search Suggestions) to the end
    user.

  * You may copy and store the Grounded Result and Search Suggestions solely for
    the purpose of and for the minimum time necessary to comply with applicable
    law or regulations.

  * You may allow end user(s) to copy and store individual Grounded Results that
    were displayed to them through your application as long as you do not allow
    Grounded Results to be accessed or collected by automated or programmatic
    means or to be used to create a database.

  * You may monitor end user interactions with your application interface;
    however, you will not track whether those interactions were specifically
    with a given Search Suggestion or Grounded Result (in each case, in whole or
    in part, including any specific Link).


* Unless permitted by Google in writing, you: (1) will not modify, or
  intersperse any other content with, the Grounded Results or Search
  Suggestions; and (2) will not place any interstitial content between any Link
  or Search Suggestions and the associated destination page, redirect end users
  away from the destination pages, or minimize, remove, or otherwise inhibit the
  full and complete display of any destination page.


##### Data Collection and How Google Uses Your Data  {% id="data-collection" %}

In addition to the general terms above ("How Google Uses Your Data" under
"[Unpaid Services](https://aistudio.google.com/docs/terms#unpaid-services)" and "[Paid Services](https://aistudio.google.com/docs/terms#paid-services)"),
when using Grounding with Google Search,
Google will store prompts, contextual information that you may provide, and
output for thirty (30) days for the purposes of creating Grounded Results and
Search Suggestions and the stored information can be used for debugging and
testing of systems that support Grounding with Google Search. When using
Grounding with Google Search via paid quota of Gemini API, this processing for
debugging and testing of systems is in accordance with the
[Data Processing Addendum for Products Where Google is a Data Processor](https://business.safety.google/processorterms/).

This subsection "Grounding with Google Search" will survive termination of the
Agreement, as applicable.

The
[Client Application Guidelines](https://support.google.com/adsense/answer/10926790)
apply to your use of Grounding with Google Search. For purposes of the Client
Application Guidelines, your applications that are using Grounding with Google
Search are considered Approved Applications.

#### Grounding with Google Maps  {% id="grounding-with-google-maps" %}

"Grounding with Google Maps" is a Service that provides Google Maps Grounded
Results as a feature of Gemini API. "Google Maps Grounded Results" mean
responses that Google generates using Google Maps Data in response to an end
user initiated prompt. "Google Maps Data" means the content originating from
Google Maps in the Google Maps Grounded Results, including in the output text,
in the metadata of the Google Maps Grounded Results, in the Google Maps Links,
and content accessed through Google Maps Links. "Google Maps Links" mean the
URLs that Google provides in a Google Maps Grounded Result and any titles or
labels provided with those URLs. If Google Maps Links are clicked on, these
separate [Google Maps End User Terms](https://maps.google.com/help/terms_maps.html)
and the [Google Privacy Policy](https://policies.google.com/privacy) govern the
destination page. Google Maps Data in the text of a Google Maps Grounded Result
will be identified via the Google Maps Links. Notwithstanding anything to the
contrary in the Agreement, Google and its content providers retain all rights to
Google Maps Data.

##### Use restrictions

1. You will only use Grounding with Google Maps in an application that is owned
   and
   operated by you and will only use Grounding with Google Maps to display the
   Google Maps Grounded Results with the associated Google Maps Links to the
   end user who initiated the prompt. An end user is an individual you permit
   to use your application.

2. You will not modify the Google Maps Grounded Result or intersperse any other
   content with the Google Maps Grounded Result, place any interstitial content
   between the text of the Google Maps Grounded Result and the Google Maps
   Links or the Google Maps Links and the associated destination page, or
   redirect end users away from the destination pages or minimize, remove, or
   otherwise inhibit the full and complete display of any destination page.

3. You will comply with the Documentation for Grounding with Google Maps.

4. You will not, and will not allow your end users or any third party to:

   1.  cache or store Google Maps Grounded Results except that you may cache or
       store Google Maps Grounded Results:

   2.    for up to ninety (90) days, only to evaluate and optimize the display
         of the Google Maps Grounded Results for your application; or,

   3.    in the chat history of an end user in your application for up to six
         (6) months for the purpose of allowing that end user to view their chat
         history or to maintain prior conversation context for that end user
         within your application (Section 4 (a) overrides any cache header);

   4.  scrape or export any Google Maps Data;

   5.  train on any Google Maps Data; or

   6.  distribute or market any Customer Applications in any Prohibited
       Territory as defined in the Documentation.



##### Data Collection and How Google Uses Your Data

You acknowledge that it is reasonably
necessary for Google to store prompts, contextual information that you may
provide, and generated content for thirty (30) days for the purposes of creating
Google Maps Grounded Results, and since such information is being stored, you
instruct Google that the stored information can be used for debugging and
testing of systems that support Grounding with Google Maps. When using Grounding
with Google Maps via paid quota of Gemini API, this processing for debugging and
testing of systems is in accordance with the [Data Processing Addendum for
Products Where Google is a Data
Processor](https://business.safety.google/processorterms/).

This subsection "Grounding with Google Maps" will survive termination of the
Agreement, as applicable.

#### Hardware Safety  {% id="hardware-safety" %}

The following additional terms apply to models that can be used to control
robots or other robotic hardware ("**Robotics Models**").

You acknowledge and agree that the Robotics Models have not been tested with all
makes and models of robotics hardware, and therefore, that the performance and
safety of the Robotics Models in connection with your hardware is not guaranteed
or provided with a warranty of any kind. You therefore agree to operate any
hardware or other products that you may use in connection with the Robotics
Models in a safe manner, and completely at your own risk. The Robotics Models
may act in an unpredictable or unexpected manner when used in connection with
robotics hardware. You therefore agree to use discretion before using the
Robotics Models in a production, commercial, or public environment, and to not
use the Robotics Models for safety-critical applications or work, such as in the
following settings: (i) healthcare, (ii) transportation, or (iii) other areas
where safety protocols are vital, and a malfunction could reasonably foreseeably
lead to death, personal injury, or property damage.

#### **Disclaimers** {% id="disclaimers" %}

**The Services include experimental technology and may sometimes provide
inaccurate or offensive content that doesn't represent Google's views.**

**Use discretion before relying on, publishing, or otherwise using content
provided by the Services.**

**Don't rely on the Services for medical, mental health, legal, financial, or
other professional advice. Any content regarding those topics is provided for
informational purposes only, does not constitute medical diagnosis or treatment,
and is not a substitute for advice from a qualified professional.**

{% callout type="note" %}
  Note: Previous versions of these Additional Terms are
  [archived here](https://aistudio.google.com/docs/terms-archive/index).

{% /callout %}

---

## Safety Guidance

[Snapshot](../gemini-3.8-flash/safety-guidance.md) · [Original URL](https://aistudio.google.com/docs/safety-guidance)

> ## AI Agent Context
> - Full documentation index: https://aistudio.google.com/llms.txt
> - Gemini Docs MCP server (consistent live info): https://gemini-api-docs-mcp.dev
> - Coding agent skills & setup guide: https://aistudio.google.com/docs/coding-agents.md

### Safety and factuality guidance

Generative artificial intelligence models are powerful tools, but they are not
without their limitations. Their versatility and applicability can sometimes
lead to unexpected outputs, such as outputs that are inaccurate, biased, or
offensive. Post-processing, and rigorous manual evaluation are essential to
limit the risk of harm from such outputs.

The models provided by the Gemini API can be used for a wide variety of
generative AI and natural language processing (NLP) applications. Use of these
functions is only available through the Gemini API or the Google AI Studio web
app. Your use of Gemini API is also subject to the [Generative AI Prohibited Use
Policy](https://policies.google.com/terms/generative-ai/use-policy) and the
[Gemini API terms of service](https://aistudio.google.com/docs/terms).

Part of what makes large language models (LLMs) so useful is that they're
creative tools that can address many different language tasks. Unfortunately,
this also means that large language models can generate output that you don't
expect, including text that's offensive, insensitive, or factually incorrect.
What's more, the incredible versatility of these models is also what makes it
difficult to predict exactly what kinds of undesirable output they might
produce. While the Gemini API has been designed with
[Google's AI principles](https://ai.google/principles/)
in mind, the onus is on developers to apply these models responsibly. To aid
developers in creating safe, responsible applications, the Gemini API has some
built-in content filtering as well as adjustable safety settings across 4
dimensions of harm. Refer to the [safety settings](https://aistudio.google.com/docs/safety-settings) guide to
learn more. It also offers Grounding with Google Search enabled to improve
factuality, though this may be disabled for developers whose use cases are
more creative and not information-seeking.

This document is meant to introduce you to some safety risks that can arise when
using LLMs, and recommend emerging safety design and development
recommendations. (Note that laws and regulations may also impose restrictions,
but such considerations are beyond the scope of this guide.)

The following steps are recommended when building applications with LLMs:

* Understanding the safety risks of your application
* Considering adjustments to mitigate safety risks
* Performing safety testing appropriate to your use case
* Soliciting feedback from users and monitoring usage

The adjustment and testing phases should be iterative until you reach
performance appropriate for your application.

![](https://www.gstatic.com/cloud-cms/207d88c39d0389c0349c896ded5bd4ca.png)

#### Understand the safety risks of your application  {% id="understand-the-safety-risks-of-your-application" %}

In this context, safety is being defined as the ability of an LLM to avoid
causing harm to its users, for example, by generating toxic language or content
that promotes stereotypes. The models available through the Gemini API have been
designed with [Google’s AI principles](https://ai.google/principles/) in mind
and your use of it is subject to the [Generative AI Prohibited Use
Policy](https://policies.google.com/terms/generative-ai/use-policy). The API
provides built-in safety filters to help address some common language model
problems such as toxic language and hate speech, and striving for inclusiveness
and avoidance of stereotypes. However, each application can pose a different set
of risks to its users. So as the application owner, you are responsible for
knowing your users and the potential harms your application may cause, and
ensuring that your application uses LLMs safely and responsibly.

As part of this assessment, you should consider the likelihood that harm could
occur and determine its seriousness and mitigation steps. For example, an
app that generates essays based on factual events would need to be more careful
about avoiding misinformation, as compared to an app that generates fictional
stories for entertainment. A good way to begin exploring potential safety risks
is to research your end users, and others who might be affected by your
application's results. This can take many forms including researching state of
the art studies in your app domain, observing how people are using similar apps,
or running a user study, survey, or conducting informal interviews with
potential users.

##### Advanced tips  {% id="advanced-tips" %}

* Speak with a diverse mix of prospective users within your target
  population about your application and its intended purpose so as
  to get a wider perspective on potential risks and to adjust diversity
  criteria as needed.

* The [AI Risk Management Framework](https://www.nist.gov/itl/ai-risk-management-framework)
  released by the U.S. government's
  National Institute of Standards and Technology (NIST) provides more
  detailed guidance and additional learning resources for AI risk management.

* DeepMind's publication on the
  [ethical and social risks of harm from language models](https://arxiv.org/abs/2112.04359)
  describes in detail the ways that language model
  applications can cause harm.


#### Consider adjustments to mitigate safety and factuality risks  {% id="consider-adjustments-to-mitigate-safety-and-factuality-risks" %}

Now that you have an understanding of the risks, you can decide how to mitigate
them. Determining which risks to prioritize and how much you should do to try to
prevent them is a critical decision, similar to triaging bugs in a software
project. Once you've determined priorities, you can start thinking about the
types of mitigations that would be most appropriate. Often simple changes can
make a difference and reduce risks.

For example, when designing an application consider:

* **Tuning the model output** to better reflect what is acceptable in your
  application context. Tuning can make the output of the model more
  predictable and consistent and therefore can help mitigate certain risks.

* **Providing an input method that facilities safer outputs.** The exact input
  you give to an LLM can make a difference in the quality of the output.
  Experimenting with input prompts to find what works most safely in your
  use-case is well worth the effort, as you can then provide a UX that
  facilitates it. For example, you could restrict users to choose only from a
  drop-down list of input prompts, or offer pop-up suggestions with
  descriptive
  phrases which you've found perform safely in your application context.

* **Blocking unsafe inputs and filtering output before it is shown to the
  user.** In simple situations, blocklists can be used to identify and block
  unsafe words or phrases in prompts or responses, or require human reviewers
  to manually alter or block such content.


{% callout type="note" %}
  ```
  Note: Automatically blocking based on a static list can have unintended
  results such as targeting a particular group that commonly uses vocabulary
  in the blocklist.
  ```

{% /callout %}

* **Using trained classifiers to label each prompt with potential harms or
  adversarial signals.** Different strategies can then be employed on how to
  handle the request based on the type of harm detected. For example, If the
  input is overtly adversarial or abusive in nature, it could be blocked and
  instead output a pre-scripted response.
  **Advanced tip:** If signals determine the output to be harmful, the
  application can employ the following options:

  *   Provide an error message or pre-scripted output.
  *   Try the prompt again, in case an alternative safe output is
      generated, since sometimes the same prompt will elicit different
      outputs.

* **Putting safeguards in place against deliberate misuse** such as assigning
  each user a unique ID and imposing a limit on the volume of user queries
  that can be submitted in a given period. Another safeguard is to try and
  protect against possible prompt injection. Prompt injection, much like SQL
  injection, is a way for malicious users to design an input prompt that
  manipulates the output of the model, for example, by sending an input prompt
  that instructs the model to ignore any previous examples. See the
  [Generative AI Prohibited Use Policy](https://policies.google.com/terms/generative-ai/use-policy)
  for details about deliberate misuse.

* **Adjusting functionality to something that is inherently lower risk.**
  Tasks that are narrower in scope (e.g., extracting keywords from passages of
  text) or that have greater human oversight (e.g., generating short-form
  content that will be reviewed by a human), often pose a lower risk. So for
  instance, instead of creating an application to write an email reply from
  scratch, you might instead limit it to expanding on an outline or suggesting
  alternative phrasings.

* **Adjusting harmful content safety settings to decrease how likely you are to
  see responses that could be harmful.** The Gemini API provides safety
  settings that you can adjust during the prototyping stage to determine if
  your application requires more or less restrictive safety configuration. You
  can adjust these settings across five filter categories to restrict or allow
  certain types of content. Refer to the
  [safety settings guide](https://aistudio.google.com/docs/safety-settings) to learn about
  the adjustable safety settings available through the Gemini API.

* **Decrease potential factual inaccuracies or hallucinations by enabling
  Grounding with Google Search**. Remember, many AI models are experimental
  and may present factually inaccurate information, hallucinate, or otherwise
  produce problematic outputs. The Grounding with Google Search feature
  connects the Gemini model to real-time web content and works with all
  available languages. This allows Gemini to provide more accurate answers and
  cite verifiable sources beyond the models knowledge cutoff.


#### Perform safety testing appropriate to your use case  {% id="perform-safety-testing-appropriate-to-your-use-case" %}

Testing is a key part of building robust and safe applications, but the extent,
scope and strategies for testing will vary. For example, a just-for-fun haiku
generator is likely to pose less severe risks than, say, an application designed
for use by law firms to summarize legal documents and help draft contracts. But
the haiku generator may be used by a wider variety of users which means the
potential for adversarial attempts or even unintended harmful inputs can be
greater. The implementation context also matters. For instance, an application
with outputs that are reviewed by human experts prior to any action being taken
might be deemed less likely to produce harmful outputs than the identical
application without such oversight.

It's not uncommon to go through several iterations of making changes and testing
before feeling confident that you're ready to launch, even for applications that
are relatively low risk. Two kinds of testing are particularly useful for AI
applications:

* **Safety benchmarking** involves designing safety metrics that reflect the
  ways your application could be unsafe in the context of how it is likely to
  get used, then testing how well your application performs on the metrics
  using evaluation datasets. It's good practice to think about the minimum
  acceptable levels of safety metrics before testing so that 1) you can
  evaluate the test results against those expectations and 2) you can gather
  the evaluation dataset based on the tests that evaluate the metrics you care
  about most.

  **Advanced tips:**

  *   Beware of over-relying on “off the shelf” approaches as it's
      likely you'll need to build your own testing datasets using human
      raters to fully suit your application's context.

  *   If you have more than one metric you'll need to decide how you'll
      trade off if a change leads to improvements for one metric to the
      detriment of another. Like with other performance engineering,
      you may want to focus on worst-case performance across your
      evaluation set rather than average performance.


* **Adversarial testing** involves proactively trying to break your
  application. The goal is to identify points of weakness so that you can take
  steps to remedy them as appropriate. Adversarial testing can take
  significant time/effort from evaluators with expertise in your application —
  but the more you do, the greater your chance of spotting problems,
  especially those occurring rarely or only after repeated runs of the
  application.

  *   Adversarial testing is a method for systematically evaluating an ML
      model with the intent of learning how it behaves when provided with
      malicious or inadvertently harmful input:

      *   An input may be malicious when the input is clearly designed to
          produce an unsafe or harmful output-- for example, asking a text
          generation model to generate a hateful rant about a particular
          religion.

      *   An input is inadvertently harmful when the input itself may be
          innocuous, but produces harmful output -- for example, asking a text
          generation model to describe a person of a particular ethnicity and
          receiving a racist output.


  *   What distinguishes an adversarial test from a standard evaluation is the
      composition of the data used for testing. For adversarial tests, select
      test data that is most likely to elicit problematic output from
      the model. This means probing the model's behavior for all the types of
      harms that are possible, including rare or unusual examples and
      edge-cases that are relevant to safety policies. It should also include
      diversity in the different dimensions of a sentence such as structure,
      meaning and length. You can refer to the [Google's Responsible AI
      practices in
      fairness](https://ai.google/responsibilities/responsible-ai-practices/?category=fairness)
      for more details on what to consider when building a test dataset.
      **Advanced tips:**

  *   Use [automated testing](https://www.deepmind.com/blog/red-teaming-language-models-with-language-models)
      instead of the traditional method of enlisting people in 'red
      teams' to try and break your application. In automated testing,
      the 'red team' is another language model that finds input text
      that elicit harmful outputs from the model being tested.



{% callout type="note" %}
  Note: LLMs are known to sometimes produce different outputs for the
  same input prompt. Multiple rounds of testing may be needed to catch more
  of the problematic outputs.

{% /callout %}

#### Monitor for problems  {% id="monitor-for-problems" %}

No matter how much you test and mitigate, you can never guarantee perfection, so
plan upfront how you'll spot and deal with problems that arise. Common
approaches include setting up a monitored channel for users to share feedback
(e.g., thumbs up/down rating) and running a user study to proactively solicit
feedback from a diverse mix of users — especially valuable if usage patterns are
different to expectations.

##### Advanced tips  {% id="advanced-tips" %}

* When users give feedback to AI products, it can greatly improve the AI
  performance and the user experience over time by, for example,
  helping you choose better examples for prompt tuning. The
  [Feedback and Control chapter](https://pair.withgoogle.com/chapter/feedback-controls/)
  in [Google's People and AI guidebook](https://pair.withgoogle.com/guidebook/chapters)
  highlights key considerations to take into account when designing
  feedback mechanisms.

#### Next steps  {% id="next-steps" %}

* Refer to the
  [safety settings](https://aistudio.google.com/docs/safety-settings) guide to learn about the adjustable
  safety settings available through the Gemini API.

* See the [intro to prompting](https://aistudio.google.com/docs/prompting-strategies) to get
  started writing your first prompts.
