"""Theme-aware constructors for interactive controls."""

from typing import Any

import customtkinter as ctk

from src.gui.theme import COLORS, CORNER_RADIUS, MIN_CONTROL_HEIGHT, TYPOGRAPHY
from src.gui.animation import AnimationRunner


def glass_frame(master: Any, **kwargs: Any) -> ctk.CTkFrame:
    """A frosted panel with a light rim and large rounded corners."""
    kwargs.setdefault("fg_color", COLORS["card_background"])
    kwargs.setdefault("corner_radius", 20)
    kwargs.setdefault("border_width", 1)
    kwargs.setdefault("border_color", COLORS["glass_border"])
    return ctk.CTkFrame(master, **kwargs)


def apply_accessible_focus(widget: Any) -> Any:
    """Add a visible keyboard-focus border while preserving the widget's normal border."""
    try:
        normal_border = widget.cget("border_color")
    except (AttributeError, ValueError):
        normal_border = COLORS["glass_border"]
    try:
        normal_border_width = int(widget.cget("border_width"))
    except (AttributeError, TypeError, ValueError):
        normal_border_width = 1

    def focus_in(_event: Any) -> None:
        try:
            widget.configure(
                border_width=2,
                border_color=COLORS["accent_hover"],
            )
        except (AttributeError, ValueError):
            return

    def focus_out(_event: Any) -> None:
        try:
            widget.configure(
                border_width=normal_border_width,
                border_color=normal_border,
            )
        except (AttributeError, ValueError):
            return

    try:
        widget.bind("<FocusIn>", focus_in, add="+")
        widget.bind("<FocusOut>", focus_out, add="+")
    except (AttributeError, ValueError):
        return widget
    return widget


def section_header(
    master: Any,
    title: str,
    description: str | None = None,
) -> ctk.CTkFrame:
    """Create a consistent heading and optional supporting description."""
    header = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(
        header,
        text=title,
        font=ctk.CTkFont(size=TYPOGRAPHY["section"], weight="bold"),
        text_color=COLORS["text_primary"],
    ).pack(anchor="w")
    if description:
        ctk.CTkLabel(
            header,
            text=description,
            text_color=COLORS["text_secondary"],
            wraplength=640,
            justify="left",
        ).pack(anchor="w", pady=(4, 0))
    return header


def status_chip(master: Any, text: str) -> ctk.CTkLabel:
    """Create a compact non-color-dependent status label."""
    return ctk.CTkLabel(
        master,
        text=text,
        fg_color=COLORS["segment_selected"],
        text_color=COLORS["text_on_accent"],
        corner_radius=CORNER_RADIUS["button"],
        font=ctk.CTkFont(size=TYPOGRAPHY["caption"], weight="bold"),
        padx=10,
        pady=4,
    )


def metric_card(
    master: Any,
    caption: str,
    value: str = "—",
    *,
    accent: Any | None = None,
) -> tuple[ctk.CTkFrame, ctk.CTkLabel]:
    """Build a compact metric card with a consistent visual hierarchy."""
    card = glass_frame(master, corner_radius=CORNER_RADIUS["card"])
    if accent is not None:
        ctk.CTkFrame(
            card, width=4, height=42, fg_color=accent, corner_radius=2
        ).pack(side="left", padx=(12, 0), pady=14)
    content = ctk.CTkFrame(card, fg_color="transparent")
    content.pack(fill="both", expand=True, padx=14, pady=12)
    ctk.CTkLabel(
        content,
        text=caption.upper(),
        font=ctk.CTkFont(size=TYPOGRAPHY["caption"], weight="bold"),
        text_color=COLORS["text_muted"],
    ).pack(anchor="w")
    label = ctk.CTkLabel(
        content,
        text=value,
        font=ctk.CTkFont(size=20, weight="bold"),
        text_color=COLORS["text_primary"],
    )
    label.pack(anchor="w", pady=(3, 0))
    return card, label


def empty_state(master: Any, title: str, description: str) -> ctk.CTkFrame:
    """Create a calm, readable empty state for data-driven panels."""
    frame = ctk.CTkFrame(master, fg_color="transparent")
    ctk.CTkLabel(
        frame,
        text=title,
        font=ctk.CTkFont(size=16, weight="bold"),
        text_color=COLORS["text_primary"],
    ).pack(anchor="w")
    ctk.CTkLabel(
        frame,
        text=description,
        wraplength=520,
        justify="left",
        text_color=COLORS["text_muted"],
    ).pack(anchor="w", pady=(4, 0))
    return frame


def apply_accessible_focus_tree(root: Any) -> None:
    """Apply keyboard focus indicators to interactive widgets below a root."""
    from tkinter import Misc

    if isinstance(
        root,
        (
            ctk.CTkEntry,
            ctk.CTkOptionMenu,
            ctk.CTkButton,
            ctk.CTkSwitch,
            ctk.CTkCheckBox,
        ),
    ):
        apply_accessible_focus(root)
    if not isinstance(root, Misc):
        return
    for child in root.winfo_children():
        apply_accessible_focus_tree(child)


def themed_button(master: Any, **kwargs: Any) -> ctk.CTkButton:
    foreground = kwargs.get("fg_color", COLORS["accent"])
    filled = foreground in (COLORS["accent"], COLORS["hero"], COLORS["break_card"])
    if "hover_color" not in kwargs:
        kwargs["hover_color"] = (
            COLORS["break_hover"] if foreground == COLORS["break_card"]
            else COLORS["accent_hover"] if foreground == COLORS["accent"]
            else COLORS["control_hover"]
        )
    kwargs.setdefault(
        "text_color",
        COLORS["text_on_accent"] if filled else COLORS["text_primary"],
    )
    kwargs.setdefault("corner_radius", CORNER_RADIUS["button"])
    kwargs.setdefault("height", MIN_CONTROL_HEIGHT)
    kwargs.setdefault("text_color_disabled", COLORS["text_secondary"])
    if not filled:
        kwargs.setdefault("border_width", 1)
        kwargs.setdefault("border_color", COLORS["glass_border"])
    button = AnimatedButton(master, **kwargs)
    return apply_accessible_focus(button)


def themed_option_menu(master: Any, **kwargs: Any) -> ctk.CTkOptionMenu:
    kwargs.setdefault("corner_radius", CORNER_RADIUS["control"])
    kwargs.setdefault("text_color", COLORS["text_primary"])
    kwargs.setdefault("dropdown_fg_color", COLORS["card_background"])
    kwargs.setdefault("dropdown_text_color", COLORS["text_primary"])
    kwargs.setdefault("dropdown_hover_color", COLORS["control_hover"])
    kwargs.setdefault("text_color_disabled", COLORS["text_secondary"])
    menu = ctk.CTkOptionMenu(master, **kwargs)
    return apply_accessible_focus(menu)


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
