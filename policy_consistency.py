#!/usr/bin/env python3

import argparse
import grp
import pwd
import sys

from dataclasses import dataclass
from typing import (
    AbstractSet,
    Callable,
    FrozenSet,
    Iterable,
    List,
    Optional,
    Tuple,
)

from command_policy import normalize_identifier
from policy_config import (
    PolicyConfigurationError,
    load_policy_config,
)


DEFAULT_CONFIG_PATH = (
    "/etc/linux-assistant/command_policy.json"
)

DEFAULT_RESTRICTED_GROUP = "restricted_ops"


class PolicyConsistencyError(RuntimeError):
    """Kullanıcı veya grup bilgileri okunamadığında oluşur."""


@dataclass(frozen=True)
class PolicyConsistencyReport:
    """Blacklist ve sudo grubu arasındaki karşılaştırma."""

    blacklisted_users: FrozenSet[str]
    restricted_group_members: FrozenSet[str]
    missing_from_restricted_group: FrozenSet[str]
    missing_from_blacklist: FrozenSet[str]
    unknown_blacklisted_users: FrozenSet[str]

    @property
    def is_consistent(self) -> bool:
        return not (
            self.missing_from_restricted_group
            or self.missing_from_blacklist
            or self.unknown_blacklisted_users
        )


def normalize_user_set(
    usernames: Iterable[str],
) -> FrozenSet[str]:
    return frozenset(
        normalize_identifier(username)
        for username in usernames
        if username.strip()
    )


def get_system_policy_state(
    group_name: str,
    group_lookup: Optional[Callable] = None,
    account_enumerator: Optional[Callable] = None,
) -> Tuple[FrozenSet[str], FrozenSet[str]]:
    """NSS üzerinden grup üyelerini ve mevcut kullanıcıları okur."""

    lookup_group = group_lookup or grp.getgrnam
    enumerate_accounts = (
        account_enumerator
        or pwd.getpwall
    )

    try:
        group_entry = lookup_group(group_name)
    except KeyError as error:
        raise PolicyConsistencyError(
            f"Kısıtlı kullanıcı grubu bulunamadı: {group_name}"
        ) from error

    try:
        accounts = list(enumerate_accounts())
    except (OSError, RuntimeError) as error:
        raise PolicyConsistencyError(
            f"Kullanıcı hesapları okunamadı: {error}"
        ) from error

    existing_users = normalize_user_set(
        account.pw_name
        for account in accounts
    )

    group_members = set(
        normalize_user_set(group_entry.gr_mem)
    )

    for account in accounts:
        if account.pw_gid == group_entry.gr_gid:
            group_members.add(
                normalize_identifier(account.pw_name)
            )

    return (
        frozenset(group_members),
        existing_users,
    )


def evaluate_policy_consistency(
    blacklisted_users: AbstractSet[str],
    restricted_group_members: AbstractSet[str],
    existing_users: AbstractSet[str],
) -> PolicyConsistencyReport:
    """Politika listeleri arasındaki farkları hesaplar."""

    normalized_blacklist = normalize_user_set(
        blacklisted_users
    )

    normalized_group_members = normalize_user_set(
        restricted_group_members
    )

    normalized_existing_users = normalize_user_set(
        existing_users
    )

    return PolicyConsistencyReport(
        blacklisted_users=normalized_blacklist,
        restricted_group_members=(
            normalized_group_members
        ),
        missing_from_restricted_group=frozenset(
            normalized_blacklist
            - normalized_group_members
        ),
        missing_from_blacklist=frozenset(
            normalized_group_members
            - normalized_blacklist
        ),
        unknown_blacklisted_users=frozenset(
            normalized_blacklist
            - normalized_existing_users
        ),
    )


def format_user_list(users: AbstractSet[str]) -> str:
    if not users:
        return "-"

    return ", ".join(sorted(users))


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Komut politikası blacklist'i ile "
            "sudo kısıtlama grubunu karşılaştırır."
        )
    )

    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG_PATH,
        help="Komut politikası JSON dosyası",
    )

    parser.add_argument(
        "--group",
        default=DEFAULT_RESTRICTED_GROUP,
        help="Kısıtlı sudo kullanıcı grubu",
    )

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    arguments = create_parser().parse_args(argv)

    try:
        config = load_policy_config(arguments.config)

        group_members, existing_users = (
            get_system_policy_state(arguments.group)
        )

        report = evaluate_policy_consistency(
            blacklisted_users=config.blacklisted_users,
            restricted_group_members=group_members,
            existing_users=existing_users,
        )

    except (
        PolicyConfigurationError,
        PolicyConsistencyError,
    ) as error:
        print(
            f"Hata: {error}",
            file=sys.stderr,
        )
        return 2

    print("POLİTİKA TUTARLILIK RAPORU")
    print("-" * 60)
    print(
        "Blacklist kullanıcıları       : "
        f"{format_user_list(report.blacklisted_users)}"
    )
    print(
        "restricted_ops üyeleri        : "
        f"{format_user_list(report.restricted_group_members)}"
    )
    print(
        "Grupta bulunmayan blacklist   : "
        f"{format_user_list(report.missing_from_restricted_group)}"
    )
    print(
        "Blacklist'te bulunmayan üyeler: "
        f"{format_user_list(report.missing_from_blacklist)}"
    )
    print(
        "Sistemde bulunmayan hesaplar  : "
        f"{format_user_list(report.unknown_blacklisted_users)}"
    )
    print("-" * 60)

    if report.is_consistent:
        print("GENEL DURUM: OK")
        return 0

    print("GENEL DURUM: CRITICAL")
    return 3


if __name__ == "__main__":
    raise SystemExit(main())
