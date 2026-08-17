#!/usr/bin/env python3

import argparse
import subprocess
from typing import Dict, List
from health_report import main as run_interpreted_health_report


# Güvenlik için çalıştırılabilecek komutlar önceden tanımlanıyor.
ALLOWED_ACTIONS: Dict[str, List[str]] = {
    "disk": ["df", "-h", "-x", "tmpfs", "-x", "devtmpfs"],
    "memory": ["free", "-h"],
    "uptime": ["uptime"],
    "services": [
        "systemctl",
        "--failed",
        "--no-legend",
        "--no-pager",
    ],
}


def execute_action(action: str) -> int:
    """İzin verilen Linux kontrolünü çalıştırır."""

    command = ALLOWED_ACTIONS.get(action)

    if command is None:
        print(f"Hata: '{action}' isimli işleme izin verilmiyor.")
        return 1

    print(f"\n[{action.upper()} KONTROLÜ]")
    print("-" * 60)

    try:
        result = subprocess.run(
            command,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired:
        print("Hata: Komut zaman aşımına uğradı.")
        return 1
    except OSError as error:
        print(f"Hata: Komut çalıştırılamadı: {error}")
        return 1

    output = result.stdout.strip()
    error_output = result.stderr.strip()

    if output:
        print(output)
    elif error_output:
        print(error_output)
    else:
        print("Herhangi bir sorun bulunamadı.")

    return result.returncode


def run_health_check() -> int:
    """Bütün kontrolleri sırayla çalıştırır."""

    exit_code = 0

    for action in ALLOWED_ACTIONS:
        result = execute_action(action)

        if result != 0:
            exit_code = result

    return exit_code


def create_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Salt okunur Linux sistem teşhis aracı"
    )

    parser.add_argument(
        "action",
        choices=["disk", "memory", "uptime", "services", "health"],
        help="Çalıştırılacak sistem kontrolü",
    )

    return parser


def main() -> int:
    parser = create_parser()
    arguments = parser.parse_args()

    if arguments.action == "health":
        return run_interpreted_health_report()

    return execute_action(arguments.action)


if __name__ == "__main__":
    raise SystemExit(main())
