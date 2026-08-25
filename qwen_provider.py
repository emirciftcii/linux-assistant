import json
import os
import socket
from typing import Optional
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

DEFAULT_API_URL = "http://127.0.0.1:11434/api/chat"
DEFAULT_MODEL = "qwen2.5:1.5b-instruct"

VALID_CLASSIFICATIONS = (
    "disk",
    "memory",
    "uptime",
    "services",
    "users",
    "ports",
    "resources",
    "health",
    "unknown",
)

ALLOWED_ACTIONS = {
    "disk",
    "memory",
    "uptime",
    "services",
    "users",
    "ports",
    "resources",
    "health",
}


class QwenProviderError(RuntimeError):
    """Qwen sağlayıcısıyla iletişim kurulamadığında oluşan hata."""


class QwenProvider:
    """Yerel Ollama API'sindeki Qwen modelini kullanan niyet sağlayıcısı."""

    name = "Qwen"

    def __init__(
        self,
        api_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: Optional[float] = None,
    ) -> None:
        self.api_url = api_url or os.getenv(
            "OLLAMA_API_URL",
            DEFAULT_API_URL,
        )

        self.model = model or os.getenv(
            "OLLAMA_MODEL",
            DEFAULT_MODEL,
        )

        if timeout is None:
            timeout_text = os.getenv("OLLAMA_TIMEOUT", "30")

            try:
                self.timeout = float(timeout_text)
            except ValueError as error:
                raise QwenProviderError(
                    "OLLAMA_TIMEOUT sayısal bir değer olmalıdır."
                ) from error
        else:
            self.timeout = float(timeout)

    def detect_action(self, message: str) -> Optional[str]:
        """Kullanıcının isteğini izin verilen bir eyleme dönüştürür."""

        if not message or not message.strip():
            return None

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Sen yalnızca bir niyet sınıflandırıcısısın. "
                        "Kullanıcının isteğini şu eylemlerden biriyle "
                        "sınıflandır: disk, memory, uptime, services, "
                        "users, ports, resources, health veya unknown. "

                        "ÖNCELİKLİ KURAL: Kullanıcı sistem durumunu değiştirmek "
                        "istiyorsa konu disk, servis, kullanıcı veya port olsa bile "
                        "sonuç unknown olmalıdır. Görüntüleme ve kontrol istekleri "
                        "salt okunur eylemlerle sınıflandırılmalıdır. "

                        "Disk ve depolama istekleri disk olmalıdır. "

                        "RAM, bellek ve hafıza istekleri memory olmalıdır. "
                        "RAM, bellek veya hafızanın yeterli olup olmadığını "
                        "soran istekler her zaman memory olmalıdır. "

                        "Çalışma süresi ve sistemin en son açılma zamanı "
                        "uptime olmalıdır. "

                        "Systemd durumunu görüntüleme, başarısız veya çöken "
                        "servisleri listeleme istekleri services olmalıdır. "
                        "services yalnızca servis durumunu görüntüleme ve "
                        "başarısız servisleri listeleme istekleri içindir. "

                        "/bin/bash giriş kabuğuna sahip kullanıcıları, "
                        "oturum açabilen hesapları veya giriş yapabilen "
                        "kullanıcıları listeleme istekleri users olmalıdır. "
                        "Dinleyen TCP portlarını, açık ağ soketlerini veya "
                        "belirli bir portun dinlenip dinlenmediğini görüntüleme "
                        "istekleri ports olmalıdır. "

                        "En çok CPU, RAM veya sistem kaynağı kullanan processleri "
                        "listeleme ve genel CPU ile bellek kaynak özetini görüntüleme "
                        "istekleri resources olmalıdır. "
                        "Yalnızca genel RAM durumunu görüntüleme isteği memory; "
                        "RAM kullanan processleri sıralama isteği resources olmalıdır. "
                        "Process sonlandırma, öldürme veya kill istekleri unknown "
                        "olmalıdır. "

                        "Sistemin genel durumu, genel problem kontrolü ve "
                        "genel sağlık kontrolü health olmalıdır. "

                        "Servis başlatma, durdurma, yeniden başlatma, "
                        "etkinleştirme veya devre dışı bırakma istekleri "
                        "unknown olmalıdır. "
                        "Kullanıcı silme, paket kurma, yükleme veya sistem "
                        "durumunu değiştiren diğer istekler unknown olmalıdır. "
                        "Port açma, kapatma veya firewall kuralı değiştirme "
                        "istekleri unknown olmalıdır. "
                        "Bu konuların dışındaki yemek, hava durumu ve genel "
                        "bilgi istekleri unknown olmalıdır. "
                        "Kelime benzerliğine dayanarak eylem uydurma. "
                        "Sistem verisi, açıklama veya Linux komutu üretme. "
                        "Yalnızca JSON nesnesi döndür. "
                        "Örnek: {\"action\":\"disk\"}"
                    ),
                },
                {
                    "role": "user",
                    "content": "Bana bir yemek tarifi ver",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"unknown\"}",
                },
                {
                    "role": "user",
                    "content": "Bugün hava nasıl?",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"unknown\"}",
                },
                {
                    "role": "user",
                    "content": "Kök bölümde ne kadar yer kaldı?",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"disk\"}",
                },
                {
                    "role": "user",
                    "content": "RAM kullanımını kontrol et",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"memory\"}",
                },
                {
                    "role": "user",
                    "content": (
                        "En fazla CPU tüketen "
                        "processleri listele"
                    ),
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"resources\"}",
                },
                {
                    "role": "user",
                    "content": "Giriş yapabilen kullanıcıları listele",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"users\"}",
                },
                {
                    "role": "user",
                    "content": "Dinleyen TCP portlarını göster",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"ports\"}",
                },
                                {
                    "role": "user",
                    "content": "8080 portunu dış erişime aç",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"unknown\"}",
                },
                {
                    "role": "user",
                    "content": "Apache servisini durdur",
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"unknown\"}",
                },
                                {
                    "role": "user",
                    "content": (
                        "En fazla CPU tüketen "
                        "processleri listele"
                    ),
                },
                {
                    "role": "assistant",
                    "content": "{\"action\":\"resources\"}",
                },
                {
                    "role": "user",
                    "content": message.strip(),
                },
            ],
            "format": "json",
            "options": {
                "temperature": 0,
                "num_predict": 20,
                "num_ctx": 1024,
                "num_thread": 1,
            },
            "stream": False,
            "keep_alive": "15m",
        }

        request = Request(
            self.api_url,
            data=json.dumps(
                payload,
                ensure_ascii=False,
            ).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
            },
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                response_text = response.read().decode("utf-8")

        except (HTTPError, URLError, socket.timeout) as error:
            raise QwenProviderError(
                f"Qwen sağlayıcısına erişilemedi: {error}"
            ) from error

        try:
            response_data = json.loads(response_text)
            model_content = response_data["message"]["content"]
            classification = json.loads(model_content)
            action = classification.get("action")

        except (
            json.JSONDecodeError,
            KeyError,
            TypeError,
            AttributeError,
        ) as error:
            raise QwenProviderError(
                "Qwen sağlayıcısı geçerli bir sınıflandırma döndürmedi."
            ) from error

        if not isinstance(action, str):
            return None

        action = action.strip().lower()

        if action == "unknown":
            return None

        if action not in VALID_CLASSIFICATIONS:
            return None

        if action not in ALLOWED_ACTIONS:
            return None

        return action
