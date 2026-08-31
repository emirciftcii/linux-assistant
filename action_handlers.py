#!/usr/bin/env python3

import subprocess

from typing import Callable, Dict, List, Optional

from health_report import main as run_interpreted_health_report

from port_report import run_port_report

from resource_report import run_resource_report

from action_context import ActionContext
from disk_report import run_disk_report

ActionHandler = Callable[[ActionContext], int]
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

def show_resources(
    context: Optional[ActionContext] = None,
) -> int:
    """Sistem kaynak kullanımını ve yoğun processleri gösterir."""

    return run_resource_report()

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

def print_service_statuses(service_output: str) -> None:
    """Systemd servislerini durumlarıyla tablo olarak yazdırır."""

    services = []

    for line in service_output.splitlines():
        normalized_line = line.strip()

        if not normalized_line:
            continue

        if normalized_line.startswith("●"):
            normalized_line = normalized_line[1:].strip()

        fields = normalized_line.split(None, 4)

        if len(fields) < 4:
            continue

        unit = fields[0]
        active_state = fields[2]
        sub_state = fields[3]
        description = fields[4] if len(fields) == 5 else ""

        if active_state == "failed" or sub_state == "failed":
            display_state = "HATALI"
        elif active_state == "active":
            display_state = "ÇALIŞIYOR"
        elif active_state == "inactive":
            display_state = "ÇALIŞMIYOR"
        else:
            display_state = active_state.upper()

        services.append(
            (
                unit,
                display_state,
                sub_state,
                description,
            )
        )

    if not services:
        print("Listelenecek systemd servisi bulunamadı.")
        return

    print(
        f"{'SERVİS':<42} "
        f"{'DURUM':<14} "
        f"{'ALT DURUM':<12} "
        f"{'AÇIKLAMA'}"
    )
    print("-" * 100)

    active_count = 0
    inactive_count = 0
    failed_count = 0
    other_count = 0

    for unit, display_state, sub_state, description in services:
        if display_state == "ÇALIŞIYOR":
            active_count += 1
        elif display_state == "ÇALIŞMIYOR":
            inactive_count += 1
        elif display_state == "HATALI":
            failed_count += 1
        else:
            other_count += 1

        print(
            f"{unit:<42} "
            f"{display_state:<14} "
            f"{sub_state:<12} "
            f"{description}"
        )

    print("-" * 100)
    print(
        f"Toplam: {len(services)} | "
        f"Çalışan: {active_count} | "
        f"Çalışmayan: {inactive_count} | "
        f"Hatalı: {failed_count} | "
        f"Diğer: {other_count}"
    )


def show_disk(
        context: Optional[ActionContext] = None,
        ) -> int:
    """Disk kullanımını eşiklerle birlikte gösterir."""

    return run_disk_report()

def show_memory(
        context: Optional[ActionContext] = None,
        ) -> int:
    """Bellek kullanımını gösterir."""

    return execute_command(
        title="MEMORY KONTROLÜ",
        command=[
            "free",
            "-h",
        ],
    )


def show_uptime(
        context: Optional[ActionContext] = None,
        ) -> int:
    """Sistemin çalışma süresini gösterir."""

    return execute_command(
        title="UPTIME KONTROLÜ",
        command=[
            "uptime",
        ],
    )

def show_services(
        context: Optional[ActionContext] = None,
        ) -> int:
    """Yüklenmiş systemd servislerini durumlarıyla gösterir."""

    return execute_command(
        title="SERVİS DURUMLARI",
        command=[
            "systemctl",
            "list-units",
            "--type=service",
            "--all",
            "--no-legend",
            "--no-pager",
            "--plain",
        ],
        output_formatter=print_service_statuses,
    )

def show_users(
        context: Optional[ActionContext] = None,
        ) -> int:
    """Giriş kabuğu /bin/bash olan kullanıcıları gösterir."""

    return execute_command(
        title="USERS KONTROLÜ",
        command=[
            "getent",
            "passwd",
        ],
        output_formatter=print_bash_users,
    )


def show_health(
        context: Optional[ActionContext] = None,
        ) -> int:
    """Yorumlanmış genel sistem sağlık raporunu çalıştırır."""

    return run_interpreted_health_report()

def show_ports(
    context: Optional[ActionContext] = None,
) -> int:
    """Dinleyen TCP portlarını denetler."""

    port_filter = (
        context.port
        if context is not None
        else None
    )

    return run_port_report(
        port_filter=port_filter
    )

ACTION_HANDLERS: Dict[str, ActionHandler] = {
    "disk": show_disk,
    "memory": show_memory,
    "uptime": show_uptime,
    "services": show_services,
    "users": show_users,
    "health": show_health,
    "ports": show_ports,
    "resources": show_resources,
}

def run_action(
    action: str,
    context: Optional[ActionContext] = None,
) -> int:
    """İzin verilen eylemi ilgili handler üzerinden çalıştırır."""

    handler = ACTION_HANDLERS.get(action)

    if handler is None:
        print(
            f"Hata: '{action}' isimli işleme "
            "izin verilmiyor."
        )
        return 1

    action_context = context or ActionContext()

    return handler(action_context)
