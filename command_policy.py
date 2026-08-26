#!/usr/bin/env python3

from dataclasses import dataclass
from typing import AbstractSet


READ_ONLY_ACTIONS = frozenset(
    {
        "disk",
        "memory",
        "uptime",
        "services",
        "health",
        "users",
        "ports",
        "resources",
    }
)

SENSITIVE_ACTIONS = frozenset(
    {
        "delete",
        "reboot",
        "shutdown",
    }
)

KNOWN_ACTIONS = READ_ONLY_ACTIONS | SENSITIVE_ACTIONS


@dataclass(frozen=True)
class PolicyDecision:
    """Bir kullanıcı eylemi için üretilen politika kararı."""

    allowed: bool
    requires_confirmation: bool
    username: str
    action: str
    reason: str


def normalize_identifier(value: str) -> str:
    """Kullanıcı ve eylem adlarını karşılaştırmaya hazırlar."""

    return value.strip().casefold()


def evaluate_command_policy(
    username: str,
    action: str,
    blacklisted_users: AbstractSet[str],
) -> PolicyDecision:
    """Kullanıcının belirtilen eylemi yapıp yapamayacağını belirler."""

    normalized_username = normalize_identifier(username)
    normalized_action = normalize_identifier(action)

    normalized_blacklist = {
        normalize_identifier(blacklisted_user)
        for blacklisted_user in blacklisted_users
    }

    if not normalized_username:
        return PolicyDecision(
            allowed=False,
            requires_confirmation=False,
            username=normalized_username,
            action=normalized_action,
            reason="Kullanıcı kimliği belirlenemedi.",
        )

    if normalized_action not in KNOWN_ACTIONS:
        return PolicyDecision(
            allowed=False,
            requires_confirmation=False,
            username=normalized_username,
            action=normalized_action,
            reason="Eylem politika tarafından tanınmıyor.",
        )

    if normalized_action in READ_ONLY_ACTIONS:
        return PolicyDecision(
            allowed=True,
            requires_confirmation=False,
            username=normalized_username,
            action=normalized_action,
            reason="Salt-okunur tanılama eylemine izin verildi.",
        )

    if normalized_username in normalized_blacklist:
        return PolicyDecision(
            allowed=False,
            requires_confirmation=False,
            username=normalized_username,
            action=normalized_action,
            reason=(
                "Kullanıcı kritik komutlar için "
                "engellenen kullanıcılar listesinde."
            ),
        )

    return PolicyDecision(
        allowed=True,
        requires_confirmation=True,
        username=normalized_username,
        action=normalized_action,
        reason=(
            "Kritik eylem için kullanıcı onayı ve "
            "işletim sistemi yetkilendirmesi gerekiyor."
        ),
    )
