#!/usr/bin/env python3

import json
import re

from dataclasses import asdict, dataclass
from typing import Dict, List, Optional


EVENT_PATTERN = re.compile(
    r"msg=audit\("
    r"(?P<timestamp>[0-9.]+):"
    r"(?P<event_id>[0-9]+)"
    r"\)"
)

FIELD_PATTERN = re.compile(
    r"(?P<name>[A-Za-z0-9_]+)="
    r"(?P<value>\"(?:\\.|[^\"])*\"|[^\s]+)"
)


@dataclass(frozen=True)
class AuditAlert:
    event_id: str
    timestamp: str
    uid: str
    command: str
    executable: str
    path: str
    exit_code: str
    key: str


def decode_field(value: str) -> str:
    """Audit alanındaki dış tırnakları kaldırır."""

    if value.startswith('"') and value.endswith('"'):
        value = value[1:-1]
        value = value.replace(r"\"", '"')
        value = value.replace(r"\\", "\\")

    return value


def parse_fields(line: str) -> Dict[str, str]:
    """Bir Audit kayıt satırındaki alanları ayrıştırır."""

    return {
        match.group("name"): decode_field(
            match.group("value")
        )
        for match in FIELD_PATTERN.finditer(line)
    }


def parse_denied_audit_events(
    raw_output: str,
    expected_key: str,
) -> List[AuditAlert]:
    """Reddedilmiş Audit olaylarını uyarı nesnelerine dönüştürür."""

    grouped_records: Dict[str, List[str]] = {}
    timestamps: Dict[str, str] = {}

    for line in raw_output.splitlines():
        event_match = EVENT_PATTERN.search(line)

        if event_match is None:
            continue

        event_id = event_match.group("event_id")
        timestamps[event_id] = event_match.group("timestamp")

        grouped_records.setdefault(
            event_id,
            [],
        ).append(line)

    alerts = []

    for event_id, records in grouped_records.items():
        syscall_fields: Optional[Dict[str, str]] = None
        selected_path = ""

        for record in records:
            fields = parse_fields(record)

            if record.startswith("type=SYSCALL"):
                if (
                    fields.get("key") == expected_key
                    and fields.get("success") == "no"
                ):
                    syscall_fields = fields

            if record.startswith("type=PATH"):
                if fields.get("nametype") == "DELETE":
                    selected_path = fields.get("name", "")

        if syscall_fields is None:
            continue

        alerts.append(
            AuditAlert(
                event_id=event_id,
                timestamp=timestamps[event_id],
                uid=syscall_fields.get("uid", "unknown"),
                command=syscall_fields.get(
                    "comm",
                    "unknown",
                ),
                executable=syscall_fields.get(
                    "exe",
                    "unknown",
                ),
                path=selected_path or "unknown",
                exit_code=syscall_fields.get(
                    "exit",
                    "unknown",
                ),
                key=expected_key,
            )
        )

    return alerts


def format_admin_alert(alert: AuditAlert) -> str:
    """Uyarıyı güvenli, tek satırlık JSON olarak biçimlendirir."""

    return json.dumps(
        {
            "event": "protected_data_denied",
            **asdict(alert),
        },
        ensure_ascii=False,
        sort_keys=True,
    )
