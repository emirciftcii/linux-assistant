#!/usr/bin/env python3

import argparse
import subprocess
from typing import Dict, List

from health_report import main as run_interpreted_health_report
from intent_router import route_intent
from qwen_provider import QwenProvider, QwenProviderError
from safety_guard import is_mutating_request


# Çalıştırılmasına izin verilen komutlar sabit olarak tanımlanır.
ALLOWED_ACTIONS: Dict[str, List[str]] = {
    "disk": [
        "df",
        "-h",
        "-x",
        "tmpfs",
        "-x",
        "devtmpfs",
    ],
    "memory": [
        "free",
        "-h",
    ],
    "uptime": [
        "uptime",
    ],
    "services": [
        "systemctl",
        "--failed",
        "--no-legend",
        "--no-pager",
    ],
    "users": [
        "getent",
        "passwd",
    ],
}


def print_bash_users(passwd_output: str) -> None:
    """Giriş kabuğu /bin/bash olan kullanıcıları yazdırır."""

    users = []

    for line in passwd_output.splitlines():
        fields = line.split(":")

        if len(fields) != 7:
            continue

        username = fields[0]
        uid = fields[2]
        home_directory = fields[5]
        login_shell = fields[6].strip()

        if login_shell == "/bin/bash":
            users.append(
                (username, uid, home_directory)
            )

    if not users:
        print("/bin/bash giriş kabuğuna sahip kullanıcı bulunamadı.")
        return

    print(
        f"{'KULLANICI':<20} "
        f"{'UID':<8} "
        f"{'EV DİZİNİ'}"
    )
    print("-" * 60)

    for username, uid, home_directory in users:
        print(
            f"{username:<20} "
            f"{uid:<8} "
            f"{home_directory}"
        )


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

    if result.returncode != 0:
        if error_output:
            print(error_output)
        else:
            print("Hata: Komut başarısız oldu.")

        return result.returncode

    if action == "users":
        print_bash_users(output)
        return 0

    if output:
        print(output)
    elif error_output:
        print(error_output)
    else:
        print("Herhangi bir sorun bulunamadı.")

    return result.returncode


def run_health_check() -> int:
    """Temel kontrolleri sırayla çalıştırır."""

    exit_code = 0

    health_actions = (
        "disk",
        "memory",
        "uptime",
        "services",
    )

    for action in health_actions:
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
        choices=[
            "disk",
            "memory",
            "uptime",
            "services",
            "users",
            "health",
            "ask",
        ],
        help="Çalıştırılacak sistem kontrolü",
    )

    parser.add_argument(
        "query",
        nargs="?",
        help="Doğal dilde yazılmış sistem yönetimi isteği",
    )

    return parser


def main() -> int:
    parser = create_parser()
    arguments = parser.parse_args()

    if arguments.action == "ask":
        if not arguments.query:
            print(
                "Hata: ask komutuyla birlikte "
                "bir soru yazmalısınız."
            )
            return 2

        if is_mutating_request(arguments.query):
            print(
                "Güvenlik reddi: Sistem durumunu değiştiren "
                "istekler desteklenmiyor."
            )
            return 2

        provider_name = "Qwen"

        try:
            detected_action = QwenProvider().detect_action(
                arguments.query
            )
        except QwenProviderError as error:
            print(f"Qwen kullanılamadı: {error}")
            print(
                "Kural tabanlı yönlendiriciye geçiliyor."
            )

            provider_name = "Kural tabanlı"
            detected_action = route_intent(
                arguments.query
            )

        if detected_action is None:
            print("İstek anlaşılamadı.")
            print(
                "Disk, bellek, servis, kullanıcı, "
                "çalışma süresi veya genel sağlık "
                "durumunu sorabilirsiniz."
            )
            return 2

        print(f"Sağlayıcı: {provider_name}")
        print(f"Algılanan eylem: {detected_action}")

        if detected_action == "health":
            return run_interpreted_health_report()

        return execute_action(detected_action)

    if arguments.action == "health":
        return run_interpreted_health_report()

    return execute_action(arguments.action)


if __name__ == "__main__":
    raise SystemExit(main())
