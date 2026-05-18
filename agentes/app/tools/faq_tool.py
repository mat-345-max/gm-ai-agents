from __future__ import annotations

from typing import Any

import httpx

from app.config import settings


class FaqTool:
    name = "faq_lookup"
    description = (
        "Consulta el modulo FAQ IA de GM-COMPONENTS por API REST "
        "para responder preguntas sobre tienda, categorias, productos y stock."
    )

    async def run(
        self,
        question: str,
        user_name: str = "Usuario Demo",
        user_email: str = "demo@gmcomponents.cl",
    ) -> dict[str, Any]:
        payload = {
            "mode": "faq",
            "usuario": {
                "correo": user_email,
                "nombre": user_name,
                "rol": "cliente",
            },
            "pregunta": question,
            "productos": [],
        }

        timeout = httpx.Timeout(settings.request_timeout_seconds)

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.post(
                settings.faq_api_url,
                json=payload,
            )
            response.raise_for_status()
            data = response.json()

        return {
            "tool": self.name,
            "source": settings.faq_api_url,
            "question": question,
            "answer": data.get("respuesta", ""),
            "suggestions": data.get("sugerencias", []),
            "featured_product": data.get("productoDestacado"),
            "related_products": data.get("productosRelacionados", []),
        }


faq_tool = FaqTool()
