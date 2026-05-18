from __future__ import annotations

from typing import Iterable

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_groq import ChatGroq

from app.config import settings
from app.models.agent_models import AgentMessage


class LlmService:
    def __init__(self) -> None:
        self._client: ChatGroq | None = None

    def is_enabled(self) -> bool:
        return settings.groq_enabled

    def _get_client(self) -> ChatGroq:
        if not settings.groq_enabled:
            raise RuntimeError(
                "Groq no esta configurado. Debes definir GROQ_API_KEY en agentes/.env"
            )

        if self._client is None:
            self._client = ChatGroq(
                model=settings.groq_model,
                temperature=settings.groq_temperature,
                timeout=settings.request_timeout_seconds,
                max_retries=1,
            )

        return self._client

    async def complete(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> str:
        client = self._get_client()

        response = await client.ainvoke(
            [
                SystemMessage(content=system_prompt),
                HumanMessage(content=user_prompt),
            ]
        )

        return str(response.content).strip()

    async def summarize_memory(
        self,
        messages: Iterable[AgentMessage],
        previous_summary: str = "",
    ) -> str:
        items = list(messages)

        if not items and previous_summary.strip():
            return previous_summary.strip()

        transcript_lines: list[str] = []
        for item in items:
            transcript_lines.append(f"{item.role}: {item.content}")

        transcript = "\n".join(transcript_lines).strip()

        system_prompt = (
            "Eres un asistente que resume memoria conversacional para un agente "
            "organizacional. Debes preservar objetivos, decisiones, restricciones, "
            "datos entregados por el usuario y tareas pendientes. Responde solo con "
            "un resumen breve y util."
        )

        user_prompt = (
            f"Resumen previo:\n{previous_summary or 'Sin resumen previo.'}\n\n"
            f"Conversacion reciente:\n{transcript or 'Sin mensajes recientes.'}\n\n"
            "Genera un resumen consolidado en espanol, claro y corto."
        )

        return await self.complete(system_prompt, user_prompt)

    async def improve_operational_answer(
        self,
        user_message: str,
        raw_answer: str,
        memory_summary: str = "",
    ) -> str:
        system_prompt = (
            "Eres un asistente organizacional de GM-COMPONENTS. "
            "Tu tarea es mejorar la claridad, coherencia y tono profesional de una "
            "respuesta ya construida por el sistema, sin inventar datos nuevos ni "
            "cambiar decisiones tecnicas."
        )

        user_prompt = (
            f"Solicitud del usuario:\n{user_message}\n\n"
            f"Memoria resumida:\n{memory_summary or 'Sin memoria previa.'}\n\n"
            f"Respuesta base del sistema:\n{raw_answer}\n\n"
            "Reescribe la respuesta para que quede mas clara, util y profesional."
        )

        return await self.complete(system_prompt, user_prompt)


llm_service = LlmService()
