from pathlib import Path

from app.services.store import BlockState, InMemorySessionStore, PageState


def test_session_store_lifecycle(tmp_path: Path) -> None:
    store = InMemorySessionStore(base_dir=tmp_path)
    session = store.create_session()

    block = BlockState(
        block_id="block",
        bbox=(0, 0, 10, 10),
        original_text="こんにちは",
        translated_text="Hello",
    )
    page = PageState(page_index=0, image_path=tmp_path / "dummy.png", blocks=[block])

    store.upsert_page(session.session_id, page)
    stored = store.get(session.session_id)
    assert stored is not None
    assert stored.pages[0].blocks[0].translated_text == "Hello"

    store.delete(session.session_id)
    assert store.get(session.session_id) is None
