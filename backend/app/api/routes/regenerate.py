from fastapi import APIRouter, HTTPException, status

from app.schemas.session import RegenerateRequest, TextBlock
from app.services.container import get_pipeline, get_session_store

router = APIRouter()


@router.post("", response_model=TextBlock)
async def regenerate_block(payload: RegenerateRequest) -> TextBlock:
    session_store = get_session_store()
    pipeline = get_pipeline()

    session = session_store.get(payload.session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found")

    page = next((p for p in session.pages if p.page_index == payload.page_index), None)
    if not page:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Page not found")

    block_idx = next((idx for idx, b in enumerate(page.blocks) if b.block_id == payload.block_id), None)
    if block_idx is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Block not found")

    block_state = page.blocks[block_idx]
    new_block_state = pipeline.regenerate_translation(
        block_state,
        target_lang=payload.target_lang,
        source_text=payload.source_text,
    )
    page.blocks[block_idx] = new_block_state
    session_store.upsert_page(payload.session_id, page)

    return TextBlock(
        block_id=new_block_state.block_id,
        bbox=new_block_state.bbox,
        original_text=new_block_state.original_text,
        translated_text=new_block_state.translated_text,
    )
