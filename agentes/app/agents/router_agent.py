from __future__ import annotations

from typing import Any

from app.planners.task_planner import task_planner


class RouterAgent:
    name = "RouterAgent"

    def route(self, user_message: str, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        detected_intent = task_planner.detect_intent(user_message, metadata)
        next_action = task_planner.decide_next_action(user_message, metadata)
        budget = task_planner.extract_budget(user_message, metadata)

        return {
            "agent": self.name,
            "intent": detected_intent,
            "next_action": next_action,
            "budget": budget,
            "notes": [
                f"Intent detectado: {detected_intent}",
                f"Accion decidida: {next_action}",
            ],
        }


router_agent = RouterAgent()