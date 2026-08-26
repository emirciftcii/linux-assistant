#!/usr/bin/env python3

import re

from typing import Optional, Pattern, Tuple


class PortFilterError(ValueError):
    """Geçersiz port numarası verildiğinde oluşan hata."""


PORT_PATTERNS: Tuple[Pattern[str], ...] = (
    re.compile(
        r"\bport\w*"
        r"(?:\s+numaras[ıi])?"
        r"\s*[:#]?\s*(\d+)\b",
        re.IGNORECASE,
    ),
    re.compile(
        r"\b(\d+)\s*"
        r"(?:(?:numaralı|numarali)\s+)?"
        r"port\w*\b",
        re.IGNORECASE,
    ),
)


def validate_port_number(port: int) -> int:
    """Port numarasının geçerli TCP aralığında olduğunu doğrular."""

    if not 1 <= port <= 65535:
        raise PortFilterError(
            "Port numarası 1 ile 65535 arasında olmalıdır."
        )

    return port


def extract_port_number(query: str) -> Optional[int]:
    """Doğal dil sorgusundan port numarasını çıkarır."""

    if not query:
        return None

    for pattern in PORT_PATTERNS:
        match = pattern.search(query)

        if match is None:
            continue

        port = int(match.group(1))

        return validate_port_number(port)

    return None
