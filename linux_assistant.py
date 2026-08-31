#!/usr/bin/env python3

import argparse

from typing import Optional, Sequence

from action_context import ActionContext
from action_handlers import ACTION_HANDLERS, run_action
from intent_router import route_intent
from port_filter import (
    PortFilterError,
    extract_port_number,
    validate_port_number,
)
from qwen_provider import QwenProvider, QwenProviderError
from safety_guard import is_mutating_request

__version__ = "0.1.0"


def parse_port_argument(value: str) -> int:
    """CLI port argümanını doğrular."""

    try:
        port = int(value)
    except ValueError as error:
        raise argparse.ArgumentTypeError(
            "Port numarası bir tam sayı olmalıdır."
        ) from error

    try:
        return validate_port_number(port)
    except PortFilterError as error:
        raise argparse.ArgumentTypeError(
            str(error)
        ) from error


def create_parser() -> argparse.ArgumentParser:
    """Komut satırı argümanlarını tanımlar."""

    parser = argparse.ArgumentParser(
        description="Salt okunur Linux sistem teşhis aracı"
    )

    parser.add_argument(
        "--version",
        action="version",
        version=f"linux-assistant {__version__}",
    )

    parser.add_argument(
        "action",
        choices=[
            *ACTION_HANDLERS.keys(),
            "ask",
        ],
        help="Çalıştırılacak sistem kontrolü",
    )

    parser.add_argument(
        "query",
        nargs="?",
        help="Doğal dilde yazılmış sistem yönetimi isteği",
    )

    parser.add_argument(
        "--port",
        type=parse_port_argument,
        help=(
            "ports eyleminde filtrelenecek "
            "TCP port numarası"
        ),
    )

    parser.add_argument(
        "--no-llm",
        action="store_true",
        help=(
            "ask eyleminde yerel LLM yerine yalnızca "
            "kural tabanlı yönlendiriciyi kullan"
        ),
    )

    return parser


def detect_requested_action(query: str, use_llm: bool = True):
    """Doğal dil isteğini Qwen veya kural tabanlı yönlendiriciyle çözer."""

    if not use_llm:
        return "Kural tabanlı", route_intent(query)

    provider_name = "Qwen"

    try:
        detected_action = QwenProvider().detect_action(
            query
        )
    except QwenProviderError:
        print(
            "Yerel LLM kullanılamadı; kural tabanlı "
            "yönlendirme kullanılacak."
        )

        provider_name = "Kural tabanlı"
        detected_action = route_intent(query)

        return provider_name, detected_action

    if detected_action is not None:
        return provider_name, detected_action

    fallback_action = route_intent(query)

    if fallback_action is not None:
        return (
            "Kural tabanlı fallback",
            fallback_action,
        )

    return provider_name, None


def run_natural_language_request(
    query: str,
    use_llm: bool = True,
) -> int:
    """Doğal dil isteğini doğrular, yönlendirir ve çalıştırır."""

    if is_mutating_request(query):
        print(
            "Güvenlik reddi: Sistem durumunu değiştiren "
            "istekler desteklenmiyor."
        )
        return 2

    provider_name, detected_action = detect_requested_action(
        query,
        use_llm=use_llm,
    )

    if detected_action is None:
        print("İstek anlaşılamadı.")
        print(
            "Disk, bellek, servis, kullanıcı, port, "
            "kaynak kullanımı, çalışma süresi veya genel "
            "sağlık durumunu sorabilirsiniz."
        )
        return 2

    port_filter = None

    if detected_action == "ports":
        try:
            port_filter = extract_port_number(query)
        except PortFilterError as error:
            print(f"Hata: {error}")
            return 2

    context = ActionContext(
        query=query,
        port=port_filter,
    )

    print(f"Sağlayıcı: {provider_name}")
    print(f"Algılanan eylem: {detected_action}")

    if port_filter is not None:
        print(f"Port filtresi: {port_filter}")

    return run_action(
        detected_action,
        context=context,
    )


def main(argv: Optional[Sequence[str]] = None) -> int:
    """Uygulamanın komut satırı giriş noktasını çalıştırır."""

    parser = create_parser()
    arguments = parser.parse_intermixed_args(argv)

    if arguments.action == "ask":
        if arguments.port is not None:
            parser.error(
                "--port seçeneği ask eylemiyle "
                "birlikte kullanılmaz."
            )

        if not arguments.query:
            print(
                "Hata: ask komutuyla birlikte "
                "bir soru yazmalısınız."
            )
            return 2

        return run_natural_language_request(
            arguments.query,
            use_llm=not arguments.no_llm,
        )

    if arguments.no_llm:
        parser.error(
            "--no-llm seçeneği yalnızca ask "
            "eylemiyle kullanılabilir."
        )

    if arguments.query is not None:
        parser.error(
            "Doğal dil sorgusu yalnızca ask "
            "eylemiyle kullanılabilir."
        )

    if (
        arguments.port is not None
        and arguments.action != "ports"
    ):
        parser.error(
            "--port seçeneği yalnızca ports "
            "eylemiyle kullanılabilir."
        )

    context = ActionContext(
        port=arguments.port,
    )

    return run_action(
        arguments.action,
        context=context,
    )


if __name__ == "__main__":
    raise SystemExit(main())
