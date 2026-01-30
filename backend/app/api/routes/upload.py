from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.core.config import get_settings
from app.schemas.session import UploadResponse
from app.services.container import get_pipeline, get_session_store

router = APIRouter()


@router.post("", response_model=UploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_pdfs(files: list[UploadFile] = File(...)) -> UploadResponse:
    if not files:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No files uploaded")

    settings = get_settings()
    session_store = get_session_store()
    pipeline = get_pipeline()

    session = session_store.create_session()
    session_dir = settings.storage_dir / session.session_id

    total_pages = 0
    for file in files:
        content = await file.read()
        if not content:
            continue
        page_states = pipeline.process_pdf(content, session_dir=session_dir)
        for page_state in page_states:
            session_store.upsert_page(session.session_id, page_state)
        total_pages += len(page_states)

    if total_pages == 0:
        session_store.delete(session.session_id)
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unable to process PDF(s)")

    return UploadResponse(session_id=session.session_id, page_count=total_pages)
