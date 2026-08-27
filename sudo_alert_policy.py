#!/usr/bin/env python3

import shlex

from dataclasses import dataclass
from pathlib import Path
from typing import AbstractSet, Optional

from command_policy import normalize_identifier
from sudo_event_parser import SudoEvent


DIRECT_SENSITIVE_COMMANDS = {
    "rm": "delete",
    "reboot": "reboot",
    "shutdown": "shutdown",
    "poweroff": "shutdown",
    "halt": "shutdown",
}

POWER_SUBCOMMANDS = {
    "reboot": "reboot",
    "poweroff": "shutdown",
    "halt": "shutdown",
}


@dataclass(frozen=True)
class SudoAlertDecision:
    """Bir sudo olayının bildirim kararını temsil eder."""

    relevant: bool
    should_alert: bool
    severity: str
    event_type: str
    sensitive_action: Optional[str]
    reason: str


def split_command(command: str):
    """Komutu shell çalıştırmadan güvenli biçimde parçalara ayırır."""

    try:
        return shlex.split(command)
    except ValueError:
        return command.split()


def command_basename(command_path: str) -> str:
    """Komut yolundan yalnızca çalıştırılabilir dosya adını döndürür."""

    return Path(command_path).name.casefold()


def detect_sensitive_action(command: str) -> Optional[str]:
    """Komut satırının kritik eylemlerden birini içerip içermediğini bulur."""

    arguments = split_command(command)

    if not arguments:
        return None

    executable = command_basename(arguments[0])

    if executable in DIRECT_SENSITIVE_COMMANDS:
        return DIRECT_SENSITIVE_COMMANDS[executable]

    if executable in {"systemctl", "loginctl"}:
        for argument in arguments[1:]:
            normalized_argument = argument.casefold()

            if normalized_argument in POWER_SUBCOMMANDS:
                return POWER_SUBCOMMANDS[normalized_argument]

    return None


def evaluate_sudo_event(
    event: SudoEvent,
    blacklisted_users: AbstractSet[str],
) -> SudoAlertDecision:
    """Sudo olayının sysadmin alarmı üretip üretmeyeceğini belirler."""

    normalized_username = normalize_identifier(
        event.username
    )

    normalized_blacklist = {
        normalize_identifier(username)
        for username in blacklisted_users
    }

    if normalized_username not in normalized_blacklist:
        return SudoAlertDecision(
            relevant=False,
            should_alert=False,
            severity="info",
            event_type="ignored_user",
            sensitive_action=None,
            reason=(
                "Kullanıcı izlenen kısıtlı kullanıcılar "
                "listesinde değil."
            ),
        )

    sensitive_action = detect_sensitive_action(
        event.command
    )

    if event.result == "denied":
        return SudoAlertDecision(
            relevant=True,
            should_alert=True,
            severity="alert",
            event_type="sudo_denied",
            sensitive_action=sensitive_action,
            reason=(
                "Kısıtlı kullanıcının sudo isteği "
                "işletim sistemi tarafından reddedildi."
            ),
        )

    if sensitive_action is not None:
        return SudoAlertDecision(
            relevant=True,
            should_alert=True,
            severity="alert",
            event_type="sensitive_sudo_allowed",
            sensitive_action=sensitive_action,
            reason=(
                "Kısıtlı kullanıcı kritik bir sudo "
                "komutunu çalıştırmayı başardı."
            ),
        )

    return SudoAlertDecision(
        relevant=True,
        should_alert=False,
        severity="notice",
        event_type="sudo_allowed",
        sensitive_action=None,
        reason=(
            "Kısıtlı kullanıcıya izin verilen sudo "
            "komutu çalıştırıldı."
        ),
    )
