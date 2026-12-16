"""Theme-aware constructors for interactive controls."""

import time
from typing import Any

import customtkinter as ctk

from src.gui.theme import COLORS


def glass_frame(master: Any, **kwargs: Any) -> ctk.CTkFrame:
    """A frosted panel with a light rim and large rounded corners."""
    kwargs.setdefault("fg_color", COLORS["card_background"])
    kwargs.setdefault("corner_radius", 20)
    kwargs.setdefault("border_width", 1)
    kwargs.setdefault("border_color", COLORS["glass_border"])
    return ctk.CTkFrame(master, **kwargs)


def themed_button(master: Any, **kwargs: Any) -> ctk.CTkButton:
    foreground = kwargs.get("fg_color", COLORS["accent"])
    filled = foreground in (COLORS["accent"], COLORS["hero"], COLORS["break_card"])
    kwargs.setdefault(
        "text_color",
        COLORS["text_on_accent"] if filled else COLORS["text_primary"],
    )
    kwargs.setdefault("corner_radius", 16)
    kwargs.setdefault("text_color_disabled", COLORS["text_secondary"])
    if not filled:
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", COLORS["glass_border"])
    return AnimatedButton(master, **kwargs)


def themed_option_menu(master: Any, **kwargs: Any) -> ctk.CTkOptionMenu:
    kwargs.setdefault("corner_radius", 12)
    kwargs.setdefault("text_color", COLORS["text_primary"])
    kwargs.setdefault("dropdown_fg_color", COLORS["card_background"])
    kwargs.setdefault("dropdown_text_color", COLORS["text_primary"])
    kwargs.setdefault("dropdown_hover_color", COLORS["control_hover"])
    kwargs.setdefault("text_color_disabled", COLORS["text_secondary"])
    return ctk.CTkOptionMenu(master, **kwargs)


def animate_progress_bar(
    progress_bar: Any,
    target: float,
    host: Any,
    reduced_motion: bool = False,
) -> None:
    """Ease a progress bar to a new value and cancel its previous animation."""
    target = min(1.0, max(0.0, target))
    previous = getattr(progress_bar, "_mindshield_progress_after_id", None)
    if previous is not None:
        try:
            host.after_cancel(previous)
        except Exception:
            pass
        progress_bar._mindshield_progress_after_id = None

    if reduced_motion:
        progress_bar.set(target)
        return

    start = float(progress_bar.get())
    started_at = time.monotonic()

    def advance() -> None:
        if not progress_bar.winfo_exists():
            progress_bar._mindshield_progress_after_id = None
            return
        progress = min(1.0, (time.monotonic() - started_at) / 0.24)
        eased = 1 - (1 - progress) ** 3
        progress_bar.set(start + (target - start) * eased)
        if progress >= 1.0:
            progress_bar.set(target)
            progress_bar._mindshield_progress_after_id = None
            return
        progress_bar._mindshield_progress_after_id = host.after(16, advance)

    advance()


class _AnimatedToggleFeedback:
    """Shared visual feedback for switches and checkboxes."""

    def _init_toggle_feedback(
        self,
        master: Any,
        reduced_motion: bool,
        base_color: Any,
    ) -> None:
        self._reduced_motion = reduced_motion or self._master_reduced_motion(master)
        self._feedback_after_id: str | None = None
        self._feedback_step = 0
        self._feedback_base_color = base_color
        self._feedback_color_option = "progress_color"

    @staticmethod
    def _master_reduced_motion(master: Any) -> bool:
        current = master
        while current is not None:
            value = getattr(current, "_reduced_motion", None)
            if isinstance(value, bool):
                return value
            current = getattr(current, "master", None)
        return False

    def _animate_toggle_feedback(self) -> None:
        if self._motion_reduced():
            return
        if self._feedback_after_id is not None:
            try:
                self.after_cancel(self._feedback_after_id)
            except Exception:
                pass
        self._feedback_step = 0
        self._feedback_tick()

    def _feedback_tick(self) -> None:
        if not self.winfo_exists() or self._motion_reduced():
            self._feedback_after_id = None
            return
        self.configure(
            **{
                self._feedback_color_option: (
                COLORS["hero_border"]
                if self._feedback_step < 3
                else self._feedback_base_color
                )
            }
        )
        self._feedback_step += 1
        if self._feedback_step >= 5:
            self._feedback_after_id = None
            return
        self._feedback_after_id = self.after(45, self._feedback_tick)

    def _motion_reduced(self) -> bool:
        return self._reduced_motion or self._master_reduced_motion(self.master)

    def _destroy_toggle_feedback(self) -> None:
        if self._feedback_after_id is not None:
            try:
                self.after_cancel(self._feedback_after_id)
            except Exception:
                pass
            self._feedback_after_id = None


class AnimatedSwitch(_AnimatedToggleFeedback, ctk.CTkSwitch):
    """Switch with a short visual confirmation when its value changes."""

    def __init__(
        self,
        master: Any,
        *,
        reduced_motion: bool = False,
        command: Any = None,
        **kwargs: Any,
    ) -> None:
        self._init_toggle_feedback(
            master,
            reduced_motion,
            kwargs.get("progress_color", COLORS["accent"]),
        )
        self._switch_command = command
        super().__init__(master, command=self._handle_toggle, **kwargs)

    def _handle_toggle(self) -> None:
        self._animate_toggle_feedback()
        if self._switch_command is not None:
            self._switch_command()

    def destroy(self) -> None:
        self._destroy_toggle_feedback()
        super().destroy()


def animated_switch(master: Any, **kwargs: Any) -> AnimatedSwitch:
    """Create a theme-aware switch with consistent toggle feedback."""
    return AnimatedSwitch(master, **kwargs)


class AnimatedCheckBox(_AnimatedToggleFeedback, ctk.CTkCheckBox):
    """Checkbox with the same motion language as application switches."""

    def __init__(
        self,
        master: Any,
        *,
        reduced_motion: bool = False,
        command: Any = None,
        **kwargs: Any,
    ) -> None:
        self._init_toggle_feedback(
            master,
            reduced_motion,
            kwargs.get("fg_color", COLORS["accent"]),
        )
        self._feedback_color_option = "fg_color"
        self._checkbox_command = command
        super().__init__(master, command=self._handle_toggle, **kwargs)

    def _handle_toggle(self) -> None:
        self._animate_toggle_feedback()
        if self._checkbox_command is not None:
            self._checkbox_command()

    def destroy(self) -> None:
        self._destroy_toggle_feedback()
        super().destroy()


def animated_checkbox(master: Any, **kwargs: Any) -> AnimatedCheckBox:
    """Create a checkbox with consistent toggle feedback."""
    return AnimatedCheckBox(master, **kwargs)


class AnimatedButton(_AnimatedToggleFeedback, ctk.CTkButton):
    """Button with a brief click confirmation that preserves its command."""

    def __init__(
        self,
        master: Any,
        *,
        reduced_motion: bool = False,
        command: Any = None,
        **kwargs: Any,
    ) -> None:
        self._init_toggle_feedback(
            master,
            reduced_motion,
            kwargs.get("fg_color", COLORS["accent"]),
        )
        self._feedback_color_option = "fg_color"
        self._button_command = command
        super().__init__(master, command=self._handle_click, **kwargs)

    def _handle_click(self) -> None:
        self._animate_toggle_feedback()
        if self._button_command is not None:
            self._button_command()

    def destroy(self) -> None:
        self._destroy_toggle_feedback()
        super().destroy()
