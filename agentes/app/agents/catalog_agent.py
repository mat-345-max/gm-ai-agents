from __future__ import annotations

from app.models.agent_models import ToolExecution
from app.tools.catalog_tool import catalog_tool


class CatalogAgent:
    name = "CatalogAgent"

    async def handle(
        self,
        user_message: str,
        query: str = "",
        category: str = "",
        brand: str = "",
        limit: int = 5,
    ) -> dict:
        result = await catalog_tool.run(
            query=query or user_message,
            category=category,
            brand=brand,
            limit=limit,
        )

        items = result.get("items") or []
        total_found = int(result.get("total_found", 0) or 0)

        if not items:
            answer = "No encontre productos en el catalogo con ese criterio."
        else:
            lines = [f"Encontre {total_found} producto(s) en el catalogo."]
            for item in items[:5]:
                lines.append("")
                lines.append(f"- {item.get('nombre', 'Producto sin nombre')}")
                lines.append(f"  Categoria: {item.get('categoria', 'Sin categoria')}")
                lines.append(f"  Precio: {item.get('precio', 'Sin precio')}")
                lines.append(f"  Stock: {item.get('stock', 'Sin stock')}")
            answer = "\n".join(lines).strip()

        tool_log = ToolExecution(
            tool_name=catalog_tool.name,
            tool_input={
                "query": query or user_message,
                "category": category,
                "brand": brand,
                "limit": limit,
            },
            tool_output=str(result)[:4000],
            success=True,
        )

        return {
            "agent": self.name,
            "answer": answer,
            "next_action": "done",
            "tools_used": [tool_log],
            "notes": [
                "Se consulto el catalogo real de GM-COMPONENTS.",
                "La respuesta se construyo desde CatalogAgent.",
            ],
        }


catalog_agent = CatalogAgent()