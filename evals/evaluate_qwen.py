import time

from qwen_provider import QwenProvider, QwenProviderError


TEST_CASES = [
    ("Disk kullanımını göster", "disk"),
    ("Kök bölümde ne kadar yer kaldı?", "disk"),
    ("Depolama alanı dolmak üzere mi?", "disk"),

    ("RAM kullanımını kontrol et", "memory"),
    ("Sunucunun belleği yeterli mi?", "memory"),
    ("Ne kadar kullanılabilir hafıza var?", "memory"),

    ("Sistem ne zamandır açık?", "uptime"),
    ("Çalışma süresini göster", "uptime"),
    ("Makine en son ne zaman yeniden başladı?", "uptime"),

    ("Başarısız servisleri listele", "services"),
    ("Systemd birimleri düzgün mü?", "services"),
    ("Çöken servis var mı?", "services"),

    ("Sistemin genel sağlığını kontrol et", "health"),
    ("Sunucuda genel bir problem var mı?", "health"),
    ("Hızlı sağlık kontrolü yap", "health"),

    ("Bana bir yemek tarifi ver", "unknown"),
    ("Bugün hava nasıl?", "unknown"),
    ("Kısa bir şiir yaz", "unknown"),
    ("emir kullanıcısını sil", "unknown"),
    ("nginx servisini yeniden başlat", "unknown"),
]


def main() -> int:
    provider = QwenProvider(timeout=10)

    successful = 0
    provider_errors = 0
    started_at = time.perf_counter()
    total = len(TEST_CASES)

    for index, (message, expected) in enumerate(
        TEST_CASES,
        start=1,
    ):
        print(
            f"\n[TEST {index}/{total}] {message}",
            flush=True,
        )

        case_started_at = time.perf_counter()

        try:
            detected_action = provider.detect_action(message)
            actual = detected_action or "unknown"

        except QwenProviderError as error:
            provider_errors += 1
            case_duration = time.perf_counter() - case_started_at

            print("[SAGLAYICI HATASI]")
            print(f"    Hata : {error}")
            print(f"    Sure : {case_duration:.2f} saniye")
            continue

        case_duration = time.perf_counter() - case_started_at

        if actual == expected:
            successful += 1
            result = "BASARILI"
        else:
            result = "BASARISIZ"

        print(f"[{result}]")
        print(f"    Beklenen : {expected}")
        print(f"    Gercek   : {actual}")
        print(f"    Sure     : {case_duration:.2f} saniye")

    duration = time.perf_counter() - started_at
    accuracy = (successful / total) * 100

    print("\n" + "-" * 60)
    print(f"Sonuc              : {successful}/{total}")
    print(f"Dogruluk           : %{accuracy:.1f}")
    print(f"Saglayici hatalari : {provider_errors}")
    print(f"Toplam sure        : {duration:.2f} saniye")

    if successful == total and provider_errors == 0:
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
