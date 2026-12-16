"""Digital Wellbeing screen-time dashboard."""

from __future__ import annotations

from datetime import date
import tkinter as tk

import customtkinter as ctk
import sqlcipher3.dbapi2 as sqlite3

from src.gui.swipe_scroll_frame import SwipeScrollableFrame
from src.gui.theme import COLORS
from src.gui.themed_controls import glass_frame, themed_button
from tkinter import filedialog


def app_usage_category(app_name: str) -> str:
    """Classify an application into a simple local wellbeing category."""
    if not isinstance(app_name, str):
        raise TypeError("app_name must be text")
    name = app_name.casefold()
    productive = (
        "code",
        "visual studio",
        "devenv",
        "excel",
        "word",
        "powerpnt",
        "onenote",
        "notepad",
        "photoshop",
        "premiere",
        "illustrator",
        "teams",
        "outlook",
    )
    distracting = (
        "chrome",
        "firefox",
        "edge",
        "msedge",
        "youtube",
        "facebook",
        "instagram",
        "tiktok",
        "twitter",
        "discord",
        "steam",
        "spotify",
    )
    if any(marker in name for marker in productive):
        return "Productive"
    if any(marker in name for marker in distracting):
        return "Entertainment / social"
    return "Other"


class DigitalWellbeingMixin:
    """Build and refresh today's foreground application usage dashboard."""

    def _export_app_usage(self) -> None:
        export_path = filedialog.asksaveasfilename(
            parent=self,
            title="Export MindShield app usage",
            defaultextension=".csv",
            filetypes=[("CSV file", "*.csv"), ("All files", "*.*")],
        )
        if not export_path:
            return
        try:
            exported_count = self.database.export_app_usage_csv(
                export_path,
                date.today(),
            )
        except (OSError, sqlite3.Error, TypeError, ValueError) as error:
            self.digital_wellbeing_status.configure(
                text=f"Could not export app usage: {error}"
            )
            return
        self.digital_wellbeing_status.configure(
            text=f"Exported {exported_count} app usage row(s)."
        )

    def _format_screen_time(self, seconds: int) -> str:
        if seconds < 60:
            return f"{seconds} sec"
        minutes, remainder = divmod(seconds, 60)
        hours, minutes = divmod(minutes, 60)
        if hours:
            return f"{hours} hr {minutes} min"
        return f"{minutes} min {remainder} sec" if remainder else f"{minutes} min"

    def _refresh_digital_wellbeing(self) -> None:
        if self._closing:
            return
        try:
            usage = self.database.get_app_usage(date.today())
        except (sqlite3.Error, TypeError, ValueError) as error:
            self.digital_wellbeing_status.configure(text=f"Could not load screen time: {error}")
        else:
            total_seconds = sum(item.duration_seconds for item in usage)
            self.digital_wellbeing_total.configure(
                text=self._format_screen_time(total_seconds)
            )
            self.digital_wellbeing_status.configure(
                text=f"{len(usage)} apps used today · Updates automatically"
            )
            for child in self.digital_wellbeing_apps.winfo_children():
                child.destroy()
            if not usage:
                ctk.CTkLabel(
                    self.digital_wellbeing_apps,
                    text="No app usage recorded yet today.",
                    text_color=COLORS["text_muted"],
                ).grid(row=0, column=0, pady=30)
            else:
                for index, item in enumerate(usage):
                    row = ctk.CTkFrame(
                        self.digital_wellbeing_apps,
                        fg_color=COLORS["card_background"],
                        corner_radius=14,
                        border_width=1,
                        border_color=COLORS["glass_border"],
                    )
                    row.grid(row=index, column=0, sticky="ew", padx=4, pady=4)
                    row.grid_columnconfigure(0, weight=1)
                    ctk.CTkLabel(
                        row,
                        text=item.app_name,
                        anchor="w",
                        font=ctk.CTkFont(size=14, weight="bold"),
                        text_color=COLORS["text_primary"],
                    ).grid(row=0, column=0, sticky="w", padx=(14, 6), pady=(10, 0))
                    ctk.CTkLabel(
                        row,
                        text="Application usage today",
                        anchor="w",
                        text_color=COLORS["text_muted"],
                    ).grid(row=1, column=0, sticky="ew", padx=(14, 6), pady=(0, 10))
                    ctk.CTkLabel(
                        row,
                        text=app_usage_category(item.app_name),
                        anchor="w",
                        text_color=COLORS["accent"],
                    ).grid(row=2, column=0, sticky="ew", padx=(14, 6), pady=(0, 10))
                    ctk.CTkLabel(
                        row,
                        text=self._format_screen_time(item.duration_seconds),
                        font=ctk.CTkFont(size=14, weight="bold"),
                        text_color=COLORS["accent"],
                    ).grid(row=0, column=1, rowspan=2, padx=(8, 14))
        self._digital_wellbeing_after_id = self.after(5000, self._refresh_digital_wellbeing)

    def _build_digital_wellbeing(self) -> None:
        tab = SwipeScrollableFrame(
            self.digital_wellbeing_tab,
            reduced_motion=self._reduced_motion,
            fg_color="transparent",
        )
        tab.grid(row=0, column=0, sticky="nsew")
        self.digital_wellbeing_tab.grid_columnconfigure(0, weight=1)
        self.digital_wellbeing_tab.grid_rowconfigure(0, weight=1)
        tab.grid_columnconfigure(0, weight=1)

        hero = glass_frame(tab)
        hero.grid(row=0, column=0, sticky="ew", padx=24, pady=24)
        hero.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            hero,
            text="Digital Wellbeing",
            font=ctk.CTkFont(size=24, weight="bold"),
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", padx=20, pady=(20, 4))
        ctk.CTkLabel(
            hero,
            text="See how you spend time across your desktop applications today.",
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", padx=20, pady=(0, 16))
        self.digital_wellbeing_total = ctk.CTkLabel(
            hero,
            text="0 min",
            font=ctk.CTkFont(size=34, weight="bold"),
            text_color=COLORS["accent"],
        )
        self.digital_wellbeing_total.grid(row=2, column=0, sticky="w", padx=20)
        ctk.CTkLabel(
            hero,
            text="Total screen time today",
            text_color=COLORS["text_secondary"],
        ).grid(row=3, column=0, sticky="w", padx=20, pady=(0, 16))
        self.digital_wellbeing_status = ctk.CTkLabel(
            hero,
            text="Loading usage...",
            text_color=COLORS["success"],
        )
        self.digital_wellbeing_status.grid(row=4, column=0, sticky="w", padx=20, pady=(0, 8))
        themed_button(
            hero,
            text="Refresh now",
            command=self._refresh_digital_wellbeing,
            fg_color=COLORS["control"],
            hover_color=COLORS["control_hover"],
        ).grid(row=5, column=0, sticky="ew", padx=20, pady=(4, 20))
        themed_button(
            hero,
            text="Export today's usage",
            command=self._export_app_usage,
            fg_color=COLORS["control"],
            hover_color=COLORS["control_hover"],
        ).grid(row=6, column=0, sticky="ew", padx=20, pady=(4, 20))

        apps_card = glass_frame(tab)
        apps_card.grid(row=1, column=0, sticky="ew", padx=24, pady=(0, 24))
        apps_card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            apps_card,
            text="Today’s app usage",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color=COLORS["text_primary"],
        ).grid(row=0, column=0, sticky="w", padx=18, pady=(18, 4))
        ctk.CTkLabel(
            apps_card,
            text="Foreground time is grouped by application and saved locally.",
            text_color=COLORS["text_muted"],
        ).grid(row=1, column=0, sticky="w", padx=18, pady=(0, 12))
        self.digital_wellbeing_apps = SwipeScrollableFrame(
            apps_card,
            height=360,
            reduced_motion=self._reduced_motion,
            fg_color=COLORS["app_background"],
            corner_radius=14,
            border_width=1,
            border_color=COLORS["glass_border"],
        )
        self.digital_wellbeing_apps.grid_columnconfigure(0, weight=1)
        self.digital_wellbeing_apps.grid(
            row=2, column=0, sticky="ew", padx=18, pady=(0, 18)
        )
        self._digital_wellbeing_after_id = None
        self._refresh_digital_wellbeing()
