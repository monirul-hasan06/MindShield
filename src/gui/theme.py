"""Semantic color tokens for light- and dark-appearance MindShield views."""

from __future__ import annotations

from typing import Final

ColorPair = tuple[str, str]

SPACING: Final[dict[str, int]] = {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 20,
    "xxl": 24,
}

CORNER_RADIUS: Final[dict[str, int]] = {
    "control": 12,
    "button": 16,
    "card": 20,
    "panel": 24,
}

MOTION_MS: Final[dict[str, int]] = {
    "control": 120,
    "transition": 240,
    "onboarding": 360,
}

MIN_CONTROL_HEIGHT: Final[int] = 40

COLORS: Final[dict[str, ColorPair]] = {
    "app_background": ("#e7e9f2", "#0c0e14"),
    "shell": ("#f7f8fc", "#171a24"),
    "tab_background": ("#f7f8fc", "#171a24"),
    "card_background": ("#ffffff", "#222636"),
    "overlay_background": ("#f5f3ff", "#2e1065"),
    "segment_background": ("#e6e8f3", "#2a3148"),
    "segment_selected": ("#ddd6fe", "#6d28d9"),
    "segment_selected_hover": ("#c4b5fd", "#5b21b6"),
    "accent": ("#6d28d9", "#6d28d9"),
    "accent_hover": ("#5b21b6", "#5b21b6"),
    "hero": ("#6d28d9", "#6d28d9"),
    "hero_border": ("#c4b5fd", "#a78bfa"),
    "break_card": ("#e11d48", "#e11d48"),
    "break_hover": ("#be123c", "#be123c"),
    "sidebar": ("#6d28d9", "#6d28d9"),
    "sidebar_text": ("#ffffff", "#ffffff"),
    "sidebar_hover": ("#7c3aed", "#7c3aed"),
    "sidebar_selected": ("#4c1d95", "#4c1d95"),
    "sidebar_selected_text": ("#ffffff", "#ffffff"),
    "sidebar_selected_hover": ("#5b21b6", "#5b21b6"),
    "nav_selected": ("#ffffff", "#ffffff"),
    "nav_selected_text": ("#6d28d9", "#6d28d9"),
    "nav_selected_hover": ("#ede9fe", "#ede9fe"),
    "control": ("#e7e9f3", "#2a3148"),
    "control_hover": ("#d5d8e8", "#3a4462"),
    "highlight": ("#6d28d9", "#ddd6fe"),
    "success": ("#047857", "#34d399"),
    "warning": ("#b45309", "#fbbf24"),
    "danger": ("#be123c", "#fb7185"),
    "text_on_accent": ("#ffffff", "#ffffff"),
    "text_primary": ("#1e1b4b", "#f8fafc"),
    "text_emphasis": ("#1e1b4b", "#ffffff"),
    "text_secondary": ("#3f3a5c", "#e2e8f0"),
    "text_muted": ("#514c69", "#c4c8dc"),
    "glass_border": ("#e1e4f0", "#343a52"),
}

APPEARANCE_MODES: Final[dict[str, str]] = {
    "Dark": "dark",
    "Light": "light",
    "System": "system",
}

TEXT_SIZE_SCALING: Final[dict[str, float]] = {
    "Small": 0.9,
    "Default": 1.0,
    "Large": 1.15,
}


def install_glass_theme() -> None:
    """Round controls and give fields a frosted border before widgets are built."""
    import customtkinter as ctk

    theme = ctk.ThemeManager.theme
    theme["CTkFrame"]["corner_radius"] = 18
    theme["CTkButton"]["corner_radius"] = 14
    theme["CTkEntry"]["corner_radius"] = 12
    theme["CTkEntry"]["border_width"] = 1
    theme["CTkEntry"]["fg_color"] = list(COLORS["control"])
    theme["CTkEntry"]["border_color"] = list(COLORS["glass_border"])
    theme["CTkEntry"]["text_color"] = list(COLORS["text_primary"])
    theme["CTkOptionMenu"]["corner_radius"] = 12
    theme["CTkTextbox"]["corner_radius"] = 12
    theme["CTkTextbox"]["border_width"] = 1
    theme["CTkTextbox"]["fg_color"] = list(COLORS["control"])
    theme["CTkTextbox"]["border_color"] = list(COLORS["glass_border"])
    theme["CTkTextbox"]["text_color"] = list(COLORS["text_primary"])
    theme["CTkCheckBox"]["corner_radius"] = 7
    theme["CTkCheckBox"]["fg_color"] = list(COLORS["accent"])
    theme["CTkCheckBox"]["hover_color"] = list(COLORS["accent_hover"])
    theme["CTkCheckBox"]["border_color"] = list(COLORS["glass_border"])
    theme["CTkCheckBox"]["text_color"] = list(COLORS["text_primary"])
    theme["CTkSwitch"]["progress_color"] = list(COLORS["accent"])
    theme["CTkSwitch"]["text_color"] = list(COLORS["text_primary"])
    theme["CTkSegmentedButton"]["corner_radius"] = 14
    theme["DropdownMenu"]["fg_color"] = list(COLORS["card_background"])
    theme["DropdownMenu"]["hover_color"] = list(COLORS["control_hover"])
    theme["DropdownMenu"]["text_color"] = list(COLORS["text_primary"])
