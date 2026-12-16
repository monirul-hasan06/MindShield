import unittest

from src.gui.dashboard_view import weekly_chart_points
from src.gui.digital_wellbeing_view import app_usage_category


class WeeklyChartTests(unittest.TestCase):
    def test_seven_empty_days_share_the_baseline(self) -> None:
        points = weekly_chart_points([0, 0, 0, 0, 0, 0, 0], 280, 120)

        self.assertEqual(len(points), 7)
        self.assertEqual(len({point[1] for point in points}), 1)

    def test_recorded_day_sits_above_empty_days(self) -> None:
        points = weekly_chart_points([0, 0, 3600, 0, 0, 0, 0], 280, 120)

        self.assertLess(points[2][1], points[0][1])
        self.assertEqual(points[0][1], points[6][1])

    def test_series_must_cover_seven_days(self) -> None:
        with self.assertRaises(ValueError):
            weekly_chart_points([0, 0, 0], 280, 120)


class AppUsageCategoryTests(unittest.TestCase):
    def test_productive_and_entertainment_categories(self) -> None:
        self.assertEqual(app_usage_category("Code.exe"), "Productive")
        self.assertEqual(
            app_usage_category("chrome.exe"),
            "Entertainment / social",
        )
        self.assertEqual(app_usage_category("explorer.exe"), "Other")


if __name__ == "__main__":
    unittest.main()
