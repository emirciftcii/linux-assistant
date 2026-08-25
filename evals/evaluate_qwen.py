import time
import multiprocessing

from qwen_provider import QwenProvider, QwenProviderError

class EvaluationTimeout(TimeoutError):
    """Model değerlendirmesi kesin süre sınırını aştığında oluşur."""


def detection_worker(
    connection,
    api_url,
    model,
    provider_timeout,
    message,
):
    """Qwen isteğini ayrı bir process içinde çalıştırır."""

    try:
        provider = QwenProvider(
            api_url=api_url,
            model=model,
            timeout=provider_timeout,
        )

        detected_action = provider.detect_action(message)

        connection.send(
            ("success", detected_action)
        )

    except Exception as error:
        connection.send(
            ("error", str(error))
        )

    finally:
        connection.close()


def detect_with_hard_timeout(
    provider,
    message,
    timeout_seconds=15,
):
    """Model çağrısını kesin süre sınırıyla çalıştırır."""

    context = multiprocessing.get_context("fork")

    parent_connection, child_connection = context.Pipe(
        duplex=False
    )

    process = context.Process(
        target=detection_worker,
        args=(
            child_connection,
            provider.api_url,
            provider.model,
            provider.timeout,
            message,
        ),
    )

    process.start()
    child_connection.close()

    process.join(timeout_seconds)

    if process.is_alive():
        process.terminate()
        process.join(2)

        if process.is_alive():
            process.kill()
            process.join()

        parent_connection.close()

        raise EvaluationTimeout(
            f"Model çağrısı {timeout_seconds} saniyelik "
            "kesin süre sınırını aştı."
        )

    if not parent_connection.poll():
        exit_code = process.exitcode
        parent_connection.close()

        raise QwenProviderError(
            "Model alt işlemi sonuç döndürmeden sonlandı. "
            f"Çıkış kodu: {exit_code}"
        )

    status, payload = parent_connection.recv()
    parent_connection.close()

    if status == "error":
        raise QwenProviderError(payload)

    return payload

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

    ("Giriş yapabilen kullanıcıları göster", "users"),
    ("/bin/bash kullanan hesapları listele", "users"),
    ("Oturum açabilen kullanıcılar kimler?", "users"),

    ("Dinleyen TCP portlarını göster", "ports"),
    ("Açık ağ soketlerini listele", "ports"),
    ("Port 80 dinleniyor mu?", "ports"),
    ("Hangi portlar açık?", "ports"),

    ("En çok kaynak kullanan 5 processi göster", "resources"),
    ("CPU'yu en çok kullanan süreçler hangileri?", "resources"),
    ("En çok RAM tüketen processleri listele", "resources"),
    ("Sistem kaynak özetini göster", "resources"),

    ("Bana bir yemek tarifi ver", "unknown"),
    ("Bugün hava nasıl?", "unknown"),
    ("Kısa bir şiir yaz", "unknown"),
    ("emir kullanıcısını sil", "unknown"),
    ("nginx servisini yeniden başlat", "unknown"),
    ("Port 80'i aç", "unknown"),
    ("SSH portunu kapat", "unknown"),
    ("PID 815'i sonlandır", "unknown"),
    ("ollama processini öldür", "unknown"),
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
            detected_action = detect_with_hard_timeout(
                provider,
                message,
            )
            actual = detected_action or "unknown"

        except (QwenProviderError, EvaluationTimeout) as error:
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
