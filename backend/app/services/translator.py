from __future__ import annotations

from typing import Protocol


class Translator(Protocol):
    def translate(self, text: str, target_lang: str = "en") -> str: ...


class EchoTranslator:
    """Lightweight fallback translator used for tests and offline mode."""

    def translate(self, text: str, target_lang: str = "en") -> str:
        return text if text else ""


class HuggingFaceTranslator:
    """Translator backed by a Hugging Face MarianMT pipeline."""

    def __init__(self, model_name: str = "Helsinki-NLP/opus-mt-ja-en") -> None:
        self.model_name = model_name
        from transformers import pipeline  # type: ignore[import-not-found]

        self._pipeline = pipeline("translation", model=model_name, tokenizer=model_name)

    def translate(self, text: str, target_lang: str = "en") -> str:
        if not text.strip():
            return ""
        try:
            result = self._pipeline(text, max_length=512)
            return result[0]["translation_text"].strip()
        except Exception:
            # Fallback to original text if translation fails
            return text
