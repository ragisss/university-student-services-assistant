"""Deterministic student-service rules for the synthetic hackathon demo."""

import math
import re

from .database import get_student_profile


DEMO_PROFILES = {
    "STU-001": {
        "leave_days_available": 5,
        "classes_attended": 36,
        "classes_held": 50,
        "attendance_minimum": 75,
    }
}


def _get_profile(student_id: str) -> dict | None:
    return get_student_profile(student_id) or DEMO_PROFILES.get(student_id.upper())


def _tool_result(answer: str, rule_id: str, title: str, snippet: str) -> dict:
    return {
        "answer": answer,
        "route": "deterministic_service_tool",
        "citations": [
            {
                "id": rule_id,
                "title": title,
                "source": "Synthetic student service rule",
                "snippet": snippet,
            }
        ],
        "model": "rule-registry",
        "fallback": False,
    }


def _matches_leave_balance(question: str) -> bool:
    query = question.lower()
    personal_balance = any(
        phrase in query
        for phrase in (
            "leave balance",
            "my leave",
            "how many leave days do i have",
        )
    )
    leave_request = bool(re.search(r"\b(request|take)\s+leave\b", query))
    return personal_balance or leave_request


def _leave_balance(student_id: str, question: str) -> dict:
    profile = _get_profile(student_id)
    if profile is None:
        return _tool_result(
            f"No synthetic profile was found for {student_id}. Add the record before checking its leave balance.",
            "rule:leave-balance-v1",
            "Demo leave balance rule",
            "No real student record was queried or changed.",
        )

    available = profile["leave_days_available"]
    requested_match = re.search(r"\b(\d{1,2})\s*days?\b", question.lower())
    requested = int(requested_match.group(1)) if requested_match else None
    if requested is None:
        answer = f"The synthetic profile has {available} leave days available."
    elif requested <= available:
        answer = (
            f"A {requested}-day request is within the {available}-day demo balance. "
            "This is only a balance check; it does not submit or approve leave."
        )
    else:
        answer = (
            f"A {requested}-day request exceeds the {available}-day demo balance "
            f"by {requested - available} day(s)."
        )
    return _tool_result(
        answer,
        "rule:leave-balance-v1",
        "Demo leave balance rule",
        f"Synthetic {student_id.upper()} leave balance: {available} days. No real request is submitted.",
    )


def _matches_attendance_calculation(question: str) -> bool:
    query = question.lower()
    has_class_counts = re.search(r"\b\d{1,3}\s*(?:out of|/|of)\s*\d{1,3}\b", query)
    if has_class_counts:
        return True
    policy_intent = any(
        phrase in query
        for phrase in ("policy", "requirement", "required", "minimum", "exception", "shortage")
    )
    if policy_intent:
        return False
    asks_about_personal_attendance = any(
        phrase in query
        for phrase in ("my attendance", "current attendance", "attendance percentage")
    )
    return "attendance" in query and asks_about_personal_attendance


def _attendance_calculation(student_id: str, question: str) -> dict:
    profile = _get_profile(student_id)
    attended = profile["classes_attended"] if profile else 0
    held = profile["classes_held"] if profile else 0
    minimum = profile["attendance_minimum"] if profile else 75

    counts = re.search(r"\b(\d{1,3})\s*(?:out of|/|of)\s*(\d{1,3})\b", question.lower())
    if counts:
        attended, held = int(counts.group(1)), int(counts.group(2))
    elif profile is None:
        return _tool_result(
            f"No synthetic profile was found for {student_id}. You can add a record or provide attended and held class counts, such as ‘36 out of 50’.",
            "rule:attendance-v1",
            "Demo attendance calculation",
            "Attendance is classes attended divided by classes held; the demo minimum is 75%.",
        )

    if held <= 0 or attended < 0 or attended > held:
        answer = "Please provide valid counts: classes held must be above zero, and attended classes cannot exceed classes held."
    else:
        current = attended / held * 100
        answer = f"Attendance is {current:.1f}% ({attended} of {held} classes). The synthetic demo minimum is {minimum}%."
        if current < minimum:
            numerator = minimum * held - 100 * attended
            needed = math.ceil(numerator / (100 - minimum))
            answer += f" Attend at least {needed} consecutive future classes with no absences to reach the minimum."
        else:
            answer += " This is at or above the demo minimum."

    return _tool_result(
        answer,
        "rule:attendance-v1",
        "Demo attendance calculation",
        f"Formula: classes attended / classes held. Synthetic demo minimum: {minimum}%.",
    )


# Ordered registry: specific service requests are handled before policy retrieval.
SERVICE_TOOL_REGISTRY = [
    {
        "name": "leave_balance",
        "matches": _matches_leave_balance,
        "run": _leave_balance,
    },
    {
        "name": "attendance_calculation",
        "matches": _matches_attendance_calculation,
        "run": _attendance_calculation,
    },
]


def run_service_tool(student_id: str, question: str) -> dict | None:
    """Return the first matching deterministic result, or None for policy RAG."""
    for tool in SERVICE_TOOL_REGISTRY:
        if tool["matches"](question):
            return tool["run"](student_id, question)
    return None
