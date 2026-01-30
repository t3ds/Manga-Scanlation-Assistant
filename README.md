# Manga Auto Translator

End-to-end tool for translating manga chapters. Upload one or more Japanese PDF pages, let the backend extract text + provisional translations, then tweak each block in a browser editor before exporting a translated PDF.

## Features

- **FastAPI backend** with pluggable OCR (`TesseractTextDetector`) and a Hugging Face MarianMT translator for JP→EN out of the box.
- **PDF pipeline** converts pages to images, detects text regions, translates, and stores per-session state.
- **React/Vite frontend** featuring drag-and-drop upload, session persistence, side-by-side editor (page preview + block list), AI re-translate button, manual bubble layout editing (drag/resizable overlays, add/delete blocks), and PDF export trigger.
- **Static asset serving** for generated page images and rendered PDFs.
- **Session storage abstraction** ready to swap for Redis/S3 later.

## Requirements

- Python 3.11+
- [Poetry](https://python-poetry.org/) (or adjust `pyproject.toml` for your manager)
- Node.js 18+
- Native deps: [Poppler](https://github.com/Belval/pdf2image#installing-poppler) for `pdf2image`, [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/) with Japanese language data
- First run will download the `Helsinki-NLP/opus-mt-ja-en` translation weights (~300 MB) via `transformers`.

## Quick start

```bash
# install deps
make install-backend
make install-frontend

# run services (separate terminals)
make dev-backend
make dev-frontend
```

Backend runs on `http://localhost:8000` by default (pass `--port 8100` to `uvicorn` if you need to avoid conflicts), frontend on `http://localhost:5173` with proxying for `/api` + `/storage`.

## Testing & linting

```bash
make test-backend   # pytest + FastAPI client
make test-frontend  # Vitest store unit test
make lint-backend   # ruff
make lint-frontend  # eslint
```

## Architecture

- `backend/app/services/pipeline.py`: orchestrates PDF rasterization, OCR via `TesseractTextDetector`, translation via `Translator`, returns `PageState`s.
- `backend/app/services/store.py`: in-memory session store with TTL + disk cleanup under `backend/app/storage/<session_id>`.
- `backend/app/api/routes`: upload, pages fetch, block update/regenerate, export PDF.
- `frontend/src/pages/UploadPage.tsx`: upload experience, stores session + navigates to editor.
- `frontend/src/pages/EditorPage.tsx`: editor layout with `PageViewer` (canvas overlay) and `TextBlockList` (editable translations).

## Swapping OCR / translation providers

- Implement `TextDetector.detect` and `Translator.translate` (see `backend/app/services/detectors.py` + `translator.py`).
- Update `TranslationPipeline` construction in `backend/app/services/container.py` to inject your custom classes.
- Environment toggles can be added to `Settings` for run-time selection.

## Export notes

`POST /api/export/{session_id}` composits translated text back onto the stored page images and returns a merged PDF. Clearing a block's translation leaves the underlying art untouched, effectively reverting to the original bubble.

## Cleanup & persistence

Generated files live under `backend/app/storage/<session_id>`. Run `make clean-storage` to remove leftovers. For production, replace the in-memory store with Redis/Postgres and save assets to blob storage.

## Roadmap ideas

- Integrate ML-based speech bubble detection for better bounding boxes
- Add style presets / font uploads for closer manga lettering
- Multi-user auth + persistent projects
- Background removal + redraw pipeline (e.g., Stable Diffusion inpainting)
