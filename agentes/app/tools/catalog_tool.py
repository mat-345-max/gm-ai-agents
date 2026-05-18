from __future__ import annotations

from typing import Any

import httpx

from app.config import settings


class CatalogTool:
    name = "catalog_lookup"
    description = (
        "Consulta el catalogo real de GM-COMPONENTS desde la API externa "
        "y permite filtrar por categoria, nombre o marca."
    )

    async def run(
        self,
        query: str = "",
        category: str = "",
        brand: str = "",
        limit: int = 10,
    ) -> dict[str, Any]:
        timeout = httpx.Timeout(settings.request_timeout_seconds)

        async with httpx.AsyncClient(timeout=timeout) as client:
            response = await client.get(settings.catalog_api_url)
            response.raise_for_status()
            products = response.json()

        normalized_query = query.strip().lower()
        normalized_category = category.strip().lower()
        normalized_brand = brand.strip().lower()

        filtered: list[dict[str, Any]] = []

        for product in products:
            nombre = str(product.get("nombre", "")).lower()
            categoria = str(product.get("categoria", "")).lower()
            descripcion = str(product.get("descripcion", "")).lower()

            matches_query = (
                not normalized_query
                or normalized_query in nombre
                or normalized_query in categoria
                or normalized_query in descripcion
            )

            matches_category = (
                not normalized_category
                or normalized_category in categoria
            )

            matches_brand = (
                not normalized_brand
                or normalized_brand in nombre
                or normalized_brand in descripcion
            )

            if matches_query and matches_category and matches_brand:
                filtered.append(
                    {
                        "id": product.get("id"),
                        "categoria": product.get("categoria"),
                        "nombre": product.get("nombre"),
                        "descripcion": product.get("descripcion"),
                        "precio": product.get("precio"),
                        "stock": product.get("stock"),
                        "image": product.get("image"),
                    }
                )

        return {
            "tool": self.name,
            "source": settings.catalog_api_url,
            "total_found": len(filtered),
            "items": filtered[: max(1, limit)],
        }


catalog_tool = CatalogTool()
