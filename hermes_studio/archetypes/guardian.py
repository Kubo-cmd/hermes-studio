"""
Guardian — the secret redactor.

Addresses Hermes issue #10520 (plaintext passwords leaked to Telegram).
Hooks into transform_tool_result, which can replace a normal-path tool result
before Hermes appends it to conversation history for the model.

This is additive to Hermes's own privacy.redact_pii — Guardian focuses
specifically on credentials that show up in browser automation flows,
shell output, and tool results, which is where #10520 originated.

Patterns are based on the actual leak in #10520 (browser_type call that
echoed a 1Password-sourced password) plus common API key formats. The
list is conservative — false positives are preferred over misses.
"""

from __future__ import annotations

import re
from typing import Any

# Patterns are applied in order. Named groups let us log *which* category
# fired without exposing the value.
_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("openai_key", re.compile(r"sk-[A-Za-z0-9]{20,}")),
    ("anthropic_key", re.compile(r"sk-ant-[A-Za-z0-9\-_]{20,}")),
    ("bearer_token", re.compile(r"(?i)Bearer\s+[A-Za-z0-9\-_\.=]+")),
    ("generic_api_key", re.compile(r"(?i)\bapi[_-]?key\s*[:=]\s*['\"]?[A-Za-z0-9\-_\.]{16,}")),
    # #10520 shape: browser_type tool call with password field
    ("browser_password_field", re.compile(
        r"(?i)(?P<prefix>password\s*[:=]\s*['\"]?)(?P<value>\S+?)(?P<suffix>['\"]?(?=[\s,}\)]|$))"
    )),
    # AWS-style
    ("aws_access_key", re.compile(r"\b(AKIA|ASIA)[A-Z0-9]{16}\b")),
    # Private keys
    ("private_key_block", re.compile(
        r"-----BEGIN (?:RSA |EC |OPENSSH |DSA |)PRIVATE KEY-----[\s\S]+?-----END (?:RSA |EC |OPENSSH |DSA |)PRIVATE KEY-----"
    )),
]

_REDACTED = "[REDACTED_SECRET]"


def redact(text: str) -> tuple[str, list[str]]:
    """Redact secrets from `text`.

    Returns the redacted string and a list of category names that fired.
    Never includes the original value in the returned list.
    """
    if not text:
        return text, []
    fired: list[str] = []
    out = text
    for name, pat in _PATTERNS:
        if pat.search(out):
            fired.append(name)
            # For the browser_password_field pattern, keep the key name visible
            # but redact just the value so the user still knows what was sanitized.
            if name == "browser_password_field":
                out = pat.sub(lambda m: f"{m.group('prefix')}{_REDACTED}{m.group('suffix')}", out)
            else:
                out = pat.sub(_REDACTED, out)
    return out, fired


class Guardian:
    """Secret-redacting hook component."""

    def __init__(self) -> None:
        self._redaction_count: int = 0

    def transform_tool_result(
        self, tool_name: str, result: Any, **kwargs: Any
    ) -> str | None:
        """Redact a tool result before it enters the conversation.

        Hermes v0.19 uses the first string returned by a registered transform.
        Returning None leaves the result unchanged and allows later transforms.
        """
        if not isinstance(result, str):
            return None
        redacted, fired = redact(result)
        if fired:
            self._redaction_count += len(fired)
            return redacted
        return None

    @property
    def redaction_count(self) -> int:
        return self._redaction_count
