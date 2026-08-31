# Linux Assistant

Linux Assistant, Linux sistemlerde temel teşhisleri güvenli ve salt-okunur şekilde çalıştırmak için geliştirilmiş bir CLI aracıdır. Türkçe doğal dil isteklerini yerel LLM veya kural tabanlı yönlendirici ile desteklenen eylemlere dönüştürebilir.

> Bu proje sistem durumunu değiştiren işlemler için tasarlanmamıştır. Servis başlatma/durdurma, paket kurma, kullanıcı silme, dosya izinlerini değiştirme veya reboot gibi istekler güvenlik nedeniyle reddedilir.

## Özellikler

- Disk kullanımı ve büyük üst seviye dizinleri raporlama
- Bellek ve swap durumunu gösterme
- Sistem uptime bilgisini gösterme
- Systemd servis durumlarını listeleme
- `/bin/bash` giriş kabuğuna sahip kullanıcıları gösterme
- Dinleyen TCP portlarını ve basit port güvenlik değerlendirmesini gösterme
- CPU/RAM kaynak özeti ve en yoğun processleri listeleme
- Genel sistem sağlık raporu üretme
- Doğal dil ile istek yönlendirme (`ask`)
- Yerel Ollama/Qwen ile niyet sınıflandırma, kullanılamazsa kural tabanlı fallback
- Sudo olayları ve politika denetimi için yardımcı modüller

## Desteklenen eylemler

```text
disk       Disk kullanım raporu
memory     Bellek kullanımı
uptime     Çalışma süresi
services   Systemd servis durumları
users      /bin/bash shell kullanan kullanıcılar
ports      Dinleyen TCP portları
resources  CPU/RAM kaynak özeti ve processler
health     Genel sistem sağlık raporu
ask        Doğal dil isteği
```

## Kullanım örnekleri

```bash
python3 linux_assistant.py disk
python3 linux_assistant.py memory
python3 linux_assistant.py health
python3 linux_assistant.py ports
python3 linux_assistant.py ports --port 80
python3 linux_assistant.py users
```

Doğal dil örnekleri:

```bash
python3 linux_assistant.py ask "disk kullanımını göster"
python3 linux_assistant.py ask "80 portu dinliyor mu?"
python3 linux_assistant.py ask "sistemin genel sağlık durumunu göster"
```

Yerel LLM kullanmadan yalnızca kural tabanlı yönlendirme yapmak için:

```bash
python3 linux_assistant.py ask --no-llm "disk kullanımını göster"
```

Sürüm bilgisi:

```bash
python3 linux_assistant.py --version
```

## Yerel LLM ayarları

Varsayılan olarak `ask` modu yerel Ollama API üzerinden Qwen modelini kullanmaya çalışır.

Varsayılanlar:

```text
OLLAMA_API_URL=http://127.0.0.1:11434/api/chat
OLLAMA_MODEL=qwen2.5:1.5b-instruct
OLLAMA_TIMEOUT=30
```

İsterseniz ortam değişkenleriyle değiştirebilirsiniz:

```bash
export OLLAMA_API_URL="http://127.0.0.1:11434/api/chat"
export OLLAMA_MODEL="qwen2.5:1.5b-instruct"
export OLLAMA_TIMEOUT="30"
```

LLM erişilemezse araç otomatik olarak kural tabanlı yönlendiriciye geçer.

## Güvenlik modeli

- LLM yalnızca niyet sınıflandırma için kullanılır.
- LLM tarafından shell komutu üretilmez veya çalıştırılmaz.
- Çalıştırılabilecek eylemler kod içinde allowlist ile sınırlandırılmıştır.
- Doğal dil istekleri değişiklik yapan fiiller açısından kontrol edilir.
- Rapor komutları `subprocess.run` ile argüman listesi kullanılarak çalıştırılır; shell interpolation yapılmaz.
- `deploy/` altında sudoers, polkit ve systemd örnekleri bulunur.

## Test

Bu repodaki testler `unittest` ile çalıştırılabilir:

```bash
python3 -m unittest discover -s tests
```

Sözdizimi/bytecode kontrolü için:

```bash
python3 -m compileall -q .
```

Ortamda `pytest` varsa alternatif olarak:

```bash
python3 -m pytest -q
```

## GitHub notu

Bu proje Git ile takip edilebilir ve GitHub'a gönderilebilir. Değişikliklerden sonra tipik akış:

```bash
git status
git add .
git commit -m "Improve linux assistant basics"
git push origin master
```

Push etmeden önce testleri çalıştırmanız önerilir.

## Deploy dosyaları

`deploy/` dizini üretim benzeri kullanım için örnek yapılandırmalar içerir:

- `deploy/sudoers/`: Kısıtlı kullanıcılar için örnek sudoers kuralları
- `deploy/polkit/`: `restricted_ops` grubu için güç yönetimi kısıtları
- `deploy/systemd/`: Sudo olaylarını periyodik işleyen servis/timer örnekleri

Bu dosyaları doğrudan uygulamadan önce kendi sistem politikanıza göre gözden geçirin.

## Durum

Proje şu an erken aşamadadır. Salt-okunur Linux teşhis aracı olarak kullanılabilir; ancak üretim kullanımı için paketleme, kurulum dokümantasyonu, CI ve politika entegrasyonunun olgunlaştırılması önerilir.
