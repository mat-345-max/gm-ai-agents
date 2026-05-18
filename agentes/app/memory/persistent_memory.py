from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import BASE_DIR
from app.models.agent_models import AgentMessage, MemorySnapshot


class PersistentMemoryStore:
    def __init__(self) -> None:
        self.base_dir = BASE_DIR / "data" / "memory"
        self.base_dir.mkdir(parents=True, exist_ok=True)

    def load(self, session_id: str) -> MemorySnapshot | None:
        path = self._get_path(session_id)
        if not path.exists():
            return None

        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            turns = [
                AgentMessage(**item)
                for item in raw.get("turns", [])
                if isinstance(item, dict)
            ]
            return MemorySnapshot(
                session_id=raw.get("session_id", session_id),
                turns=turns,
                summary=str(raw.get("summary", "")).strip(),
            )
        except Exception:
            return None

    def save(self, snapshot: MemorySnapshot) -> str:
        path = self._get_path(snapshot.session_id)
        payload: dict[str, Any] = {
            "session_id": snapshot.session_id,
            "summary": snapshot.summary,
            "turns": [item.model_dump(mode="json") for item in snapshot.turns],
        }
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return str(path)

    def delete(self, session_id: str) -> None:
        path = self._get_path(session_id)
        if path.exists():
            path.unlink()

    def _get_path(self, session_id: str) -> Path:
        safe_session_id = "".join(
            ch for ch in session_id if ch.isalnum() or ch in {"-", "_"}
        ).strip()
        safe_session_id = safe_session_id or "session"
        return self.base_dir / f"{safe_session_id}.json"


persistent_memory_store = PersistentMemoryStore()