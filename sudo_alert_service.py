#!/usr/bin/env python3

import argparse
import subprocess
import sys

from pathlib import Path
from typing import Callable, Optional, Union

from policy_config import (
    PolicyConfigurationError,
    load_policy_config,
)
from sudo_event_notifier import (
    SudoNotification,
    build_sudo_notification,
)
from sudo_journal_source import (
    SudoJournalError,
    fetch_journal_records,
    read_journal_cursor,
    write_journal_cursor,
)


DEFAULT_CONFIG_PATH = (
    "/etc/linux-assistant/command_policy.json"
)

DEFAULT_STATE_PATH = (
    "/var/lib/linux-assistant/sudo-alert-state.json"
)

LOGGER_TAG = "linux-assistant-sudo-alert"


class SudoAlertServiceError(RuntimeError):
    """Sudo bildirimi gönderilemediğinde oluşur."""


def emit_notification(
    notification: SudoNotification,
    runner: Optional[Callable] = None,
) -> None:
    """Bildirimi logger üzerinden sistem günlüğüne gönderir."""

    command_runner = runner or subprocess.run

    result = command_runner(
        [
            "/usr/bin/logger",
            "--priority",
            notification.priority,
            "--tag",
            LOGGER_TAG,
            "--",
            notification.payload,
        ],
        capture_output=True,
        text=True,
        timeout=5,
        check=False,
    )

    if result.returncode != 0:
        error_message = (
            result.stderr.strip()
            or "logger bilinmeyen bir hata döndürdü."
        )

        raise SudoAlertServiceError(
            f"Sysadmin bildirimi gönderilemedi: {error_message}"
        )


def run_sudo_alert_service(
    config_path: Union[str, Path],
    state_path: Union[str, Path],
    record_fetcher: Optional[Callable] = None,
    notification_writer: Optional[Callable] = None,
    cursor_reader: Optional[Callable] = None,
    cursor_writer: Optional[Callable] = None,
) -> int:
    """Yeni sudo olaylarını işler ve bildirim sayısını döndürür."""

    fetch_records = (
        record_fetcher
        or fetch_journal_records
    )

    write_notification = (
        notification_writer
        or emit_notification
    )

    read_cursor = (
        cursor_reader
        or read_journal_cursor
    )

    write_cursor = (
        cursor_writer
        or write_journal_cursor
    )

    policy_config = load_policy_config(config_path)
    current_cursor = read_cursor(state_path)
    records = fetch_records(current_cursor)

    if not records:
        print("Yeni sudo olayı bulunamadı.")
        return 0

    if current_cursor is None:
        write_cursor(
            state_path,
            records[-1].cursor,
        )

        print(
            "Başlangıç journal cursor değeri kaydedildi; "
            "geçmiş olaylar bildirilmedi."
        )
        return 0

    notification_count = 0

    for record in records:
        notification = build_sudo_notification(
            message=record.message,
            blacklisted_users=(
                policy_config.blacklisted_users
            ),
            timestamp=record.timestamp,
            cursor=record.cursor,
        )

        if notification is not None:
            write_notification(notification)
            notification_count += 1

        write_cursor(
            state_path,
            record.cursor,
        )

    print(
        f"Yeni sysadmin bildirimi: {notification_count}"
    )

    return notification_count


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Yeni sudo olaylarını sysadmin "
            "bildirimlerine dönüştürür."
        )
    )

    parser.add_argument(
        "--config",
        default=DEFAULT_CONFIG_PATH,
        help="Komut politikası JSON dosyası",
    )

    parser.add_argument(
        "--state",
        default=DEFAULT_STATE_PATH,
        help="Journal cursor durum dosyası",
    )

    return parser


def main() -> int:
    arguments = create_parser().parse_args()

    try:
        run_sudo_alert_service(
            config_path=arguments.config,
            state_path=arguments.state,
        )
    except (
        PolicyConfigurationError,
        SudoJournalError,
        SudoAlertServiceError,
        OSError,
        subprocess.SubprocessError,
    ) as error:
        print(
            f"Hata: {error}",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
