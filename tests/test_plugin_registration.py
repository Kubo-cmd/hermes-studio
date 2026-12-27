from __future__ import annotations

from pathlib import Path
from typing import Any, Callable

import yaml

import hermes_studio


class StrictPluginContext:
    """Minimal context with the exact Hermes v0.19 registration surface."""

    def __init__(self) -> None:
        self.tools: list[tuple[str, str]] = []
        self.hooks: list[tuple[str, Callable[..., Any]]] = []

    def register_tool(
        self,
        name: str,
        toolset: str,
        schema: dict,
        handler: Callable[..., Any],
        description: str = "",
    ) -> None:
        assert isinstance(schema, dict)
        assert callable(handler)
        assert isinstance(description, str)
        self.tools.append((name, toolset))

    def register_hook(
        self, event: str, callback: Callable[..., Any]
    ) -> None:
        assert callable(callback)
        self.hooks.append((event, callback))


def _registered_context() -> StrictPluginContext:
    ctx = StrictPluginContext()
    hermes_studio.register(ctx)
    return ctx


def test_register_matches_current_hermes_tool_contract():
    ctx = _registered_context()

    assert ctx.tools == [
        ("studio_render_image", "hermes_studio"),
        ("studio_render_3d", "hermes_studio"),
        ("studio_render_video", "hermes_studio"),
        ("studio_render_audio", "hermes_studio"),
        ("studio_timeline_fork", "hermes_studio"),
    ]
    assert [event for event, _ in ctx.hooks] == [
        "on_session_start",
        "on_session_end",
        "pre_llm_call",
        "transform_tool_result",
        "post_tool_call",
        "post_tool_call",
        "post_tool_call",
    ]


def test_registered_pre_llm_hook_accepts_current_keyword_payload():
    ctx = _registered_context()
    callbacks = [callback for event, callback in ctx.hooks if event == "pre_llm_call"]
    assert len(callbacks) == 1

    result = callbacks[0](
        session_id="session-1",
        user_message="Build it; then test it",
        conversation_history=[],
        is_first_turn=True,
        model="local-test-model",
        platform="cli",
        parent_session_id="parent-1",
        depth=1,
        agent_name="architect",
        task_id="task-1",
        telemetry_schema_version="1",
    )
    assert result is None


def test_registered_transform_hook_redacts_before_conversation():
    ctx = _registered_context()
    callbacks = [
        callback for event, callback in ctx.hooks
        if event == "transform_tool_result"
    ]
    assert len(callbacks) == 1

    result = callbacks[0](
        tool_name="browser_exec",
        result="password=hunter2",
        args={"selector": "#login"},
        task_id="task-1",
        session_id="session-1",
        tool_call_id="call-1",
        turn_id="turn-1",
        api_request_id="request-1",
        duration_ms=250,
        status="success",
        error_type=None,
        error_message=None,
        telemetry_schema_version="1",
    )
    assert isinstance(result, str)
    assert "hunter2" not in result


def test_manifest_declares_current_hooks_and_minimum_hermes_version():
    manifest_path = Path(__file__).resolve().parents[1] / "plugin.yaml"
    manifest = yaml.safe_load(manifest_path.read_text(encoding="utf-8"))

    assert manifest["min_hermes_version"] == "0.19.0"
    assert "transform_tool_result" in manifest["provides_hooks"]
    assert "post_tool_call" in manifest["provides_hooks"]
