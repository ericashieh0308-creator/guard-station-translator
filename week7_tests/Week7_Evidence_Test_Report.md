
# Week 7 Evidence Test Report
## Multilingual Guard Station Translator — Guard-to-Visitor Workflow

**Project:** Multilingual Guard Station Communication Assistant  
**Reporting Period:** Week 7  
**Component:** Guard-to-Visitor Translation Pipeline  
**Technologies:** Python, Whisper, M2M100, PyTorch, Tkinter  
**Evaluation Status:** Preliminary — Human Validation Pending

---

## 1. Executive Summary

During Week 7, the Guard-to-Visitor workflow was evaluated for multilingual translation generation, translation quality, and potential improvements through English instruction rewording.

The evaluation covered five target languages: Chinese, Spanish, French, Russian, and Arabic.

A total of 110 translation-generation records were produced across three testing phases:

- Baseline translation testing: 50 records
- Translation improvement Round 1: 30 records
- Translation improvement Round 2: 30 records

All 110 translation-generation attempts completed without reported generation errors.

However, successful generation does not demonstrate semantic accuracy, safety, or readiness for real-world deployment.

The tests identified multiple translation issues involving visitor registration, elevator directions, access badges, and security-related terminology.

---

## 2. Testing Objectives

The objectives of Week 7 were to:

1. Verify translation generation across five target languages.
2. Identify semantic and terminology errors in common guard-station instructions.
3. Conduct a preliminary AI-assisted translation quality evaluation.
4. Prioritize translations requiring further review.
5. Compare original instructions with two alternative English phrasings.
6. Document observed improvements and remaining limitations.

---

## 3. Test Environment

The tests were conducted locally in PyCharm using Python and the Hugging Face M2M100 translation model.

**Model:** facebook/m2m100_418M

**Source Language:** English

**Target Languages:**

- Chinese (zh)
- Spanish (es)
- French (fr)
- Russian (ru)
- Arabic (ar)

The translation experiments evaluated the text-to-text translation component.

They did not independently measure Whisper speech recognition accuracy, end-to-end audio latency, or the accuracy of the Visitor-to-Guard workflow.

---

## 4. Baseline Translation Generation Test

Ten English guard-station instructions were translated into five languages.

**Test coverage:** 10 instructions × 5 languages = 50 records.

The instructions covered:

- Visitor check-in
- Identity verification
- Visitor registration
- Directions
- Waiting instructions
- Access control
- Appointment confirmation
- Restricted areas
- Emergency instructions
- Delivery instructions

### Results

| Metric | Result |
|---|---|
| Total generation attempts | 50 |
| Successfully generated | 50 |
| Reported generation errors | 0 |
| Generation success rate | 100% |

**Evidence:**

- `guard_translation_test_cases.csv`
- `translation_accuracy_results.csv`
- PyCharm execution screenshot

Although all translations were generated, several contained inaccurate or unnatural wording.

For example, "Please check in at the front desk" was translated into Chinese as "请点击前台。", incorrectly interpreting "check in" as clicking.

---

## 5. AI-Assisted Preliminary Quality Evaluation

The 50 baseline translations were subjected to a preliminary AI-assisted quality review using a five-point scoring rubric.

### Scoring Rubric

| Score | Interpretation |
|---|---|
| 5 | Accurate, clear, and natural |
| 4 | Meaning preserved with minor wording issues |
| 3 | Generally understandable but requires improvement |
| 2 | Significant semantic or terminology error |
| 1 | Incorrect or difficult to understand |

### Preliminary Results

| Language | Average Score | Low-Score Cases (1–2) |
|---|---:|---:|
| Chinese | 2.9 / 5 | 6 |
| Spanish | 3.6 / 5 | 2 |
| French | 3.6 / 5 | 2 |
| Russian | 3.4 / 5 | 4 |
| Arabic | 3.5 / 5 | 3 |
| **Total** | | **17** |

Seventeen of the 50 translations were flagged for priority review, representing 34% of the evaluated records.

Chinese had the lowest preliminary average score and the highest number of low-scoring cases.

These results are AI-generated preliminary judgments, not independently verified human accuracy measurements.

### Evidence

- `translation_quality_evaluation_AI_preliminary.csv`
- `week7_language_summary.csv`
- `week7_priority_review.csv`

---

## 6. Translation Improvement Experiment — Round 1

Three problematic English instructions were selected for rewording.

| Test ID | Original Instruction | Round 1 Rewording |
|---|---|---|
| G-IMP-01 | Please check in at the front desk. | Please register your arrival at the reception desk. |
| G-IMP-02 | Take the elevator to the fifth floor. | Please ride the elevator to floor five. |
| G-IMP-03 | You need an access badge to enter this area. | You must show your building entry identification card to enter this area. |

Each original and reworded instruction was translated into five languages.

**Total:** 3 scenarios × 2 versions × 5 languages = 30 records.

### Results

- Generated: 30
- Errors: 0
- Generation success rate: 100%

### Observations

**G-IMP-01 — Visitor Check-in**

Rewording improved the representation of visitor registration in several languages, although some unnatural wording remained.

**G-IMP-02 — Elevator Directions**

The Chinese rewording improved the meaning of taking the elevator.

However, the Spanish and French outputs introduced wording associated with driving or operating an elevator rather than riding it.

**G-IMP-03 — Access Badge**

Some translations became more understandable, but the revised English instruction introduced a potential distinction between an access badge and a general identification card.

Therefore, the Round 1 access-control rewording cannot be accepted as an equivalent instruction without further review.

**Evidence:** `translation_improvement_results.csv`

---

## 7. Translation Improvement Experiment — Round 2

A second round of English rewording was developed to address problems observed in Round 1.

| Test ID | Round 2 Rewording |
|---|---|
| G-IMP-01 | Please register at the reception desk. |
| G-IMP-02 | Please use the elevator to go to the fifth floor. |
| G-IMP-03 | Please present your access badge before entering this area. |

The same five target languages were tested.

**Total:** 30 translation-generation records.

### Results

- Generated: 30
- Errors: 0
- Generation success rate: 100%

### Observations

**G-IMP-01 — Visitor Check-in**

The revised translations generally communicated registration more clearly than the baseline.

However, some language-specific wording and grammatical issues remained.

**G-IMP-02 — Elevator Directions**

Round 2 produced the strongest observed improvement.

For example:

- Baseline Chinese: 把电梯带到五楼。
- Round 2 Chinese: 请使用电梯前往五楼。

The Round 2 Spanish and French outputs also avoided the problematic driving-related wording observed in Round 1.

**G-IMP-03 — Access Badge**

Translation problems persisted.

For example, the Chinese output used "访问标志" instead of a clear equivalent for a physical access badge.

The Spanish and French outputs also retained terminology that may not accurately communicate the security requirement.

Therefore, this instruction remains unresolved.

**Evidence:** `translation_improvement_round2_results.csv`

---

## 8. Three-Version Comparison

A Python script was developed to combine the original translations, Round 1 outputs, and Round 2 outputs into a structured comparison.

### Results

| Metric | Result |
|---|---:|
| Round 1 records | 30 |
| Round 2 records | 30 |
| Three-version comparison cases | 15 |
| Cases pending human review | 15 |

The comparison script verified that both experimental rounds used consistent baseline English instructions and baseline translation outputs.

### Preliminary Findings

| Scenario | Preliminary Finding |
|---|---|
| Visitor check-in | Rewording improved the intended registration meaning |
| Elevator directions | Round 2 provided the clearest overall improvement |
| Access badge | Terminology problems remained unresolved |

No version has yet been formally approved for deployment based solely on these preliminary results.

**Evidence:**

- `compare_translation_rounds.py`
- `week7_three_version_comparison.csv`
- `Week7_Translation_Improvement_Comparison.csv`

---

## 9. Key Risks and Limitations

### 9.1 Translation Generation vs. Accuracy

The 100% generation success rate indicates that the translation model produced outputs without reported execution errors.

It does not mean that the translations were 100% correct.

### 9.2 Preliminary AI Evaluation

The quality scores were generated through AI-assisted review.

They require independent human verification, particularly for Russian and Arabic and for instructions with security implications.

### 9.3 Security-Sensitive Terminology

Incorrect translations of access badges, authorization requirements, or restricted-area instructions could cause visitors to misunderstand security procedures.

These translations must be reviewed before operational use.

### 9.4 Rewording Trade-Offs

English rewording can improve some target languages while reducing accuracy in others.

Therefore, improvements must be evaluated across all supported languages rather than judged using one language alone.

### 9.5 Limited Test Coverage

The current tests use a fixed set of English instructions.

Additional testing is needed for natural speech, accents, background noise, longer instructions, ambiguous wording, and real-world interactions.

---

## 10. Evidence Inventory

The following files document the Week 7 work:

### Baseline Testing

- `guard_translation_test_cases.csv`
- `run_translation_accuracy_tests.py`
- `translation_accuracy_results.csv`

### Quality Evaluation

- `translation_quality_evaluation.csv`
- `prepare_quality_evaluation.py`
- `translation_quality_evaluation_complete.csv`
- `translation_quality_evaluation_AI_preliminary.csv`
- `analyze_translation_quality.py`
- `week7_language_summary.csv`
- `week7_priority_review.csv`

### Translation Improvement Experiments

- `test_translation_improvements.py`
- `translation_improvement_results.csv`
- `test_translation_improvements_round2.py`
- `translation_improvement_round2_results.csv`

### Comparison

- `compare_translation_rounds.py`
- `week7_three_version_comparison.csv`
- `Week7_Translation_Improvement_Comparison.csv`

### Execution Screenshots

- `G-ACC-EVAL-02_Quality_Evaluation_Preparation.png`
- `G-ACC-ANALYSIS-01_Language_Quality_Summary.png`
- `G-ACC-ANALYSIS-02_Priority_Review_Cases.png`
- `G-IMP-BATCH-01_Execution_Result.png`
- `G-IMP-R2-BATCH-01_Execution_Result.png`
- `G-IMP-COMPARE-01_Three_Version_Comparison.png`

Screenshot filenames represent the planned evidence inventory. Their existence and storage locations must be confirmed separately.

---

## 11. Recommendations

Based on the preliminary findings:

1. Prioritize human review of the 17 low-scoring baseline translations.
2. Consider Round 2 rewording for visitor check-in and elevator directions, subject to verification.
3. Do not adopt the access-badge rewordings without further terminology validation.
4. Develop a verified multilingual glossary for recurring guard-station instructions.
5. Retest selected translations after implementing controlled improvements.
6. Preserve the guard approval and manual correction process before displaying translated instructions to visitors.
7. Maintain separate records of translation generation, translation quality, and human approval.

---

## 12. Next Steps

The next development phase should focus on:

- Human review of priority translations
- Validation of security-related terminology
- Controlled integration of approved English instruction templates
- End-to-end testing of the Guard-to-Visitor workflow
- Continued coordination with the Visitor-to-Guard component
- Preparation for the final Capstone demonstration

---

## 13. Conclusion

Week 7 demonstrated that the M2M100 translation component could generate outputs across five target languages without reported generation failures in the tested scenarios.

The evaluation also identified meaningful limitations in semantic accuracy and security-related terminology.

Two rounds of English instruction rewording showed that carefully selected wording can improve translation quality, particularly for elevator directions.

However, improvements were not uniform across languages, and access-control terminology remained problematic.

The current findings support continued development and controlled testing, but they do not establish production readiness.

**Overall Status: Translation generation verified for the tested inputs; translation quality and operational safety require further human validation.**
