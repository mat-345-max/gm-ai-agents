from __future__ import annotations

from typing import Any

import httpx

from app.config import settings


class RecommendationTool:
    name = "recommendation_lookup"
    description = (
        "Consulta el backend principal de recomendaciones de GM-COMPONENTS "
        "por API REST para obtener preguntas guiadas o resultados finales."
    )

    async def run(
        self,
        message: str,
        budget: int | None = None,
        step: str = "initial",
        state: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "message": message,
            "step": step,
        }

        if budget is not None:
            payload["budget"] = budget

        if state:
            payload["state"] = state

        timeout = httpx.Timeout(settings.request_timeout_seconds)

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                settings.recommendation_api_url,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return {
            "tool": self.name,
            "source": settings.recommendation_api_url,
            "mode": data.get("mode", ""),
            "answer": data.get("answer", ""),
            "next_step": data.get("nextStep", ""),
            "quick_options": data.get("quickOptions", []),
            "state": data.get("state", {}),
            "suggestions": data.get("suggestions", []),
            "confidence": data.get("confidence"),
            "ai_context": data.get("aiContext", {}),
        }


recommendation_tool = RecommendationTool()
