"""Visitor-to-guard prototype: multilingual visitor speech -> English for guard.

Extracted from the team's Colab prototype (Faster Whisper small + M2M100 418M).
This is intentionally separate from guard_pipeline.py (guard -> visitor).
Models are loaded lazily; weights are downloaded at first use.


Contributor: Satwika Kancharana (Visitor-to-Guard module).
"""

from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from threading import Lock
from typing import Literal, TypedDict

import torch
from faster_whisper import WhisperModel
from transformers import M2M100ForConditionalGeneration, M2M100Tokenizer

SUPPORTED_LANGUAGES = {"ar", "zh", "en", "fr", "ru", "es"}
MODEL_ID = "facebook/m2m100_418M"
MAX_SOURCE_CHARACTERS = 2_000
MAX_NEW_TOKENS = 100


class VisitorBackendError(ValueError):
    """A visitor input or processing error safe to show to the user."""

    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code
        self.message = message


class VisitorTranscription(TypedDict):
    transcription: str
    source_language: str
    language_origin: Literal["manual", "detected"]
    language_probability: float | None
    asr_seconds: float


class VisitorToGuard:
    """Run automatic language detection, speech recognition, then English MT."""

    def __init__(self, device: str = "auto"):
        if device == "auto":
            device = "cuda" if torch.cuda.is_available() else "cpu"
        if device not in {"cpu", "cuda"}:
            raise ValueError("device must be auto, cpu or cuda")
        if device == "cuda" and not torch.cuda.is_available():
            raise RuntimeError("CUDA requested but not available")

        self.device = device
        self._asr_lock = Lock()
        # M2M100Tokenizer.src_lang is mutable; serialize its use with MT inference.
        self._translation_lock = Lock()
        self.asr = WhisperModel(
            "small",
            device=device,
            compute_type="float16" if device == "cuda" else "int8",
        )
        self.tokenizer = M2M100Tokenizer.from_pretrained(MODEL_ID)
        self.mt_model = M2M100ForConditionalGeneration.from_pretrained(
            MODEL_ID
        ).to(device)
        self.mt_model.eval()

    def translate_to_english(self, text: str, language: str, *, strict: bool = False) -> str:
        """Translate a submitted draft. Unified callers use strict=True to reject partial output."""
        if not isinstance(language, str) or language not in SUPPORTED_LANGUAGES:
            raise VisitorBackendError("unsupported_language", "Select a supported visitor language.")
        if not isinstance(text, str) or not text.strip():
            raise VisitorBackendError("empty_source_text", "Enter or transcribe a visitor message.")
        if language == "en":
            return text
        if strict and len(text) > MAX_SOURCE_CHARACTERS:
            raise VisitorBackendError("source_too_long", "Split the visitor message into shorter turns.")

        # Keep source-language selection, tokenization, inference and decoding
        # inside one critical section: the tokenizer is shared across requests.
        with self._translation_lock:
            self.tokenizer.src_lang = language
            inputs = self.tokenizer(text, return_tensors="pt", truncation=not strict)
            if strict and inputs["input_ids"].shape[-1] > self.mt_model.config.max_position_embeddings:
                raise VisitorBackendError("source_too_long", "Split the visitor message into shorter turns.")
            with torch.inference_mode():
                tokens = self.mt_model.generate(
                    **inputs.to(self.device),
                    forced_bos_token_id=self.tokenizer.get_lang_id("en"),
                    max_new_tokens=MAX_NEW_TOKENS,
                    num_beams=4,
                )
            # Encoder-decoder generation includes the decoder start token.
            # Reaching the cap can force EOS even when the translation is incomplete.
            if strict and tokens.shape[-1] >= MAX_NEW_TOKENS + 1:
                raise VisitorBackendError(
                    "translation_too_long",
                    "The translation reached its length limit. Split the visitor message into shorter turns.",
                )
            translation = self.tokenizer.batch_decode(
                tokens, skip_special_tokens=True
            )[0].strip()
            if strict and not translation:
                raise VisitorBackendError("empty_translation", "Translation returned no text. Try again.")
            return translation

    def transcribe_visitor(
        self, audio_path: str | Path, *, language: str | None = None
    ) -> VisitorTranscription:
        """Return an editable draft. Omit language to use automatic detection."""
        if language is not None and (
            not isinstance(language, str) or language not in SUPPORTED_LANGUAGES
        ):
            raise VisitorBackendError("unsupported_language", "Select a supported visitor language.")
        try:
            path = Path(audio_path)
            is_file = path.is_file()
        except (TypeError, ValueError, OSError):
            is_file = False
        if not is_file:
            raise FileNotFoundError("Select an existing visitor audio file.")

        options = {} if language is None else {"language": language}
        with self._asr_lock:
            start = time.perf_counter()
            try:
                segments, info = self.asr.transcribe(str(path), beam_size=5, **options)
                transcript = " ".join(
                    text for segment in segments if (text := segment.text.strip())
                )
            except Exception:
                raise VisitorBackendError(
                    "transcription_failed", "Could not transcribe the audio. Try another recording or type your message."
                ) from None
            asr_seconds = time.perf_counter() - start

        if not transcript:
            raise VisitorBackendError("empty_transcription", "No speech recognized. Record again or type your message.")
        if language is None:
            if info.language not in SUPPORTED_LANGUAGES:
                raise VisitorBackendError(
                    "unsupported_language", "Detected an unsupported language. Select a supported language and try again."
                )
            return {
                "transcription": transcript,
                "source_language": info.language,
                "language_origin": "detected",
                "language_probability": info.language_probability,
                "asr_seconds": asr_seconds,
            }
        return {
            "transcription": transcript,
            "source_language": language,
            "language_origin": "manual",
            "language_probability": None,
            "asr_seconds": asr_seconds,
        }

    def process(self, audio_path: str) -> dict:
        """Keep the standalone audio-to-English result contract."""
        draft = self.transcribe_visitor(audio_path)
        transcript = draft["transcription"]
        asr_seconds = draft["asr_seconds"]

        start = time.perf_counter()
        english = self.translate_to_english(transcript, draft["source_language"])
        translation_seconds = time.perf_counter() - start

        return {
            "detected_language": draft["source_language"],
            "language_probability": round(draft["language_probability"], 3),
            "transcription": transcript,
            "english_translation": english,
            "asr_seconds": round(asr_seconds, 2),
            "translation_seconds": round(translation_seconds, 2),
            "total_seconds": round(asr_seconds + translation_seconds, 2),
        }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("audio_path", help="Path to .wav, .mp3, or .m4a recording")
    parser.add_argument("--device", choices=["auto", "cpu", "cuda"], default="auto")
    args = parser.parse_args()
    result = VisitorToGuard(device=args.device).process(args.audio_path)
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
