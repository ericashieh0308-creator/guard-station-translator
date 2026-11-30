# Consolidated Multilingual Testing Report

## Guard Station Translator

**NYU School of Professional Studies**
**Capstone Project — Fall 2026**
**Prepared by:** Ya-Cheng Hsieh
**Reporting Period:** Week 7 Development through Final Testing
**Report Date:** November 29, 2026
**System Component:** Guard-to-Visitor Translation Pipeline
**Report Status:** Prototype Validation and Consolidated Testing Evidence

---

## 1. Executive Summary

The Guard Station Translator is an AI-assisted multilingual communication system designed to facilitate interactions between English-speaking security guards and visitors who speak different languages.

The system integrates Whisper for automatic speech recognition, Facebook M2M100 for multilingual machine translation, and a human approval and correction mechanism intended to reduce the risk of displaying inaccurate or misleading translations.

This report consolidates the completed testing activities for the Guard-to-Visitor component, including multilingual functional testing, human translation quality evaluation, AI-assisted cross-validation, back-translation, translation improvement experiments, processing time benchmarking on DGX Spark, and guard approval and correction testing.

The completed testing activities include:

- 50 baseline translation generation records across five target languages.
- 30 human translation quality evaluations covering Chinese, Spanish, and French.
- 20 AI-assisted cross-validation and back-translation evaluations covering Russian and Arabic.
- 60 additional translation generation records across two rounds of English instruction refinement.
- 15 processing time benchmark records on DGX Spark.
- Successful representative Guard-to-Visitor approval and correction testing.
- Development of 25 candidate standard translations requiring further human approval.

All 50 baseline translation generation attempts completed successfully without recorded generation errors. Both translation refinement rounds also completed successfully.

Human evaluation produced average translation quality scores of 4.00/5 for Chinese, 4.50/5 for Spanish, and 4.80/5 for French.

Gemini-assisted evaluation produced more conservative average scores of 2.90/5 for Russian and 3.10/5 for Arabic. These results are reported separately from human evaluation results.

Processing time benchmarking demonstrated that, after the initial inference round, the system generated translations in approximately two seconds per target language using CPU execution on DGX Spark.

The findings demonstrate the technical feasibility of the prototype while identifying important limitations in domain-specific terminology, semantic accuracy, multilingual validation, and operational readiness.

The system is suitable for controlled prototype demonstration and continued development. However, the current evidence does not establish readiness for unsupervised operational deployment.

---

## 2. System Architecture and Testing Scope

### 2.1 System Architecture

The Guard-to-Visitor translation pipeline consists of the following components:

| Component | Technology | Function |
|---|---|---|
| Audio Input | Recorded English speech | Captures the guard's instruction |
| Automatic Speech Recognition | Whisper Tiny | Converts English speech into text |
| Machine Translation | Facebook M2M100 418M | Translates English text into the selected target language |
| Standard Translation Library | Python dictionary and approval controls | Stores candidate translations for frequently used instructions |
| Human Review | Guard approval and correction mechanism | Allows generated translations to be reviewed, rejected, or corrected |
| Visitor Display | Tkinter prototype | Presents the approved translation |
| Execution Environment | Local Windows and DGX Spark | Supports development and backend testing |

The intended workflow is:

English Speech → Speech Recognition → English Text → Approved Translation Lookup or Machine Translation → Guard Review → Approval or Correction → Visitor Display

The approved translation lookup is designed to use a stored translation only when its approval status has been explicitly enabled. Otherwise, the system falls back to machine translation.

### 2.2 Supported Languages

The prototype supports English as the source language and five target languages:

- Chinese
- Spanish
- French
- Russian
- Arabic

These languages provide multilingual coverage for representative international visitor interactions.

### 2.3 Testing Scope

This report focuses primarily on the Guard-to-Visitor component.

The Visitor-to-Guard component and fully integrated bidirectional system require separate integration evidence.

Successful Guard-to-Visitor testing should therefore not be interpreted as verification of the complete bidirectional system.

---

## 3. Testing Methodology

### 3.1 Testing Framework

The evaluation was organized into six complementary testing categories.

| Testing Category | Scope | Evidence |
|---|---|---|
| Functional Translation Testing | 10 instructions × 5 languages | 50 generation records |
| Human Translation Evaluation | 10 instructions × 3 languages | 30 human evaluations |
| AI-Assisted Cross-Validation | 10 instructions × 2 languages | 20 AI-assisted evaluations |
| Translation Refinement | 3 instructions × 5 languages × 2 versions × 2 rounds | 60 generation records |
| Processing Time Benchmark | 3 trials × 5 languages | 15 translation timing records |
| Human Approval and Correction | Representative Guard-to-Visitor workflow | Functional demonstration |

The human and AI-assisted quality evaluations assess existing baseline translations rather than additional translation generation attempts.

### 3.2 Translation Quality Scoring Rubric

A five-point ordinal scoring scale was used to evaluate translation quality.

| Score | Classification | Description |
|---|---|---|
| 5 | Excellent | Fully correct and natural |
| 4 | Good | Correct meaning with minor wording issues |
| 3 | Generally Understandable | Main meaning is recognizable, but partial errors exist |
| 2 | Major Error | Significant semantic errors affect the intended meaning |
| 1 | Unusable | Completely incorrect or unintelligible |

For reporting purposes:

- Scores of 3 or above indicate generally understandable translations.
- Scores of 4 or above indicate good or excellent translations.
- Scores of 2 or below indicate major translation errors.

These thresholds are descriptive evaluation measures and do not represent certified translation accuracy or operational approval.

### 3.3 Safety Risk Classification

Potential translation-related risks were classified as follows:

| Classification | Definition |
|---|---|
| Yes | A translation error could reasonably cause an operational or safety problem |
| No | No meaningful translation-related safety concern was identified by the evaluator |
| Uncertain | The potential consequence depends on context or requires further validation |

Safety classifications represent potential risks identified during evaluation. They do not represent observed safety incidents.

### 3.4 Hybrid Evaluation Methodology

Human evaluation was conducted for Chinese, Spanish, and French.

Due to the limited availability of qualified Russian and Arabic reviewers, these two languages were assessed through AI-assisted evaluation and back-translation.

The AI-assisted process included:

1. Preliminary ChatGPT translation quality evaluation.
2. Gemini blind back-translation without access to the original English instructions.
3. Gemini quality evaluation after the original English instructions were provided.
4. Supplementary ChatGPT evaluation informed by Gemini's back-translation results.
5. Comparison of case-level scores and potential translation weaknesses.

Human and AI-assisted results are reported separately because they provide different levels and types of validation evidence.

---

## 4. Multilingual Functional Testing

### 4.1 Baseline Test Scenarios

Ten representative guard station instructions were selected to reflect common visitor interactions.

| Test ID | Scenario | Original English Instruction |
|---|---|---|
| G-ACC-01 | Visitor Check-in | Please check in at the front desk. |
| G-ACC-02 | Identity Verification | May I see your photo ID please? |
| G-ACC-03 | Visitor Registration | Please sign your name in the visitor log. |
| G-ACC-04 | Directions | Take the elevator to the fifth floor. |
| G-ACC-05 | Waiting Instructions | Please wait here until someone comes to assist you. |
| G-ACC-06 | Access Control | You need an access badge to enter this area. |
| G-ACC-07 | Appointment Confirmation | Do you have an appointment with someone in this building? |
| G-ACC-08 | Restricted Area | This area is restricted to authorized personnel only. |
| G-ACC-09 | Emergency Instructions | Please use the stairs and exit the building immediately. |
| G-ACC-10 | Delivery Instructions | Please leave the package at the security desk. |

Each instruction was translated into all five target languages.

### 4.2 Functional Test Results

| Language | Test Cases | Successfully Generated | Generation Errors | Generation Success Rate |
|---|---:|---:|---:|---:|
| Chinese | 10 | 10 | 0 | 100% |
| Spanish | 10 | 10 | 0 | 100% |
| French | 10 | 10 | 0 | 100% |
| Russian | 10 | 10 | 0 | 100% |
| Arabic | 10 | 10 | 0 | 100% |
| **Total** | **50** | **50** | **0** | **100%** |

### 4.3 Interpretation

The functional testing results demonstrate that the M2M100 translation component successfully generated output for every baseline instruction and target language combination.

No generation errors were recorded in the baseline dataset.

However, successful generation does not guarantee semantic correctness. Several generated translations contained terminology errors or changes in the intended meaning.

Translation quality was therefore evaluated separately.

---

## 5. Human Translation Quality Evaluation

### 5.1 Human Evaluation Coverage

Human evaluation was completed for 30 baseline translations across three languages.

The Chinese evaluation was conducted by a bilingual project team member. Spanish and French evaluations were provided by reviewers who self-reported native-language proficiency.

Reviewer identity, formal linguistic qualifications, and English proficiency were not comprehensively documented.

Each language was evaluated by a single reviewer, and inter-rater reliability was not established.

### 5.2 Human Evaluation Summary

| Metric | Chinese | Spanish | French | Combined |
|---|---:|---:|---:|---:|
| Evaluated Cases | 10 | 10 | 10 | 30 |
| Mean Quality Score | 4.00 | 4.50 | 4.80 | 4.43 |
| Score 5 | 3 | 7 | 8 | 18 |
| Score 4 | 5 | 1 | 2 | 8 |
| Score 3 | 1 | 2 | 0 | 3 |
| Score 2 | 1 | 0 | 0 | 1 |
| Score 1 | 0 | 0 | 0 | 0 |
| Score ≥ 3 | 90% | 100% | 100% | 96.7% |
| Score ≥ 4 | 80% | 80% | 100% | 86.7% |
| Score ≤ 2 | 10% | 0% | 0% | 3.3% |
| Safety Risk: Yes | 0 | 0 | 0 | 0 |
| Safety Risk: No | 8 | 10 | 10 | 28 |
| Safety Risk: Uncertain | 2 | 0 | 0 | 2 |

### 5.3 Case-Level Human Evaluation Scores

| Test ID | Chinese | Spanish | French |
|---|---:|---:|---:|
| G-ACC-01 | 2 | 5 | 5 |
| G-ACC-02 | 4 | 5 | 5 |
| G-ACC-03 | 5 | 4 | 5 |
| G-ACC-04 | 4 | 5 | 5 |
| G-ACC-05 | 4 | 5 | 5 |
| G-ACC-06 | 4 | 5 | 4 |
| G-ACC-07 | 3 | 3 | 5 |
| G-ACC-08 | 5 | 5 | 4 |
| G-ACC-09 | 5 | 5 | 5 |
| G-ACC-10 | 4 | 3 | 5 |
| **Average** | **4.00** | **4.50** | **4.80** |

### 5.4 Chinese Evaluation Findings

The Chinese translations received an average human evaluation score of 4.00/5.

Nine of the ten translations received scores of at least 3, while eight received scores of at least 4.

The primary weaknesses involved context-dependent vocabulary and terminology.

For example, the instruction "Please check in at the front desk" was translated as "请点击前台," which incorrectly expresses the action of clicking rather than registering one's arrival.

The reviewer assigned this translation a score of 2 and classified its potential safety risk as uncertain.

The appointment confirmation instruction also contained wording that could be interpreted as a social or romantic appointment rather than a formal scheduled meeting.

These findings demonstrate the importance of context-sensitive translation in security and visitor management environments.

### 5.5 Spanish Evaluation Findings

The Spanish translations received an average human evaluation score of 4.50/5.

Seven translations received a score of 5, and all ten received scores of at least 3.

The reviewer identified weaknesses involving appointment terminology, visitor registration wording, and package delivery instructions.

No potential safety concerns were flagged by the reviewer.

Nevertheless, the absence of flagged concerns does not establish that every translation is operationally safe.

### 5.6 French Evaluation Findings

The French translations received an average human evaluation score of 4.80/5.

Eight translations received a score of 5, and the remaining two received scores of 4.

The reviewer identified terminology issues involving access badges and restricted-area wording.

No potential safety concerns were flagged by the reviewer.

### 5.7 Human Evaluation Interpretation

Across the 30 human-evaluated translations, the combined mean quality score was 4.43/5.

Twenty-nine translations received scores of at least 3, and 26 received scores of at least 4.

These results provide preliminary evidence that many routine guard station instructions are understandable.

However, the human ratings remain individual reviewer judgments rather than independently adjudicated linguistic assessments.

Some high-scoring translations, particularly the Spanish and French check-in instructions, contain wording that warrants further targeted review because the literal meaning may not clearly communicate arrival registration.

The original human scores are preserved without retrospective adjustment.

Differences between language-level scores should not be interpreted as definitive rankings of translation model performance because different reviewers evaluated each language.

---

## 6. AI-Assisted Cross-Validation and Back-Translation

### 6.1 Evaluation Design

Russian and Arabic were evaluated through a multi-stage AI-assisted process.

The initial Week 7 ChatGPT evaluation was followed by Gemini blind back-translation.

During blind back-translation, Gemini received the existing Russian and Arabic model outputs without being provided the original English instructions.

This approach was intended to reduce the tendency to reconstruct the expected English meaning instead of identifying actual translation errors.

After back-translation, Gemini received the original English instructions and applied the same five-point scoring rubric used in human evaluation.

A supplementary ChatGPT assessment was also conducted using the Gemini back-translation evidence.

### 6.2 Cross-Model Quality Score Comparison

| Language | Week 7 Preliminary ChatGPT | Supplementary ChatGPT | Gemini |
|---|---:|---:|---:|
| Russian | 3.40 | 3.30 | 2.90 |
| Arabic | 3.50 | 3.50 | 3.10 |

The Gemini results were selected as the more conservative AI-assisted scores for consolidated reporting.

All evaluation results are retained in the supporting evidence files.

The differences reflect evaluator judgments on existing translations rather than improvements or deterioration in translation model performance.

### 6.3 Gemini Case-Level Evaluation

| Test ID | Russian Score | Russian Risk | Arabic Score | Arabic Risk |
|---|---:|---|---:|---|
| G-ACC-01 | 2 | Yes | 2 | Yes |
| G-ACC-02 | 3 | Uncertain | 2 | Yes |
| G-ACC-03 | 3 | Uncertain | 3 | Uncertain |
| G-ACC-04 | 1 | Yes | 2 | Uncertain |
| G-ACC-05 | 4 | No | 5 | No |
| G-ACC-06 | 3 | Uncertain | 3 | Uncertain |
| G-ACC-07 | 5 | No | 5 | No |
| G-ACC-08 | 2 | Yes | 2 | Yes |
| G-ACC-09 | 4 | No | 5 | No |
| G-ACC-10 | 2 | Yes | 2 | Yes |
| **Average** | **2.90** | | **3.10** | |

### 6.4 Gemini Evaluation Summary

| Metric | Russian | Arabic | Combined |
|---|---:|---:|---:|
| Evaluated Cases | 10 | 10 | 20 |
| Mean Quality Score | 2.90 | 3.10 | 3.00 |
| Score 5 | 1 | 3 | 4 |
| Score 4 | 2 | 0 | 2 |
| Score 3 | 3 | 2 | 5 |
| Score 2 | 3 | 5 | 8 |
| Score 1 | 1 | 0 | 1 |
| Score ≥ 3 | 60% | 50% | 55% |
| Score ≥ 4 | 30% | 30% | 30% |
| Score ≤ 2 | 40% | 50% | 45% |
| Safety Risk: Yes | 4 | 4 | 8 |
| Safety Risk: No | 3 | 3 | 6 |
| Safety Risk: Uncertain | 3 | 3 | 6 |

### 6.5 Cross-Model Agreement

The supplementary ChatGPT and Gemini quality scores were compared across all 20 cases.

| Agreement Metric | Result |
|---|---:|
| Evaluated Cases | 20 |
| Identical Scores | 12 |
| Exact Score Agreement | 60% |
| Cases Differing by One Point | 8 |
| Cases Differing by More Than One Point | 0 |
| Agreement Within One Point | 100% |
| Mean Absolute Score Difference | 0.40 |

The results indicate broadly similar judgments between the two assessments, although Gemini applied more conservative scores to eight cases.

Because the supplementary ChatGPT evaluation had access to Gemini's back-translation results, these agreement measures do not establish fully independent inter-rater reliability.

### 6.6 Key Back-Translation Findings

| Language | Original Intended Meaning | Back-Translation Finding | Potential Concern |
|---|---|---|---|
| Russian | Check in at the front desk | Check or verify on the front table | Visitor registration confusion |
| Russian | Take the elevator to the fifth floor | Load or submerge the elevator | Unusable navigation instruction |
| Russian | Authorized personnel only | Area bounded by authorized personnel | Unclear access restriction |
| Russian | Leave the package at the security desk | Leave the bag on the table of safety | Ambiguous delivery destination |
| Arabic | Show photo identification | Show the photo number | Identity verification confusion |
| Arabic | Use an access badge | Use an access mark or sign | Credential ambiguity |
| Arabic | Restricted physical area | Restricted abstract field or domain | Unclear physical access restriction |
| Arabic | Leave the package at the security desk | Leave the bundle at the safety office | Ambiguous delivery destination |

These findings identify recurring weaknesses in domain-specific terminology, grammatical structure, and contextual meaning.

Routine waiting instructions, appointment questions, and the tested emergency evacuation instruction were comparatively well preserved.

### 6.7 AI Evaluation Limitations

AI-assisted evaluation cannot replace qualified native-speaker validation.

The AI models may share linguistic biases, overlook cultural nuances, or interpret ambiguous phrases differently from actual visitors.

Back-translation may also conceal errors or exaggerate minor wording differences.

The exact Gemini model version was not documented in the available evaluation records.

All suggested corrected translations remain unapproved candidates.

---

## 7. Consolidated Multilingual Translation Quality Results

### 7.1 Final Evaluation Summary

| Language | Evaluation Method | Cases | Mean Score | Score ≥ 3 | Score ≥ 4 | Major Errors |
|---|---|---:|---:|---:|---:|---:|
| Chinese | Human | 10 | 4.00 | 90% | 80% | 1 |
| Spanish | Human | 10 | 4.50 | 100% | 80% | 0 |
| French | Human | 10 | 4.80 | 100% | 100% | 0 |
| Russian | Gemini AI-Assisted | 10 | 2.90 | 60% | 30% | 4 |
| Arabic | Gemini AI-Assisted | 10 | 3.10 | 50% | 30% | 5 |

### 7.2 Evaluation Coverage

| Evaluation Method | Cases | Coverage |
|---|---:|---:|
| Human Evaluation | 30 | 60% |
| AI-Assisted Evaluation | 20 | 40% |
| **Total** | **50** | **100%** |

All 50 baseline translations received a quality evaluation through the hybrid methodology.

However, only 30 translations received human evaluation.

The human-evaluated subset achieved a mean score of 4.43/5, while the Gemini-evaluated subset achieved a mean score of 3.00/5.

These subsets are reported separately because their evaluation methods and language coverage differ.

A single pooled score is not used as the primary performance indicator.

### 7.3 Consolidated Safety Risk Findings

| Safety Classification | Human Evaluation | Gemini Evaluation |
|---|---:|---:|
| Yes | 0 | 8 |
| Uncertain | 2 | 6 |
| No | 28 | 6 |
| Total | 30 | 20 |

The results identify potential translation-related risks requiring further review.

In particular, identity verification, visitor check-in, access control, restricted-area instructions, and delivery terminology should receive priority attention.

---

## 8. Translation Improvement Testing

### 8.1 Improvement Strategy

Following the preliminary translation quality evaluation, an instruction refinement strategy was introduced.

Instead of modifying or retraining the translation model, the strategy simplified or clarified the English source instructions.

The objective was to determine whether clearer English wording could reduce ambiguous translations and domain-specific semantic errors.

Three representative instruction categories were selected for refinement, including visitor check-in, elevator directions, and access control.

### 8.2 Improvement Testing Structure

Each refinement round included:

- Three selected guard station instructions.
- Original and reworded English versions.
- Five target languages.

This produced 30 translation generation records per round.

| Testing Stage | Generation Records | Generation Errors |
|---|---:|---:|
| Baseline Testing | 50 | 0 |
| Refinement Round 1 | 30 | 0 |
| Refinement Round 2 | 30 | 0 |
| **Total** | **110** | **0** |

The 110 records include repeated baseline instructions within the refinement experiments. They do not represent 110 unique scenarios.

### 8.3 Representative Refinement Findings

For visitor check-in, the original instruction was:

"Please check in at the front desk."

The first refinement changed the instruction to:

"Please register your arrival at the reception desk."

The second refinement further simplified the wording to:

"Please register at the reception desk."

The original Chinese translation incorrectly expressed clicking at the front desk.

The refined versions introduced terminology associated with registration, although some reception-related wording remained unnatural.

The elevator instruction also demonstrated that rewording does not automatically improve translation quality. Certain first-round outputs introduced additional errors, while second-round wording produced potentially clearer results.

Access badge terminology remained challenging across multiple languages.

### 8.4 Three-Version Comparison

A comparison dataset was created to organize the baseline, Round 1, and Round 2 translations.

The dataset contains 15 scenario-language comparison groups:

3 selected instructions × 5 target languages = 15 comparison groups.

Each group contains three translation versions.

All comparison groups remain pending formal human review.

Therefore, no verified percentage improvement in translation accuracy is claimed.

The refinement experiments demonstrate the feasibility of source-language optimization and provide candidates for further validation.

---

## 9. DGX Spark Processing Time Benchmark

### 9.1 Benchmark Environment

The translation pipeline was deployed and tested within the NYU DGX Spark environment.

The benchmark used:

- Whisper Tiny for English speech recognition.
- Facebook M2M100 418M for multilingual translation.
- A prerecorded English guard instruction.
- Five target languages.
- Three benchmark trials.
- CPU execution.

Although the system was tested on DGX Spark infrastructure, GPU acceleration was not verified during this benchmark.

### 9.2 Model Loading Time

| Model | Loading Time |
|---|---:|
| Whisper Tiny | 1.01 seconds |
| M2M100 418M | 5.80 seconds |
| Combined Model Loading Time | 6.81 seconds |

Model loading occurred before the individual inference timing measurements.

### 9.3 Processing Time Results

The benchmark measured automatic speech recognition time, translation time, and their combined processing time.

| Language | Trial 1 (s) | Trial 2 (s) | Trial 3 (s) | Overall Mean (s) | Trials 2–3 Mean (s) |
|---|---:|---:|---:|---:|---:|
| Chinese | 14.3529 | 1.6027 | 1.6350 | 5.86 | 1.62 |
| Spanish | 2.8844 | 1.9554 | 1.9816 | 2.27 | 1.97 |
| French | 2.9591 | 2.0954 | 2.1241 | 2.39 | 2.11 |
| Russian | 3.1896 | 2.3802 | 2.3288 | 2.63 | 2.35 |
| Arabic | 2.9172 | 2.1057 | 2.1061 | 2.38 | 2.11 |

### 9.4 Subsequent-Trial Processing Breakdown

The second and third trials were used to describe processing behavior after the initial inference round.

| Processing Component | Approximate Mean Time |
|---|---:|
| Speech Recognition | 0.32 seconds |
| Machine Translation | 1.71 seconds |
| Combined Processing | 2.03 seconds |

Machine translation accounted for approximately 84% of the combined processing time in these subsequent trials.

### 9.5 Initial Inference Observation

The first Chinese translation required approximately 14.35 seconds, substantially longer than later Chinese translations.

The translation component accounted for approximately 13.15 seconds of this first measurement.

This observation is consistent with a possible initial inference or runtime warm-up effect.

However, the exact cause was not isolated experimentally.

Because Chinese was processed first in every trial, language-specific effects cannot be separated from execution-order effects.

The initial measurement is retained in the complete benchmark results rather than excluded from the overall averages.

### 9.6 Benchmark Interpretation

The subsequent trials suggest that the tested speech recognition and translation pipeline can produce an individual target-language translation in approximately two seconds under the measured conditions.

This provides preliminary evidence of practical responsiveness for routine visitor interactions.

However, the benchmark does not include:

- Human approval and correction time.
- Visitor interface rendering time.
- Live microphone recording time.
- Network communication overhead.
- Complete bidirectional conversation latency.
- Model loading time within individual inference measurements.

Speech recognition was performed once per trial, and its timing was reused in each language-specific record. Therefore, the 15 translation timing records represent three speech recognition executions and 15 translation executions.

The results should not be interpreted as a verified end-to-end response-time guarantee.

---

## 10. Guard Approval and Correction Testing

### 10.1 Purpose

The Guard Approval and Correction mechanism was introduced to reduce the risk of automatically displaying inaccurate translations.

The mechanism allows a generated translation to be reviewed before it is presented to the visitor.

The intended workflow includes:

1. Capture and transcribe the English instruction.
2. Generate or retrieve the target-language translation.
3. Present the translation for review.
4. Accept or reject the generated translation.
5. Enter a corrected translation when necessary.
6. Confirm approval.
7. Display the approved text.

### 10.2 Representative Local Test

A representative Chinese-language test was conducted using the English instruction:

"Please check in at the front desk and wait for further instructions."

The generated Chinese translation incorrectly used terminology associated with clicking at the front desk.

The translation was rejected through the approval workflow.

A corrected Traditional Chinese instruction was entered:

"請到前台登記，並等待進一步指示。"

The corrected translation was subsequently approved and successfully presented through the Tkinter visitor display.

### 10.3 DGX Spark Backend Test

The Guard-to-Visitor backend was also tested on DGX Spark.

The representative workflow successfully completed:

- Audio transcription.
- Target-language translation.
- Translation rejection.
- Manual correction.
- Final approval.
- Backend completion confirmation.

The backend displayed a successful completion message.

The Tkinter graphical interface was not verified on DGX Spark because the required graphical environment was unavailable.

The local graphical interface and DGX Spark backend are therefore treated as separate functional evidence.

### 10.4 Approval Mechanism Limitations

The successful test demonstrates that the system can accept, reject, and replace generated translations.

However, it does not establish that an English-speaking guard can independently identify errors in an unfamiliar target language.

The representative correction was possible because the tester understood Chinese.

For languages unfamiliar to the guard, additional safeguards are necessary, including validated standard translations, back-translation assistance, qualified human support, and escalation procedures.

Human approval should not be treated as equivalent to linguistic validation.

---

## 11. Standard Translation Library

### 11.1 Development

A standard translation library was introduced to support frequently repeated guard station instructions.

The initial library contains:

5 standard English instructions × 5 target languages = 25 candidate translations.

The library is designed to reduce dependence on unrestricted machine translation for common and potentially sensitive instructions.

### 11.2 Approval Controls

Each candidate translation is associated with an explicit approval status.

The lookup mechanism returns a stored translation only when its approval status has been enabled.

If no approved translation is available, the system falls back to the machine translation component.

### 11.3 Current Validation Status

| Library Metric | Status |
|---|---:|
| Candidate English Instructions | 5 |
| Target Languages | 5 |
| Candidate Translations | 25 |
| Formally Approved Translations | 0 |
| Pending Approval | 25 |

All candidate translations remain unapproved pending qualified human validation.

The library is a proposed risk mitigation mechanism rather than an already validated translation resource.

### 11.4 Recommended Future Use

Before operational deployment, standard translations should be reviewed by qualified language reviewers and relevant security personnel.

Approved translations should be version-controlled, periodically reviewed, and protected against unauthorized modification.

Safety-critical instructions should preferentially use verified standard translations rather than unrestricted model-generated output.

---

## 12. Sponsor Value and Operational Readiness

### 12.1 Potential Sponsor Value

The Guard Station Translator is intended to support communication between security personnel and international visitors.

The prototype demonstrates potential value in several areas.

| Value Area | Potential Benefit |
|---|---|
| Multilingual Accessibility | Supports communication across multiple languages |
| Visitor Experience | Reduces communication barriers during routine interactions |
| Operational Efficiency | May reduce time spent resolving basic language difficulties |
| Consistency | Supports standardized frequently used instructions |
| Human Oversight | Enables rejection and correction before display |
| Governance | Supports controlled approval of standard translations |
| Scalability | Provides a modular architecture for additional language support |

These benefits represent anticipated sponsor value based on prototype capabilities.

Actual improvements in visitor satisfaction, guard productivity, operational efficiency, and safety have not yet been measured through a formal sponsor acceptance study.

### 12.2 Operational Readiness Assessment

| Capability | Current Status |
|---|---|
| Five-language translation generation | Functionally verified |
| Human evaluation for three languages | Completed with reviewer limitations |
| Russian and Arabic AI-assisted evaluation | Completed |
| Translation refinement experiments | Generation completed; quality approval pending |
| DGX Spark backend execution | Verified on CPU |
| Processing time benchmark | Completed under limited test conditions |
| Guard approval and correction | Representative workflow verified |
| Local visitor display | Representative workflow verified |
| DGX Spark graphical interface | Not verified |
| Standard translation library | Implemented; candidate approval pending |
| Live microphone workflow | Further verification required |
| Complete bidirectional integration | Further integration evidence required |
| Sponsor acceptance testing | Pending |
| Unsupervised operational deployment | Not established |

### 12.3 Recommended Deployment Position

The current system should be classified as a controlled prototype.

It is appropriate for academic demonstration, stakeholder discussion, and continued testing.

It should not be relied upon as the sole communication mechanism for safety-critical instructions or access authorization decisions.

---

## 13. Limitations

### 13.1 Limited Test Dataset

The baseline dataset contains ten predefined guard station instructions per target language.

These instructions represent selected operational scenarios but do not cover all possible visitor interactions, accents, dialects, background noise conditions, or unexpected conversational inputs.

### 13.2 Limited Human Evaluation

Human evaluation was completed for three of the five target languages.

Each language was evaluated by a single reviewer.

Reviewer qualifications and English proficiency were not fully documented.

The Chinese evaluation also involved a project team member, limiting evaluator independence.

No formal inter-rater reliability study was conducted.

### 13.3 AI-Assisted Evaluation Limitations

Russian and Arabic were evaluated through AI-assisted methods rather than qualified human review.

AI scores and suggested corrections may contain errors.

The results should be considered preliminary evidence requiring further validation.

### 13.4 Translation Refinement Limitations

Although both instruction refinement rounds successfully generated translations, the resulting versions have not undergone complete comparative human evaluation.

No statistically or linguistically verified improvement in translation accuracy is claimed.

### 13.5 Processing Time Limitations

The processing time benchmark used a single prerecorded English instruction, three trials, and CPU execution.

The benchmark did not evaluate realistic background noise, concurrent users, longer conversations, GPU acceleration, or complete interaction latency.

### 13.6 Speech Recognition Limitations

Representative speech recognition functionality was demonstrated successfully.

However, no comprehensive word error rate evaluation was conducted across diverse speakers, accents, speaking speeds, or acoustic environments.

### 13.7 Human Oversight Limitations

A guard may not understand the generated target-language text.

Consequently, manual approval alone cannot guarantee translation accuracy.

Additional language verification and escalation controls remain necessary.

### 13.8 Operational and Governance Limitations

The system has not completed formal production security testing, comprehensive privacy assessment, operational acceptance testing, or deployment certification.

Future testing should address consent, data retention, access control, sensitive information handling, and system failure procedures.

---

## 14. Recommendations and Future Development

### 14.1 Priority 1 — Complete Bidirectional Integration

Integrate the Guard-to-Visitor and Visitor-to-Guard components into a unified interaction workflow.

Conduct representative end-to-end testing covering both communication directions and the approval and correction mechanism.

### 14.2 Priority 2 — Validate Standard Translations

Obtain qualified human review of the 25 candidate standard translations.

Prioritize instructions involving identity verification, access control, restricted areas, visitor registration, and emergency communication.

Only enable translations that have received documented approval.

### 14.3 Priority 3 — Improve Domain-Specific Terminology

Develop a controlled multilingual glossary for common security and visitor management terminology.

Priority terms include:

- Check-in.
- Reception desk.
- Photo identification.
- Visitor log.
- Access badge.
- Authorized personnel.
- Restricted area.
- Security desk.

### 14.4 Priority 4 — Strengthen Human Oversight

Provide additional assistance to guards who do not understand the target language.

Potential improvements include back-translation displays, approved phrase selection, uncertainty indicators, and escalation to qualified language support.

### 14.5 Priority 5 — Expand Performance Testing

Conduct additional benchmarks using:

- Multiple English speakers.
- Different accents and speaking speeds.
- Background noise.
- Short and long instructions.
- Randomized target-language execution order.
- CPU and GPU execution where available.
- Complete end-to-end interaction timing.

### 14.6 Priority 6 — Conduct Sponsor Acceptance Testing

Invite representative security personnel and stakeholders to evaluate the integrated prototype.

Collect evidence concerning:

- Ease of use.
- Translation clarity.
- Interaction completion time.
- Guard confidence.
- Visitor comprehension.
- Error recovery.
- Operational suitability.

Use the results to determine whether the system meets sponsor expectations and identify further development requirements.

---

## 15. Final Conclusion

The consolidated testing results demonstrate that the Guard Station Translator has achieved meaningful prototype-level technical progress.

The Guard-to-Visitor component successfully generated all 50 baseline translations across five target languages. Two additional instruction refinement rounds produced 60 further translation generation records without recorded generation errors.

Human evaluation of Chinese, Spanish, and French produced a combined average quality score of 4.43/5.

AI-assisted cross-validation and back-translation identified significant weaknesses in Russian and Arabic, particularly in security-related terminology and context-dependent instructions.

The DGX Spark processing time benchmark demonstrated subsequent-trial processing times of approximately two seconds per target language under the tested CPU conditions.

Representative testing also verified the functional ability to reject, correct, approve, and display a translation locally, as well as complete the approval workflow within the DGX Spark backend.

Together, these results support the technical feasibility of an AI-assisted multilingual guard station communication system.

However, translation generation success must be distinguished from linguistic accuracy, and prototype functionality must be distinguished from operational readiness.

The system requires additional qualified language validation, verified standard translations, complete bidirectional integration, broader performance testing, and sponsor acceptance testing before operational deployment.

The current prototype provides a foundation for the final Capstone demonstration and future development of a more reliable, governed, and accessible multilingual communication system.

---

## Appendix A — Consolidated Testing Evidence Inventory

| Evidence File | Purpose |
|---|---|
| guard_translation_test_cases.csv | Original baseline English test instructions |
| translation_accuracy_results.csv | 50 baseline multilingual translation records |
| translation_quality_evaluation_AI_preliminary.csv | Preliminary AI-assisted quality evaluation |
| week7_language_summary.csv | Preliminary language-level evaluation summary |
| week7_priority_review.csv | Cases requiring priority review |
| Chinese_Human_Validation_Results.csv | Chinese human evaluation |
| Spanish_Human_Validation_Results.csv | Spanish human evaluation |
| French_Human_Validation_Results.csv | French human evaluation |
| Russian_Arabic_AI_Cross_Validation.csv | Russian and Arabic cross-model evaluation |
| translation_improvement_results.csv | First refinement round |
| translation_improvement_round2_results.csv | Second refinement round |
| week7_three_version_comparison.csv | Baseline and refinement comparison |
| Week7_Evidence_Test_Report.md | Original Week 7 testing report |
| processing_time_results.csv | DGX Spark processing time benchmark |
| benchmark_processing_time.py | Processing time benchmark implementation |
| approved_translations.py | Standard translation library and approval controls |
| guard_pipeline.py | Local Guard-to-Visitor pipeline |
| guard_pipeline_dgx_test.py | DGX Spark backend testing implementation |

---

## Appendix B — Key Performance Indicators for Final Presentation

| KPI | Result |
|---|---|
| Supported Target Languages | 5 |
| Baseline Test Scenarios | 10 |
| Baseline Translation Generation Records | 50 |
| Baseline Generation Success Rate | 100% |
| Human Evaluation Coverage | 30/50 (60%) |
| AI-Assisted Evaluation Coverage | 20/50 (40%) |
| Combined Quality Evaluation Coverage | 50/50 (100%) |
| Human Evaluation Mean Quality Score | 4.43/5 |
| Human Evaluations Scoring ≥ 3 | 96.7% |
| Human Evaluations Scoring ≥ 4 | 86.7% |
| Russian Gemini Mean Score | 2.90/5 |
| Arabic Gemini Mean Score | 3.10/5 |
| Cross-Model Exact Score Agreement | 60% |
| Cross-Model Agreement Within One Point | 100% |
| Additional Refinement Generation Records | 60 |
| Total Baseline and Refinement Generation Records | 110 |
| Recorded Generation Errors | 0 |
| DGX Spark Translation Timing Records | 15 |
| Subsequent-Trial Mean Processing Time | Approximately 2.03 seconds |
| Standard Translation Candidates | 25 |
| Formally Approved Standard Translations | 0 |
| Representative Guard Approval and Correction | Successfully Demonstrated |
| Current System Classification | Controlled Prototype |

---

**End of Report**
