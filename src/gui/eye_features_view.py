"""Dedicated eye-care features page."""

from __future__ import annotations

import customtkinter as ctk

from src.gui.swipe_scroll_frame import SwipeScrollableFrame
from src.gui.themed_controls import glass_frame, section_header, themed_button, themed_option_menu
from src.gui.theme import COLORS


class EyeFeaturesMixin:
    """Build and manage the standalone Eye Features page."""

    def _apply_eye_features(self) -> None:
        """Save the eye-care schedule using the same timer configuration as Settings."""
        # Reuse the existing validation and timer update path so both pages behave
        # identically. The settings controls remain the canonical shared controls.
        self.work_interval_entry.delete(0, "end")
        self.work_interval_entry.insert(0, self.eye_interval_entry.get())
        self.break_duration_entry.delete(0, "end")
        self.break_duration_entry.insert(0, self.eye_break_duration_entry.get())
        if self._apply_timer_settings():
            self.eye_interval_entry.delete(0, "end")
            self.eye_interval_entry.insert(0, str(self._work_interval_minutes))
            self.eye_break_duration_entry.delete(0, "end")
            self.eye_break_duration_entry.insert(0, str(self._break_duration_seconds))
            self.eye_status_label.configure(text="Eye-care schedule saved.")
        else:
            self.eye_status_label.configure(text=self.status_label.cget("text"))

    def _save_eye_prompt(self, label: str) -> None:
        """Save the break reminder selected on the dedicated page."""
        self.break_prompt_menu.set(label)
        self._save_break_prompt(label)
        self.eye_prompt_status.configure(text=self.status_label.cget("text"))

    def _build_eye_features(self) -> None:
        tab = SwipeScrollableFrame(
            self.eye_features_tab,
            reduced_motion=self._reduced_motion,
            fg_color="transparent",
        )
        tab.grid(row=0, column=0, sticky="nsew")
        self.eye_features_tab.grid_columnconfigure(0, weight=1)
        self.eye_features_tab.grid_rowconfigure(0, weight=1)
        self.eye_features_scroll_frame = tab
        tab.grid_columnconfigure(0, weight=1)

        header = ctk.CTkFrame(tab, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(18, 4))
        ctk.CTkLabel(
            header,
            text="Eye Features",
            font=ctk.CTkFont(size=28, weight="bold"),
            text_color=COLORS["text_primary"],
        ).pack(anchor="w")
        ctk.CTkLabel(
            header,
            text="Protect your eyes during focused screen time with gentle, configurable reminders.",
            text_color=COLORS["text_secondary"],
            wraplength=760,
            justify="left",
        ).pack(anchor="w", pady=(4, 8))

        schedule = glass_frame(tab)
        schedule.grid(row=1, column=0, sticky="ew", padx=24, pady=12)
        section_header(
            schedule,
            "Eye-care schedule",
            "MindShield pauses focus at the interval and shows your selected eye-care reminder.",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", padx=18, pady=(18, 12))
        ctk.CTkLabel(schedule, text="Focus interval (minutes)", text_color=COLORS["text_secondary"]).grid(
            row=1, column=0, sticky="w", padx=18, pady=8
        )
        self.eye_interval_entry = ctk.CTkEntry(schedule, width=140)
        self.eye_interval_entry.insert(0, str(self._work_interval_minutes))
        self.eye_interval_entry.grid(row=1, column=1, sticky="e", padx=18, pady=8)
        ctk.CTkLabel(schedule, text="Eye-care break length (seconds)", text_color=COLORS["text_secondary"]).grid(
            row=2, column=0, sticky="w", padx=18, pady=8
        )
        self.eye_break_duration_entry = ctk.CTkEntry(schedule, width=140)
        self.eye_break_duration_entry.insert(0, str(self._break_duration_seconds))
        self.eye_break_duration_entry.grid(row=2, column=1, sticky="e", padx=18, pady=8)
        themed_button(
            schedule,
            text="Save Eye-care Schedule",
            command=self._apply_eye_features,
            fg_color=COLORS["accent"],
            hover_color=COLORS["accent_hover"],
        ).grid(row=3, column=0, columnspan=2, sticky="ew", padx=18, pady=(12, 6))
        self.eye_status_label = ctk.CTkLabel(schedule, text="Changes apply to your next focus session.", text_color=COLORS["text_muted"])
        self.eye_status_label.grid(row=4, column=0, columnspan=2, sticky="w", padx=18, pady=(0, 16))
        schedule.grid_columnconfigure(0, weight=1)

        reminder = glass_frame(tab)
        reminder.grid(row=2, column=0, sticky="ew", padx=24, pady=12)
        section_header(reminder, "Reminder style", "Choose the guidance shown when an eye-care break begins.").grid(
            row=0, column=0, sticky="ew", padx=18, pady=(18, 10)
        )
        self.eye_prompt_menu = themed_option_menu(
            reminder,
            values=["Eye-care (20-20-20)", "Stretch", "Hydrate", "No prompt"],
            command=self._save_eye_prompt,
            fg_color=COLORS["control"],
            button_color=COLORS["control_hover"],
        )
        prompt_label = {
            "eye_care": "Eye-care (20-20-20)",
            "stretch": "Stretch",
            "hydrate": "Hydrate",
            "none": "No prompt",
        }.get(self._break_prompt_mode, "Eye-care (20-20-20)")
        self.eye_prompt_menu.set(prompt_label)
        self.eye_prompt_menu.grid(row=1, column=0, sticky="ew", padx=18, pady=(0, 6))
        self.eye_prompt_status = ctk.CTkLabel(reminder, text="Saved automatically.", text_color=COLORS["text_muted"])
        self.eye_prompt_status.grid(row=2, column=0, sticky="w", padx=18, pady=(0, 16))
        reminder.grid_columnconfigure(0, weight=1)

        tips = glass_frame(tab)
        tips.grid(row=3, column=0, sticky="ew", padx=24, pady=(12, 24))
        section_header(tips, "20-20-20 eye-care guide", "A simple habit for long screen sessions.").grid(
            row=0, column=0, sticky="ew", padx=18, pady=(18, 8)
        )
        ctk.CTkLabel(
            tips,
            text="Every 20 minutes, look at something about 20 feet away for 20 seconds.\n\nBlink regularly, keep your screen at a comfortable distance, and adjust brightness to match your surroundings. Eye-care reminders are wellness prompts, not medical advice.",
            text_color=COLORS["text_secondary"],
            justify="left",
            wraplength=760,
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 18))
        tips.grid_columnconfigure(0, weight=1)
