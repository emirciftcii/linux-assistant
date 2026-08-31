# Deploy dosyaları

Bu dizin Linux Assistant'ın kısıtlı/operasyonel ortamlarda kullanılabilmesi için örnek yapılandırmalar içerir.

## sudoers

`sudoers/` altındaki dosyalar örnek sudo politikalarıdır.

- `linux-assistant-logging`: sudo olaylarının syslog'a yazılması için logging ayarları
- `linux-assistant-restricted`: `restricted_ops` grubu için bazı salt-okunur komutlara NOPASSWD izni örneği

> Not: Uygulamanın tüm eylemleri bu sudoers örneğindeki komutlarla birebir kapsanmaz. Üretimde kullanmadan önce ihtiyaç duyulan komutları ve argümanları kendi güvenlik politikanıza göre gözden geçirin.

## polkit

`polkit/00-linux-assistant-restricted.rules`, `restricted_ops` grubundaki kullanıcıların reboot/shutdown gibi güç yönetimi işlemlerini reddetmek için örnek polkit kuralıdır.

## systemd

`systemd/` altındaki dosyalar sudo olaylarını periyodik olarak işleyen servis ve timer örneğidir.

- `linux-assistant-sudo-alert.service`: sudo olaylarını okuyup sysadmin bildirimi üretir
- `linux-assistant-sudo-alert.timer`: servisi belirli aralıklarla çalıştırır

Bu dosyaları uygulamadan önce yolları, kullanıcı/grup adlarını ve kurum politikanızı doğrulayın.
