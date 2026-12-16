import unittest

from src.gui.animation import AnimationRunner, ease_out_cubic


class FakeHost:
    def __init__(self) -> None:
        self.callbacks: dict[str, object] = {}
        self.cancelled: list[str] = []
        self._next_id = 0

    def after(self, _milliseconds: int, callback: object) -> str:
        self._next_id += 1
        callback_id = str(self._next_id)
        self.callbacks[callback_id] = callback
        return callback_id

    def after_cancel(self, callback_id: str) -> None:
        self.cancelled.append(callback_id)
        self.callbacks.pop(callback_id, None)


class AnimationRunnerTests(unittest.TestCase):
    def test_ease_out_curve_is_clamped(self) -> None:
        self.assertEqual(ease_out_cubic(-1), 0)
        self.assertEqual(ease_out_cubic(0), 0)
        self.assertEqual(ease_out_cubic(1), 1)
        self.assertEqual(ease_out_cubic(2), 1)

    def test_reduced_motion_completes_without_scheduling(self) -> None:
        host = FakeHost()
        values: list[float] = []
        runner = AnimationRunner(host)

        runner.run(
            duration_ms=200,
            update=values.append,
            reduced_motion=True,
        )

        self.assertEqual(values, [1.0])
        self.assertFalse(runner.active)
        self.assertEqual(host.callbacks, {})

    def test_new_animation_cancels_previous_animation(self) -> None:
        host = FakeHost()
        runner = AnimationRunner(host)
        runner.run(duration_ms=500, update=lambda _value: None)
        first_id = next(iter(host.callbacks))

        runner.run(duration_ms=500, update=lambda _value: None)

        self.assertIn(first_id, host.cancelled)
        self.assertTrue(runner.active)

    def test_destroy_cancels_scheduled_callback(self) -> None:
        host = FakeHost()
        runner = AnimationRunner(host)
        runner.run(duration_ms=500, update=lambda _value: None)

        runner.destroy()

        self.assertFalse(runner.active)
        self.assertEqual(host.callbacks, {})


if __name__ == "__main__":
    unittest.main()
