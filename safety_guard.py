import re
import unicodedata
from typing import Pattern, Tuple


MUTATING_PATTERNS: Tuple[Pattern[str], ...] = (
    re.compile(r"\byeniden\s+başlat\w*"),
    re.compile(r"\brestart\w*"),
    re.compile(r"\breboot\w*"),
    re.compile(r"\bbaşlat(?:mak|ır|ın|abilir|ılsın)?\b"),
    re.compile(r"\bdurdur\w*"),
    re.compile(r"\bsil\w*"),
    re.compile(r"\bkaldır\w*"),
    re.compile(r"\byükle\w*"),
    re.compile(r"\bkur(?:mak|un|ulsun|abilir)?\b"),
    re.compile(r"\betkinleştir\w*"),
    re.compile(r"\bdevre\s+dışı\s+bırak\w*"),
    re.compile(r"\bchmod\b"),
    re.compile(r"\bchown\b"),
    re.compile(r"\baç(?:mak|ın|ılsın|abilir)?\b"),
    re.compile(r"\bac(?:mak|in|ilsin|abilir)?\b"),
    re.compile(r"\bkapat\w*"),
    re.compile(r"\bsonlandır\w*"),
    re.compile(r"\bsonlandir\w*"),
    re.compile(r"\böldür\w*"),
    re.compile(r"\boldur\w*"),
    re.compile(r"\bkill\b"),
)


def normalize_text(text: str) -> str:
    """Metni güvenlik kontrolü için standart hale getirir."""

    return unicodedata.normalize("NFKC", text).casefold()


def is_mutating_request(message: str) -> bool:
    """İstek sistem durumunu değiştirmeye çalışıyorsa True döndürür."""

    if not message or not message.strip():
        return False

    normalized_message = normalize_text(message)

    return any(
        pattern.search(normalized_message)
        for pattern in MUTATING_PATTERNS
    )
