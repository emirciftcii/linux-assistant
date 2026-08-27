#!/usr/bin/env python3

from dataclasses import dataclass
from typing import Dict, Optional


DENIED_REASONS = (
    "command not allowed",
    "user not in sudoers",
    "not allowed to execute",
)


@dataclass(frozen=True)
class SudoEvent:
    """Bir sudo komut olayının ayrıştırılmış hâli."""

    username: str
    target_user: str
    command: str
    tty: str
    working_directory: str
    result: str
    reason: str


def parse_metadata(metadata_text: str) -> Dict[str, str]:
    """Noktalı virgülle ayrılmış sudo alanlarını sözlüğe dönüştürür."""

    fields: Dict[str, str] = {}

    for segment in metadata_text.split(" ; "):
        segment = segment.strip()

        if "=" not in segment:
            continue

        key, value = segment.split("=", 1)
        fields[key.strip().upper()] = value.strip()

    return fields


def parse_sudo_message(message: str) -> Optional[SudoEvent]:
    """Bir sudo journal mesajını komut olayına dönüştürür."""

    if not isinstance(message, str):
        return None

    normalized_message = message.strip()

    if not normalized_message or ":" not in normalized_message:
        return None

    username, remainder = normalized_message.split(":", 1)
    username = username.strip()
    remainder = remainder.strip()

    if not username:
        return None

    command_marker = " ; COMMAND="

    if command_marker not in remainder:
        return None

    metadata_text, command = remainder.split(
        command_marker,
        1,
    )

    command = command.strip()

    if not command:
        return None

    segments = [
        segment.strip()
        for segment in metadata_text.split(" ; ")
        if segment.strip()
    ]

    reason_segments = [
        segment
        for segment in segments
        if "=" not in segment
    ]

    reason = " ; ".join(reason_segments)
    normalized_reason = reason.casefold()

    denied = any(
        denied_reason in normalized_reason
        for denied_reason in DENIED_REASONS
    )

    fields = parse_metadata(metadata_text)

    return SudoEvent(
        username=username,
        target_user=fields.get("USER", ""),
        command=command,
        tty=fields.get("TTY", ""),
        working_directory=fields.get("PWD", ""),
        result="denied" if denied else "allowed",
        reason=reason,
    )
