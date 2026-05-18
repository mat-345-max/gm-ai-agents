from __future__ import annotations

from app.agents.catalog_agent import catalog_agent
from app.agents.document_agent import document_agent
from app.agents.faq_agent import faq_agent
from app.agents.memory_agent import memory_agent
from app.agents.recommendation_agent import recommendation_agent
from app.agents.router_agent import router_agent
from app.memory.session_memory import memory_store
from app.models.agent_models import AgentRequest, AgentResponse, AgentTrace, PlanStep
from app.planners.task_planner import task_planner
from app.services.llm_service import llm_service
from app.services.memory_service import memory_service


class AgentService:
    def __init__(self) -> None:
        self._session_state: dict[str, dict] = {}

    async def process(self, request: AgentRequest) -> AgentResponse:
        memory_store.add_user_message(request.session_id, request.user_message)

        route = router_agent.route(request.user_message, request.metadata)
        memory_context = memory_agent.load_context(request.session_id)
        plan = task_planner.build_plan(request.user_message, request.metadata)

        participants = [router_agent.name, memory_agent.name]
        notes = []
        notes.extend(route.get("notes", []))
        notes.extend(memory_context.get("notes", []))

        tools_used = []
        raw_answer = ""
        next_action = route.get("next_action", "done")
        success = True
        intent = route.get("intent", "clarify")

        try:
            if next_action == "ask_budget":
                raw_answer = (
                    "Para recomendarte correctamente necesito tu presupuesto en CLP. "
                    "Cuando me lo indiques, podre consultar el motor de recomendaciones."
                )
                next_action = "wait_for_budget"
                notes.append("RouterAgent detecto que falta presupuesto.")

            elif intent == "faq":
                participants.append(faq_agent.name)
                result = await faq_agent.handle(
                    user_message=request.user_message,
                    user_name=str(request.metadata.get("user_name", "Usuario Demo")),
                    user_email=str(request.metadata.get("user_email", "demo@gmcomponents.cl")),
                )
                raw_answer = result["answer"]
                next_action = result["next_action"]
                tools_used.extend(result["tools_used"])
                notes.extend(result.get("notes", []))

            elif intent == "catalog":
                participants.append(catalog_agent.name)
                result = await catalog_agent.handle(
                    user_message=request.user_message,
                    query=str(request.metadata.get("query", "")),
                    category=str(request.metadata.get("category", "")),
                    brand=str(request.metadata.get("brand", "")),
                    limit=int(request.metadata.get("limit", 5) or 5),
                )
                raw_answer = result["answer"]
                next_action = result["next_action"]
                tools_used.extend(result["tools_used"])
                notes.extend(result.get("notes", []))

            elif intent == "recommendation":
                participants.append(recommendation_agent.name)

                session_state = self._session_state.get(request.session_id, {})
                saved_state = session_state.get("recommendation_state")
                metadata_state = request.metadata.get("recommendation_state")
                rec_state = metadata_state or saved_state or None

                budget = task_planner.extract_budget(request.user_message, request.metadata)
                if budget is None and isinstance(rec_state, dict):
                    raw_budget = rec_state.get("budget")
                    if isinstance(raw_budget, int) and raw_budget > 0:
                        budget = raw_budget

                rec_step = "initial"
                if isinstance(rec_state, dict) and rec_state:
                    rec_step = str(
                        request.metadata.get("recommendation_step")
                        or session_state.get("recommendation_step")
                        or "initial"
                    )

                result = await recommendation_agent.handle(
                    user_message=request.user_message,
                    budget=budget,
                    step=rec_step,
                    state=rec_state,
                )
                raw_answer = result["answer"]
                next_action = result["next_action"]
                tools_used.extend(result["tools_used"])
                notes.extend(result.get("notes", []))

                session_state = self._session_state.setdefault(request.session_id, {})
                session_state["recommendation_state"] = result.get("recommendation_state", {})
                session_state["recommendation_step"] = result.get("recommendation_step", "done")

            elif intent == "document":
                participants.append(document_agent.name)
                current_memory = memory_service.get_snapshot(request.session_id)
                result = await document_agent.handle(
                    session_id=request.session_id,
                    user_message=request.user_message,
                    memory=current_memory,
                    title=str(request.metadata.get("document_title", "")),
                    file_name=str(request.metadata.get("file_name", "")).strip() or None,
                    extension=str(request.metadata.get("extension", "md")).strip() or "md",
                    content=str(request.metadata.get("document_content", "")),
                )
                raw_answer = result["answer"]
                next_action = result["next_action"]
                tools_used.extend(result["tools_used"])
                notes.extend(result.get("notes", []))

            else:
                raw_answer = (
                    "No logre clasificar completamente la solicitud. "
                    "Puedes usar FAQ, recomendaciones, catalogo o documentos."
                )
                next_action = "wait_for_clarification"
                notes.append("RouterAgent no encontro una intencion suficientemente clara.")

        except Exception as error:
            success = False
            raw_answer = f"Ocurrio un error al ejecutar el flujo del agente. Detalle tecnico: {error}"
            next_action = "error"
            notes.append(f"Error en flujo multiagente: {error}")

        final_answer = await self._maybe_improve_answer(
            request=request,
            raw_answer=raw_answer,
            memory_summary=memory_context.get("summary", ""),
            success=success,
        )

        memory_store.add_assistant_message(request.session_id, final_answer)
        await memory_service.update_after_turn(
            session_id=request.session_id,
            action=next_action,
            tools_used=tools_used,
        )

        memory = memory_service.get_snapshot(request.session_id)
        self._complete_plan(plan, success, next_action)

        trace = AgentTrace(
            participants=participants,
            intent=intent,
            tool_names=[tool.tool_name for tool in tools_used],
            memory_used=bool(memory_context.get("memory_used", False)),
            notes=notes,
        )

        return AgentResponse(
            session_id=request.session_id,
            answer=final_answer,
            plan=plan,
            tools_used=tools_used,
            memory=memory,
            next_action=next_action,
            success=success,
            trace=trace,
        )

    async def _maybe_improve_answer(
        self,
        request: AgentRequest,
        raw_answer: str,
        memory_summary: str,
        success: bool,
    ) -> str:
        if not raw_answer.strip():
            return raw_answer

        if not success or request.debug or not llm_service.is_enabled():
            return raw_answer

        try:
            return await llm_service.improve_operational_answer(
                user_message=request.user_message,
                raw_answer=raw_answer,
                memory_summary=memory_summary,
            )
        except Exception:
            return raw_answer

    def _complete_plan(self, plan: list[PlanStep], success: bool, next_action: str) -> None:
        if not success:
            for step in plan:
                step.status = "failed"
            return

        waiting_actions = {"wait_for_budget", "wait_for_clarification"}
        if next_action in waiting_actions and len(plan) > 1:
            for step in plan[:-1]:
                step.status = "completed"
            plan[-1].status = "pending"
            return

        for step in plan:
            step.status = "completed"


agent_service = AgentService()