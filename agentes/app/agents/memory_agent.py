from __future__ import annotations

from app.models.agent_models import MemorySnapshot
from app.services.memory_service import memory_service


class MemoryAgent:
    name = "MemoryAgent"

    def load_context(self, session_id: str) -> dict:
        snapshot: MemorySnapshot = memory_service.get_snapshot(session_id)

        return {
            "agent": self.name,
            "memory_used": bool(snapshot.turns or snapshot.summary),
            "summary": snapshot.summary,
            "turn_count": len(snapshot.turns),
            "notes": [
                f"Mensajes recuperados: {len(snapshot.turns)}",
                f"Resumen disponible: {'si' if bool(snapshot.summary.strip()) else 'no'}",
            ],
        }


memory_agent = MemoryAgent()