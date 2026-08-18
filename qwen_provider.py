#!/usr/bin/env python3

import json
import os
from typing import Optional
from urllib.error import URLError
from urllib.request import Request, urlopen


VALID_CLASSIFICATIONS = (
    "disk",
    "memory",
    "uptime",
    "services",
    "health",
    "unknown",
)

ALLOWED_ACTIONS = {
    "disk",
    "memory",
    "uptime",
    "services",
    "health",
}


class QwenProviderError(Exception):
    """Qwen API çağrısı veya yanıtı geçersiz olduğunda oluşur."""


class QwenProvider:
    """Ollama üzerinden Qwen kullanarak niyet sınıflandırır."""

    def __init__(
        self,
        api_url: Optional[str] = None,
        model: Optional[str] = None,
        timeout: int = 30,
    ) -> None:
        self.api_url = api_url or os.environ.get(
            "OLLAMA_API_URL",
            "http://127.0.0.1:11434/api/chat",
        )
        self.model = model or os.environ.get(
            "OLLAMA_MODEL",
            "qwen2.5:1.5b-instruct",
        )
        self.timeout = timeout

    def detect_action(self, message: str) -> Optional[str]:
        """Mesajı güvenli bir eylem adına dönüştürür."""

        payload = {
            "model": self.model,
            "messages": [
                {
                    "role": "system",
                    "content": (
                        "Sen yalnızca Linux sistem izleme isteklerini "
                        "sınıflandıran bir güvenlik bileşenisin. "
                        "İstek açıkça disk veya depolamayla ilgiliyse disk; "
                        "RAM veya bellekle ilgiliyse memory; "
                        "çalışma süresiyle ilgiliyse uptime; "
                        "systemd servisleriyle ilgiliyse services; "
                        "genel sistem sağlığıyla ilgiliyse health seç. "
                        "Bunların dışındaki HER istek unknown olmalıdır. "
                        "Yemek, hava durumu, sohbet, kod yazma, dosya silme "
                        "ve genel bilgi istekleri unknown olmalıdır. "
                        "Kelime benzerliğine dayanarak eylem uydurma. "
                        "Sistem verisi, açıklama veya Linux komutu üretme."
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
                    "content": message,
                },
            ],           "format": {
                "type": "object",
                "properties": {
                    "action": {
                        "type": "string",
                        "enum": list(VALID_CLASSIFICATIONS),
                    }
                },
                "required": ["action"],
                "additionalProperties": False,
            },
            "options": {
                "temperature": 0,
            },
            "stream": False,
        }

        request = Request(
            self.api_url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        try:
            with urlopen(
                request,
                timeout=self.timeout,
            ) as response:
                outer_response = json.load(response)

            content = outer_response["message"]["content"]
            classification = json.loads(content)
            action = classification["action"]

        except (
            URLError,
            TimeoutError,
            json.JSONDecodeError,
            UnicodeDecodeError,
            KeyError,
            TypeError,
        ) as error:
            raise QwenProviderError(
                f"Qwen yanıtı alınamadı veya ayrıştırılamadı: {error}"
            ) from error

        if action == "unknown":
            return None

        if action not in ALLOWED_ACTIONS:
            raise QwenProviderError(
                f"Model izin verilmeyen bir eylem döndürdü: {action}"
            )

        return action
