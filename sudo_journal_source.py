#!/usr/bin/env python3

import json
import os
import subprocess
import tempfile

from dataclasses import dataclass
from json import JSONDecodeError
from pathlib import Path
from typing import Callable, List, Optional, Union


STATE_VERSION = 1


class SudoJournalError(RuntimeError):
    """Sudo journal kayıtları okunamadığında oluşur."""


@dataclass(frozen=True)
class JournalRecord:
    """Journal'dan alınan tek bir sudo kaydı."""

    cursor: str
    message: str
    timestamp: str


def parse_journal_json_line(
    line: str,
) -> Optional[JournalRecord]:
    """Journal JSON satırını doğrulayıp sudo kaydına dönüştürür."""

    try:
        data = json.loads(line)
    except (JSONDecodeError, TypeError):
        return None

    if not isinstance(data, dict):
        return None

    cursor = data.get("__CURSOR")
    message = data.get("MESSAGE")
    timestamp = data.get("__REALTIME_TIMESTAMP", "")

    if not isinstance(cursor, str) or not cursor:
        return None

    if not isinstance(message, str) or not message:
        return None

    if not isinstance(timestamp, str):
        timestamp = str(timestamp)

    return JournalRecord(
        cursor=cursor,
        message=message,
        timestamp=timestamp,
    )


def build_journal_command(
    cursor: Optional[str],
) -> List[str]:
    """Yalnızca gerekli sudo kayıtlarını okuyacak komutu oluşturur."""

    command = [
        "journalctl",
        "-t",
        "sudo",
        "--no-pager",
        "-o",
        "json",
    ]

    if cursor:
        command.extend(
            [
                "--after-cursor",
                cursor,
            ]
        )
    else:
        command.append("--lines=1")

    return command


def fetch_journal_records(
    cursor: Optional[str],
    runner: Optional[Callable] = None,
) -> List[JournalRecord]:
    """Journal'dan son cursor sonrasındaki sudo kayıtlarını getirir."""

    command_runner = runner or subprocess.run

    result = command_runner(
        build_journal_command(cursor),
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )

    if result.returncode != 0:
        error_message = (
            result.stderr.strip()
            or "journalctl bilinmeyen bir hata döndürdü."
        )

        raise SudoJournalError(
            f"Sudo journal kayıtları okunamadı: {error_message}"
        )

    records = []

    for line in result.stdout.splitlines():
        record = parse_journal_json_line(line)

        if record is not None:
            records.append(record)

    return records


def read_journal_cursor(
    path: Union[str, Path],
) -> Optional[str]:
    """Son işlenen journal cursor değerini okur."""

    state_path = Path(path)

    if not state_path.exists():
        return None

    try:
        data = json.loads(
            state_path.read_text(encoding="utf-8")
        )
    except (OSError, JSONDecodeError) as error:
        raise SudoJournalError(
            f"Journal durum dosyası okunamadı: {error}"
        ) from error

    if not isinstance(data, dict):
        raise SudoJournalError(
            "Journal durum dosyasının kökü nesne olmalıdır."
        )

    if data.get("version") != STATE_VERSION:
        raise SudoJournalError(
            "Journal durum dosyasının sürümü desteklenmiyor."
        )

    cursor = data.get("cursor")

    if not isinstance(cursor, str) or not cursor:
        raise SudoJournalError(
            "Journal durum dosyasındaki cursor geçersiz."
        )

    return cursor


def write_journal_cursor(
    path: Union[str, Path],
    cursor: str,
) -> None:
    """Cursor değerini atomik biçimde durum dosyasına yazar."""

    if not isinstance(cursor, str) or not cursor:
        raise SudoJournalError(
            "Boş journal cursor kaydedilemez."
        )

    state_path = Path(path)

    try:
        state_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        file_descriptor, temporary_name = tempfile.mkstemp(
            prefix=f".{state_path.name}.",
            dir=str(state_path.parent),
            text=True,
        )

        try:
            with os.fdopen(
                file_descriptor,
                "w",
                encoding="utf-8",
            ) as temporary_file:
                json.dump(
                    {
                        "version": STATE_VERSION,
                        "cursor": cursor,
                    },
                    temporary_file,
                    ensure_ascii=False,
                    sort_keys=True,
                )
                temporary_file.write("\n")

            os.chmod(temporary_name, 0o600)
            os.replace(temporary_name, state_path)

        except Exception:
            try:
                os.unlink(temporary_name)
            except OSError:
                pass

            raise

    except OSError as error:
        raise SudoJournalError(
            f"Journal durum dosyası yazılamadı: {error}"
        ) from error
