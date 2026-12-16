"""Theme-aware constructors for interactive controls."""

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
    return ctk.CTkButton(master, **kwargs)


def themed_option_menu(master: Any, **kwargs: Any) -> ctk.CTkOptionMenu:
    kwargs.setdefault("corner_radius", 12)
    kwargs.setdefault("text_color", COLORS["text_primary"])
    kwargs.setdefault("dropdown_fg_color", COLORS["card_background"])
    kwargs.setdefault("dropdown_text_color", COLORS["text_primary"])
    kwargs.setdefault("dropdown_hover_color", COLORS["control_hover"])
    kwargs.setdefault("text_color_disabled", COLORS["text_secondary"])
    return ctk.CTkOptionMenu(master, **kwargs)


class AnimatedSwitch(ctk.CTkSwitch):
    """Switch with a short visual confirmation when its value changes."""

    def __init__(
        self,
        master: Any,
        *,
        reduced_motion: bool = False,
        command: Any = None,
        **kwargs: Any,
    ) -> None:
        self._reduced_motion = reduced_motion or self._master_reduced_motion(master)
        self._switch_command = command
        self._feedback_after_id: str | None = None
        self._feedback_step = 0
        self._feedback_base_color = kwargs.get("progress_color", COLORS["accent"])
        super().__init__(master, command=self._handle_toggle, **kwargs)

    @staticmethod
    def _master_reduced_motion(master: Any) -> bool:
        current = master
        while current is not None:
            value = getattr(current, "_reduced_motion", None)
            if isinstance(value, bool):
                return value
            current = getattr(current, "master", None)
        return False

    def _handle_toggle(self) -> None:
        self._animate_toggle_feedback()
        if self._switch_command is not None:
            self._switch_command()

    def _animate_toggle_feedback(self) -> None:
        if self._reduced_motion:
            return
        if self._feedback_after_id is not None:
            try:
                self.after_cancel(self._feedback_after_id)
            except Exception:
                pass
        self._feedback_step = 0
        self._feedback_tick()

    def _feedback_tick(self) -> None:
        if not self.winfo_exists():
            self._feedback_after_id = None
            return
        # A quick accent flash makes keyboard and pointer toggles feel immediate.
        self.configure(
            progress_color=(
                COLORS["hero_border"]
                if self._feedback_step < 3
                else self._feedback_base_color
            )
        )
        self._feedback_step += 1
        if self._feedback_step >= 5:
            self._feedback_after_id = None
            return
        self._feedback_after_id = self.after(45, self._feedback_tick)

    def destroy(self) -> None:
        if self._feedback_after_id is not None:
            try:
                self.after_cancel(self._feedback_after_id)
            except Exception:
                pass
            self._feedback_after_id = None
        super().destroy()


def animated_switch(master: Any, **kwargs: Any) -> AnimatedSwitch:
    """Create a theme-aware switch with consistent toggle feedback."""
    return AnimatedSwitch(master, **kwargs)
