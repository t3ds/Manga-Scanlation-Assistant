from typing import Tuple
from uuid import uuid4

from fastapi import APIRouter, HTTPException, status

from app.schemas.session import (
    CreateBlockRequest,
    DeleteBlockRequest,
    TextBlock,
    UpdateBlockGeometryRequest,
    UpdateBlockRequest,
)
from app.services.container import get_session_store
from app.services.store import BlockState

router = APIRouter()


def _require_session_and_page(session_id: str, page_index: int):
    session_store = get_session_store()
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    page = next((p for p in session.pages if p.page_index == page_index), None)
    if not page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Page not found")
    return session_store, page


def _serialize_block(block: BlockState) -> TextBlock:
    return TextBlock(
        block_id=block.block_id,
        bbox=_ensure_tuple(block.bbox),
        original_text=block.original_text,
        translated_text=block.translated_text,
    )


def _ensure_tuple(bbox: Tuple[int, int, int, int]) -> Tuple[int, int, int, int]:
    return tuple(int(value) for value in bbox)  # type: ignore[return-value]


@router.post("", response_model=TextBlock, status_code=status.HTTP_201_CREATED)
async def create_block(payload: CreateBlockRequest) -> TextBlock:
    session_store, page = _require_session_and_page(payload.session_id, payload.page_index)
    block = BlockState(
        block_id=uuid4().hex,
        bbox=payload.bbox,
        original_text=payload.original_text or "",
        translated_text=payload.translated_text or "",
    )
    page.blocks.append(block)
    session_store.upsert_page(payload.session_id, page)
    return _serialize_block(block)


@router.put("", response_model=TextBlock)
async def update_block(payload: UpdateBlockRequest) -> TextBlock:
    session_store, page = _require_session_and_page(payload.session_id, payload.page_index)

    block = next((b for b in page.blocks if b.block_id == payload.block_id), None)
    if not block:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found")

    block.translated_text = payload.translated_text
    if payload.bbox:
        block.bbox = tuple(int(value) for value in payload.bbox)
    session_store.upsert_page(payload.session_id, page)
    return _serialize_block(block)


@router.patch("/geometry", response_model=TextBlock)
async def update_block_geometry(payload: UpdateBlockGeometryRequest) -> TextBlock:
    session_store, page = _require_session_and_page(payload.session_id, payload.page_index)
    block = next((b for b in page.blocks if b.block_id == payload.block_id), None)
    if not block:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found")

    block.bbox = tuple(int(value) for value in payload.bbox)
    session_store.upsert_page(payload.session_id, page)
    return _serialize_block(block)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
async def delete_block(payload: DeleteBlockRequest) -> None:
    session_store, page = _require_session_and_page(payload.session_id, payload.page_index)
    before = len(page.blocks)
    page.blocks = [block for block in page.blocks if block.block_id != payload.block_id]
    if len(page.blocks) == before:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found")
    session_store.upsert_page(payload.session_id, page)
