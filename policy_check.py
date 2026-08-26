#!/usr/bin/env python3

import argparse

from typing import List, Optional

from command_policy import evaluate_command_policy
from policy_audit import PolicyAuditError, write_policy_audit
from policy_config import (
    PolicyConfigurationError,
    load_policy_config,
)
from policy_identity import (
    UserIdentityError,
    get_current_username,
)


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Bir eylemi kullanıcı politikası açısından değerlendirir. "
            "Herhangi bir sistem komutu çalıştırmaz."
        )
    )

    parser.add_argument(
        "action",
        help="Değerlendirilecek politika eylemi",
    )

    parser.add_argument(
        "--config",
        required=True,
        help="JSON politika dosyasının yolu",
    )

    return parser


def main(argv: Optional[List[str]] = None) -> int:
    parser = create_parser()
    arguments = parser.parse_args(argv)

    try:
        config = load_policy_config(arguments.config)
        username = get_current_username()

        decision = evaluate_command_policy(
            username=username,
            action=arguments.action,
            blacklisted_users=config.blacklisted_users,
        )

        write_policy_audit(decision)

    except (
        PolicyConfigurationError,
        UserIdentityError,
        PolicyAuditError,
    ) as error:
        print(f"Hata: {error}")
        return 2

    print(f"Kullanıcı : {decision.username}")
    print(f"Eylem     : {decision.action}")

    if decision.allowed:
        print("Karar     : İZİN VERİLDİ")
    else:
        print("Karar     : REDDEDİLDİ")

    if decision.requires_confirmation:
        print("Onay      : GEREKLİ")
    else:
        print("Onay      : GEREKLİ DEĞİL")

    print(f"Gerekçe   : {decision.reason}")
    print()
    print("Not: Bu araç herhangi bir sistem komutu çalıştırmadı.")

    return 0 if decision.allowed else 3


if __name__ == "__main__":
    raise SystemExit(main())
