#!/usr/bin/env python3

import subprocess

from dataclasses import dataclass
from typing import Dict, Iterable, List


class ProcessReportError(RuntimeError):
    """Process bilgileri alınamadığında oluşan hata."""


@dataclass(frozen=True)
class ProcessInfo:
    pid: int
    ppid: int
    user: str
    stat: str
    cpu_percent: float
    memory_percent: float
    elapsed_time: str
    command: str


PROCESS_STATE_LABELS = {
    "R": "ÇALIŞIYOR",
    "S": "UYKU",
    "D": "I/O BEKLİYOR",
    "T": "DURDURULMUŞ",
    "Z": "ZOMBIE",
    "I": "IDLE",
    "X": "ÖLÜ",
}


def process_state_label(stat: str) -> str:
    """ps STAT değerinin temel durumunu açıklar."""

    if not stat:
        return "BİLİNMİYOR"

    return PROCESS_STATE_LABELS.get(
        stat[0],
        "BİLİNMİYOR",
    )


def process_health(stat: str) -> str:
    """Process state için basit sağlık sonucu üretir."""

    if not stat:
        return "UNKNOWN"

    if stat[0] in {"D", "T", "Z", "X"}:
        return "WARNING"

    return "OK"


def parse_ps_output(output: str) -> List[ProcessInfo]:
    """Başlıksız ps çıktısını ayrıştırır."""

    processes = []

    for line in output.splitlines():
        fields = line.split(None, 7)

        if len(fields) != 8:
            continue

        try:
            process = ProcessInfo(
                pid=int(fields[0]),
                ppid=int(fields[1]),
                user=fields[2],
                stat=fields[3],
                cpu_percent=float(fields[4]),
                memory_percent=float(fields[5]),
                elapsed_time=fields[6],
                command=fields[7],
            )
        except ValueError:
            continue

        processes.append(process)

    return processes


def collect_process_info(
    pids: Iterable[int],
) -> Dict[int, ProcessInfo]:
    """Verilen PID'lerin process bilgilerini tek ps çağrısıyla toplar."""

    unique_pids = sorted(set(pids))

    if not unique_pids:
        return {}

    pid_argument = ",".join(
        str(pid)
        for pid in unique_pids
    )

    try:
        result = subprocess.run(
            [
                "ps",
                "-p",
                pid_argument,
                "-o",
                "pid=,ppid=,user=,stat=,%cpu=,%mem=,etime=,comm=",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise ProcessReportError(
            "ps komutu zaman aşımına uğradı."
        ) from error
    except OSError as error:
        raise ProcessReportError(
            f"ps komutu çalıştırılamadı: {error}"
        ) from error

    if result.returncode != 0 and not result.stdout.strip():
        message = (
            result.stderr.strip()
            or "Process bilgileri alınamadı."
        )
        raise ProcessReportError(message)

    processes = parse_ps_output(result.stdout)

    return {
        process.pid: process
        for process in processes
    }


def print_process_details(
    pids: Iterable[int],
) -> None:
    """Port sahiplerinin process ayrıntılarını yazdırır."""

    print()
    print("[PORT SAHİBİ PROCESSLER]")
    print("-" * 110)

    try:
        processes = collect_process_info(pids)
    except ProcessReportError as error:
        print(f"Uyarı: {error}")
        return

    if not processes:
        print(
            "Processler sonlandırılmış olabilir; "
            "ayrıntı bilgisi alınamadı."
        )
        return

    print(
        f"{'PID':<8} "
        f"{'PPID':<8} "
        f"{'KULLANICI':<14} "
        f"{'STAT':<8} "
        f"{'ANLAMI':<15} "
        f"{'CPU':>7} "
        f"{'MEM':>7} "
        f"{'SÜRE':>12} "
        f"{'PROCESS':<18} "
        f"{'DURUM'}"
    )
    print("-" * 110)

    for pid in sorted(processes):
        process = processes[pid]

        print(
            f"{process.pid:<8} "
            f"{process.ppid:<8} "
            f"{process.user:<14} "
            f"{process.stat:<8} "
            f"{process_state_label(process.stat):<15} "
            f"{process.cpu_percent:>6.1f}% "
            f"{process.memory_percent:>6.1f}% "
            f"{process.elapsed_time:>12} "
            f"{process.command:<18} "
            f"{process_health(process.stat)}"
        )
