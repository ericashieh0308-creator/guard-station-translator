# Visitor-to-Guard Module — Satwika Kancharana — Prototype and Pilot Evidence

**Contributor:** Satwika Kancharana (Visitor-to-Guard).

**Project:** Multilingual Guard Station Communication Assistant (NYU SPS Capstone)  
**Component:** Visitor → Guard; integration with Guard → Visitor still pending  
**Last updated:** December 4, 2026  
**Environment:** Google Colab, Tesla T4; Faster Whisper small; M2M100 418M

## What works in the Colab prototype

1. Visitor-recording transcription and automatic language identification using Faster Whisper small.
2. Translation into guard-facing English using M2M100, with English passthrough.
3. Processing-time measurement and CSV persistence.
4. A Gradio Visitor-to-Guard component with audio input and English output was launched in Colab. Its processing callback was successfully exercised with a saved Spanish audio file. **Browser microphone/upload controls were not yet functionally verified.**
5. Text-based Visitor-to-Guard input is supplied as a separate repository Gradio module (`visitor_to_guard_gradio.py`) for team integration; **this standalone file has not yet been executed end to end in the repository environment.**

The reusable Python module, batch evaluator and notebook are on this PR branch. This branch does not modify the teammate's Guard-to-Visitor implementation. The unified, continuous two-direction conversation remains a team integration task.

## Planned versus completed testing

- **Planned:** 90 cases = 15 scenarios × 6 languages.
- **Recorded/processed in the current pilot:** 8 audio cases, across all six languages.
- **Not yet run:** 82 planned cases.
- **Full bidirectional conversation tests:** Not yet completed.
- These eight recordings are an **initial component smoke test**, not an estimate of overall accuracy. Sources (synthetic versus human) must be verified and tagged individually before making human-speech accuracy claims.
- Script-based reference text has not been independently confirmed against every audio clip. No validated six-language WER, CER, intent-accuracy, noise-robustness, or end-to-end success rate is claimed.

### Observed pilot outputs

| Case | Detected | Visitor/source transcription (observed) | Guard-facing English (observed) |
| --- | --- | --- | --- |
| es_01 | es | ¿Dónde se lleva a cabo el evento? | Where does the event take place? |
| es_03 | es | Estoy aquí para visitar a un estudiante. ¿Dónde debo registrarme? | I am here to visit a student. where should I register? |
| es_08 | es | ¿Hay un baño en este piso? | Is there a bathroom on this floor? |
| en_01 | en | Where's the event taking place? | Where's the event taking place? |
| fr_01 | fr | où se déroule l'événement | Where the event takes place |
| ru_01 | ru | Где проходит мероприятие? | Where is the event? |
| zh_01 | zh | 请问活动在哪里举行? | Where does the event take place? |
| ar_01 | ar | أين يقام الحدث؟ | Where is the event? |

**Observed language detection:** 8/8 matched the intended recording language in this limited set. Translation wording is sometimes incomplete or paraphrased (notably the French sentence fragment). These observations are not independently validated translation-quality scores.

An additional direct invocation of the Colab Gradio callback with `es_01.m4a` returned the correct Spanish transcription and English meaning in **1.11 seconds**, excluding model load. This is a single warmed-up observation, not a benchmark or browser UI acceptance test.

## Implementation and integration contract

- `visitor_to_guard.py`: `VisitorToGuard(device="auto").process(audio_path)` returns `detected_language`, `language_probability`, `transcription`, `english_translation`, and component/total times.
- `VisitorToGuard.translate_to_english(text, language)` handles typed text with an explicit language code.
- `visitor_to_guard_gradio.py`: standalone audio and typed-input UI; do not treat as the integrated two-screen product.
- `visitor_batch_evaluate.py`: fills pending evaluation rows using recordings kept privately outside GitHub.

## Agreed final product scope and professor feedback

- Finish **one integrated Visitor → Guard → Visitor exchange** before completing the 90-case matrix.
- Visitor can choose a language manually or use automatic detection; remember it for the session.
- Both visitor and guard may speak or type and revise **their own source-language text**.
- Automatically translate guard responses into the visitor language without a mandatory foreign-translation approval step.
- Support multi-turn conversation history and a closing **“Did you get your answer?” Yes/No** question.
- A single normal, complete exchange is the minimum live demo if time is limited. Show the user journey.
- Distinguish synthetic and human recordings in subsequent evidence. Field feedback from guards is optional and requires access/consent arrangements.
- Do not confuse a component Gradio demo with a tested end-to-end system.

## Risks and limitations

Translation may distort context-specific directives (check-in, directions, access), and Whisper may transcribe silence/noise inaccurately. The future integrated demo needs input revision, error handling, session isolation, and clearly labeled machine-generated translations. Recordings, potentially sensitive transcript data, and local evaluation CSVs remain outside public source control.

## Next steps (in priority order)

1. Merge/reconcile this PR with the teammate's Guard-to-Visitor components and implement one session-based Gradio conversation flow.
2. Demonstrate a complete visitor question, English guard response, automatic visitor-language translation, and end-of-conversation feedback.
3. Execute feasible integrated cases across the six languages; log successes, failures, latency, and synthetic/human origin. Explicitly document the unrun cases.
4. Prepare the journey map and demo script; perform optional guard-station field testing only if permission and time permit.

**Evidence source:** Local Colab runs and private `visitor_guard_evaluation.csv`; repository contains code and high-level nonsensitive observations only.
