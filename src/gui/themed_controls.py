"""Theme-aware constructors for interactive controls."""

from typing import Any

import customtkinter as ctk

from src.gui.theme import COLORS
from src.gui.animation import AnimationRunner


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
    runner = getattr(progress_bar, "_mindshield_progress_runner", None)
    if not isinstance(runner, AnimationRunner):
        runner = AnimationRunner(host)
        progress_bar._mindshield_progress_runner = runner
    start = float(progress_bar.get())
    runner.run(
        duration_ms=240,
        reduced_motion=reduced_motion,
        is_alive=progress_bar.winfo_exists,
        update=lambda progress: progress_bar.set(
            start + (target - start) * progress
        ),
    )


class _AnimatedToggleFeedback:
    """Shared visual feedback for switches and checkboxes."""

    def _init_toggle_feedback(
        self,
        master: Any,
        reduced_motion: bool,
        base_color: Any,
    ) -> None:
        self._reduced_motion = reduced_motion or self._master_reduced_motion(master)
        self._feedback_runner = AnimationRunner(self)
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
        self._feedback_runner.run(
            duration_ms=225,
            reduced_motion=self._motion_reduced(),
            is_alive=self.winfo_exists,
            update=self._apply_feedback,
        )

    def _apply_feedback(self, progress: float) -> None:
        self.configure(
            **{
                self._feedback_color_option: (
                    COLORS["hero_border"]
                    if progress < 0.6
                    else self._feedback_base_color
                )
            }
        )

    def _motion_reduced(self) -> bool:
        return self._reduced_motion or self._master_reduced_motion(self.master)

    def _destroy_toggle_feedback(self) -> None:
        self._feedback_runner.destroy()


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
