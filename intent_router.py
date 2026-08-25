#!/usr/bin/env python3

import unicodedata

from typing import Dict, List, Optional

INTENT_KEYWORDS: Dict[str, List[str]] = {

     "ports": [
        "dinleyen port",
        "açık port",
        "acik port",
        "tcp port",
        "ağ port",
        "ag port",
        "dinleyen soket",
        "açık soket",
        "acik soket",
        "listening port",
        "socket",
        "soket",
        "port",
    ],

    "users": [
        "giriş yapabilen kullanıcı",
        "giris yapabilen kullanici",
        "oturum açabilen",
        "oturum acabilen",
        "/bin/bash",
        "login shell",
        "giriş yetkisi olan",
        "giris yetkisi olan",
    ],
    "health": [
        "sağlık",
        "sağlıklı",
        "saglik",
        "saglikli",
        "genel durum",
        "sistem durumu",
        "health",
    ],
    "services": [
        "servis",
        "service",
        "systemctl",
        "başarısız",
        "basarisiz",
        "failed",
    ],
    "resources": [
        "kaynak kullanan",
        "kaynak tüketen",
        "kaynak tuketen",
        "en çok cpu",
        "en cok cpu",
        "en fazla cpu",
        "cpu kullanan process",
        "cpu kullanan süreç",
        "cpu kullanan surec",
        "en çok bellek kullanan",
        "en cok bellek kullanan",
        "en çok ram kullanan",
        "en cok ram kullanan",
        "en fazla ram",
        "process kullanımı",
        "process kullanimi",
        "top process",
        "sistem kaynak özeti",
        "sistem kaynak ozeti",
    ],
    "memory": [
        "bellek",
        "ram",
        "memory",
    ],
    "disk": [
        "disk",
        "depolama",
        "boş alan",
        "bos alan",
        "dosya sistemi",
        "filesystem",
    ],
    "uptime": [
        "uptime",
        "çalışma süresi",
        "calisma suresi",
        "ne kadar süredir",
        "ne kadar suredir",
        "açık",
        "acik",
    ],
}


def normalize_text(text: str) -> str:
    """Türkçe karakterleri karşılaştırmaya uygun hâle getirir."""

    normalized = unicodedata.normalize(
        "NFKD",
        text.casefold(),
    )

    without_marks = "".join(
        character
        for character in normalized
        if not unicodedata.combining(character)
    )

    return without_marks.replace("ı", "i").strip()

def route_intent(message: str) -> Optional[str]:
    """Kullanıcı mesajını izin verilen bir eyleme dönüştürür."""

    normalized_message = normalize_text(message)

    for action, keywords in INTENT_KEYWORDS.items():
        for keyword in keywords:
            normalized_keyword = normalize_text(keyword)

            if normalized_keyword in normalized_message:
                return action

    return None
