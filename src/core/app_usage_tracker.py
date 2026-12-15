"""Track the foreground Windows application for Digital Wellbeing."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable

import psutil
import pywinctl

logger = logging.getLogger(__name__)


class AppUsageTracker:
    """Poll the active desktop process and report usage in short intervals."""

    def __init__(
        self,
        on_usage: Callable[[str, str, int], None],
        check_interval_sec: float = 5.0,
    ) -> None:
        if not callable(on_usage):
            raise TypeError("on_usage must be callable")
        if check_interval_sec <= 0:
            raise ValueError("check_interval_sec must be positive")
        self.on_usage = on_usage
        self.check_interval_sec = float(check_interval_sec)
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        """Start foreground polling."""
        if self._thread is not None and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(
            target=self._run,
            name="MindShieldAppUsageTracker",
            daemon=True,
        )
        self._thread.start()

    def stop(self, timeout: float | None = None) -> None:
        """Stop foreground polling."""
        self._stop_event.set()
        if self._thread is not None and self._thread is not threading.current_thread():
            self._thread.join(timeout)

    def _run(self) -> None:
        while not self._stop_event.wait(self.check_interval_sec):
            try:
                window = pywinctl.getActiveWindow()
                if window is None:
                    continue
                pid = window.getPID()
                if not pid or not psutil.pid_exists(pid):
                    continue
                process = psutil.Process(pid)
                name = process.name()
                executable_path = process.exe()
                self.on_usage(name, executable_path, int(round(self.check_interval_sec)))
            except (OSError, RuntimeError, ValueError, psutil.Error) as error:
                logger.debug("Could not record foreground app usage: %s", error)
            except Exception:
                logger.exception("Unexpected app usage tracker failure")
