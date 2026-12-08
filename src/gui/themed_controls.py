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
