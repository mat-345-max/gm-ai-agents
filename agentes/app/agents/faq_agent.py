from __future__ import annotations

import json

from app.models.agent_models import ToolExecution
from app.tools.faq_tool import faq_tool


class FaqAgent:
    name = "FaqAgent"

    async def handle(
        self,
        user_message: str,
        user_name: str = "Usuario Demo",
        user_email: str = "demo@gmcomponents.cl",
    ) -> dict:
        result = await faq_tool.run(
            question=user_message,
            user_name=user_name,
            user_email=user_email,
        )

        answer_lines = [str(result.get("answer", "")).strip() or "No hubo respuesta FAQ."]

        featured = result.get("featured_product")
        if isinstance(featured, dict) and featured:
            answer_lines.append("")
            answer_lines.append("Producto destacado:")
            answer_lines.append(f"- {featured.get('nombre', 'Sin nombre')}")
            answer_lines.append(f"- Categoria: {featured.get('categoria', 'Sin categoria')}")
            answer_lines.append(f"- Precio: {featured.get('precio', 'Sin precio')}")
            answer_lines.append(f"- Stock: {featured.get('stock', 'Sin stock')}")

        related = result.get("related_products") or []
        if related:
            answer_lines.append("")
            answer_lines.append("Productos relacionados:")
            for item in related[:5]:
                answer_lines.append(f"- {item.get('nombre', 'Producto')}")

        suggestions = result.get("suggestions") or []
        if suggestions:
            answer_lines.append("")
            answer_lines.append("Siguientes consultas sugeridas:")
            for item in suggestions[:4]:
                answer_lines.append(f"- {item}")

        tool_log = ToolExecution(
            tool_name=faq_tool.name,
            tool_input={"question": user_message},
            tool_output=json.dumps(result, ensure_ascii=False, default=str)[:4000],
            success=True,
        )

        return {
            "agent": self.name,
            "answer": "\n".join(answer_lines).strip(),
            "next_action": "done",
            "tools_used": [tool_log],
            "notes": [
                "Se consulto el modulo FAQ IA del proyecto EVA1.",
                "La respuesta se construyo desde FaqAgent.",
            ],
        }


faq_agent = FaqAgent()