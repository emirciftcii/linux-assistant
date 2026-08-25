#!/usr/bin/env python3

import os
import re
import subprocess

from dataclasses import dataclass
from typing import List, Tuple


WARNING_THRESHOLD = 80
CRITICAL_THRESHOLD = 90
PROCESS_LIMIT = 5


class ResourceReportError(RuntimeError):
    """Kaynak bilgileri alınamadığında oluşan hata."""


@dataclass(frozen=True)
class MemorySnapshot:
    total_bytes: int
    used_bytes: int
    available_bytes: int
    swap_total_bytes: int
    swap_used_bytes: int


@dataclass(frozen=True)
class ResourceProcess:
    pid: int
    user: str
    stat: str
    cpu_percent: float
    memory_percent: float
    rss_kib: int
    command: str


def format_bytes(size: int) -> str:
    """Bayt değerini okunabilir biçime dönüştürür."""

    value = float(size)

    for unit in ("B", "KiB", "MiB", "GiB", "TiB"):
        if value < 1024 or unit == "TiB":
            return f"{value:.2f} {unit}"

        value /= 1024

    return f"{value:.2f} TiB"


def resource_status(percentage: float) -> str:
    """CPU veya bellek yüzdesini sınıflandırır."""

    if percentage >= CRITICAL_THRESHOLD:
        return "CRITICAL"

    if percentage >= WARNING_THRESHOLD:
        return "WARNING"

    return "OK"


def percentage(used: int, total: int) -> float:
    """Güvenli yüzdelik hesaplar."""

    if total <= 0:
        return 0.0

    return used / total * 100


def parse_free_output(output: str) -> MemorySnapshot:
    """free -b çıktısını ayrıştırır."""

    memory_fields = None
    swap_fields = None

    for line in output.splitlines():
        if line.startswith("Mem:"):
            memory_fields = line.split()
        elif line.startswith("Swap:"):
            swap_fields = line.split()

    if memory_fields is None or len(memory_fields) < 7:
        raise ResourceReportError(
            "free çıktısında bellek bilgisi bulunamadı."
        )

    if swap_fields is None or len(swap_fields) < 4:
        raise ResourceReportError(
            "free çıktısında swap bilgisi bulunamadı."
        )

    try:
        total_bytes = int(memory_fields[1])
        available_bytes = int(memory_fields[6])
        swap_total_bytes = int(swap_fields[1])
        swap_used_bytes = int(swap_fields[2])
    except ValueError as error:
        raise ResourceReportError(
            "free çıktısındaki sayısal değerler geçersiz."
        ) from error

    effective_used_bytes = total_bytes - available_bytes

    return MemorySnapshot(
        total_bytes=total_bytes,
        used_bytes=effective_used_bytes,
        available_bytes=available_bytes,
        swap_total_bytes=swap_total_bytes,
        swap_used_bytes=swap_used_bytes,
    )


def parse_total_cpu_usage(output: str) -> float:
    """top çıktısının son örneğinden toplam CPU kullanımını çıkarır."""

    cpu_lines = [
        line
        for line in output.splitlines()
        if "%Cpu(s):" in line
    ]

    if not cpu_lines:
        raise ResourceReportError(
            "top çıktısında CPU özeti bulunamadı."
        )

    match = re.search(
        r"([0-9.]+)\s+id",
        cpu_lines[-1],
    )

    if match is None:
        raise ResourceReportError(
            "top çıktısındaki idle değeri ayrıştırılamadı."
        )

    idle_percentage = float(match.group(1))

    return max(
        0.0,
        min(100.0, 100.0 - idle_percentage),
    )


def parse_top_processes(
    output: str,
    limit: int = PROCESS_LIMIT,
) -> List[ResourceProcess]:
    """top çıktısının son örneğindeki processleri ayrıştırır."""

    lines = output.splitlines()

    header_indexes = [
        index
        for index, line in enumerate(lines)
        if line.lstrip().startswith("PID USER")
    ]

    if not header_indexes:
        raise ResourceReportError(
            "top çıktısında process başlığı bulunamadı."
        )

    processes = []

    for line in lines[header_indexes[-1] + 1:]:
        fields = line.split(None, 11)

        if len(fields) != 12:
            continue

        try:
            process = ResourceProcess(
                pid=int(fields[0]),
                user=fields[1],
                stat=fields[7],
                cpu_percent=float(fields[8]),
                memory_percent=float(fields[9]),
                rss_kib=int(fields[5]),
                command=fields[11],
            )
        except ValueError:
            continue

        if process.command == "top":
            continue

        processes.append(process)

    processes.sort(
        key=lambda process: process.cpu_percent,
        reverse=True,
    )

    return processes[:limit]


def parse_ps_processes(
    output: str,
    limit: int = PROCESS_LIMIT,
) -> List[ResourceProcess]:
    """ps çıktısını ayrıştırıp belleğe göre sıralar."""

    processes = []

    for line in output.splitlines():
        fields = line.split(None, 6)

        if len(fields) != 7:
            continue

        try:
            process = ResourceProcess(
                pid=int(fields[0]),
                user=fields[1],
                stat=fields[2],
                cpu_percent=float(fields[3]),
                memory_percent=float(fields[4]),
                rss_kib=int(fields[5]),
                command=fields[6],
            )
        except ValueError:
            continue

        processes.append(process)

    processes.sort(
        key=lambda process: process.rss_kib,
        reverse=True,
    )

    return processes[:limit]


def run_command(
    command: List[str],
    timeout: int,
) -> str:
    """Komutu C locale ile çalıştırıp çıktısını döndürür."""

    command_environment = os.environ.copy()
    command_environment["LC_ALL"] = "C"

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            env=command_environment,
        )
    except subprocess.TimeoutExpired as error:
        raise ResourceReportError(
            f"{command[0]} komutu zaman aşımına uğradı."
        ) from error
    except OSError as error:
        raise ResourceReportError(
            f"{command[0]} komutu çalıştırılamadı: {error}"
        ) from error

    if result.returncode != 0:
        message = (
            result.stderr.strip()
            or f"{command[0]} komutu başarısız oldu."
        )
        raise ResourceReportError(message)

    return result.stdout


def collect_resource_data() -> Tuple[
    MemorySnapshot,
    float,
    List[ResourceProcess],
    List[ResourceProcess],
]:
    """free, top ve ps üzerinden kaynak bilgilerini toplar."""

    free_output = run_command(
        ["free", "-b"],
        timeout=10,
    )
    top_output = run_command(
        [
            "top",
            "-b",
            "-n",
            "2",
            "-d",
            "1",
            "-w",
            "160",
            "-o",
            "%CPU",
        ],
        timeout=15,
    )
    ps_output = run_command(
        [
            "ps",
            "-eo",
            "pid=,user=,stat=,%cpu=,%mem=,rss=,comm=",
            "--sort=-rss",
        ],
        timeout=10,
    )

    return (
        parse_free_output(free_output),
        parse_total_cpu_usage(top_output),
        parse_top_processes(top_output),
        parse_ps_processes(ps_output),
    )


def print_process_table(
    title: str,
    processes: List[ResourceProcess],
) -> None:
    """Process listesini tablo olarak yazdırır."""

    print()
    print(f"[{title}]")
    print("-" * 90)
    print(
        f"{'PID':<8} "
        f"{'KULLANICI':<14} "
        f"{'STAT':<8} "
        f"{'CPU':>8} "
        f"{'MEM':>8} "
        f"{'RSS':>12} "
        f"{'PROCESS'}"
    )
    print("-" * 90)

    if not processes:
        print("Gösterilecek process bulunamadı.")
        return

    for process in processes:
        print(
            f"{process.pid:<8} "
            f"{process.user:<14} "
            f"{process.stat:<8} "
            f"{process.cpu_percent:>7.1f}% "
            f"{process.memory_percent:>7.1f}% "
            f"{format_bytes(process.rss_kib * 1024):>12} "
            f"{process.command}"
        )


def run_resource_report() -> int:
    """Sistem kaynak kullanım raporunu üretir."""

    print("\n[SİSTEM KAYNAK DURUMU]")
    print("-" * 70)

    try:
        (
            memory,
            cpu_percentage,
            cpu_processes,
            memory_processes,
        ) = collect_resource_data()
    except ResourceReportError as error:
        print(f"Hata: {error}")
        return 1

    memory_percentage = percentage(
        memory.used_bytes,
        memory.total_bytes,
    )
    swap_percentage = percentage(
        memory.swap_used_bytes,
        memory.swap_total_bytes,
    )

    print(
        f"CPU kullanımı      : %{cpu_percentage:.1f} "
        f"[{resource_status(cpu_percentage)}]"
    )
    print(
        f"Bellek kullanımı   : %{memory_percentage:.1f} "
        f"[{resource_status(memory_percentage)}]"
    )
    print(
        f"Kullanılabilir RAM : "
        f"{format_bytes(memory.available_bytes)}"
    )
    print(
        f"Swap kullanımı     : %{swap_percentage:.1f} "
        f"[{resource_status(swap_percentage)}]"
    )

    print_process_table(
        "EN ÇOK CPU KULLANAN 5 PROCESS",
        cpu_processes,
    )
    print_process_table(
        "EN ÇOK BELLEK KULLANAN 5 PROCESS",
        memory_processes,
    )

    print()
    print(
        "Not: Process CPU yüzdesi çekirdek başınadır; "
        "çok çekirdekli sistemlerde %100'ü aşabilir."
    )

    return 0
