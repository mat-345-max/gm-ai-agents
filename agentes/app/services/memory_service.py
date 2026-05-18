from __future__ import annotations

from app.memory.persistent_memory import persistent_memory_store
from app.memory.session_memory import memory_store
from app.models.agent_models import MemorySnapshot, ToolExecution
from app.services.llm_service import llm_service


class MemoryService:
    def get_snapshot(self, session_id: str) -> MemorySnapshot:
        in_memory = memory_store.get_snapshot(session_id)

        if in_memory.turns or in_memory.summary:
            return in_memory

        persisted = persistent_memory_store.load(session_id)
        if persisted is None:
            return in_memory

        for item in persisted.turns:
            if item.role == "user":
                memory_store.add_user_message(session_id, item.content)
            elif item.role == "assistant":
                memory_store.add_assistant_message(session_id, item.content)
            elif item.role == "tool":
                memory_store.add_tool_message(session_id, item.content)

        if persisted.summary.strip():
            memory_store.set_summary(session_id, persisted.summary)

        return memory_store.get_snapshot(session_id)

    def clear(self, session_id: str) -> None:
        memory_store.clear(session_id)
        persistent_memory_store.delete(session_id)

    async def refresh_summary(self, session_id: str) -> str:
        snapshot = self.get_snapshot(session_id)
        summary = await self._build_summary(snapshot)
        memory_store.set_summary(session_id, summary)
        self._persist(session_id)
        return summary

    async def update_after_turn(
        self,
        session_id: str,
        action: str = "",
        tools_used: list[ToolExecution] | None = None,
    ) -> str:
        snapshot = self.get_snapshot(session_id)
        base_summary = await self._build_summary(snapshot)

        tool_names = ", ".join(tool.tool_name for tool in (tools_used or [])) or "sin herramientas"
        enriched_summary = (
            f"{base_summary}\n\n"
            f"Ultima accion ejecutada: {action or 'sin accion definida'}.\n"
            f"Herramientas utilizadas: {tool_names}."
        ).strip()

        memory_store.set_summary(session_id, enriched_summary)
        self._persist(session_id)
        return enriched_summary

    def persist_now(self, session_id: str) -> str:
        snapshot = self.get_snapshot(session_id)
        return persistent_memory_store.save(snapshot)

    async def _build_summary(self, snapshot: MemorySnapshot) -> str:
        if llm_service.is_enabled():
            try:
                return await llm_service.summarize_memory(
                    messages=snapshot.turns,
                    previous_summary=snapshot.summary,
                )
            except Exception:
                return self._fallback_summary(snapshot)

        return self._fallback_summary(snapshot)

    def _fallback_summary(self, snapshot: MemorySnapshot) -> str:
        if not snapshot.turns:
            return "Sesion sin historial relevante."

        last_user_message = ""
        last_assistant_message = ""

        for item in reversed(snapshot.turns):
            if not last_assistant_message and item.role == "assistant":
                last_assistant_message = item.content
            if not last_user_message and item.role == "user":
                last_user_message = item.content
            if last_user_message and last_assistant_message:
                break

        lines = [
            "Resumen operativo de memoria:",
            f"- Session ID: {snapshot.session_id}",
            f"- Total de mensajes recordados: {len(snapshot.turns)}",
            f"- Ultima solicitud del usuario: {last_user_message or 'No registrada'}",
            f"- Ultima respuesta del asistente: {last_assistant_message or 'No registrada'}",
        ]

        if snapshot.summary.strip():
            lines.append(f"- Resumen previo: {snapshot.summary.strip()}")

        return "\n".join(lines).strip()

    def _persist(self, session_id: str) -> None:
        snapshot = memory_store.get_snapshot(session_id)
        persistent_memory_store.save(snapshot)


memory_service = MemoryService()