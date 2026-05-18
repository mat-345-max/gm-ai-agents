from __future__ import annotations

import json
import re
import unicodedata
from typing import Any

from app.models.agent_models import ToolExecution
from app.tools.catalog_tool import catalog_tool
from app.tools.recommendation_tool import recommendation_tool


class RecommendationAgent:
    name = "RecommendationAgent"

    async def handle(
        self,
        user_message: str,
        budget: int | None = None,
        step: str = "initial",
        state: dict[str, Any] | None = None,
    ) -> dict:
        result = await recommendation_tool.run(
            message=user_message,
            budget=budget,
            step=step,
            state=state,
        )

        suggestions = result.get("suggestions") or []

        if not suggestions:
            suggestions = await self._catalog_fallback(user_message, budget)
            result["suggestions"] = suggestions
            result["mode"] = "result"
            result["answer"] = self._fallback_answer(user_message, budget, suggestions)

        suggestions = self._filter_by_budget(suggestions, budget)
        suggestions = await self._enrich_products_with_catalog_images(
        suggestions,
        user_message,
       )
        result["suggestions"] = suggestions

        answer = self._format_answer(result, budget, suggestions)

        tool_log = ToolExecution(
            tool_name=recommendation_tool.name,
            tool_input={
                "message": user_message,
                "budget": budget,
                "step": step,
                "state": state or {},
            },
            tool_output=json.dumps(result, ensure_ascii=False, default=str)[:4000],
            success=True,
        )

        return {
            "agent": self.name,
            "answer": answer,
            "next_action": result.get("next_step") or "done",
            "tools_used": [tool_log],
            "recommendation_state": result.get("state") or {},
            "recommendation_step": result.get("next_step") or "done",
            "notes": [
                "RecommendationAgent uso presupuesto antes de consultar.",
                "Se consulto el backend principal de recomendaciones.",
                "Si el backend no entrego productos, se uso catalogo como respaldo.",
            ],
        }

    async def _enrich_products_with_catalog_images(
        self,
        products: list[dict[str, Any]],
        user_message: str,
    ) -> list[dict[str, Any]]:
        if not products:
            return products

        queries = self._build_catalog_queries(user_message)
        for product in products:
            name = str(product.get("nombre") or product.get("name") or "").strip()
            if name:
                queries.append(name)

        catalog_items: list[dict[str, Any]] = []
        seen: set[str] = set()

        for query in list(dict.fromkeys(queries)):
            result = await catalog_tool.run(query=query, limit=12)
            for item in result.get("items") or []:
                key = str(item.get("id") or item.get("nombre") or "").strip().lower()
                if key and key not in seen:
                    seen.add(key)
                    catalog_items.append(item)

        enriched: list[dict[str, Any]] = []

        for product in products:
            if product.get("image"):
                enriched.append(product)
                continue

            matched = self._find_catalog_match(product, catalog_items)
            if matched:
                merged = {
                    **matched,
                    **product,
                    "image": matched.get("image") or product.get("image"),
                    "descripcion": product.get("descripcion") or matched.get("descripcion"),
                    "categoria": product.get("categoria") or matched.get("categoria"),
                    "precio": product.get("precio") or matched.get("precio"),
                    "stock": product.get("stock") or matched.get("stock"),
                }
                enriched.append(merged)
            else:
                enriched.append(product)

        return enriched

    def _find_catalog_match(
        self,
        product: dict[str, Any],
        catalog_items: list[dict[str, Any]],
    ) -> dict[str, Any] | None:
        product_name = self._normalize(str(product.get("nombre") or product.get("name") or ""))

        if not product_name:
            return catalog_items[0] if catalog_items else None

        for item in catalog_items:
            item_name = self._normalize(str(item.get("nombre") or ""))
            if item_name and (item_name in product_name or product_name in item_name):
                return item

        product_tokens = set(product_name.split())

        best_match = None
        best_score = 0

        for item in catalog_items:
            item_name = self._normalize(str(item.get("nombre") or ""))
            item_tokens = set(item_name.split())
            score = len(product_tokens.intersection(item_tokens))

            if score > best_score:
                best_match = item
                best_score = score

        return best_match if best_score >= 1 else None

    def _build_catalog_queries(self, user_message: str) -> list[str]:
        text = self._normalize(user_message)
        queries: list[str] = []

        model_tokens = re.findall(r"(rtx\s*\d{3,4}|gtx\s*\d{3,4}|rx\s*\d{3,4}|i[3579]\s*\d{3,5}|ryzen\s*\d)", text)
        for token in model_tokens:
            queries.append(token.replace(" ", ""))

        if "nvidia" in text or "rtx" in text or "gtx" in text:
            queries.append("nvidia")

        if "amd" in text or re.search(r"\brx\s*\d", text):
            queries.append("amd")

        if any(term in text for term in ["grafica", "graficas", "tarjeta grafica", "gpu", "video", "gaming"]):
            queries.extend(["grafica", "tarjeta"])

        if any(term in text for term in ["procesador", "procesadores", "cpu", "ryzen", "intel"]):
            queries.extend(["procesador", "cpu"])

        if any(term in text for term in ["ram", "memoria"]):
            queries.extend(["ram", "memoria"])

        if any(term in text for term in ["ssd", "disco", "almacenamiento", "nvme"]):
            queries.extend(["ssd", "nvme"])

        if any(term in text for term in ["placa", "placa madre", "motherboard"]):
            queries.extend(["placa", "motherboard"])

        if any(term in text for term in ["gabinete", "case"]):
            queries.extend(["gabinete", "case"])

        if not queries:
            queries.append(user_message)

        return list(dict.fromkeys(query.strip() for query in queries if query.strip()))

    def _format_answer(
        self,
        result: dict[str, Any],
        budget: int | None,
        suggestions: list[dict[str, Any]],
    ) -> str:
        base_answer = str(result.get("answer", "")).strip()

        if not suggestions:
            return (
                base_answer
                or "No encontre una opcion concreta dentro del presupuesto indicado. Prueba con otro presupuesto o una categoria mas amplia."
            )

        budget_text = f" dentro de tu presupuesto de CLP {budget:,}".replace(",", ".") if budget else ""
        lines = [f"Estas son las mejores opciones que encontre{budget_text}:"]

        for product in suggestions[:5]:
            lines.append(
                f"- {product.get('nombre', 'Producto')} | "
                f"Precio: {product.get('precio', 'N/D')} | "
                f"Stock: {product.get('stock', 'N/D')}"
            )

        return "\n".join(lines).strip()

    def _fallback_answer(
        self,
        user_message: str,
        budget: int | None,
        suggestions: list[dict[str, Any]],
    ) -> str:
        if suggestions:
            budget_text = f" y presupuesto de CLP {budget:,}".replace(",", ".") if budget else ""
            return f"Busque en el catalogo productos relacionados con tu solicitud{budget_text}."

        return "No encontre productos claros para esa busqueda en este intento."

    def _filter_by_budget(
        self,
        products: list[dict[str, Any]],
        budget: int | None,
    ) -> list[dict[str, Any]]:
        if not budget:
            return products

        filtered = []
        for product in products:
            price = self._to_number(product.get("precio"))
            if price == 0 or price <= budget:
                filtered.append(product)

        return filtered

    def _to_number(self, value: Any) -> int:
        digits = "".join(ch for ch in str(value or "") if ch.isdigit())
        return int(digits) if digits else 0

    def _normalize(self, value: str) -> str:
        text = unicodedata.normalize("NFD", str(value or ""))
        text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
        return re.sub(r"\s+", " ", text.lower()).strip()


recommendation_agent = RecommendationAgent()