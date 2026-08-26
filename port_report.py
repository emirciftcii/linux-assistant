#!/usr/bin/env python3

import ipaddress
import re
import subprocess

from dataclasses import dataclass
from typing import List, Optional, Tuple
from process_report import print_process_details


ALLOWED_NETWORK_PORTS = {
    22: "SSH",
}

LOCAL_ONLY_PORTS = {
    11434: "Ollama API",
}

PLAINTEXT_PORTS = {
    21: "FTP",
    23: "Telnet",
    80: "HTTP",
    110: "POP3",
    143: "IMAP",
    389: "LDAP",
}


class PortReportError(RuntimeError):
    """Dinleyen portlar alınamadığında oluşan hata."""


@dataclass(frozen=True)
class TcpListener:
    address: str
    port: int
    pid: Optional[int] = None
    process_name: Optional[str] = None


@dataclass(frozen=True)
class PortAssessment:
    status: str
    policy: str
    explanation: str


def parse_endpoint(endpoint: str):
    """ss adres:port alanını adres ve port olarak ayırır."""

    if endpoint.startswith("["):
        closing_bracket = endpoint.find("]")

        if closing_bracket == -1:
            raise ValueError(
                f"Geçersiz IPv6 uç noktası: {endpoint}"
            )

        address = endpoint[1:closing_bracket]
        port_text = endpoint[closing_bracket + 1:]

        if not port_text.startswith(":"):
            raise ValueError(
                f"Geçersiz IPv6 uç noktası: {endpoint}"
            )

        port_text = port_text[1:]
    else:
        address, port_text = endpoint.rsplit(":", 1)

    return address, int(port_text)

PROCESS_PATTERN = re.compile(
    r'users:\(\("([^"]+)",pid=(\d+)'
)


def parse_process_details(
    process_text: str,
) -> Tuple[Optional[str], Optional[int]]:
    """ss süreç alanından ilk process adını ve PID'yi çıkarır."""

    match = PROCESS_PATTERN.search(process_text)

    if match is None:
        return None, None

    process_name = match.group(1)
    pid = int(match.group(2))

    return process_name, pid

def parse_ss_output(output: str) -> List[TcpListener]:
    """ss -H -lntp çıktısını ayrıştırır."""

    listeners = []

    for line in output.splitlines():
        fields = line.split()

        if len(fields) < 5:
            continue

        state = fields[0]

        if state != "LISTEN":
            continue

        try:
            address, port = parse_endpoint(fields[3])
        except (ValueError, IndexError):
            continue

        process_text = " ".join(fields[5:])
        process_name, pid = parse_process_details(
            process_text
        )

        listeners.append(
            TcpListener(
                address=address,
                port=port,
                pid=pid,
                process_name=process_name,
            )
        )

    return listeners


def listener_scope(address: str) -> str:
    """Dinleme adresinin ağ kapsamını belirler."""

    normalized_address = address.split("%", 1)[0]

    if normalized_address == "0.0.0.0":
        return "TÜM IPv4"

    if normalized_address in {"::", "*"}:
        return "TÜM IPv6"

    try:
        parsed_address = ipaddress.ip_address(
            normalized_address
        )
    except ValueError:
        return "BİLİNMİYOR"

    if parsed_address.is_loopback:
        return "YEREL"

    return "AĞ"


def assess_listener(
    listener: TcpListener,
) -> PortAssessment:
    """Dinleyen TCP portunu güvenlik politikasına göre değerlendirir."""

    scope = listener_scope(listener.address)

    if scope == "YEREL":
        service_name = (
            LOCAL_ONLY_PORTS.get(listener.port)
            or ALLOWED_NETWORK_PORTS.get(listener.port)
            or PLAINTEXT_PORTS.get(listener.port)
            or "Yerel servis"
        )

        return PortAssessment(
            status="OK",
            policy="YEREL",
            explanation=service_name,
        )

    if listener.port in LOCAL_ONLY_PORTS:
        service_name = LOCAL_ONLY_PORTS[listener.port]

        return PortAssessment(
            status="CRITICAL",
            policy="LOCAL-ONLY İHLALİ",
            explanation=(
                f"{service_name} yalnızca loopback "
                "adresinde dinlemelidir."
            ),
        )

    if listener.port in PLAINTEXT_PORTS:
        service_name = PLAINTEXT_PORTS[listener.port]

        return PortAssessment(
            status="WARNING",
            policy="ŞİFRESİZ PROTOKOL",
            explanation=(
                f"{service_name} trafiği ağ üzerinde "
                "şifrelenmeden taşınabilir."
            ),
        )

    if listener.port in ALLOWED_NETWORK_PORTS:
        service_name = ALLOWED_NETWORK_PORTS[listener.port]

        return PortAssessment(
            status="OK",
            policy="İZİNLİ",
            explanation=service_name,
        )

    return PortAssessment(
        status="WARNING",
        policy="TANIMSIZ",
        explanation=(
            "Bu ağ portu mevcut politikada tanımlanmamış."
        ),
    )


def collect_tcp_listeners() -> List[TcpListener]:
    """Dinleyen TCP soketlerini ss ile toplar."""

    try:
        result = subprocess.run(
            [
                "ss",
                "-H",
                "-lntp",
            ],
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        raise PortReportError(
            "ss komutu zaman aşımına uğradı."
        ) from error
    except OSError as error:
        raise PortReportError(
            f"ss komutu çalıştırılamadı: {error}"
        ) from error

    if result.returncode != 0:
        message = (
            result.stderr.strip()
            or "ss komutu başarısız oldu."
        )
        raise PortReportError(message)

    return parse_ss_output(result.stdout)


def format_endpoint(listener: TcpListener) -> str:
    """Adres ve portu okunabilir uç nokta biçimine getirir."""

    if ":" in listener.address:
        return f"[{listener.address}]:{listener.port}"

    return f"{listener.address}:{listener.port}"


def run_port_report(
        port_filter: Optional[int] = None,
        ) -> int:
    """Dinleyen TCP portlarını değerlendirip raporlar."""

    print("\n[DİNLEYEN TCP PORTLARI]")
    print("-" * 110)

    try:
        listeners = collect_tcp_listeners()
    except PortReportError as error:
        print(f"Hata: {error}")
        return 1
    if port_filter is not None:
        listeners = [
            listener
            for listener in listeners
            if listener.port == port_filter
        ]

        if not listeners:
            print(
                f"TCP/{port_filter} portunda dinleyen "
                "bir socket bulunamadı."
            )
            return 0

    elif not listeners:
        print("Dinleyen TCP portu bulunamadı.")
        return 0

    print(
        f"{'UÇ NOKTA':<24} "
        f"{'KAPSAM':<14} "
        f"{'PID':<8} "
        f"{'PROCESS':<16} "
        f"{'POLİTİKA':<22} "
        f"{'DURUM':<10} "
        f"{'AÇIKLAMA'}"
    )
    print("-" * 135)

    status_counts = {
        "OK": 0,
        "WARNING": 0,
        "CRITICAL": 0,
    }

    for listener in listeners:
        assessment = assess_listener(listener)
        status_counts[assessment.status] += 1

        pid_text = (
            str(listener.pid)
            if listener.pid is not None
            else "-"
        )
        process_text = (
            listener.process_name
            if listener.process_name is not None
            else "-"
        )

        print(
            f"{format_endpoint(listener):<24} "
            f"{listener_scope(listener.address):<14} "
            f"{pid_text:<8} "
            f"{process_text:<16} "
            f"{assessment.policy:<22} "
            f"{assessment.status:<10} "
            f"{assessment.explanation}"
        )

    print("-" * 135)
    print(
        f"Toplam: {len(listeners)} | "
        f"OK: {status_counts['OK']} | "
        f"Warning: {status_counts['WARNING']} | "
        f"Critical: {status_counts['CRITICAL']}"
    )
    print()
    print(
        "Not: Bu rapor dinleyen soketleri değerlendirir; "
        "firewall ve harici ağ erişimini henüz doğrulamaz."
    )

    visible_pids = sorted(
        {
            listener.pid
            for listener in listeners
            if listener.pid is not None
        }
    )

    if visible_pids:
        print_process_details(visible_pids)
    else:
        print()
        print(
            "Süreç bilgileri mevcut kullanıcı yetkileriyle "
            "görüntülenemedi. Port denetimi etkilenmedi."
        )

    return 0
