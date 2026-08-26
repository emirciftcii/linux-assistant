#!/usr/bin/env python3

import os
import subprocess

from dataclasses import dataclass
from typing import List, Optional, Tuple


WARNING_THRESHOLD = 80
CRITICAL_THRESHOLD = 90
DU_TIMEOUT_SECONDS = 30


class DiskReportError(RuntimeError):
    """Disk bilgileri alınamadığında oluşan hata."""


@dataclass(frozen=True)
class FilesystemUsage:
    filesystem: str
    total_bytes: int
    used_bytes: int
    available_bytes: int
    usage_percent: int
    mountpoint: str


def format_bytes(size: int) -> str:
    """Bayt değerini okunabilir birime dönüştürür."""

    value = float(size)

    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.2f} {unit}"

        value /= 1024

    return f"{value:.2f} TiB"


def usage_status(usage_percent: int) -> str:
    """Kullanım yüzdesine göre disk durumunu belirler."""

    if usage_percent >= CRITICAL_THRESHOLD:
        return "CRITICAL"

    if usage_percent >= WARNING_THRESHOLD:
        return "WARNING"

    return "OK"


def parse_df_output(output: str) -> List[FilesystemUsage]:
    """POSIX biçimindeki df çıktısını ayrıştırır."""

    filesystems = []

    for line_number, line in enumerate(output.splitlines()):
        if line_number == 0:
            continue

        fields = line.split(None, 5)

        if len(fields) != 6:
            continue

        try:
            total_bytes = int(fields[1])
            used_bytes = int(fields[2])
            available_bytes = int(fields[3])
            usage_percent = int(fields[4].rstrip("%"))
        except ValueError:
            continue

        filesystems.append(
            FilesystemUsage(
                filesystem=fields[0],
                total_bytes=total_bytes,
                used_bytes=used_bytes,
                available_bytes=available_bytes,
                usage_percent=usage_percent,
                mountpoint=fields[5],
            )
        )

    return filesystems


def collect_filesystem_usage() -> List[FilesystemUsage]:
    """Disk bölümlerinin kullanım bilgilerini df ile toplar."""

    try:
        result = subprocess.run(
            [
                "df",
                "-P",
                "-B1",
                "-x",
                "tmpfs",
                "-x",
                "devtmpfs",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise DiskReportError(
            "df komutu zaman aşımına uğradı."
        ) from error
    except OSError as error:
        raise DiskReportError(
            f"df komutu çalıştırılamadı: {error}"
        ) from error

    if result.returncode != 0:
        message = (
            result.stderr.strip()
            or "df komutu başarısız oldu."
        )
        raise DiskReportError(message)

    filesystems = parse_df_output(result.stdout)

    if not filesystems:
        raise DiskReportError(
            "df çıktısında dosya sistemi bulunamadı."
        )

    return filesystems


def parse_du_output(
    output: str,
    mountpoint: str,
    limit: int = 3,
) -> List[Tuple[int, str]]:
    """du çıktısını ayrıştırır ve en büyük öğeleri döndürür."""

    entries = []
    normalized_mountpoint = os.path.normpath(mountpoint)

    for line in output.splitlines():
        fields = line.split(None, 1)

        if len(fields) != 2:
            continue

        try:
            size = int(fields[0])
        except ValueError:
            continue

        path = fields[1]
        normalized_path = os.path.normpath(path)

        if normalized_path == normalized_mountpoint:
            continue

        entries.append(
            (size, path)
        )

    entries.sort(
        key=lambda entry: entry[0],
        reverse=True,
    )

    return entries[:limit]


def collect_top_entries(
    mountpoint: str,
) -> Tuple[List[Tuple[int, str]], Optional[str]]:
    """Bağlama noktasındaki en büyük üst düzey öğeleri bulur."""

    try:
        result = subprocess.run(
            [
                "du",
                "-x",
                "-a",
                "-B1",
                "--max-depth=1",
                "--",
                mountpoint,
            ],
            capture_output=True,
            text=True,
            timeout=DU_TIMEOUT_SECONDS,
            check=False,
        )
    except subprocess.TimeoutExpired:
        return (
            [],
            "du taraması 30 saniyelik süre sınırını aştı.",
        )
    except OSError as error:
        return (
            [],
            f"du komutu çalıştırılamadı: {error}",
        )

    entries = parse_du_output(
        result.stdout,
        mountpoint,
    )

    warning = None

    if result.returncode != 0:
        warning = (
            "Bazı dizinler okunamadı; sonuçlar yalnızca "
            "erişilebilen öğeleri içeriyor."
        )

    return entries, warning


def print_filesystem_table(
    filesystems: List[FilesystemUsage],
) -> None:
    """Dosya sistemi durumlarını tablo olarak yazdırır."""

    print(
        f"{'DOSYA SİSTEMİ':<25} "
        f"{'BAĞLAMA':<15} "
        f"{'TOPLAM':>10} "
        f"{'KULLANILAN':>12} "
        f"{'BOŞ':>10} "
        f"{'KULLANIM':>9} "
        f"{'DURUM':>10}"
    )
    print("-" * 100)

    for filesystem in filesystems:
        print(
            f"{filesystem.filesystem:<25} "
            f"{filesystem.mountpoint:<15} "
            f"{format_bytes(filesystem.total_bytes):>10} "
            f"{format_bytes(filesystem.used_bytes):>12} "
            f"{format_bytes(filesystem.available_bytes):>10} "
            f"{('%' + str(filesystem.usage_percent)):>9} "
            f"{usage_status(filesystem.usage_percent):>10}"
        )


def print_large_entries(
    filesystem: FilesystemUsage,
) -> None:
    """Eşik aşan dosya sisteminin büyük öğelerini gösterir."""

    status = usage_status(
        filesystem.usage_percent
    )

    print()
    print(
        f"[{status}] {filesystem.mountpoint} bağlama noktası "
        f"%{filesystem.usage_percent} dolu."
    )
    print(
        "Erişilebilen en büyük 3 üst düzey öğe:"
    )

    entries, warning = collect_top_entries(
        filesystem.mountpoint
    )

    if warning:
        print(f"Uyarı: {warning}")

    if not entries:
        print("Boyut bilgisi alınabilecek öğe bulunamadı.")
        return

    for index, (size, path) in enumerate(
        entries,
        start=1,
    ):
        print(
            f"{index}. {format_bytes(size):>10}  {path}"
        )


def run_disk_report() -> int:
    """Disk kullanım raporunu üretir."""

    print("\n[DİSK DURUMU]")
    print("-" * 100)

    try:
        filesystems = collect_filesystem_usage()
    except DiskReportError as error:
        print(f"Hata: {error}")
        return 1

    print_filesystem_table(filesystems)

    high_usage_filesystems = [
        filesystem
        for filesystem in filesystems
        if filesystem.usage_percent >= WARNING_THRESHOLD
    ]

    for filesystem in high_usage_filesystems:
        print_large_entries(filesystem)

    if not high_usage_filesystems:
        print()
        print(
            "Tüm dosya sistemlerinin kullanımı "
            "uyarı eşiğinin altında."
        )

    return 0
