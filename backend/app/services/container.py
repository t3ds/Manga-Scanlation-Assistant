from functools import lru_cache

from app.core.config import get_settings
from app.services.pipeline import TranslationPipeline
from app.services.store import InMemorySessionStore
from app.services.translator import HuggingFaceTranslator


@lru_cache
def get_session_store() -> InMemorySessionStore:
    settings = get_settings()
    return InMemorySessionStore(settings.storage_dir)


@lru_cache
def get_pipeline() -> TranslationPipeline:
    translator = HuggingFaceTranslator()
    return TranslationPipeline(translator=translator)
