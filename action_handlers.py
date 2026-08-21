#!/usr/bin/env python3

import subprocess

from typing import Callable, Dict, List, Optional

from health_report import main as run_interpreted_health_report


ActionHandler = Callable[[], int]
OutputFormatter = Callable[[str], None]


def print_header(title: str) -> None:
    """Bir sistem kontrolü için standart başlık yazdırır."""

    print(f"\n[{title}]")
    print("-" * 60)


def execute_command(
    title: str,
    command: List[str],
    output_formatter: Optional[OutputFormatter] = None,
    empty_message: str = "Herhangi bir sorun bulunamadı.",
) -> int:
    """Sabit bir salt-okunur komutu güvenli biçimde çalıştırır."""

    print_header(title)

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

    if output_formatter is not None:
        output_formatter(output)
    elif output:
        print(output)
    elif error_output:
        print(error_output)
    else:
        print(empty_message)

    return 0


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
        print(
            "/bin/bash giriş kabuğuna sahip "
            "kullanıcı bulunamadı."
        )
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


def show_disk() -> int:
    """Disk kullanımını gösterir."""

    return execute_command(
        title="DISK KONTROLÜ",
        command=[
            "df",
            "-h",
            "-x",
            "tmpfs",
            "-x",
            "devtmpfs",
        ],
    )


def show_memory() -> int:
    """Bellek kullanımını gösterir."""

    return execute_command(
        title="MEMORY KONTROLÜ",
        command=[
            "free",
            "-h",
        ],
    )


def show_uptime() -> int:
    """Sistemin çalışma süresini gösterir."""

    return execute_command(
        title="UPTIME KONTROLÜ",
        command=[
            "uptime",
        ],
    )


def show_services() -> int:
    """Başarısız systemd servislerini gösterir."""

    return execute_command(
        title="SERVICES KONTROLÜ",
        command=[
            "systemctl",
            "--failed",
            "--no-legend",
            "--no-pager",
        ],
    )


def show_users() -> int:
    """Giriş kabuğu /bin/bash olan kullanıcıları gösterir."""

    return execute_command(
        title="USERS KONTROLÜ",
        command=[
            "getent",
            "passwd",
        ],
        output_formatter=print_bash_users,
    )


def show_health() -> int:
    """Yorumlanmış genel sistem sağlık raporunu çalıştırır."""

    return run_interpreted_health_report()


ACTION_HANDLERS: Dict[str, ActionHandler] = {
    "disk": show_disk,
    "memory": show_memory,
    "uptime": show_uptime,
    "services": show_services,
    "users": show_users,
    "health": show_health,
}


def run_action(action: str) -> int:
    """İzin verilen eylemi ilgili handler üzerinden çalıştırır."""

    handler = ACTION_HANDLERS.get(action)

    if handler is None:
        print(
            f"Hata: '{action}' isimli işleme "
            "izin verilmiyor."
        )
        return 1

    return handler()
