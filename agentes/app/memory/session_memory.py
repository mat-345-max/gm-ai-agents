from __future__ import annotations

from collections import defaultdict

from app.config import settings
from app.models.agent_models import AgentMessage, MemorySnapshot


class SessionMemoryStore:
    def __init__(self, max_turns: int) -> None:
        self.max_turns = max_turns
        self._messages: dict[str, list[AgentMessage]] = defaultdict(list)
        self._summaries: dict[str, str] = {}

    def get_snapshot(self, session_id: str) -> MemorySnapshot:
        return MemorySnapshot(
            session_id=session_id,
            turns=list(self._messages.get(session_id, [])),
            summary=self._summaries.get(session_id, ""),
        )

    def add_user_message(self, session_id: str, content: str) -> None:
        self._append_message(
            session_id,
            AgentMessage(role="user", content=content),
        )

    def add_assistant_message(self, session_id: str, content: str) -> None:
        self._append_message(
            session_id,
            AgentMessage(role="assistant", content=content),
        )

    def add_tool_message(self, session_id: str, content: str) -> None:
        self._append_message(
            session_id,
            AgentMessage(role="tool", content=content),
        )

    def set_summary(self, session_id: str, summary: str) -> None:
        self._summaries[session_id] = summary.strip()

    def clear(self, session_id: str) -> None:
        self._messages.pop(session_id, None)
        self._summaries.pop(session_id, None)

    def _append_message(self, session_id: str, message: AgentMessage) -> None:
        history = self._messages[session_id]
        history.append(message)

        if len(history) > self.max_turns:
            self._messages[session_id] = history[-self.max_turns :]


memory_store = SessionMemoryStore(
    max_turns=settings.memory_window_turns,
)
