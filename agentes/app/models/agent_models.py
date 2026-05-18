from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


MessageRole = Literal["system", "user", "assistant", "tool"]
PlanStatus = Literal["pending", "completed", "failed", "skipped"]


class AgentMessage(BaseModel):
    role: MessageRole
    content: str = Field(..., min_length=1)
    created_at: datetime = Field(default_factory=datetime.utcnow)


class PlanStep(BaseModel):
    step_number: int = Field(..., ge=1)
    title: str = Field(..., min_length=1)
    description: str = ""
    status: PlanStatus = "pending"


class ToolExecution(BaseModel):
    tool_name: str = Field(..., min_length=1)
    tool_input: dict[str, Any] = Field(default_factory=dict)
    tool_output: str = ""
    success: bool = True


class MemorySnapshot(BaseModel):
    session_id: str = Field(..., min_length=1)
    turns: list[AgentMessage] = Field(default_factory=list)
    summary: str = ""


class AgentTrace(BaseModel):
    participants: list[str] = Field(default_factory=list)
    intent: str = ""
    tool_names: list[str] = Field(default_factory=list)
    memory_used: bool = False
    notes: list[str] = Field(default_factory=list)


class AgentRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    user_message: str = Field(..., min_length=1)
    user_id: str | None = None
    debug: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)


class AgentResponse(BaseModel):
    session_id: str
    answer: str
    plan: list[PlanStep] = Field(default_factory=list)
    tools_used: list[ToolExecution] = Field(default_factory=list)
    memory: MemorySnapshot | None = None
    next_action: str = ""
    success: bool = True
    trace: AgentTrace | None = None