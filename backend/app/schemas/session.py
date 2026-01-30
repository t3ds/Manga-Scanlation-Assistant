from __future__ import annotations

from pathlib import Path
from typing import List, Tuple

from pydantic import BaseModel, Field


class TextBlock(BaseModel):
    block_id: str
    bbox: Tuple[int, int, int, int]
    original_text: str = ""
    translated_text: str = ""


class PagePayload(BaseModel):
    page_index: int
    image_url: str
    blocks: List[TextBlock] = Field(default_factory=list)


class UploadResponse(BaseModel):
    session_id: str
    page_count: int


class PagesResponse(BaseModel):
    session_id: str
    pages: List[PagePayload]


class RegenerateRequest(BaseModel):
    session_id: str
    page_index: int
    block_id: str
    source_text: str | None = None
    target_lang: str = "en"


class UpdateBlockRequest(BaseModel):
    session_id: str
    page_index: int
    block_id: str
    translated_text: str
    bbox: Tuple[int, int, int, int] | None = None


class UpdateBlockGeometryRequest(BaseModel):
    session_id: str
    page_index: int
    block_id: str
    bbox: Tuple[int, int, int, int]


class CreateBlockRequest(BaseModel):
    session_id: str
    page_index: int
    bbox: Tuple[int, int, int, int]
    original_text: str = ""
    translated_text: str = ""


class DeleteBlockRequest(BaseModel):
    session_id: str
    page_index: int
    block_id: str


class ExportResponse(BaseModel):
    download_url: str


def image_path_to_url(path: Path) -> str:
    return f"/storage/{path.parent.name}/{path.name}"
