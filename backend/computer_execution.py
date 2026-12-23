"""Functional action reporting for the existing Windows interaction tools."""

from __future__ import annotations

import computer_use


def execute_observed_action(action: str, **arguments) -> dict:
    """Run once, then observe the result without assuming the goal was achieved."""
    try:
        result = computer_use.computer_action(action, **arguments)
    except Exception as exc:
        return {
            "success": False,
            "action": action,
            "error": str(exc)[:300],
            "verification": {"status": "not_observed"},
        }

    result = dict(result)
    if not result.get("success") or action == "wait":
        result["verification"] = {"status": "not_applicable"}
        return result

    try:
        observation = computer_use.observe_screen(include_screenshot=False)
    except Exception as exc:
        result["verification"] = {"status": "unavailable", "detail": str(exc)[:200]}
        return result

    # A new observation is evidence of the current state, not proof of a click,
    # typed text, navigation, or media playback having the requested effect.
    status = "observed"
    if action == "focus_window":
        target = str(arguments.get("target", "")).strip().casefold()
        if target and str(observation.get("active_window", "")).strip().casefold() == target:
            status = "verified"
    result["verification"] = {"status": status}
    result["observation"] = observation
    return result
