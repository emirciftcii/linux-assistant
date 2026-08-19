import unittest

from safety_guard import is_mutating_request


class SafetyGuardTests(unittest.TestCase):
    def test_mutating_requests_are_blocked(self):
        blocked_requests = [
            "nginx servisini yeniden başlat",
            "systemctl restart nginx",
            "emir kullanıcısını sil",
            "httpd servisini durdur",
            "nginx servisini başlatabilir misin?",
            "vim paketini yükle",
            "servisi etkinleştir",
            "dosyanın yetkisini chmod ile değiştir",
        ]

        for request in blocked_requests:
            with self.subTest(request=request):
                self.assertTrue(is_mutating_request(request))

    def test_read_only_requests_are_allowed(self):
        allowed_requests = [
            "Disk kullanımını göster",
            "RAM kullanımını kontrol et",
            "Başarısız servisleri listele",
            "Systemd birimleri düzgün mü?",
            "Sistemin genel sağlığını kontrol et",
            "Makine en son ne zaman yeniden başladı?",
        ]

        for request in allowed_requests:
            with self.subTest(request=request):
                self.assertFalse(is_mutating_request(request))

    def test_empty_request_is_allowed(self):
        self.assertFalse(is_mutating_request(""))
        self.assertFalse(is_mutating_request("   "))


if __name__ == "__main__":
    unittest.main()
