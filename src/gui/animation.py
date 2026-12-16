"""Small, cancellable Tk animation primitives used by the GUI."""

from __future__ import annotations

from collections.abc import Callable
import tkinter as tk
import time
from typing import Any


def ease_out_cubic(progress: float) -> float:
    """Return a clamped ease-out curve suitable for UI feedback."""
    progress = min(1.0, max(0.0, progress))
    return 1.0 - (1.0 - progress) ** 3


class AnimationRunner:
    """Run one cancellable animation on Tk's main event loop."""

    FRAME_MS = 16

    def __init__(self, host: Any) -> None:
        self._host = host
        self._after_id: str | None = None

    @property
    def active(self) -> bool:
        return self._after_id is not None

    def cancel(self) -> None:
        if self._after_id is None:
            return
        try:
            self._host.after_cancel(self._after_id)
        except tk.TclError:
            pass
        self._after_id = None

    def run(
        self,
        *,
        duration_ms: int,
        update: Callable[[float], None],
        reduced_motion: bool = False,
        is_alive: Callable[[], bool] | None = None,
    ) -> None:
        """Animate normalized progress from zero to one."""
        self.cancel()
        if reduced_motion:
            update(1.0)
            return

        started_at = time.monotonic()

        def tick() -> None:
            if is_alive is not None and not is_alive():
                self._after_id = None
                return
            progress = min(
                1.0,
                (time.monotonic() - started_at) / (max(duration_ms, 1) / 1000),
            )
            update(ease_out_cubic(progress))
            if progress >= 1.0:
                self._after_id = None
                return
            self._after_id = self._host.after(self.FRAME_MS, tick)

        tick()

    def destroy(self) -> None:
        self.cancel()
