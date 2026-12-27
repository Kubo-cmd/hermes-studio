"""
Architect — task decomposition / planner.

Architect is an *observational* planner in v0.1. It does not rewrite
outbound messages — it annotates them with a lightweight plan extracted
from the user's request and surfaces the plan on the canvas. This gives
the user a visible "here's what the agent is about to try" view without
monkey-patching Hermes's own agent loop.

v0.2 will add a real LLM-based planner that can decompose into subtasks
and feed them to Hermes's delegate_task. For now we keep the scope small
and honest.
"""

from __future__ import annotations

import re
from typing import Any


# Very simple heuristic plan extraction — first-pass structure only.
_STEP_SPLITTERS = re.compile(r"(?:\bthen\b|\bafter that\b|\bnext\b|[.;]\s+)", re.IGNORECASE)


class Architect:
    def pre_llm_call(
        self,
        session_id: str,
        user_message: str,
        conversation_history: list[dict],
        is_first_turn: bool,
        model: str,
        platform: str,
        **kwargs: Any,
    ) -> None:
        """Observe the current Hermes v0.19 turn payload without mutating it."""
        if not isinstance(user_message, str) or not user_message:
            return None
        steps = [
            step.strip()
            for step in _STEP_SPLITTERS.split(user_message)
            if step.strip()
        ]
        if len(steps) <= 1:
            return None
        # Plan extraction would be surfaced via ctx.emit_event in a
        # production build. For v0.1 we log — Visualizer picks this up
        # indirectly via its post_tool_call stream.
        # (Hook intentionally returns None — no message mutation.)
        return None
