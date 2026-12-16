"""Dashboard tab for the MindShield window."""

from __future__ import annotations

import logging
import math
import threading
import time
from collections.abc import Sequence
from datetime import date, datetime, timedelta
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox
from zipfile import BadZipFile

import customtkinter as ctk
import sqlcipher3.dbapi2 as sqlite3

from src.core.focus_app import FocusAppController
from src.core.timer_manager import TimerManager
from src.core.tray_manager import TrayManager
from src.core.window_tracker import WindowTracker
from src.database.db_handler import DatabaseHandler, WorkZoneProfile
from src.gui.overlay_window import OverlayWindow
from src.gui.swipe_scroll_frame import SwipeScrollableFrame
from src.gui.theme import APPEARANCE_MODES, COLORS, TEXT_SIZE_SCALING
from src.gui.themed_controls import (
    apply_accessible_focus,
    glass_frame,
    section_header,
    status_chip,
    themed_button,
    themed_option_menu,
)
from src.gui.user_text import (
    get_next_greeting_change,
    get_time_of_day_greeting,
    normalize_user_name,
    widget_is_text_entry,
)

logger = logging.getLogger(__name__)

PRESET_MENU_PROMPT = "Choose a preset"
NEW_PRESET_LABEL = "New preset"
PRESET_PROFILE_NONE = "No workspace change"
_WEEK_CHART_BG = "#6d28d9"


def weekly_chart_points(
    totals_seconds: Sequence[int],
    width: int,
    height: int,
) -> list[tuple[float, float]]:
    """Map seven daily totals onto a polyline inside the chart area."""
    if len(totals_seconds) != 7:
        raise ValueError("A weekly chart needs exactly seven daily totals")
    if width < 2 or height < 2:
        raise ValueError("Chart size must be positive")
    pad_x = 28
    pad_top = 8
    pad_bottom = 36
    usable_width = max(width - pad_x * 2, 1)
    usable_height = max(height - pad_top - pad_bottom, 1)
    peak = max(totals_seconds) or 1
    points: list[tuple[float, float]] = []
    for index, seconds in enumerate(totals_seconds):
        x = pad_x + usable_width * index / 6
        y = pad_top + usable_height * (1 - (seconds / peak))
        points.append((x, y))
    return points


def _chart_hour_label(seconds: int) -> str:
    hours = seconds / 3600
    if seconds <= 0:
        return "0h"
    if hours >= 10:
        return f"{hours:.0f}h"
    return f"{hours:.1f}h"


class DashboardMixin:
    """Dashboard tab for the MindShield window."""

    @staticmethod
    def _overview_stat(parent: ctk.CTkFrame, column: int, caption: str) -> ctk.CTkLabel:
        cell = ctk.CTkFrame(parent, fg_color="transparent")
        cell.grid(row=0, column=column, sticky="w")
        ctk.CTkLabel(
            cell,
            text=caption,
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")
        value = ctk.CTkLabel(
            cell,
            text="—",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["text_primary"],
        )
        value.pack(anchor="w")
        return value

    def _appearance_label(self) -> str:
        return next(
            (
                label
                for label, mode in APPEARANCE_MODES.items()
                if mode == self._appearance_mode
            ),
            "Dark",
        )


    def _build_dashboard(self) -> None:
        tab = SwipeScrollableFrame(
            self.dashboard_tab,
            reduced_motion=self._reduced_motion,
            fg_color="transparent",
        )
        tab.grid(row=0, column=0, sticky="nsew")
        self.dashboard_tab.grid_columnconfigure(0, weight=1)
        self.dashboard_tab.grid_rowconfigure(0, weight=1)
        self.dashboard_scroll_frame = tab
        tab.grid_columnconfigure(0, weight=3)
        tab.grid_columnconfigure(1, weight=2)

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.grid(row=0, column=0, columnspan=2, sticky="ew", padx=22, pady=(8, 4))
        ctk.CTkLabel(
            header,
            text="Today",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["text_muted"],
        ).pack(anchor="w")
        self.greeting_label = ctk.CTkLabel(
            header,
            text="Welcome",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS["text_primary"],
        )
        self.greeting_label.pack(anchor="w", pady=(2, 0))
        self.phase_label = status_chip(header, "FOCUS SESSION")
        self.phase_label.pack(anchor="w", pady=(4, 0))
        privacy = ctk.CTkLabel(
            header,
            text="  Stored locally  •  No cloud sync  ",
            fg_color=COLORS["control"],
            text_color=COLORS["text_secondary"],
            corner_radius=12,
            font=ctk.CTkFont(size=11, weight="bold"),
            padx=8,
            pady=4,
        )
        privacy.pack(anchor="w", pady=(8, 0))
        summary = ctk.CTkFrame(header, fg_color="transparent")
        summary.pack(fill="x", pady=(12, 2))
        for column in range(4):
            summary.grid_columnconfigure(column, weight=1)
        self.overview_today_label = self._overview_stat(summary, 0, "TODAY")
        self.overview_streak_label = self._overview_stat(summary, 1, "STREAK")
        self.overview_goal_label = self._overview_stat(summary, 2, "DAILY GOAL")
        self.overview_week_label = self._overview_stat(summary, 3, "THIS WEEK")

        hero = glass_frame(
            tab,
            fg_color=COLORS["hero"],
            border_color=COLORS["hero_border"],
            corner_radius=24,
        )
        hero.grid(row=1, column=0, sticky="nsew", padx=(20, 8), pady=10)
        ctk.CTkLabel(
            hero,
            text="Your next focused session",
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color=COLORS["text_on_accent"],
        ).pack(anchor="w", padx=22, pady=(20, 4))
        ctk.CTkLabel(
            hero,
            text="Choose a work zone, set your intention, and begin.",
            text_color=("#ede9fe", "#ede9fe"),
            font=ctk.CTkFont(size=13),
            wraplength=420,
            justify="left",
        ).pack(anchor="w", padx=22, pady=(0, 12))
        initial_minutes, initial_seconds = divmod(
            math.ceil(self.timer_manager.work_interval_sec), 60
        )
        self.countdown_label = ctk.CTkLabel(
            hero,
            text=f"{initial_minutes:02d}:{initial_seconds:02d}",
            font=ctk.CTkFont(size=56, weight="bold"),
            text_color=COLORS["text_on_accent"],
        )
        self.countdown_label.pack(anchor="w", padx=22, pady=(4, 8))
        self.timer_progress = ctk.CTkProgressBar(
            hero,
            height=10,
            progress_color=COLORS["text_on_accent"],
            fg_color=("#c4b5fd", "#c4b5fd"),
        )
        self.timer_progress.set(1)
        self.timer_progress.pack(fill="x", padx=22, pady=(0, 14))
        focus_duration_row = ctk.CTkFrame(hero, fg_color="transparent")
        focus_duration_row.pack(anchor="w", padx=22, pady=(0, 8))
        ctk.CTkLabel(
            focus_duration_row,
            text="Focus for",
            text_color=COLORS["text_on_accent"],
        ).pack(side="left", padx=(0, 8))
        self.focus_duration_entry = ctk.CTkEntry(
            focus_duration_row,
            width=72,
            justify="center",
            fg_color=COLORS["nav_selected"],
            text_color=COLORS["nav_selected_text"],
            border_color=COLORS["hero_border"],
        )
        self.focus_duration_entry.insert(0, str(self._work_interval_minutes))
        self.focus_duration_entry.pack(side="left", padx=4)
        apply_accessible_focus(self.focus_duration_entry)
        ctk.CTkLabel(
            focus_duration_row,
            text="minutes",
            text_color=("#ede9fe", "#ede9fe"),
        ).pack(side="left", padx=(8, 0))
        self.work_zone_label = ctk.CTkLabel(
            hero,
            text=f"Active Work Zone: {self.active_work_zone}",
            font=ctk.CTkFont(size=14),
            text_color=COLORS["text_on_accent"],
        )
        self.work_zone_label.pack(anchor="w", padx=22, pady=(4, 8))
        ctk.CTkLabel(
            hero,
            text="This week",
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=("#ede9fe", "#ede9fe"),
        ).pack(anchor="w", padx=22, pady=(8, 0))
        self._overview_week: list[tuple[str, int]] = []
        self.week_chart = tk.Canvas(
            hero,
            height=128,
            highlightthickness=0,
            bd=0,
            bg=_WEEK_CHART_BG,
        )
        self.week_chart.pack(fill="x", padx=12, pady=(0, 12))
        self.week_chart.bind("<Configure>", lambda _event: self._draw_week_chart())

        actions = ctk.CTkFrame(tab, fg_color="transparent")
        actions.grid(row=1, column=1, sticky="nsew", padx=(8, 20), pady=10)
        actions.grid_columnconfigure(0, weight=1)
        actions.grid_rowconfigure((0, 1), weight=1)

        focus_actions = glass_frame(
            actions,
            fg_color=COLORS["hero"],
            border_color=COLORS["hero_border"],
            corner_radius=24,
        )
        focus_actions.grid(row=0, column=0, sticky="nsew", pady=(0, 8))
        ctk.CTkLabel(
            focus_actions,
            text="Start work",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text_on_accent"],
        ).pack(anchor="w", padx=18, pady=(16, 10))
        self.start_button = themed_button(
            focus_actions,
            text="Start Work",
            height=46,
            fg_color=COLORS["nav_selected"],
            hover_color=COLORS["nav_selected_hover"],
            text_color=COLORS["nav_selected_text"],
            border_width=0,
            command=self._start_work,
        )
        self.start_button.pack(fill="x", padx=18, pady=(0, 8))
        self.pause_button = themed_button(
            focus_actions,
            text="Pause Work",
            height=38,
            fg_color=("#8b5cf6", "#8b5cf6"),
            hover_color=("#7c3aed", "#7c3aed"),
            text_color=COLORS["text_on_accent"],
            text_color_disabled=("#ede9fe", "#ede9fe"),
            border_width=0,
            state="disabled",
            command=self._toggle_work_pause,
        )
        self.pause_button.pack(fill="x", padx=18, pady=4)
        self.stop_button = themed_button(
            focus_actions,
            text="Stop Work",
            height=38,
            fg_color=("#8b5cf6", "#8b5cf6"),
            hover_color=("#7c3aed", "#7c3aed"),
            text_color=COLORS["text_on_accent"],
            text_color_disabled=("#ede9fe", "#ede9fe"),
            border_width=0,
            state="disabled",
            command=self._stop_work,
        )
        self.stop_button.pack(fill="x", padx=18, pady=(4, 16))

        break_card = glass_frame(
            actions,
            fg_color=COLORS["break_card"],
            border_color=("#fecdd3", "#fecdd3"),
            corner_radius=24,
        )
        break_card.grid(row=1, column=0, sticky="nsew", pady=(8, 0))
        ctk.CTkLabel(
            break_card,
            text="Take a Break",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text_on_accent"],
        ).pack(anchor="w", padx=18, pady=(16, 4))
        ctk.CTkLabel(
            break_card,
            text="Step away, then return to the same focus session.",
            text_color=("#ffe4e6", "#ffe4e6"),
            font=ctk.CTkFont(size=12),
            wraplength=280,
            justify="left",
        ).pack(anchor="w", padx=18, pady=(0, 10))
        break_row = ctk.CTkFrame(break_card, fg_color="transparent")
        break_row.pack(fill="x", padx=18, pady=(0, 16))
        self.break_length_menu = themed_option_menu(
            break_row,
            values=["5", "10", "15"],
            width=72,
            fg_color=COLORS["nav_selected"],
            button_color=COLORS["nav_selected_hover"],
            text_color=COLORS["break_card"],
        )
        self.break_length_menu.set("5")
        self.break_length_menu.pack(side="left", padx=(0, 8))
        self.break_button = themed_button(
            break_row,
            text="Start break",
            height=40,
            fg_color=COLORS["nav_selected"],
            hover_color=COLORS["nav_selected_hover"],
            text_color=COLORS["break_card"],
            border_width=0,
            command=self._start_selected_break,
        )
        self.break_button.pack(side="left", fill="x", expand=True)

        status_frame = glass_frame(tab, corner_radius=18)
        status_frame.grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=20, pady=(4, 8)
        )
        self.status_label = ctk.CTkLabel(
            status_frame,
            text="Ready when you are.",
            anchor="w",
            text_color=COLORS["text_secondary"],
            font=ctk.CTkFont(size=13),
        )
        self.status_label.pack(fill="x", padx=16, pady=12)

        zone_card = glass_frame(tab, corner_radius=22)
        zone_card.grid(
            row=3, column=0, columnspan=2, sticky="ew", padx=20, pady=(8, 20)
        )
        workspace_header = section_header(
            zone_card,
            "Focus workspace",
            "Match a title, app, path, Explorer folder, or browser URL.",
        )
        workspace_header.grid(
            row=0,
            column=0,
            columnspan=2,
            sticky="ew",
            padx=18,
            pady=(16, 8),
        )
        self._loading_presets = True
        self._focus_presets = []
        self.focus_preset_menu = themed_option_menu(
            zone_card,
            values=[PRESET_MENU_PROMPT],
            height=36,
            command=self._apply_focus_preset,
            fg_color=COLORS["control"],
            button_color=COLORS["control_hover"],
        )
        self.focus_preset_menu.set(PRESET_MENU_PROMPT)
        self._loading_presets = False
        self.focus_preset_menu.grid(
            row=2, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 8)
        )
        self.work_zone_selector = themed_option_menu(
            zone_card,
            values=[profile.name for profile in self._work_zone_profiles],
            height=38,
            command=self._activate_work_zone_profile,
            fg_color=COLORS["control"],
            button_color=COLORS["control_hover"],
        )
        self.work_zone_selector.set(self.active_work_zone)
        self.work_zone_selector.grid(
            row=3, column=0, sticky="ew", padx=(18, 10), pady=(0, 8)
        )
        themed_button(
            zone_card,
            text="Edit Profiles",
            command=lambda: self.tabs.set("Settings"),
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
        ).grid(row=3, column=1, padx=(0, 18), pady=(0, 8))
        self.workspace_rules_label = ctk.CTkLabel(
            zone_card,
            text="No enabled rules in this workspace.",
            justify="left",
            anchor="w",
            wraplength=640,
            text_color=COLORS["text_secondary"],
        )
        self.workspace_rules_label.grid(
            row=4, column=0, columnspan=2, sticky="ew", padx=18, pady=(4, 8)
        )
        guard_row = ctk.CTkFrame(zone_card, fg_color="transparent")
        guard_row.grid(
            row=5, column=0, columnspan=2, sticky="ew", padx=18, pady=(0, 16)
        )
        guard_row.grid_columnconfigure(0, weight=1)
        self.guard_status_label = ctk.CTkLabel(
            guard_row,
            text="Focus guard off · Distraction suppression off",
            anchor="w",
            justify="left",
            text_color=COLORS["text_muted"],
        )
        self.guard_status_label.grid(row=0, column=0, sticky="w")
        themed_button(
            guard_row,
            text="Settings",
            width=110,
            command=lambda: self.tabs.set("Settings"),
            fg_color=COLORS["control"],
            hover_color=COLORS["control_hover"],
        ).grid(row=0, column=1, sticky="e", padx=(12, 0))
        zone_card.grid_columnconfigure(0, weight=1)

    def _refresh_overview(self) -> None:
        """Reload Overview totals, the weekly line, rules, and guard status."""
        if not hasattr(self, "overview_today_label"):
            return
        try:
            today_minutes = self.database.get_todays_total_minutes()
            streak = self.database.get_current_streak_days()
            week = self.database.get_weekly_logs()
        except sqlite3.Error as error:
            self.status_label.configure(text=f"Could not load overview totals: {error}")
            return

        week_seconds = sum(total for _, total in week)
        goal = self._daily_goal_minutes
        self.overview_today_label.configure(text=f"{today_minutes} min")
        self.overview_streak_label.configure(
            text=f"{streak} day{'s' if streak != 1 else ''}"
        )
        self.overview_goal_label.configure(text=f"{today_minutes} / {goal} min")
        self.overview_week_label.configure(
            text=self._format_tracked_duration(week_seconds)
        )
        self._overview_week = week
        self._draw_week_chart()
        self._refresh_workspace_summary()
        self._reload_focus_preset_menus()

    def _draw_week_chart(self) -> None:
        canvas = getattr(self, "week_chart", None)
        if canvas is None:
            return
        previous_animation = getattr(self, "_week_chart_animation_after_id", None)
        if previous_animation is not None:
            try:
                self.after_cancel(previous_animation)
            except tk.TclError:
                pass
            self._week_chart_animation_after_id = None
        width = canvas.winfo_width()
        height = canvas.winfo_height()
        canvas.delete("all")
        if width < 2 or height < 2 or len(self._overview_week) != 7:
            return
        totals = [seconds for _, seconds in self._overview_week]
        points = weekly_chart_points(totals, width, height)
        for (day, seconds), (x, y) in zip(self._overview_week, points, strict=True):
            canvas.create_oval(x - 3, y - 3, x + 3, y + 3, fill="#ffffff", outline="")
            weekday = date.fromisoformat(day).strftime("%a")
            canvas.create_text(
                x,
                height - 22,
                text=weekday,
                fill="#ede9fe",
                font=("Segoe UI", 9),
            )
            canvas.create_text(
                x,
                height - 8,
                text=_chart_hour_label(seconds),
                fill="#ffffff",
                font=("Segoe UI", 9),
            )

        if len(points) <= 1:
            return
        line = canvas.create_line(
            points[0][0],
            points[0][1],
            points[1][0],
            points[1][1],
            fill="#ffffff",
            width=2,
            smooth=False,
        )
        if self._reduced_motion:
            canvas.coords(line, *[coord for point in points for coord in point])
            return

        def reveal(next_point: int = 2) -> None:
            if not canvas.winfo_exists():
                self._week_chart_animation_after_id = None
                return
            canvas.coords(line, *[coord for point in points[:next_point] for coord in point])
            if next_point >= len(points):
                self._week_chart_animation_after_id = None
                return
            self._week_chart_animation_after_id = self.after(45, reveal, next_point + 1)

        self._week_chart_animation_after_id = self.after(45, reveal)

    def _refresh_workspace_summary(self) -> None:
        profile = self._active_work_zone_profile
        labels = {value: label for label, value in self.PROFILE_MATCH_TYPES.items()}
        enabled = [rule for rule in profile.rules if rule.enabled]
        if enabled:
            lines = [
                f"{labels.get(rule.match_type, rule.match_type)}: {rule.pattern}"
                for rule in enabled
            ]
            text = "\n".join(lines)
        else:
            text = "No enabled rules in this workspace."
        self.workspace_rules_label.configure(text=text)
        guard = "on" if self._focus_guard_enabled else "off"
        suppression = "on" if self._suppress_distractions_enabled else "off"
        self.guard_status_label.configure(
            text=(
                f"Focus guard {guard} · Distraction suppression {suppression}"
            )
        )

    def _reload_focus_preset_menus(self) -> None:
        if not hasattr(self, "focus_preset_menu"):
            return
        try:
            presets = self.database.list_focus_presets()
        except sqlite3.Error as error:
            self.status_label.configure(text=f"Could not load focus presets: {error}")
            return
        self._focus_presets = presets
        names = [preset.name for preset in presets]
        overview_values = [PRESET_MENU_PROMPT, *names] if names else [PRESET_MENU_PROMPT]
        self._loading_presets = True
        try:
            self.focus_preset_menu.configure(values=overview_values)
            self.focus_preset_menu.set(PRESET_MENU_PROMPT)
            if hasattr(self, "settings_preset_menu"):
                settings_values = [NEW_PRESET_LABEL, *names] if names else [NEW_PRESET_LABEL]
                current = self.settings_preset_menu.get()
                self.settings_preset_menu.configure(values=settings_values)
                if current not in settings_values:
                    self.settings_preset_menu.set(NEW_PRESET_LABEL)
                profile_values = [
                    PRESET_PROFILE_NONE,
                    *[profile.name for profile in self._work_zone_profiles],
                ]
                selected_profile = self.preset_profile_menu.get()
                self.preset_profile_menu.configure(values=profile_values)
                if selected_profile not in profile_values:
                    self.preset_profile_menu.set(PRESET_PROFILE_NONE)
        finally:
            self._loading_presets = False
        if hasattr(self, "schedule_menu"):
            self._reload_focus_schedules()

    def _apply_focus_preset(self, name: str) -> None:
        """Copy a saved routine into the interval fields and active profile."""
        if self._loading_presets or name == PRESET_MENU_PROMPT:
            return
        preset = next((item for item in self._focus_presets if item.name == name), None)
        if preset is None:
            self.status_label.configure(text="Choose a saved focus preset.")
            return
        self.work_interval_entry.delete(0, "end")
        self.work_interval_entry.insert(0, str(preset.work_interval_minutes))
        self.break_duration_entry.delete(0, "end")
        self.break_duration_entry.insert(0, str(preset.break_duration_seconds))
        if not self._apply_timer_settings():
            return
        if preset.work_zone_profile_id is not None:
            profile = next(
                (
                    item
                    for item in self._work_zone_profiles
                    if item.id == preset.work_zone_profile_id
                ),
                None,
            )
            if profile is not None and profile.name != self.active_work_zone:
                self._activate_work_zone_profile(profile.name)
        self.status_label.configure(
            text=f"Applied preset {preset.name}. Work has not started."
        )

