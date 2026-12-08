# NYU Guard Station Translator

The unified app provides two panels of one kiosk conversation. The Guard
Station displays English. The Visitor Station displays each turn in its
recorded visitor language, including Arabic right-to-left text. Both accept
typed text, browser microphone recordings, and uploaded audio.

## Install and run

Use the repository's Python environment, FFmpeg on PATH, and a PyTorch build
appropriate for your OS and device. Gradio 6.13.0 is inherited from the guard
interface requirements. The combined requirements reuse both backend manifests.

The visitor requirements pin **PyAV 18.0.0**. Faster Whisper 1.2.1 calls
`av.open(..., metadata_errors="ignore")` during audio decoding. PyAV 19 removed
that argument, so PyAV 19.0.2 can fail before transcription even when the model
has loaded. PyAV 18.0.0 retains the argument and provides Python 3.12 wheels
for Windows x86-64 and Linux ARM64 (manylinux, glibc 2.28 or newer).

Native validation used Faster Whisper **1.2.1**, CTranslate2 **4.9.2**,
Transformers **4.57.6**, PyAV **18.0.0**, and Gradio **6.13.0**.
DGX Spark used **PyTorch 2.15.0+cpu** on Linux ARM64. This is an environment
reference. Install the appropriate PyTorch build for the target platform
before installing the unified requirements.

From the repository root on Windows PowerShell with an existing `.venv`:

```powershell
ffmpeg -version
.\.venv\Scripts\python.exe -m pip install -r unified_gradio_requirements.txt
.\.venv\Scripts\python.exe unified_gradio.py --device cpu
```

From the repository root on DGX Spark with the approved ARM64 Python
environment active:

```bash
ffmpeg -version
python -m pip install -r unified_gradio_requirements.txt
python unified_gradio.py --device cpu
```

Open `http://127.0.0.1:7860`. For an approved remote DGX session, forward the
loopback port from your workstation:

```sh
ssh -N -L 7860:127.0.0.1:7860 YOUR_NYU_USER@YOUR_DGX_HOST
```

The app binds to loopback with `share=False`. Use `--port` if the default port
is occupied. Microphone capture requires browser permission and a secure
context such as localhost or HTTPS. CPU is the validation baseline. The
`auto` and `cuda` options require compatible PyTorch and CTranslate2 stacks
for GPU operation. Model weights must be available from approved download
sources or verified local caches.

### Repair a Visitor audio decoding failure

If the Visitor Station reports “Could not read this recording” and a local
traceback reports an unexpected `metadata_errors` argument, stop the app and
run these commands from the repository root in Windows PowerShell. Use the
same virtual environment that launches the app:

```powershell
.\.venv\Scripts\python.exe -m pip install --only-binary=av -r unified_gradio_requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -c "import av; print(av.__version__)"
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -p "test_visitor_audio_decoding.py" -v
.\.venv\Scripts\python.exe unified_gradio.py --device cpu
```

The version check should print `18.0.0`. The targeted test decodes and
resamples a generated WAV using Faster Whisper's real PyAV decoder, without
loading model weights. If the test passes and microphone transcription still
fails, try a fresh recording or WAV upload and inspect the local traceback
before changing dependencies again. On DGX Spark, use the same requirements,
`pip check`, and targeted test with the approved ARM64 environment active.

## Use the station

1. Keep Chinese for the planned demonstration, choose a different supported
   language, or choose Auto.
2. Type directly into the appropriate panel or record/upload audio and choose
   **Transcribe Audio**. Review and edit the draft as needed.
3. Choose **Send to Visitor** or **Send to Guard**. Translation runs on the
   submitted draft and both panels update from the same history. Drafts remain
   editable after Send. Use **Clear Draft** to remove the text, audio reference,
   and status for that speaker while retaining sent turns.
4. The visitor can answer the localized **Did you get your answer?** question
   after a successful turn. **Yes** completes the conversation and further
   sends require reset. **No** allows the conversation to continue, and the
   prompt returns after the next successful turn. Feedback indicates whether
   the visitor wants to continue and does not score translation quality.
5. **Reset Session** clears both panels, history, feedback, audio references,
   drafts, and status, then restores Chinese. It invalidates pending requests.

In Auto mode, a guard can prepare a greeting before the language is resolved.
Send waits until the visitor speaks or someone selects a supported language.
Typed visitor text also requires a resolved language. Auto can use the first
supported visitor speech detection at or above the provisional 0.70 threshold.
A low-confidence draft stays editable while the language is chosen manually.
Once resolved, the language persists for subsequent turns. Manual selection
takes precedence. If it conflicts with a transcribed visitor draft, transcribe
again or clear that draft before typing in the new language. Existing turns
retain their original language labels and wording.

## Integration and privacy

`unified_conversation.py` owns the session revision, resolved language,
feedback, canonical turn history, and controller. `unified_gradio.py` binds
those operations to the two panels. The app reuses both backend classes and
uses strict visitor translation for Send. Model instances are initialized on
first use and reused within the app. Inference is serialized, and session
updates use an independent per-browser lock and revision. Language selection,
Clear Draft, and feedback verify the revision captured at submission. Reset
invalidates pending work. A separate snapshot sequence orders browser
responses within the same revision, and draft-clearing markers are carried
forward if a Reset or Clear Draft response arrives out of order. Send shows
progress while requests wait or run. Intentionally repeated text is allowed.

The app keeps conversation history and feedback in memory only. It does not
write chat logs. Gradio manages its own temporary audio copies, checking for
files older than 15 minutes every minute and cleaning its tracked cache on
shutdown. Reset immediately clears input references. Cache cleanup follows the
retention schedule. The controller never deletes caller-owned audio. The local
launcher caps uploads at 20 MB. Use synthetic audio during validation.

The panels share one browser session. A separate visitor device would require
session pairing and access control, including protection for Gradio upload
URLs. Keep both backends on CPU for the first
DGX acceptance run, and measure memory before enabling concurrent models or GPU
operation.

## Verification and next checkpoint

```sh
python -B -m unittest discover -s tests -v
```

For the optional browser regression, use a development environment with
Node.js, Playwright, and Chromium, then run from the repository root:

```sh
node tests/unified_ordering_browser.cjs
```

The browser test starts a loopback app with model doubles. Set `PYTHON_BIN`
if the app environment is not the active `python`, or `CHROMIUM_PATH` to use
an installed Chromium. It delays a control request across Reset and runs the
actual browser snapshot handler with reversed delivery.

The automated suite uses model doubles for inference and a real decoder for
the synthetic WAV regression. For manual acceptance, run a complete
Mandarin Visitor → Guard → Visitor exchange on Windows and DGX Spark CPU.
Exercise live microphone permission and upload, both typed paths, an edited
source draft in each direction, both feedback choices, and reset during an
in-flight request. Then check Auto with short and noisy recordings, Arabic
rendering, and all six languages. Review meaning with fluent speakers.
Functional generation and feedback do not establish translation accuracy.
