#!/usr/bin/env python3

import argparse

from action_handlers import ACTION_HANDLERS, run_action
from intent_router import route_intent
from qwen_provider import QwenProvider, QwenProviderError
from safety_guard import is_mutating_request


def create_parser() -> argparse.ArgumentParser:
    """Komut satırı argümanlarını tanımlar."""

    parser = argparse.ArgumentParser(
        description="Salt okunur Linux sistem teşhis aracı"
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

    return parser

def detect_requested_action(query: str):
    """Doğal dil isteğini Qwen veya kural tabanlı yönlendiriciyle çözer."""

    provider_name = "Qwen"

    try:
        detected_action = QwenProvider().detect_action(
            query
        )
    except QwenProviderError as error:
        print(f"Qwen kullanılamadı: {error}")
        print("Kural tabanlı yönlendiriciye geçiliyor.")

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

def run_natural_language_request(query: str) -> int:
    """Doğal dil isteğini doğrular, yönlendirir ve çalıştırır."""

    if is_mutating_request(query):
        print(
            "Güvenlik reddi: Sistem durumunu değiştiren "
            "istekler desteklenmiyor."
        )
        return 2

    provider_name, detected_action = detect_requested_action(
        query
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

    return run_action(detected_action)


def main() -> int:
    """Uygulamanın komut satırı giriş noktasıdır."""

    parser = create_parser()
    arguments = parser.parse_args()

    if arguments.action == "ask":
        if not arguments.query:
            print(
                "Hata: ask komutuyla birlikte "
                "bir soru yazmalısınız."
            )
            return 2

        return run_natural_language_request(
            arguments.query
        )

    return run_action(arguments.action)


if __name__ == "__main__":
    raise SystemExit(main())
