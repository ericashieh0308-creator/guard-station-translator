# Guard-to-Visitor Gradio station

This standalone station exercises the guard workflow with a browser microphone,
audio upload, or typed English. The verified backend provides transcription and
translation. The station owns its editable draft, display, timings, and session
history. The teammate's unified application continues to own bidirectional
conversation, visitor language detection, and visitor feedback.

## Install and launch

Use Python 3.11 or newer, FFmpeg on PATH, and a PyTorch build appropriate for
the target platform. The UI requirements include the existing backend
requirements and pin Gradio to **6.13.0**, the version verified for this UI.
Use an existing compatible ML environment if available. The install command
does not request upgrades of packages that already satisfy the requirements.

Whisper Tiny and M2M100 weights are needed on first inference. Provide approved
access to the model download services or verified cached weights. An English
text passthrough check can run without those weights.

### Windows PowerShell

From the repository root, use your existing `.venv`. If it does not exist,
create it first with `py -3.12 -m venv .venv`.

```powershell
ffmpeg -version
.\.venv\Scripts\python.exe -m pip install -r guard_to_visitor_gradio_requirements.txt
.\.venv\Scripts\python.exe guard_to_visitor_gradio.py
```

Open `http://127.0.0.1:7860` in a browser and grant microphone permission when
prompted. For PyCharm, select `.venv\Scripts\python.exe` as the interpreter
and run `guard_to_visitor_gradio.py` from the repository root.

### NYU DGX Spark

From the repository root, activate the NYU-approved Python environment with a
compatible Linux ARM64 PyTorch build. Run:

```bash
ffmpeg -version
python -m pip install -r guard_to_visitor_gradio_requirements.txt
python guard_to_visitor_gradio.py
```

The backend uses `device="auto"`. An explicit CPU baseline can be launched with:

```bash
python -c 'from guard_to_visitor import GuardToVisitor; from guard_to_visitor_gradio import create_app; from guard_to_visitor_gradio_components import CSS; create_app(GuardToVisitor(device="cpu")).launch(server_name="127.0.0.1", server_port=7860, share=False, css=CSS)'
```

For remote access, use approved SSH forwarding from your workstation:

```sh
ssh -N -L 7860:127.0.0.1:7860 YOUR_NYU_USER@YOUR_DGX_HOST
```

Then open `http://127.0.0.1:7860` on your workstation. Replace the SSH user and
host with the values provided by NYU. An approved HTTPS proxy is another option
if it supports Gradio's queue and event-stream requests. Browser microphone
capture requires a secure context (HTTPS or localhost). On a restricted
network, audio upload can test the flow without browser microphone access.
The standalone entry point binds only to loopback with `share=False`.

## Operate the station

1. Select the visitor language. Chinese is the initial and reset default.
   English, Spanish, French, Russian, and Arabic are also available. The selection
   remains in the current page session while sending turns.
2. For voice, record or upload audio and choose **Transcribe Audio**. Edit the
   English draft when needed. For text, type directly in the same draft field.
3. Choose **Translate & Send**. The latest successful translation appears in
   the visitor panel with its language and is appended to history alongside
   the original English. Arabic is rendered right-to-left as Unicode text.
4. **Clear Draft** clears audio, English input, and draft-related status while
   keeping sent turns and the selected language. **Reset Session** clears all
   visible session data and restores Chinese. Requests submitted before the
   clear or reset are invalidated by a session revision.

The processing fields show measured ASR and translation time returned by the
backend, plus the translation method and available device. They omit UI delay
and backend model initialization. An approved exact match or English
passthrough can report a duration that rounds to zero.

## Reuse in the unified application

- `guard_to_visitor_gradio.py` builds the standalone app and configures local launch.
- `guard_to_visitor_gradio_components.py` exposes `build_station(backend)` for use
  inside an existing `gr.Blocks` context. The host can pass its own
  `GuardToVisitor` instance and the exported `CSS` at launch.
- For shared controls and history, the host can instead call
  `StationCallbacks(backend).transcribe(audio_path, session, revision)` and
  `StationCallbacks(backend).translate(final_english, visitor_language, session, revision)`.
  Supply an independent `StationSession` per browser session and pass the
  revision captured at submission. A `None` result means the pending request
  became stale. The escaped visitor and history renderers can be reused independently.
- The unified app can also call the backend directly. Use
  `transcribe_english(audio_path)["transcription"]` for an editable draft and
  `translate_english(final_english, visitor_language)` on Send. Reuse one model
  instance per worker. Keep unified history, automatic or manual language
  selection, feedback, and audio cleanup in the host application.

## Privacy and verification

History is held in Gradio session memory. The station writes no conversation
log. Reset immediately clears the session state and visible fields. Gradio
manages microphone and upload cache copies, checking every 60 seconds for
files older than 900 seconds and cleaning tracked cache files at shutdown.
Clear and Reset drop the audio input reference. They do not immediately
erase cached uploads or delete the original file on the user's computer.
Use synthetic recordings and text for testing.

The automated suite uses model doubles:

```sh
python -B -m unittest discover -s tests -v
```

### Manual acceptance checklist

- Record with the browser microphone, upload a synthetic WAV, and transcribe
  each. Edit the English before sending and confirm the final text is the one
  shown in history.
- Send each demo sentence below dynamically, using both typed and spoken
  inputs across the sequence. Send an additional original sentence.
- Check all six languages, English passthrough, Arabic direction, and a narrow
  viewport. Try markup in a message and confirm that it appears as plain text.
- Send several turns and verify history order, language labels, and independent
  history in a second browser session. Verify Clear Draft, then reset during a
  pending transcription or translation and confirm no old result reappears.
- Try blank text, missing audio, and an unreadable upload. Confirm that errors are
  actionable and any existing draft remains editable.
- Review output meaning with a fluent reviewer. The owner’s prior DGX CPU test
  observed an Arabic omission of the meeting-confirmation clause. Rephrasing
  helped selected Chinese inputs, and accuracy on arbitrary input remains
  uncertain. Live microphone behavior, real-model validation of this UI, and
  integrated bidirectional behavior require their own checks.

Demo inputs:

- “Hello. Welcome to New York University. How can I help you?”
- “Please show me an identification card that has your photo. Please show me your meeting confirmation.”
- “Please go to the front desk and register your name. Then wait for more instructions.”
- “Your meeting is confirmed. Please use the elevator to go to the third floor.”
