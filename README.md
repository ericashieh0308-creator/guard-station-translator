# guard-station-translator
Multilingual AI-powered guard-station communication assistant for the NYU SPS Capstone Project.

## Guard-to-Visitor backend

`GuardToVisitor` runs English speech recognition with OpenAI Whisper Tiny and
translates submitted English with Meta M2M100 418M. Supported target codes are
`en` (English), `zh` (Chinese), `es` (Spanish), `fr` (French), `ru` (Russian),
and `ar` (Arabic). The backend returns Unicode text for the shared interface.

### Install

Use Python 3.11 or newer in a virtual environment. Install the FFmpeg
command-line application separately and verify that `ffmpeg -version` works
from the same shell that runs Python. On Windows, add FFmpeg to PATH. On
Linux, use the system package manager or an approved environment image.

Install a [PyTorch build](https://pytorch.org/get-started/locally/) for the
target OS, architecture, and CPU or CUDA runtime, then install the guard-side
dependencies:

```sh
python -m pip install -r guard_to_visitor_requirements.txt
```

The dependencies are PyTorch, OpenAI Whisper, Transformers, and SentencePiece.
The PyTorch minimum supports the Transformers checkpoint-loading path for
PyTorch weights. Model weights are loaded on first use and need access to
Whisper's download host and Hugging Face, or populated model caches.

Use `device="cpu"` for an explicit CPU run. `device="auto"` selects CUDA when
PyTorch reports it available. `device="cuda"` validates CUDA immediately.
DGX Spark requires a compatible Linux ARM64 PyTorch/CUDA build or NVIDIA image.
The repository's historical DGX benchmark used CPU. Phase 1 has no verified
real-model GPU result on DGX Spark.

### Call from the shared Gradio application

Reuse one backend per worker. Pass a filepath from Gradio's audio input
(`type="filepath"`) to transcription. Present the returned draft in an editable
source textbox, then pass its final value and the session's language code to
translation when the guard sends the message. Typed input goes directly to
translation. The backend returns the translated text on that call.

```python
from guard_to_visitor import GuardBackendError, GuardToVisitor

guard_backend = GuardToVisitor(device="auto")

def voice_draft(audio_path):
    return guard_backend.transcribe_english(audio_path)["transcription"]

def send_guard_text(final_english, visitor_language):
    return guard_backend.translate_english(final_english, visitor_language)

# In the UI's event handler:
try:
    turn = send_guard_text("Your appointment has been confirmed.", "zh")
except GuardBackendError as error:
    # Show error.message and keep the source draft available for retry.
    # Use error.code to choose a UI recovery action.
    pass
else:
    # Append the successful turn to the current session's history.
    visitor_text = turn["translated_text"]
```

Transcription returns `transcription`, `source_language`, `asr_seconds`,
and `device`. Translation returns `source_text`, `translated_text`,
`source_language`, `target_language`, `method`, `translation_seconds`, and
`device`. The method is `passthrough`, `approved_phrase`, or `model`.
Passthrough and approved exact matches report `device=None`. Timings are
monotonic and exclude model initialization, audio decoding, lock wait, and
source editing. CUDA timing synchronizes the device. Model instances are
reused within a worker, with inference serialized for concurrent callbacks.

Handle `GuardBackendError.code` and display `.message`. Length limits return an
error so the caller can ask the guard to split the message. The text limit is
2,000 characters plus the model's token limit, and the generation budget is 256
new tokens. A generation that reaches that cap is rejected. The backend reads
the provided audio only. The shared app owns language selection, history, and
cleanup of its temporary audio.

### Validate

The unit suite uses model doubles and requires no downloads:

```sh
python -B -m unittest discover -s tests -v
```

For a real smoke test, activate the configured environment, then start
`python` from the repository root and enter the following. Have a synthetic
English speech WAV available and enter its path when prompted. Use `"cpu"`
on Windows and for a DGX Spark baseline. Repeat with `"cuda"` on DGX Spark
after confirming your ARM64 PyTorch build detects the GPU.

```python
from guard_to_visitor import GuardToVisitor

backend = GuardToVisitor(device="cpu")
wav_path = input("Synthetic English WAV path: ")
draft = backend.transcribe_english(wav_path)
assert draft["transcription"]
assert backend.translate_english(draft["transcription"], "zh")["translated_text"]

message = "Your appointment has been confirmed. Please take the elevator to the third floor."
for language in ("en", "zh", "es", "fr", "ru", "ar"):
    result = backend.translate_english(message, language)
    assert result["translated_text"]
    print(language, result["device"], result["translation_seconds"], result["translated_text"])
assert backend.translate_english(message, "en")["translated_text"] == message
```

Review the synthetic translations for meaning, particularly appointment
confirmation and the floor number. Run the same calls again on the same
instance to compare warm processing times.
