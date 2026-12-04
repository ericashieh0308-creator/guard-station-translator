"""Guard-to-Visitor speech recognition and translation for application callbacks."""

from __future__ import annotations

from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Literal, TypedDict

from approved_translations import get_approved_translation

LanguageCode = Literal["en", "zh", "es", "fr", "ru", "ar"]
Device = Literal["auto", "cpu", "cuda"]
SUPPORTED_LANGUAGES = frozenset({"en", "zh", "es", "fr", "ru", "ar"})
MAX_SOURCE_CHARACTERS = 2_000
MAX_NEW_TOKENS = 256
TRANSLATION_MODEL = "facebook/m2m100_418M"


class GuardBackendError(Exception):
    """Expose a stable code and a display-safe message to the caller."""

    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


class TranscriptionResult(TypedDict):
    transcription: str
    source_language: Literal["en"]
    asr_seconds: float
    device: str


class TranslationResult(TypedDict):
    source_text: str
    translated_text: str
    source_language: Literal["en"]
    target_language: LanguageCode
    method: Literal["passthrough", "approved_phrase", "model"]
    translation_seconds: float
    device: str | None


class GuardToVisitor:
    """Reuse models within a worker and serialize access to their inference state."""

    def __init__(self, device: Device = "auto") -> None:
        if device not in ("auto", "cpu", "cuda"):
            raise GuardBackendError("invalid_device", "Choose auto, cpu, or cuda.")
        self._device = device
        self._lock = Lock()
        self._asr = None
        self._translation = None
        if device == "cuda":
            self._resolve_device(self._load_torch())

    @staticmethod
    def _load_torch():
        try:
            import torch
        except Exception:
            raise GuardBackendError(
                "model_load_failed", "PyTorch could not be loaded."
            ) from None
        return torch

    def _resolve_device(self, torch) -> str:
        if self._device == "cpu":
            return "cpu"
        try:
            cuda_available = torch.cuda.is_available()
        except Exception:
            cuda_available = False
        if self._device == "auto":
            self._device = "cuda" if cuda_available else "cpu"
        elif not cuda_available:
            raise GuardBackendError(
                "device_unavailable", "CUDA is unavailable. Select CPU or auto."
            )
        return self._device

    @staticmethod
    def _inference_clock(torch, device: str) -> float:
        if device == "cuda":
            torch.cuda.synchronize(device)
        return perf_counter()

    def transcribe_english(self, audio_path: str | Path) -> TranscriptionResult:
        """Decode a caller-owned audio file and return an editable English draft."""
        try:
            path = Path(audio_path)
            is_file = path.is_file()
        except (TypeError, ValueError, OSError):
            raise GuardBackendError("invalid_audio_path", "Provide a valid audio file.") from None
        if not is_file:
            raise GuardBackendError("invalid_audio_path", "Provide an existing audio file.")

        with self._lock:
            try:
                import whisper
            except Exception:
                raise GuardBackendError(
                    "model_load_failed", "Whisper could not be loaded."
                ) from None
            try:
                audio = whisper.load_audio(str(path))
            except Exception:
                raise GuardBackendError(
                    "audio_decode_failed", "The audio could not be decoded. Check the file and FFmpeg."
                ) from None
            if not audio.any():
                raise GuardBackendError("no_speech", "No speech was recognized. Try again or type the message.")

            torch = self._load_torch()
            device = self._resolve_device(torch)
            if self._asr is None:
                try:
                    self._asr = whisper.load_model("tiny", device=device).eval()
                except Exception:
                    raise GuardBackendError(
                        "model_load_failed", "The speech recognition model could not be loaded."
                    ) from None
            try:
                start = self._inference_clock(torch, device)
                with torch.inference_mode():
                    result = self._asr.transcribe(audio, language="en", task="transcribe", fp16=False)
                elapsed = self._inference_clock(torch, device) - start
                transcription = result["text"].strip()
            except Exception:
                raise GuardBackendError(
                    "inference_failed", "Speech recognition failed. Try again or type the message."
                ) from None
            if not transcription:
                raise GuardBackendError("no_speech", "No speech was recognized. Try again or type the message.")

        return {
            "transcription": transcription,
            "source_language": "en",
            "asr_seconds": elapsed,
            "device": device,
        }

    def _load_translation(self, device: str):
        try:
            from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer

            tokenizer = M2M100Tokenizer.from_pretrained(TRANSLATION_MODEL)
            tokenizer.src_lang = "en"
            model = M2M100ForConditionalGeneration.from_pretrained(TRANSLATION_MODEL)
            return tokenizer, model.to(device).eval()
        except Exception:
            raise GuardBackendError(
                "model_load_failed", "The translation model could not be loaded."
            ) from None

    def translate_english(
        self, source_text: str, target_language: LanguageCode
    ) -> TranslationResult:
        """Translate the final submitted English text using the session's language."""
        if not isinstance(target_language, str) or target_language not in SUPPORTED_LANGUAGES:
            raise GuardBackendError("unsupported_language", "Choose a supported visitor language.")
        if not isinstance(source_text, str) or not source_text.strip():
            raise GuardBackendError("empty_source_text", "Enter an English message.")
        if len(source_text) > MAX_SOURCE_CHARACTERS:
            raise GuardBackendError("source_too_long", "Split the message into shorter turns.")

        start = perf_counter()
        device = None
        if target_language == "en":
            translated_text = source_text
            method = "passthrough"
            elapsed = perf_counter() - start
        else:
            approved_text = get_approved_translation(source_text, target_language)
            if approved_text is not None:
                translated_text = approved_text
                method = "approved_phrase"
                elapsed = perf_counter() - start
            else:
                translated_text, elapsed, device = self._translate_with_model(source_text, target_language)
                method = "model"

        return {
            "source_text": source_text,
            "translated_text": translated_text,
            "source_language": "en",
            "target_language": target_language,
            "method": method,
            "translation_seconds": elapsed,
            "device": device,
        }

    def _translate_with_model(self, source_text: str, target_language: LanguageCode):
        with self._lock:
            torch = self._load_torch()
            device = self._resolve_device(torch)
            if self._translation is None:
                self._translation = self._load_translation(device)
            tokenizer, model = self._translation
            try:
                start = self._inference_clock(torch, device)
                inputs = tokenizer(source_text, return_tensors="pt", truncation=False)
                if inputs["input_ids"].shape[-1] > model.config.max_position_embeddings:
                    raise GuardBackendError("source_too_long", "Split the message into shorter turns.")
                with torch.inference_mode():
                    tokens = model.generate(
                        **inputs.to(device),
                        forced_bos_token_id=tokenizer.get_lang_id(target_language),
                        max_new_tokens=MAX_NEW_TOKENS,
                    )
                # Generation includes one decoder start token in addition to new tokens.
                if tokens.shape[-1] >= MAX_NEW_TOKENS + 1:
                    raise GuardBackendError(
                        "translation_too_long", "The translation reached its length limit. Split the message into shorter turns."
                    )
                translated_text = tokenizer.batch_decode(tokens, skip_special_tokens=True)[0].strip()
                elapsed = self._inference_clock(torch, device) - start
            except GuardBackendError:
                raise
            except Exception:
                raise GuardBackendError("inference_failed", "Translation failed. Try again.") from None
            if not translated_text:
                raise GuardBackendError("empty_translation", "Translation returned no text. Try again.")
            return translated_text, elapsed, device
