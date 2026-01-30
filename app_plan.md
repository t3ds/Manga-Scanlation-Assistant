# Manga Auto Translator – Continuation Plan

This document captures the current state of the project and a concrete backlog so another agent can pick up immediately.

---

## 1. Architecture Recap

### Backend (FastAPI / Poetry)
- **Entrypoint**: `backend/app/main.py` mounts `/api/*` plus static `/storage`.
- **Config**: `backend/app/core/config.py` (storage path, CORS origins).
- **OCR/Translation pipeline**: `backend/app/services/pipeline.py` orchestrates `pdf2image` → `TesseractTextDetector` → `HuggingFaceTranslator`. Blocks are stored as `(x, y, w, h)` tuples.
- **Session store**: `backend/app/services/store.py` keeps per-session `PageState` in memory + disk cache.
- **API surface**: `backend/app/api/routes/`
  - `upload.py` – accept PDF(s), run pipeline, seed session.
  - `pages.py` – return page metadata + block list.
  - `blocks.py` – CRUD for block text + geometry (recently added create / patch / delete).
  - `regenerate.py` – re-translate a block.
  - `export.py` – render PDF with translated bubbles.

### Frontend (React + Vite + Zustand)
- `frontend/src/pages/UploadPage.tsx` – PDF upload + session bootstrap.
- `frontend/src/pages/EditorPage.tsx` – main workspace with layout-edit toggle.
- `frontend/src/components/PageViewer.tsx` – canvas overlay using `react-rnd` so blocks can be dragged/resized.
- `frontend/src/components/TextBlockList.tsx` – textual control panel (edit/delete/create blocks, AI rewrite).
- State management via `frontend/src/hooks/useSessionStore.ts` (persisted in `localStorage`).

---

## 2. Completed Work (key references)

- **Pipeline line grouping (fewer tiny blocks)**  
```34:136:backend/app/services/pipeline.py
detections = _group_lines(self.text_detector.detect(image))
...
def _group_lines(...):
    max_gap = max(15, int(avg_height * 1.2))
    ...
```

- **Block CRUD endpoints (create / geometry patch / delete)**  
```43:92:backend/app/api/routes/blocks.py
@router.post("", ...)
async def create_block(...):
    ...
@router.patch("/geometry", ...)
async def update_block_geometry(...):
    ...
@router.delete("", ...)
async def delete_block(...):
    ...
```

- **Interactive overlay + store helpers**  
```34:180:frontend/src/components/PageViewer.tsx
const PageViewer = ({ page, editable, selectedBlockId, onSelectBlock }: Props) => {
    ...
    <Rnd
        disableDragging={!editable}
        onDragStop={handleDragStop}
        onResizeStop={handleResizeStop}
    >
        <div className={bubbleClasses.join(" ")}>{text}</div>
    </Rnd>
}
```

```5:63:frontend/src/hooks/useSessionStore.ts
addBlock: (pageIndex, newBlock) => set(...)
removeBlock: (pageIndex, blockId) => set(...)
```

- **Block panel controls**  
```20:173:frontend/src/components/TextBlockList.tsx
<button onClick={handleCreateBlock}>Add block</button>
...
<button onClick={() => handleDeleteBlock(block.block_id)}>Delete</button>
```

- **Testing hooks** (`frontend/src/hooks/useSessionStore.test.ts`) and API (`backend/tests/test_blocks_routes.py`) cover new flows.

---

## 3. Outstanding Work / Backlog

### A. Accuracy & Automation
1. **Speech bubble detection upgrade**  
   - Investigate ML-based detectors (e.g., YOLO, EAST) or OpenCV contour pipeline.  
   - Swap into `TranslationPipeline` by implementing a new `TextDetector`.
2. **Translation quality**  
   - Option to select different models (NLLB, GPT) via env var and expose in settings.

### B. UX / Features
1. **Block snapping & guidelines**  
   - Add alignment guides, shift-key snapping, keyboard nudge controls in `PageViewer`.
2. **Multi-select editing**  
   - Allow selecting multiple blocks to move together, update store & API in batch.
3. **Undo/redo**  
   - Maintain an action stack on the client; optionally persist in session store.
4. **Font/Styling controls**  
   - Panel options for font family, casing, stroke width. Store these per block to use in export canvas.
5. **Per-block translation history**  
   - Keep previous AI rewrites for quick revert; extend backend schema accordingly.

### C. Persistence & Collaboration
1. **Durable storage**  
   - Replace in-memory sessions with Redis/Postgres; store generated assets in S3 or Supabase storage.  
   - Update `InMemorySessionStore` interface to support async backend.
2. **Auth & multi-user sessions**  
   - Basic auth (Clerk/Supabase) + ability to resume sessions later.

### D. Pipeline & Ops
1. **Background job queue**  
   - Move PDF processing to Celery/RQ so large uploads don’t block HTTP response.
2. **Dockerization**  
   - Compose file with FastAPI, Vite (or SSR build), OCR deps (Poppler/Tesseract) baked in.
3. **Telemetry & logging**  
   - Structured logging around OCR duration, translation errors, export metrics.

---

## 4. Setup & Commands

```bash
# Backend
cd backend
poetry install
poetry run uvicorn app.main:app --port 8100 --reload

# Frontend
cd frontend
npm install
npm run dev
```

- Frontend proxy (`vite.config.ts`) already points to `http://localhost:8100`.
- For testing:
```bash
make test-backend    # pytest (includes block CRUD test)
make test-frontend   # vitest (Zustand store)
```

**Native deps**: Poppler + Tesseract with Japanese training data must be installed system-wide before the backend OCR works.

---

## 5. Suggested Next Steps for New Agent

1. **Decide on the next feature bucket** (e.g., bubble detection upgrade vs. UI polish).  
2. **If working on detection**:  
   - Prototype OpenCV contour detection using existing sample pages.  
   - Slot into `TranslationPipeline` via a new `TextDetector` implementation and add a feature flag in `Settings`.
3. **If working on UX**:  
   - Start with snapping guidelines – focus on `PageViewer.tsx`, add overlay ruler components, and update CSS.  
   - Keep API untouched; only commit geometry once on drop to avoid flooding.
4. **Document results** by updating this file and README (new features / instructions).

---

## 6. Known Issues / TODOs
- Bounding boxes still rely on heuristic line grouping; vertical Japanese text can merge incorrectly.
- Export text still uses a fixed font (DejaVu Sans). Need manga-style font selection & per-block styling.
- No pagination UI for multi-page uploads beyond Prev/Next; thumbnails would help.
- Session cleanup job is missing (storage dir grows over time). Add cron or background task.
- No rate limiting / auth on API.

---

## 7. Useful References
- Sample backend request to update geometry:
```http
PATCH /api/blocks/geometry
{
  "session_id": "...",
  "page_index": 0,
  "block_id": "...",
  "bbox": [120, 80, 200, 110]
}
```
- Sample frontend store interaction (adding block):
```ts
useSessionStore.getState().addBlock(pageIndex, {
  block_id: "temp",
  bbox: [20, 20, 180, 80],
  original_text: "",
  translated_text: ""
});
```

Keep this plan updated as you land new work so future agents can continue seamlessly.


