#!/usr/bin/env python3

import json

from dataclasses import dataclass
from json import JSONDecodeError
from pathlib import Path
from typing import FrozenSet, Union

from command_policy import normalize_identifier


SUPPORTED_CONFIG_VERSION = 1


class PolicyConfigurationError(ValueError):
    """Politika yapılandırması geçersiz olduğunda oluşur."""


@dataclass(frozen=True)
class CommandPolicyConfig:
    version: int
    blacklisted_users: FrozenSet[str]


def load_policy_config(
    path: Union[str, Path],
) -> CommandPolicyConfig:
    """JSON politika yapılandırmasını okuyup doğrular."""

    config_path = Path(path)

    try:
        raw_content = config_path.read_text(encoding="utf-8")
    except OSError as error:
        raise PolicyConfigurationError(
            f"Politika dosyası okunamadı: {error}"
        ) from error

    try:
        data = json.loads(raw_content)
    except JSONDecodeError as error:
        raise PolicyConfigurationError(
            f"Politika dosyası geçerli JSON değil: {error}"
        ) from error

    if not isinstance(data, dict):
        raise PolicyConfigurationError(
            "Politika dosyasının kökü bir JSON nesnesi olmalıdır."
        )

    version = data.get("version")

    if version != SUPPORTED_CONFIG_VERSION:
        raise PolicyConfigurationError(
            f"Desteklenmeyen politika sürümü: {version!r}"
        )

    raw_users = data.get("blacklisted_users")

    if not isinstance(raw_users, list):
        raise PolicyConfigurationError(
            "blacklisted_users bir liste olmalıdır."
        )

    normalized_users = set()

    for username in raw_users:
        if not isinstance(username, str) or not username.strip():
            raise PolicyConfigurationError(
                "Blacklist kullanıcı adları boş olmayan "
                "metin değerleri olmalıdır."
            )

        normalized_users.add(
            normalize_identifier(username)
        )

    return CommandPolicyConfig(
        version=version,
        blacklisted_users=frozenset(normalized_users),
    )
