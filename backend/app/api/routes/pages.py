from fastapi import APIRouter, HTTPException, status

from app.schemas.session import PagePayload, PagesResponse, TextBlock, image_path_to_url
from app.services.container import get_session_store

router = APIRouter()


@router.get("/{session_id}", response_model=PagesResponse)
async def fetch_pages(session_id: str) -> PagesResponse:
    session_store = get_session_store()
    session = session_store.get(session_id)
    if not session:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Session not found or expired")

    pages: list[PagePayload] = []
    for page_state in session.pages:
        blocks = [
            TextBlock(
                block_id=block.block_id,
                bbox=block.bbox,
                original_text=block.original_text,
                translated_text=block.translated_text,
            )
            for block in page_state.blocks
        ]
        pages.append(
            PagePayload(
                page_index=page_state.page_index,
                image_url=image_path_to_url(page_state.image_path),
                blocks=blocks,
            )
        )

    return PagesResponse(session_id=session.session_id, pages=pages)
