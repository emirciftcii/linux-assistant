#!/usr/bin/env python3

import json
import os
import subprocess

from pathlib import Path
from typing import Callable, List, Optional, Set, Union

from audit_alert import (
    AuditAlert,
    format_admin_alert,
    parse_denied_audit_events,
)


AUDIT_KEY = "linux_assistant_protected"
LOGGER_TAG = "linux-assistant-audit-alert"
DEFAULT_STATE_FILE = Path(
    "/var/lib/linux-assistant/audit-alert-state.json"
)
MAX_SEEN_EVENTS = 1000


class AuditNotifierError(RuntimeError):
    """Audit kayıtları okunamadığında veya bildirilemediğinde oluşur."""


def event_token(alert: AuditAlert) -> str:
    """Reboot sonrasında da ayırt edilebilir olay kimliği üretir."""

    return f"{alert.timestamp}:{alert.event_id}"


def load_seen_events(
    state_path: Union[str, Path],
) -> List[str]:
    path = Path(state_path)

    if not path.exists():
        return []

    try:
        data = json.loads(
            path.read_text(encoding="utf-8")
        )
    except (OSError, json.JSONDecodeError) as error:
        raise AuditNotifierError(
            f"Notifier durum dosyası okunamadı: {error}"
        ) from error

    seen_events = data.get("seen_events")

    if not isinstance(seen_events, list):
        raise AuditNotifierError(
            "Notifier durum dosyası geçersiz."
        )

    if not all(
        isinstance(token, str)
        for token in seen_events
    ):
        raise AuditNotifierError(
            "Notifier olay kimlikleri geçersiz."
        )

    return seen_events[-MAX_SEEN_EVENTS:]


def save_seen_events(
    state_path: Union[str, Path],
    seen_events: List[str],
) -> None:
    path = Path(state_path)
    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    temporary_path = path.with_suffix(
        path.suffix + ".tmp"
    )

    content = json.dumps(
        {
            "seen_events": seen_events[
                -MAX_SEEN_EVENTS:
            ],
        },
        indent=2,
        sort_keys=True,
    )

    try:
        temporary_path.write_text(
            content + "\n",
            encoding="utf-8",
        )
        os.chmod(temporary_path, 0o600)
        os.replace(temporary_path, path)
    except OSError as error:
        raise AuditNotifierError(
            f"Notifier durum dosyası yazılamadı: {error}"
        ) from error


def run_ausearch(
    runner: Optional[Callable] = None,
) -> str:
    """Başarısız korunan-dizin olaylarını ham formatta okur."""

    command_runner = runner or subprocess.run

    result = command_runner(
        [
            "ausearch",
            "--input-logs",
            "--start",
            "today",
            "--key",
            AUDIT_KEY,
            "--success",
            "no",
            "--raw",
        ],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )

    if result.returncode not in (0, 1):
        raise AuditNotifierError(
            "ausearch çalıştırılamadı: "
            + (
                result.stderr.strip()
                or f"çıkış kodu {result.returncode}"
            )
        )

    if result.returncode == 1:
        return ""

    return result.stdout


def send_admin_alert(
    alert: AuditAlert,
    runner: Optional[Callable] = None,
) -> None:
    """Uyarıyı yüksek öncelikle sistem günlüğüne gönderir."""

    command_runner = runner or subprocess.run

    result = command_runner(
        [
            "logger",
            "--priority",
            "authpriv.alert",
            "--tag",
            LOGGER_TAG,
            "--",
            format_admin_alert(alert),
        ],
        capture_output=True,
        text=True,
        timeout=3,
        check=False,
    )

    if result.returncode != 0:
        raise AuditNotifierError(
            "Yönetici uyarısı yazılamadı: "
            + (
                result.stderr.strip()
                or f"çıkış kodu {result.returncode}"
            )
        )


def notify_new_alerts(
    raw_output: str,
    state_path: Union[str, Path],
    notifier: Optional[Callable[[AuditAlert], None]] = None,
) -> int:
    """Yalnızca daha önce bildirilmemiş olayları gönderir."""

    alert_sender = notifier or send_admin_alert
    seen_events = load_seen_events(state_path)
    seen_set: Set[str] = set(seen_events)
    notification_count = 0

    alerts = parse_denied_audit_events(
        raw_output,
        expected_key=AUDIT_KEY,
    )

    for alert in alerts:
        token = event_token(alert)

        if token in seen_set:
            continue

        alert_sender(alert)

        seen_events.append(token)
        seen_set.add(token)
        notification_count += 1

        save_seen_events(
            state_path,
            seen_events,
        )

    return notification_count


def main() -> int:
    try:
        raw_output = run_ausearch()
        notification_count = notify_new_alerts(
            raw_output,
            DEFAULT_STATE_FILE,
        )
    except AuditNotifierError as error:
        print(f"Hata: {error}")
        return 2

    print(
        f"Yeni yönetici uyarısı: "
        f"{notification_count}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
