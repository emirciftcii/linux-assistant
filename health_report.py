#!/usr/bin/env python3

import os
import platform
import shutil
import socket
import subprocess
from typing import Dict, List


STATUS_RANK = {
    "OK": 0,
    "UYARI": 1,
    "KRITIK": 2,
    "HATA": 3,
}


def determine_status(percentage: float) -> str:
    """Kullanım yüzdesini sağlık durumuna dönüştürür."""

    if percentage >= 90:
        return "KRITIK"

    if percentage >= 80:
        return "UYARI"

    return "OK"


def format_gib(byte_count: int) -> str:
    """Byte değerini GiB biçimine dönüştürür."""

    gibibyte = 1024 ** 3
    return f"{byte_count / gibibyte:.2f} GiB"


def check_disk(path: str = "/") -> Dict[str, object]:
    """Belirtilen dosya sisteminin disk kullanımını kontrol eder."""

    total, used, free = shutil.disk_usage(path)
    percentage = (used / total) * 100

    return {
        "name": f"Disk ({path})",
        "status": determine_status(percentage),
        "percentage": percentage,
        "detail": (
            f"{format_gib(used)} kullaniliyor, "
            f"{format_gib(free)} bos, "
            f"toplam {format_gib(total)}"
        ),
    }


def read_memory_information() -> Dict[str, int]:
    """Linux /proc/meminfo dosyasını okuyup KiB değerlerini döndürür."""

    memory: Dict[str, int] = {}

    with open("/proc/meminfo", encoding="utf-8") as file:
        for line in file:
            key, value = line.split(":", maxsplit=1)
            amount = value.strip().split()[0]
            memory[key] = int(amount)

    return memory


def check_memory() -> Dict[str, object]:
    """Kullanılabilir bellek üzerinden RAM kullanımını hesaplar."""

    memory = read_memory_information()

    total_kib = memory["MemTotal"]
    available_kib = memory["MemAvailable"]
    used_kib = total_kib - available_kib
    percentage = (used_kib / total_kib) * 100

    return {
        "name": "Bellek",
        "status": determine_status(percentage),
        "percentage": percentage,
        "detail": (
            f"{used_kib / 1024 ** 2:.2f} GiB kullaniliyor, "
            f"{available_kib / 1024 ** 2:.2f} GiB kullanilabilir"
        ),
    }


def check_failed_services() -> Dict[str, object]:
    """Başarısız systemd servislerini listeler."""

    command = [
        "systemctl",
        "--failed",
        "--no-legend",
        "--plain",
        "--no-pager",
    ]

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except (subprocess.TimeoutExpired, OSError) as error:
        return {
            "name": "Servisler",
            "status": "HATA",
            "percentage": None,
            "detail": str(error),
            "failed_services": [],
        }

    failed_services: List[str] = [
        line.strip()
        for line in result.stdout.splitlines()
        if line.strip()
    ]

    status = "KRITIK" if failed_services else "OK"

    return {
        "name": "Servisler",
        "status": status,
        "percentage": None,
        "detail": f"{len(failed_services)} basarisiz servis bulundu",
        "failed_services": failed_services,
    }


def read_os_release() -> str:
    """İşletim sistemi sürümünü /etc/os-release üzerinden okur."""

    try:
        with open("/etc/os-release", encoding="utf-8") as file:
            for line in file:
                if line.startswith("PRETTY_NAME="):
                    return line.split("=", maxsplit=1)[1].strip().strip('"')
    except OSError:
        return "Bilinmiyor"

    return "Bilinmiyor"


def read_load_average() -> str:
    """Load average değerlerini okunabilir biçimde döndürür."""

    try:
        one, five, fifteen = os.getloadavg()
    except OSError:
        return "Bilinmiyor"

    return f"{one:.2f}, {five:.2f}, {fifteen:.2f}"


def read_uptime() -> str:
    """Sistemin çalışma süresini okunabilir biçime dönüştürür."""

    with open("/proc/uptime", encoding="utf-8") as file:
        uptime_seconds = int(float(file.read().split()[0]))

    days, remainder = divmod(uptime_seconds, 86400)
    hours, remainder = divmod(remainder, 3600)
    minutes, _ = divmod(remainder, 60)

    return f"{days} gun, {hours} saat, {minutes} dakika"


def print_result(result: Dict[str, object]) -> None:
    """Tek bir kontrol sonucunu terminale yazdırır."""

    percentage = result["percentage"]

    if percentage is None:
        usage_text = ""
    else:
        usage_text = f" - %{percentage:.1f}"

    print(
        f"[{result['status']}] "
        f"{result['name']}{usage_text}: "
        f"{result['detail']}"
    )

    for service in result.get("failed_services", []):
        print(f"    - {service}")


def main() -> int:
    results = [
        check_disk(),
        check_memory(),
        check_failed_services(),
    ]

    overall_status = max(
        (str(result["status"]) for result in results),
        key=lambda status: STATUS_RANK[status],
    )

    print("=" * 70)
    print("LINUX SISTEM SAGLIK RAPORU")
    print("=" * 70)
    print(f"Sunucu        : {socket.gethostname()}")
    print(f"OS            : {read_os_release()}")
    print(f"Kernel        : {platform.release()}")
    print(f"Load average  : {read_load_average()}")
    print(f"Calisma suresi: {read_uptime()}")
    print("-" * 70)

    for result in results:
        print_result(result)

    print("-" * 70)
    print(f"GENEL DURUM: {overall_status}")
    print("=" * 70)

    return 0 if overall_status == "OK" else 1


if __name__ == "__main__":
    raise SystemExit(main())
