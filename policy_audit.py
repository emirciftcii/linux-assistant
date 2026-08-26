#!/usr/bin/env python3

import subprocess

from typing import Callable, Optional

from command_policy import PolicyDecision


LOGGER_TAG = "linux-assistant-policy"


class PolicyAuditError(RuntimeError):
    """Politika kararı sistem günlüğüne yazılamadığında oluşur."""


def sanitize_log_value(value: str) -> str:
    """Satır enjeksiyonunu engellemek için log değerini temizler."""

    return " ".join(value.split())


def format_policy_event(
    decision: PolicyDecision,
) -> str:
    """Politika kararını tek satırlık yapılandırılmış olaya dönüştürür."""

    result = "allowed" if decision.allowed else "denied"

    confirmation = (
        "required"
        if decision.requires_confirmation
        else "not-required"
    )

    username = sanitize_log_value(decision.username)
    action = sanitize_log_value(decision.action)
    reason = sanitize_log_value(decision.reason)

    return (
        "event=command_policy "
        f"user={username} "
        f"action={action} "
        f"result={result} "
        f"confirmation={confirmation} "
        f'reason="{reason}"'
    )


def write_policy_audit(
    decision: PolicyDecision,
    runner: Optional[Callable] = None,
) -> None:
    """Politika kararını logger üzerinden sistem günlüğüne gönderir."""

    command_runner = runner or subprocess.run
    priority = (
        "authpriv.warning"
        if not decision.allowed
        else "authpriv.notice"
    )

    result = command_runner(
        [
            "logger",
            "--priority",
            priority,
            "--tag",
            LOGGER_TAG,
            "--",
            format_policy_event(decision),
        ],
        capture_output=True,
        text=True,
        timeout=3,
        check=False,
    )

    if result.returncode != 0:
        error_message = (
            result.stderr.strip()
            or "logger bilinmeyen bir hata döndürdü."
        )

        raise PolicyAuditError(
            f"Politika olayı kaydedilemedi: {error_message}"
        )
