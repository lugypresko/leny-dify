from __future__ import annotations

import re
from dataclasses import dataclass, field


@dataclass(slots=True)
class MissionSpec:
    task_type: str
    goal: str | None = None
    target_audience: str | None = None
    constraints: list[str] = field(default_factory=list)
    deliverable: str | None = None
    missing_fields: list[str] = field(default_factory=list)
    is_ready: bool = False


def _normalize_message(message: str) -> str:
    return " ".join(message.strip().split())


def _extract_goal(normalized: str) -> str | None:
    lowered = normalized.lower()
    if "לידים" in normalized or "leads" in lowered:
        return "leads"
    if "brand" in lowered or "מותג" in normalized:
        return "brand"
    if "hiring" in lowered or "גיוס" in normalized:
        return "hiring"
    return None


def _extract_target_audience(normalized: str) -> str | None:
    match = re.search(r"(?:עבור|for)\s+(.+)$", normalized, re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return None


def build_mission_spec(message: str) -> MissionSpec:
    normalized = _normalize_message(message)
    lowered = normalized.lower()

    if "אסטרטגיית שיווק" in normalized or "marketing strategy" in lowered:
        task_type = "marketing_strategy"
        deliverable = "marketing strategy"
    else:
        task_type = "general_mission"
        deliverable = None

    goal = _extract_goal(normalized)
    target_audience = _extract_target_audience(normalized)

    missing_fields: list[str] = []
    if goal is None:
        missing_fields.append("goal")
    if target_audience is None:
        missing_fields.append("target_audience")

    return MissionSpec(
        task_type=task_type,
        goal=goal,
        target_audience=target_audience,
        deliverable=deliverable,
        missing_fields=missing_fields,
        is_ready=not missing_fields,
    )
