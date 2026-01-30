from pathlib import Path

from fastapi.testclient import TestClient

from app.main import app
from app.services.container import get_session_store
from app.services.store import PageState


def _seed_session(tmp_path: Path) -> str:
    store = get_session_store()
    session = store.create_session()
    image_path = tmp_path / f"{session.session_id}.png"
    image_path.write_bytes(b"test")
    page = PageState(page_index=0, image_path=image_path, blocks=[])
    store.upsert_page(session.session_id, page)
    return session.session_id


def test_block_crud(tmp_path: Path) -> None:
    client = TestClient(app)
    session_id = _seed_session(tmp_path)

    create_payload = {
        "session_id": session_id,
        "page_index": 0,
        "bbox": [10, 20, 120, 60],
        "original_text": "こんにちは",
        "translated_text": "Hello",
    }
    create_resp = client.post("/api/blocks", json=create_payload)
    assert create_resp.status_code == 201
    created = create_resp.json()
    block_id = created["block_id"]

    patch_payload = {
        "session_id": session_id,
        "page_index": 0,
        "block_id": block_id,
        "bbox": [15, 25, 140, 70],
    }
    patch_resp = client.patch("/api/blocks/geometry", json=patch_payload)
    assert patch_resp.status_code == 200
    assert patch_resp.json()["bbox"] == [15, 25, 140, 70]

    delete_payload = {
        "session_id": session_id,
        "page_index": 0,
        "block_id": block_id,
    }
    delete_resp = client.request("DELETE", "/api/blocks", json=delete_payload)
    assert delete_resp.status_code == 204

    store = get_session_store()
    store.delete(session_id)
