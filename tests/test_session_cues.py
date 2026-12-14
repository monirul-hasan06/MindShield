import unittest
from datetime import date, timedelta
from unittest.mock import patch

from src.core.tray_manager import tray_status_text
from src.gui.analytics_view import best_focus_day
from src.gui.session_controller import play_break_chime


class BestFocusDayTests(unittest.TestCase):
    def test_picks_the_busiest_day_and_treats_an_empty_week_as_none(self) -> None:
        today = date.today()
        logs = [
            ((today - timedelta(days=6 - offset)).isoformat(), 0)
            for offset in range(7)
        ]

        self.assertIsNone(best_focus_day(logs))

        logs[2] = (logs[2][0], 3600)
        logs[4] = (logs[4][0], 120)
        self.assertEqual(best_focus_day(logs), (logs[2][0], 3600))

    def test_requires_seven_days(self) -> None:
        with self.assertRaises(ValueError):
            best_focus_day([("2026-12-09", 0)])


class TrayStatusTests(unittest.TestCase):
    def test_status_includes_today_and_streak(self) -> None:
        self.assertEqual(
            tray_status_text(40, 3),
            "Today: 40 min · Streak: 3 days",
        )
        self.assertEqual(
            tray_status_text(0, 1),
            "Today: 0 min · Streak: 1 day",
        )


class BreakSoundTests(unittest.TestCase):
    def test_disabled_setting_does_not_play_a_sound(self) -> None:
        with patch("src.gui.session_controller.winsound.MessageBeep") as beep:
            play_break_chime(False, ending=False)
            play_break_chime(False, ending=True)

        beep.assert_not_called()


if __name__ == "__main__":
    unittest.main()
