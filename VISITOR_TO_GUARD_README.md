# Visitor-to-Guard component — Satwika Kancharana

**Contributor / module owner:** Satwika Kancharana (Visitor-to-Guard).  
**Naming convention:** Python modules use `visitor_to_guard_...` / `visitor_batch_evaluate.py`, mirroring the team's `guard_to_visitor_...` Python modules. The work is separate from the Guard-to-Visitor component.

This branch provides the visitor-side half of the NYU Guard Station Translator, designed to be integrated with the teammate's Guard-to-Visitor backend.

## Capabilities

- Record/upload visitor speech in Arabic (`ar`), Mandarin (`zh`), English (`en`), French (`fr`), Russian (`ru`), or Spanish (`es`).
- Auto-detect spoken language using Faster Whisper `small`, transcribe, translate to guard-facing English using M2M100 `facebook/m2m100_418M`.
- Pass English speech through without machine translation.
- Handle **typed** visitor messages using a manually selected source language.
- Report transcription, translation, detected language, and elapsed time.
- Store pilot evidence through a resumable evaluator. No visitor recordings or private evaluation CSVs are committed.

## Files

| File | Purpose |
| --- | --- |
| `visitor_to_guard.py` | Reusable speech recognition and translation backend |
| `visitor_to_guard_gradio.py` | Standalone Gradio visitor component (audio + text) |
| `visitor_batch_evaluate.py` | Local resumable evaluation-CSV runner |
| `visitor_to_guard_demo.ipynb` | Google Colab notebook |
| `Visitor_to_Guard_Pilot_Report.md` | Testing evidence and limitations |
| `visitor_to_guard_requirements.txt` | Dependencies |

## Install

```bash
python -m pip install -r visitor_to_guard_requirements.txt
```

GPU environments may require matching NVIDIA CUDA/cuDNN and CTranslate2 libraries. The Colab prototype used a Tesla T4; CPU operation is supported, usually more slowly.

## Run with an existing audio file

```bash
python visitor_to_guard.py path/to/es_01.m4a --device auto
```

## Launch the standalone Gradio component

```bash
python visitor_to_guard_gradio.py
```

Select **Speak / Upload** to auto-detect visitor language from a recording, or **Type** to manually choose the source language and translate a typed visitor message. The initial model download/loading may take time.

The Colab UI's backend callback has been validated on Spanish audio, but **the newly committed standalone Gradio module has not yet undergone a full browser acceptance test**. Do not interpret the demo as two isolated security-controlled displays or as the completed end-to-end application.

## Evaluate locally

```bash
python visitor_batch_evaluate.py \
  --evaluation-csv /path/to/visitor_guard_evaluation.csv \
  --audio-root /path/to/audio_recordings \
  --device auto
```

Use filenames such as `es/es_01.m4a`. The evaluator skips completed IDs and never automatically assigns language/translation accuracy scores.

## Testing status

As of December 4, 2026, **8 visitor recordings** were processed across the six supported languages, out of **90 planned cases**. Language identification matched the intended language in those eight smoke tests. These results are preliminary, with no independent fluent-speaker or complete conversation validation. See `Visitor_to_Guard_Pilot_Report.md` for observed outputs and limitations.

## Integration priorities

1. Combine this module with the teammate's Guard-to-Visitor backend into one session-based Gradio app.
2. Remember selected/detected visitor language; accept text or voice from both people.
3. Allow each party to correct their own source-language message, then translate automatically; **no mandatory foreign-translation approval**.
4. Maintain a continuous conversation history and ask **“Did you get your answer?”** at session end.
5. Validate full exchanges across six languages, clearly distinguish synthetic/human recordings, and report unrun test cases.

Never commit sensitive recordings, credentials, or private evaluation data.
