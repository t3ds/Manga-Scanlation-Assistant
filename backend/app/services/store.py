from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional
from uuid import uuid4
import shutil


@dataclass
class BlockState:
    block_id: str
    bbox: tuple[int, int, int, int]
    original_text: str
    translated_text: str


@dataclass
class PageState:
    page_index: int
    image_path: Path
    blocks: List[BlockState] = field(default_factory=list)


@dataclass
class SessionState:
    session_id: str
    created_at: datetime
    expires_at: datetime
    pages: List[PageState] = field(default_factory=list)


class InMemorySessionStore:
    def __init__(self, base_dir: Path, ttl_minutes: int = 120) -> None:
        self.base_dir = base_dir
        self.ttl = timedelta(minutes=ttl_minutes)
        self._sessions: Dict[str, SessionState] = {}
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def create_session(self) -> SessionState:
        session_id = uuid4().hex
        session_dir = self.base_dir / session_id
        session_dir.mkdir(parents=True, exist_ok=True)
        session = SessionState(
            session_id=session_id,
            created_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + self.ttl,
        )
        self._sessions[session_id] = session
        return session

    def get(self, session_id: str) -> Optional[SessionState]:
        session = self._sessions.get(session_id)
        if session and session.expires_at < datetime.utcnow():
            self.delete(session_id)
            return None
        return session

    def upsert_page(self, session_id: str, page: PageState) -> None:
        session = self._sessions.setdefault(
            session_id,
            SessionState(
                session_id=session_id,
                created_at=datetime.utcnow(),
                expires_at=datetime.utcnow() + self.ttl,
            ),
        )
        for idx, existing in enumerate(session.pages):
            if existing.page_index == page.page_index:
                session.pages[idx] = page
                break
        else:
            session.pages.append(page)
        session.pages.sort(key=lambda p: p.page_index)

    def delete(self, session_id: str) -> None:
        session = self._sessions.pop(session_id, None)
        if session:
            session_dir = self.base_dir / session_id
            if session_dir.exists():
                shutil.rmtree(session_dir, ignore_errors=True)

    def list_active(self) -> List[SessionState]:
        return [session for session in self._sessions.values() if session.expires_at > datetime.utcnow()]
