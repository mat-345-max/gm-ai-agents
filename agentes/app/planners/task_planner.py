from __future__ import annotations

import re
import unicodedata
from typing import Any

from app.config import settings
from app.models.agent_models import PlanStep


class TaskPlanner:
    def build_plan(
        self,
        user_message: str,
        metadata: dict[str, Any] | None = None,
    ) -> list[PlanStep]:
        intent = self.detect_intent(user_message, metadata)
        budget = self.extract_budget(user_message, metadata)

        if intent == "recommendation":
            steps = [
                self._step(1, "Analizar necesidad", "Identificar componente, contexto y objetivo del usuario."),
                self._step(2, "Revisar memoria", "Recuperar contexto previo de la sesion para no repetir preguntas."),
            ]

            if budget is None:
                steps.append(
                    self._step(
                        3,
                        "Solicitar presupuesto",
                        "Pedir presupuesto en CLP antes de consultar el motor de recomendaciones.",
                    )
                )
                steps.append(
                    self._step(
                        4,
                        "Esperar datos faltantes",
                        "Detener la ejecucion hasta recibir presupuesto u otros datos clave.",
                    )
                )
            else:
                steps.append(
                    self._step(
                        3,
                        "Consultar recomendador",
                        "Invocar la API de recomendaciones de GM-COMPONENTS con presupuesto y contexto.",
                    )
                )
                steps.append(
                    self._step(
                        4,
                        "Sintetizar respuesta",
                        "Explicar el resultado y proponer siguiente accion util para el usuario.",
                    )
                )

            return steps[: settings.max_plan_steps]

        if intent == "faq":
            steps = [
                self._step(1, "Clasificar consulta", "Determinar si la pregunta es de tienda, stock, categoria o producto."),
                self._step(2, "Revisar memoria", "Recuperar contexto previo para mantener continuidad."),
                self._step(3, "Consultar FAQ IA", "Invocar la API FAQ existente del proyecto EVA1."),
                self._step(4, "Responder con contexto", "Entregar respuesta clara y consistente con los datos recuperados."),
            ]
            return steps[: settings.max_plan_steps]

        if intent == "catalog":
            steps = [
                self._step(1, "Identificar filtro", "Determinar categoria, marca o termino de busqueda."),
                self._step(2, "Consultar catalogo", "Invocar la API del catalogo real de GM-COMPONENTS."),
                self._step(3, "Ordenar resultados", "Reducir ruido y mostrar opciones relevantes."),
                self._step(4, "Responder", "Devolver hallazgos de forma estructurada y util."),
            ]
            return steps[: settings.max_plan_steps]

        if intent == "document":
            steps = [
                self._step(1, "Entender encargo", "Identificar el objetivo del documento solicitado."),
                self._step(2, "Reunir insumos", "Recopilar la informacion disponible desde memoria o herramientas."),
                self._step(3, "Redactar borrador", "Generar un documento claro y reutilizable."),
                self._step(4, "Guardar salida", "Persistir el documento en la carpeta output."),
            ]
            return steps[: settings.max_plan_steps]

        steps = [
            self._step(1, "Aclarar solicitud", "Pedir una precision minima para decidir la herramienta correcta."),
            self._step(2, "Esperar contexto", "No ejecutar herramientas hasta reducir la ambiguedad."),
        ]
        return steps[: settings.max_plan_steps]

    def decide_next_action(
        self,
        user_message: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        intent = self.detect_intent(user_message, metadata)
        budget = self.extract_budget(user_message, metadata)

        if intent == "recommendation" and budget is None:
            return "ask_budget"

        if intent == "recommendation":
            return "use_recommendation_tool"

        if intent == "faq":
            return "use_faq_tool"

        if intent == "catalog":
            return "use_catalog_tool"

        if intent == "document":
            return "use_writer_tool"

        return "ask_clarification"

    def detect_intent(
        self,
        user_message: str,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        text = self._normalize(user_message)
        meta = metadata or {}

        if meta.get("force_intent") in {"faq", "catalog", "recommendation", "document"}:
            return str(meta["force_intent"])

        recommendation_terms = {
            "recomienda", "recomendacion", "recomendar", "presupuesto", "quiero una",
            "quiero un", "grafica", "procesador", "ram", "placa madre", "gabinete",
            "gaming", "oficina", "edicion", "diseno grafico", "calidad precio",
        }
        faq_terms = {
            "que vende", "quienes son", "stock", "disponible", "disponibilidad",
            "tienen", "tiene", "gm components", "gm-components", "faq",
        }
        catalog_terms = {
            "catalogo", "lista", "listar", "mostrar productos", "productos",
            "marca", "categoria", "buscar", "busqueda",
        }
        document_terms = {
            "escribe", "redacta", "genera documento", "genera reporte", "guardar",
            "crea informe", "crear informe", "borrador", "documento",
        }

        if self._contains_any(text, document_terms):
            return "document"

        if self._contains_any(text, recommendation_terms):
            return "recommendation"

        if self._contains_any(text, faq_terms):
            return "faq"

        if self._contains_any(text, catalog_terms):
            return "catalog"

        return "clarify"

    def extract_budget(
        self,
        user_message: str,
        metadata: dict[str, Any] | None = None,
    ) -> int | None:
        meta = metadata or {}

        if isinstance(meta.get("budget"), int) and meta["budget"] > 0:
            return int(meta["budget"])

        digits = re.findall(r"\d[\d\.]*", user_message or "")
        if not digits:
            return None

        normalized_numbers: list[int] = []
        for raw in digits:
            cleaned = raw.replace(".", "").replace(",", "").strip()
            if cleaned.isdigit():
                value = int(cleaned)
                if value > 0:
                    normalized_numbers.append(value)

        if not normalized_numbers:
            return None

        return max(normalized_numbers)

    def _contains_any(self, text: str, terms: set[str]) -> bool:
        return any(term in text for term in terms)

    def _normalize(self, value: str) -> str:
        text = unicodedata.normalize("NFD", str(value or ""))
        text = "".join(ch for ch in text if unicodedata.category(ch) != "Mn")
        return re.sub(r"\s+", " ", text.lower()).strip()

    def _step(self, number: int, title: str, description: str) -> PlanStep:
        return PlanStep(
            step_number=number,
            title=title,
            description=description,
            status="pending",
        )


task_planner = TaskPlanner()
