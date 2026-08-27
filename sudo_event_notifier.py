#!/usr/bin/env python3

import json

from dataclasses import dataclass
from typing import AbstractSet, Optional

from sudo_alert_policy import evaluate_sudo_event
from sudo_event_parser import parse_sudo_message


@dataclass(frozen=True)
class SudoNotification:
    """Sistem günlüğüne gönderilecek yapılandırılmış bildirim."""

    priority: str
    payload: str


def build_sudo_notification(
    message: str,
    blacklisted_users: AbstractSet[str],
    timestamp: str = "",
    cursor: str = "",
) -> Optional[SudoNotification]:
    """Ham sudo mesajından sysadmin bildirimi üretir."""

    event = parse_sudo_message(message)

    if event is None:
        return None

    decision = evaluate_sudo_event(
        event,
        blacklisted_users,
    )

    if not decision.relevant:
        return None

    payload = {
        "command": event.command,
        "event": decision.event_type,
        "reason": decision.reason,
        "result": event.result,
        "sensitive_action": decision.sensitive_action,
        "source": "sudo",
        "target_user": event.target_user,
        "timestamp": timestamp,
        "tty": event.tty,
        "user": event.username,
        "working_directory": event.working_directory,
    }

    if cursor:
        payload["journal_cursor"] = cursor

    return SudoNotification(
        priority=f"authpriv.{decision.severity}",
        payload=json.dumps(
            payload,
            ensure_ascii=False,
            sort_keys=True,
        ),
    )
