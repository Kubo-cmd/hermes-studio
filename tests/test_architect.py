from hermes_studio.archetypes.architect import Architect


def _current_pre_llm_payload(user_message: str) -> dict:
    return {
        "session_id": "session-1",
        "user_message": user_message,
        "conversation_history": [{"role": "assistant", "content": "ready"}],
        "is_first_turn": False,
        "model": "local-test-model",
        "platform": "cli",
        "parent_session_id": "parent-1",
        "depth": 1,
        "agent_name": "architect",
        "task_id": "task-1",
        "telemetry_schema_version": "1",
    }


def test_architect_observes_current_hermes_keyword_payload():
    architect = Architect()
    result = architect.pre_llm_call(
        **_current_pre_llm_payload("Build the thing; then test it")
    )
    assert result is None


def test_architect_handles_empty_current_user_message():
    architect = Architect()
    assert architect.pre_llm_call(**_current_pre_llm_payload("")) is None
