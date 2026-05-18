from __future__ import annotations

from typing import Any

from fastapi import APIRouter

from app.models.agent_models import AgentRequest, AgentResponse, MemorySnapshot
from app.planners.task_planner import task_planner
from app.services.agent_service import agent_service
from app.services.memory_service import memory_service


router = APIRouter(
    prefix="/agent",
    tags=["agent"],
)


@router.post("/plan")
async def preview_plan(payload: AgentRequest) -> dict[str, Any]:
    plan = task_planner.build_plan(
        payload.user_message,
        payload.metadata,
    )
    next_action = task_planner.decide_next_action(
        payload.user_message,
        payload.metadata,
    )
    detected_budget = task_planner.extract_budget(
        payload.user_message,
        payload.metadata,
    )
    detected_intent = task_planner.detect_intent(
        payload.user_message,
        payload.metadata,
    )

    return {
        "session_id": payload.session_id,
        "detected_intent": detected_intent,
        "detected_budget": detected_budget,
        "next_action": next_action,
        "plan": [step.model_dump() for step in plan],
    }


@router.post("/run", response_model=AgentResponse)
async def run_agent(payload: AgentRequest) -> AgentResponse:
    return await agent_service.process(payload)


@router.get("/memory/{session_id}", response_model=MemorySnapshot)
async def get_memory(session_id: str) -> MemorySnapshot:
    return memory_service.get_snapshot(session_id)


@router.post("/memory/{session_id}/persist")
async def persist_memory(session_id: str) -> dict[str, Any]:
    path = memory_service.persist_now(session_id)
    return {
        "ok": True,
        "session_id": session_id,
        "path": path,
    }


@router.delete("/memory/{session_id}")
async def clear_memory(session_id: str) -> dict[str, Any]:
    memory_service.clear(session_id)
    return {
        "ok": True,
        "session_id": session_id,
        "message": "Memory cleared",
    }