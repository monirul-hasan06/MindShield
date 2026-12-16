import unittest

from src.core.localization import localize, normalize_locale


class LocalizationTests(unittest.TestCase):
    def test_supported_and_unknown_locales(self) -> None:
        self.assertEqual(normalize_locale("en-US"), "en")
        self.assertEqual(normalize_locale("de-DE"), "en")

    def test_english_message_lookup_and_fallback(self) -> None:
        self.assertEqual(localize("en", "break_started"), "Your break has started.")
        self.assertEqual(localize("fr", "unknown_key"), "unknown_key")


if __name__ == "__main__":
    unittest.main()
