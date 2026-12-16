"""Eye-care break overlay window."""

from __future__ import annotations

import math
import time
import tkinter as tk
from collections.abc import Callable

import customtkinter as ctk

from src.gui.monitor_bounds import foreground_monitor_bounds, overlay_geometry
from src.gui.theme import COLORS
from src.gui.themed_controls import (
    apply_accessible_focus,
    glass_frame,
    themed_button,
)


class OverlayWindow(ctk.CTkToplevel):
    """Frameless, translucent reminder shown during a break."""

    MESSAGE = (
        "Eye-Care Break! Look at an object 20 feet away for 20 seconds."
    )
    PROMPTS = {
        "eye_care": MESSAGE,
        "stretch": "Stand up, stretch gently, and relax your shoulders.",
        "hydrate": "Take a few sips of water and enjoy your break.",
        "none": "",
    }

    def __init__(
        self,
        master: tk.Misc,
        break_duration_sec: int = 20,
        mode: str = "overlay",
        message: str = MESSAGE,
        on_pause: Callable[[], None] | None = None,
        on_return_to_work: Callable[[], None] | None = None,
        reduced_motion: bool = False,
        monitor_bounds: tuple[int, int, int, int] | None = None,
    ) -> None:
        if isinstance(break_duration_sec, bool) or not isinstance(break_duration_sec, int):
            raise TypeError("break_duration_sec must be an integer")
        if break_duration_sec <= 0:
            raise ValueError("break_duration_sec must be greater than zero")
        if mode not in ("overlay", "toast"):
            raise ValueError("mode must be 'overlay' or 'toast'")
        if not isinstance(message, str):
            raise TypeError("message must be a string")
        if not isinstance(reduced_motion, bool):
            raise TypeError("reduced_motion must be a bool")

        super().__init__(master)
        self._initial_duration_seconds = break_duration_sec
        self._remaining_seconds = break_duration_sec
        self._deadline = time.monotonic() + break_duration_sec
        self._after_id: str | None = None
        self._fade_after_id: str | None = None
        self._on_pause = on_pause
        self._on_return_to_work = on_return_to_work
        self._reduced_motion = reduced_motion
        self._paused = False
        self._target_alpha = 0.84 if mode == "overlay" else 0.94
        self._fading_out = False

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        self.attributes("-alpha", 0.0)
        self.configure(fg_color=COLORS["overlay_background"])

        bounds = monitor_bounds or foreground_monitor_bounds()
        x, y, width, height = overlay_geometry(mode, bounds)
        self.geometry(f"{width}x{height}+{x}+{y}")

        shell = glass_frame(
            self,
            fg_color=COLORS["overlay_background"],
            corner_radius=0,
        )
        shell.pack(fill="both", expand=True)
        content = ctk.CTkFrame(shell, fg_color="transparent")
        content.place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(
            content,
            text="TAKE A MOMENT",
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["text_muted"],
        ).pack(pady=(18, 4))
        self.message_label = ctk.CTkLabel(
            content,
            text=message,
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text_primary"],
            wraplength=420,
        )
        self.message_label.pack(padx=24, pady=(24, 12))

        self.countdown_label = ctk.CTkLabel(
            content,
            text="",
            font=ctk.CTkFont(size=32, weight="bold"),
            text_color=COLORS["highlight"],
        )
        self.countdown_label.pack(pady=(0, 24))
        self.break_progress = ctk.CTkProgressBar(
            content,
            width=360,
            height=8,
            progress_color=COLORS["highlight"],
            fg_color=COLORS["control"],
        )
        self.break_progress.set(1)
        self.break_progress.pack(fill="x", padx=24, pady=(0, 20))

        actions = ctk.CTkFrame(content, fg_color="transparent")
        actions.pack(fill="x", padx=24, pady=(0, 20))
        self.pause_button = themed_button(
            actions,
            text="Pause Break",
            command=self._request_pause,
            fg_color=COLORS["control"],
            hover_color=COLORS["control_hover"],
        )
        self.pause_button.pack(side="left", expand=True, fill="x", padx=(0, 8))
        self.return_button = themed_button(
            actions,
            text="Back to Work",
            command=self._request_return_to_work,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
        )
        self.return_button.pack(side="left", expand=True, fill="x", padx=(8, 0))
        apply_accessible_focus(self.pause_button)
        apply_accessible_focus(self.return_button)
        self.after(20, self.pause_button.focus_set)

        self._fade_in()
        self._update_countdown()

    def _request_pause(self) -> None:
        if self._on_pause is not None:
            self._on_pause()

    def _request_return_to_work(self) -> None:
        if self._on_return_to_work is not None:
            self._on_return_to_work()

    def set_paused(self, paused: bool) -> None:
        """Synchronize the reminder countdown with the main break timer."""
        if self._paused == paused:
            return
        self._paused = paused
        if paused:
            self._remaining_seconds = max(
                0,
                math.ceil(self._deadline - time.monotonic()),
            )
            if self._after_id is not None:
                try:
                    self.after_cancel(self._after_id)
                except tk.TclError:
                    pass
                self._after_id = None
            self.countdown_label.configure(
                text=f"Break paused — {self._remaining_seconds} seconds remaining"
            )
            self.pause_button.configure(text="Resume Break")
            return

        self._deadline = time.monotonic() + self._remaining_seconds
        self.pause_button.configure(text="Pause Break")
        self._update_countdown()

    def _fade_in(self, step: int = 0) -> None:
        if self._reduced_motion:
            self.attributes("-alpha", self._target_alpha)
            self._fade_after_id = None
            return
        self.attributes("-alpha", self._target_alpha * step / 8)
        if step >= 8:
            self._fade_after_id = None
            return
        self._fade_after_id = self.after(20, self._fade_in, step + 1)

    def _fade_out(self, step: int = 0) -> None:
        if self._reduced_motion:
            self._fade_after_id = None
            self.destroy()
            return
        self.attributes("-alpha", self._target_alpha * (1 - step / 8))
        if step >= 8:
            self._fade_after_id = None
            self.destroy()
            return
        self._fade_after_id = self.after(20, self._fade_out, step + 1)

    def _update_countdown(self) -> None:
        if self._paused:
            return
        remaining = max(0, math.ceil(self._deadline - time.monotonic()))
        self._remaining_seconds = remaining
        self.break_progress.set(
            self._remaining_seconds / max(1, self._initial_duration_seconds)
        )
        unit = "second" if remaining == 1 else "seconds"
        self.countdown_label.configure(text=f"{remaining} {unit} remaining")

        if remaining == 0:
            self._after_id = None
            if not self._fading_out:
                self._fading_out = True
                self._fade_out()
            return

        self._after_id = self.after(200, self._update_countdown)

    def destroy(self) -> None:
        """Cancel the pending countdown callback before destroying the window."""
        if self._after_id is not None:
            try:
                self.after_cancel(self._after_id)
            except tk.TclError:
                pass
            self._after_id = None
        if self._fade_after_id is not None:
            try:
                self.after_cancel(self._fade_after_id)
            except tk.TclError:
                pass
            self._fade_after_id = None
        super().destroy()
