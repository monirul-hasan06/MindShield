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

TYPOGRAPHY: Final[dict[str, int]] = {
    "caption": 11,
    "body": 13,
    "label": 14,
    "section": 18,
    "title": 28,
    "hero_timer": 56,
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
    "app_background": ("#f5f7fb", "#0b1020"),
    "shell": ("#ffffff", "#151c2e"),
    "tab_background": ("#f5f7fb", "#151c2e"),
    "card_background": ("#ffffff", "#1d2740"),
    "overlay_background": ("#eef3ff", "#16264a"),
    "segment_background": ("#e6e8f3", "#2a3148"),
    "segment_selected": ("#ddd6fe", "#6d28d9"),
    "segment_selected_hover": ("#c4b5fd", "#5b21b6"),
    "accent": ("#6657d9", "#5b4ac7"),
    "accent_hover": ("#5546c5", "#4b3cae"),
    "hero": ("#6657d9", "#354477"),
    "hero_border": ("#bcb5ff", "#7c8fd2"),
    "break_card": ("#d95d73", "#d95d73"),
    "break_hover": ("#bd4960", "#bd4960"),
    "sidebar": ("#6657d9", "#151c2e"),
    "sidebar_text": ("#ffffff", "#ffffff"),
    "sidebar_hover": ("#6a5ad5", "#263553"),
    "sidebar_selected": ("#ffffff", "#ffffff"),
    "sidebar_selected_text": ("#4c1d95", "#4c1d95"),
    "sidebar_selected_hover": ("#ede9fe", "#ede9fe"),
    "nav_selected": ("#ffffff", "#ffffff"),
    "nav_selected_text": ("#5546c5", "#ffffff"),
    "nav_selected_hover": ("#ede9fe", "#ede9fe"),
    "control": ("#edf0f7", "#263553"),
    "control_hover": ("#dce2ef", "#344566"),
    "highlight": ("#6657d9", "#bdb7ff"),
    "success": ("#117568", "#48c7b0"),
    "warning": ("#b45309", "#fbbf24"),
    "danger": ("#be123c", "#fb7185"),
    "text_on_accent": ("#ffffff", "#ffffff"),
    "text_primary": ("#18213a", "#f6f7fb"),
    "text_emphasis": ("#18213a", "#ffffff"),
    "text_secondary": ("#46516b", "#d2d9e8"),
    "text_muted": ("#5c6780", "#9eabc2"),
    "glass_border": ("#dce2ef", "#344566"),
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
