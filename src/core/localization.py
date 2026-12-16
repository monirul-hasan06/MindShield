"""Small localization foundation for MindShield."""

from __future__ import annotations


SUPPORTED_LOCALES = ("en",)
DEFAULT_LOCALE = "en"

_MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "app_name": "MindShield",
        "focus_session": "Focus session",
        "break_started": "Your break has started.",
        "break_completed": "Break completed. Time to resume focus.",
        "work_paused": "Work paused.",
        "work_resumed": "Work resumed.",
        "session_recovered": "Recovered your interrupted session.",
    }
}


def normalize_locale(locale: str) -> str:
    """Normalize a locale and fall back to English when unsupported."""
    if not isinstance(locale, str):
        raise TypeError("locale must be text")
    normalized = locale.strip().lower().replace("-", "_")
    base = normalized.split("_", 1)[0]
    return base if base in SUPPORTED_LOCALES else DEFAULT_LOCALE


def localize(locale: str, key: str) -> str:
    """Return a localized message, falling back to English."""
    normalized = normalize_locale(locale)
    if not isinstance(key, str):
        raise TypeError("key must be text")
    return _MESSAGES[normalized].get(
        key,
        _MESSAGES[DEFAULT_LOCALE].get(key, key),
    )
