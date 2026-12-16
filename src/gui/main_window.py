"""Primary MindShield desktop application window."""

from __future__ import annotations

import logging
import sys
import threading
import time
from datetime import date, datetime
from pathlib import Path
import tkinter as tk
from tkinter import messagebox

import customtkinter as ctk
import sqlcipher3.dbapi2 as sqlite3

from src.core.focus_app import FocusAppController
from src.core.hotkey_listener import GlobalHotkeyListener
from src.core.app_usage_tracker import AppUsageTracker
from src.core.timer_manager import TimerManager
from src.core.tray_manager import TrayManager
from src.core.window_tracker import WindowTracker
from src.database.db_handler import DatabaseHandler
from src.gui.analytics_view import AnalyticsMixin
from src.gui.app_settings import load_app_settings
from src.gui.dashboard_view import DashboardMixin
from src.gui.digital_wellbeing_view import DigitalWellbeingMixin
from src.gui.eye_features_view import EyeFeaturesMixin
from src.gui.focus_guard_view import FocusGuardMixin
from src.gui.onboarding_view import OnboardingMixin
from src.gui.overlay_window import OverlayWindow
from src.gui.session_controller import SessionControllerMixin
from src.gui.settings_view import SettingsMixin
from src.gui.swipe_scroll_frame import SwipeScrollableFrame
from src.gui.theme import APPEARANCE_MODES, COLORS, TEXT_SIZE_SCALING, install_glass_theme
from src.gui.themed_controls import (
    apply_accessible_focus_tree,
    glass_frame,
    themed_option_menu,
)
from src.gui.window_effects import apply_glass_material
from src.gui.user_text import (
    get_next_greeting_change,
    get_time_of_day_greeting,
    normalize_user_name,
    widget_is_text_entry,
)
from src.gui.work_zone_editor import WorkZoneEditorMixin

logger = logging.getLogger(__name__)


class _SectionNav:
    """Shows one named page and keeps the sidebar selection in sync."""

    def __init__(
        self,
        pages: dict[str, ctk.CTkFrame],
        buttons: dict[str, ctk.CTkButton],
    ) -> None:
        self._pages = pages
        self._buttons = buttons
        self._current = ""

    def get(self) -> str:
        return self._current

    def set(self, name: str) -> None:
        page = self._pages.get(name)
        if page is None:
            return
        page.tkraise()
        self._current = name
        for key, button in self._buttons.items():
            selected = key == name
            button.configure(
                fg_color=(
                    COLORS["sidebar_selected"] if selected else "transparent"
                ),
                text_color=(
                    COLORS["sidebar_selected_text"]
                    if selected
                    else COLORS["sidebar_text"]
                ),
                hover_color=(
                    COLORS["sidebar_selected_hover"]
                    if selected
                    else COLORS["sidebar_hover"]
                ),
            )
            # CustomTkinter can defer redraws for widgets inside a themed
            # container. Force the selected red surface to repaint immediately
            # after a navigation click.
            try:
                button.update_idletasks()
            except (AttributeError, tk.TclError):
                pass


class MainWindow(
    DashboardMixin,
    AnalyticsMixin,
    DigitalWellbeingMixin,
    EyeFeaturesMixin,
    SettingsMixin,
    WorkZoneEditorMixin,
    FocusGuardMixin,
    OnboardingMixin,
    SessionControllerMixin,
    ctk.CTk,
):
    """MindShield dashboard, analytics, and settings interface."""

    WEEKLY_GOAL_DAYS = 7
    PROFILE_MATCH_TYPES = {
        "Any window details": "any",
        "Window title": "title",
        "App / process": "process",
        "Executable path": "path",
        "Browser URL / folder": "accessible",
    }
    FOCUS_GUARD_MATCH_TYPES = {
        "Window title": "title",
        "App / process": "process",
        "Executable path": "path",
        "Browser URL": "accessible",
    }
    MATCH_MODE_LABELS = {
        "Contains": "contains",
        "Whole word": "token",
    }

    def __init__(
        self,
        database: DatabaseHandler | None = None,
        db_path: str | Path | None = None,
        timer_manager: TimerManager | None = None,
        window_tracker: WindowTracker | None = None,
        start_tray: bool = True,
    ) -> None:
        install_glass_theme()
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=COLORS["app_background"])

        self.title("MindShield")
        self.geometry("1180x800")
        self.minsize(980, 680)
        resource_root = Path(
            getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[2])
        )
        icon_path = resource_root / "assets" / "mindshield.ico"
        if icon_path.is_file():
            try:
                self.iconbitmap(default=str(icon_path))
            except tk.TclError:
                logger.warning("Could not load the MindShield icon at %s", icon_path)

        self.database = database or DatabaseHandler(db_path)
        loaded_settings = load_app_settings(self.database)
        self._startup_warnings = loaded_settings.warnings
        self._work_zone_profiles = self.database.list_work_zone_profiles()
        self._active_work_zone_profile = (
            self.database.get_active_work_zone_profile()
        )
        self.active_work_zone = self._active_work_zone_profile.name
        self._editing_profile_id: int | None = None
        self._profile_rules: list[tuple[str, str, bool, str]] = []
        self._work_interval_minutes = loaded_settings.work_interval_minutes
        self._break_duration_seconds = loaded_settings.break_duration_seconds
        self._daily_goal_minutes = loaded_settings.daily_goal_minutes
        self._focus_app_path = loaded_settings.focus_app_path
        self._focus_guard_enabled = loaded_settings.focus_guard_enabled
        self._focus_guard_rules = [
            (rule.match_type, rule.pattern, rule.enabled, rule.match_mode)
            for rule in self.database.get_focus_guard_rules()
        ]
        self._focus_guard_rules_dirty = False
        self._meeting_mode_minutes = loaded_settings.meeting_mode_minutes
        self._break_overlay_mode = loaded_settings.break_overlay_mode
        self._break_prompt_mode = loaded_settings.break_prompt_mode
        self._user_name = loaded_settings.user_name
        self._show_first_run_onboarding = loaded_settings.show_first_run_onboarding
        self._demo_mode_enabled_at_startup = loaded_settings.demo_mode
        self._suppress_distractions_enabled = loaded_settings.suppress_distractions
        self._facebook_video_blocker_enabled = loaded_settings.facebook_video_blocker_enabled
        self._youtube_shorts_blocker_enabled = loaded_settings.youtube_shorts_blocker_enabled
        self._instagram_reels_blocker_enabled = loaded_settings.instagram_reels_blocker_enabled
        self._app_block_enabled = loaded_settings.app_block_enabled
        self._app_block_rules = [
            (rule.executable_path, rule.enabled)
            for rule in self.database.get_app_block_rules()
        ]
        self._appearance_mode = loaded_settings.appearance_mode
        self._text_size = loaded_settings.text_size
        self._reduced_motion = loaded_settings.reduced_motion
        self._desktop_notifications = loaded_settings.desktop_notifications
        self._locale = loaded_settings.locale
        ctk.set_appearance_mode(self._appearance_mode)
        ctk.set_widget_scaling(TEXT_SIZE_SCALING[self._text_size])
        self._work_started = False
        self._manual_break_active = False
        self._manual_break_duration_seconds = 0
        self._window_tracking_started = False
        self._scheduled_break_id: int | None = None
        self._activity_data_lock = threading.Lock()
        self._closing = False
        self._last_displayed_timer_state: str | None = None
        self._overlay: OverlayWindow | None = None
        self._onboarding_window: ctk.CTkToplevel | None = None
        self._onboarding_name_entry: ctk.CTkEntry | None = None
        self._onboarding_feedback_label: ctk.CTkLabel | None = None
        self._onboarding_animation_after_id: str | None = None
        self._onboarding_animation_step = 0
        self._greeting_refresh_after_id: str | None = None
        self._progress_animation_after_id: str | None = None
        self._progress_animation_start = 1.0
        self._progress_animation_target = 1.0
        self._progress_animation_step = 0
        self._timer_progress_value = 1.0
        self._countdown_pulse_after_id: str | None = None
        self._countdown_pulse_step = 0
        self._pending_work_segments: list[tuple[int, str, datetime | None]] = []
        self._status_error_until = 0.0
        self._hotkey_listener: GlobalHotkeyListener | None = None
        self._session_checkpoint_after_id: str | None = None
        self._schedule_after_id: str | None = None
        self._scheduled_start_keys: set[str] = set()

        self.timer_manager = timer_manager or TimerManager(
            work_interval_sec=self._work_interval_minutes * 60,
            break_duration_sec=self._break_duration_seconds,
        )
        if timer_manager is None and self._demo_mode_enabled_at_startup:
            self.timer_manager.toggle_demo_mode(True)
        self.timer_manager.on_tick = self._on_timer_tick
        self.timer_manager.on_break_start = self._on_break_start
        self.timer_manager.on_break_end = self._on_break_end
        self.timer_manager.on_break_end_early = self._on_break_end_early
        self.timer_manager.on_state_update = self._on_timer_state_update

        self.focus_app_controller = FocusAppController()
        self.window_tracker = window_tracker or WindowTracker(self.active_work_zone)
        self.window_tracker.set_work_zone_profile(
            self._active_work_zone_profile.name,
            [
                (
                    rule.match_type,
                    rule.pattern,
                    rule.enabled,
                    rule.match_mode,
                )
                for rule in self._active_work_zone_profile.rules
            ],
        )
        self.window_tracker.set_suppress_distractions(
            self._suppress_distractions_enabled
        )
        self.window_tracker.set_content_blockers(
            self._facebook_video_blocker_enabled,
            self._youtube_shorts_blocker_enabled,
            self._instagram_reels_blocker_enabled,
        )
        self.window_tracker.set_app_block(
            self._app_block_enabled,
            [path for path, enabled in self._app_block_rules if enabled],
        )
        self.window_tracker.set_focus_guard(
            self._focus_guard_enabled,
            self._focus_app_path,
            self._focus_guard_rules,
        )
        self.window_tracker.on_focus_app_required = self._ensure_focus_app_from_tracker
        self.window_tracker.on_distraction_detected = self._on_distraction_detected
        self.app_usage_tracker = AppUsageTracker(self._record_app_usage)
        self._digital_wellbeing_after_id: str | None = None
        self.tray_manager: TrayManager | None = None

        self._build_interface()
        self._restore_session_checkpoint()
        self._session_checkpoint_after_id = self.after(
            5000,
            self._persist_session_checkpoint_periodically,
        )
        self._schedule_after_id = self.after(
            30000,
            self._check_focus_schedules_periodically,
        )
        self._hotkey_listener = GlobalHotkeyListener(
            lambda: self.after(0, self._handle_global_hotkey)
        )
        self._hotkey_listener.start()
        self._refresh_dashboard_greeting()
        self._refresh_analytics()
        if self._startup_warnings:
            self._set_status(self._startup_warnings[0], error=True)
        if self._show_first_run_onboarding:
            self.after(100, self._show_onboarding)

        if start_tray:
            self.attach_tray_manager(
                TrayManager(
                    app_instance=self,
                    on_meeting_mode=self._start_meeting_break,
                    on_toggle_pause=self._toggle_work_pause,
                    on_stop=self._stop_work,
                    on_exit=self.destroy,
                )
            )

    def attach_tray_manager(self, tray_manager: TrayManager) -> None:
        """Attach and start a tray manager created for this window."""
        if self.tray_manager is not None:
            self.tray_manager.stop()
        self.tray_manager = tray_manager
        self.tray_manager.start()

    def present_window(self) -> None:
        """Show the main window after another launch asks for it."""
        self.deiconify()
        self.lift()
        self.focus_force()

    def _persist_session_checkpoint_periodically(self) -> None:
        """Keep recovery state current without relying on a graceful shutdown."""
        if self._closing:
            return
        self._persist_session_checkpoint()
        self._session_checkpoint_after_id = self.after(
            5000,
            self._persist_session_checkpoint_periodically,
        )

    def _check_focus_schedules_periodically(self) -> None:
        """Start a matching enabled focus schedule once per minute."""
        if self._closing:
            return
        try:
            self._check_focus_schedules()
        finally:
            self._schedule_after_id = self.after(
                30000,
                self._check_focus_schedules_periodically,
            )

    def _check_focus_schedules(self) -> None:
        now = datetime.now()
        if self.timer_manager.state != "idle":
            return
        try:
            schedules = self.database.list_focus_schedules()
            presets = self.database.list_focus_presets()
        except (sqlite3.Error, TypeError, ValueError) as error:
            self._set_status(
                f"Could not load focus schedules: {error}",
                error=True,
            )
            return

        day = now.strftime("%a")
        minute_key = now.strftime("%Y-%m-%d %H:%M")
        for schedule in schedules:
            if not schedule.enabled or schedule.start_time != now.strftime("%H:%M"):
                continue
            if day not in schedule.weekdays.split(","):
                continue
            key = f"{schedule.id}:{minute_key}"
            if key in self._scheduled_start_keys:
                continue
            preset = next(
                (item for item in presets if item.id == schedule.preset_id),
                None,
            )
            if preset is None:
                continue

            self._scheduled_start_keys.add(key)
            self.focus_duration_entry.delete(0, "end")
            self.focus_duration_entry.insert(0, str(preset.work_interval_minutes))
            self.work_interval_entry.delete(0, "end")
            self.work_interval_entry.insert(0, str(preset.work_interval_minutes))
            self.break_duration_entry.delete(0, "end")
            self.break_duration_entry.insert(0, str(preset.break_duration_seconds))
            if not self._apply_timer_settings():
                continue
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
                text=f"Scheduled focus started: {schedule.name}"
            )
            self._start_work()

    def _set_status(self, text: str, *, error: bool = False) -> None:
        """Show a status line. Errors stay up when the timer phase changes."""
        self.status_label.configure(text=text)
        self._status_error_until = time.monotonic() + 8 if error else 0.0

    def _report_data_loss(self, message: str) -> None:
        """Keep a save failure visible and explain it in a dialog."""
        def show() -> None:
            if self._closing:
                return
            self._set_status(message, error=True)
            messagebox.showerror("Could not save focus time", message, parent=self)

        if threading.current_thread() is threading.main_thread():
            show()
        elif not self._closing:
            self.after(0, show)

    def _build_interface(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        shell = glass_frame(self, fg_color=COLORS["shell"], corner_radius=28)
        shell.grid(row=0, column=0, sticky="nsew", padx=16, pady=16)
        shell.grid_columnconfigure(0, minsize=188, weight=0)
        shell.grid_columnconfigure(1, weight=1)
        shell.grid_rowconfigure(0, weight=1)

        sidebar = ctk.CTkFrame(
            shell,
            fg_color=COLORS["sidebar"],
            corner_radius=24,
        )
        sidebar.grid(row=0, column=0, sticky="nsew", padx=(12, 6), pady=12)
        sidebar.grid_columnconfigure(0, weight=1)
        sidebar.grid_rowconfigure(2, weight=1)

        mark = ctk.CTkFrame(
            sidebar,
            width=52,
            height=52,
            corner_radius=16,
            fg_color=COLORS["nav_selected"],
        )
        mark.grid(row=0, column=0, pady=(18, 6))
        mark.grid_propagate(False)
        ctk.CTkLabel(
            mark,
            text="MS",
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=COLORS["nav_selected_text"],
        ).place(relx=0.5, rely=0.5, anchor="center")
        ctk.CTkLabel(
            sidebar,
            text="MindShield",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color=COLORS["sidebar_text"],
        ).grid(row=1, column=0, pady=(0, 16))
        nav_names = (
            ("Dashboard", "Today"),
            ("Profile & Analytics", "Insights"),
            ("Digital Wellbeing", "Wellbeing"),
            ("Eye Features", "Eye care"),
            ("Social Blocking", "Web rules"),
            ("App Block", "App rules"),
            ("Settings", "Settings"),
        )
        nav_buttons: dict[str, ctk.CTkButton] = {}
        nav_holder = ctk.CTkFrame(sidebar, fg_color="transparent")
        nav_holder.grid(row=2, column=0, sticky="new", padx=10)
        for name, label in nav_names:
            button = ctk.CTkButton(
                nav_holder,
                text=label,
                anchor="w",
                height=42,
                corner_radius=14,
                font=ctk.CTkFont(size=14, weight="bold"),
                fg_color="transparent",
                hover_color=COLORS["sidebar_hover"],
                text_color=COLORS["sidebar_text"],
                command=lambda page=name: self.tabs.set(page),
            )
            button.pack(fill="x", pady=4)
            nav_buttons[name] = button

        appearance = ctk.CTkFrame(sidebar, fg_color="transparent")
        appearance.grid(row=3, column=0, sticky="sew", padx=12, pady=(8, 16))
        ctk.CTkLabel(
            appearance,
            text="Light / Dark",
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color=COLORS["sidebar_text"],
        ).pack(anchor="w", pady=(0, 6))
        self.dashboard_appearance_menu = themed_option_menu(
            appearance,
            values=list(APPEARANCE_MODES),
            command=self._save_appearance_mode,
            width=150,
            fg_color=COLORS["nav_selected"],
            button_color=COLORS["nav_selected_hover"],
            button_hover_color=COLORS["hero_border"],
            text_color=COLORS["nav_selected_text"],
        )
        self.dashboard_appearance_menu.set(self._appearance_label())
        self.dashboard_appearance_menu.pack(fill="x")

        content = ctk.CTkFrame(shell, fg_color="transparent")
        content.grid(row=0, column=1, sticky="nsew", padx=(6, 12), pady=12)
        content.grid_columnconfigure(0, weight=1)
        content.grid_rowconfigure(0, weight=1)
        pages: dict[str, ctk.CTkFrame] = {}
        for name, _label in nav_names:
            page = ctk.CTkFrame(content, fg_color="transparent")
            page.grid(row=0, column=0, sticky="nsew")
            pages[name] = page
        self.dashboard_tab = pages["Dashboard"]
        self.analytics_tab = pages["Profile & Analytics"]
        self.digital_wellbeing_tab = pages["Digital Wellbeing"]
        self.eye_features_tab = pages["Eye Features"]
        self.social_blocking_tab = pages["Social Blocking"]
        self.app_block_tab = pages["App Block"]
        self.settings_tab = pages["Settings"]
        self.tabs = _SectionNav(pages, nav_buttons)
        self.tabs.set("Dashboard")
        original_set = self.tabs.set

        def _show_section(name: str) -> None:
            original_set(name)
            if name == "Dashboard":
                self._refresh_overview()

        self.tabs.set = _show_section

        self._build_dashboard()
        self._build_analytics()
        self._build_digital_wellbeing()
        self._build_eye_features()
        self._build_social_blocking()
        self._build_app_block()
        self._build_settings()
        apply_accessible_focus_tree(self)
        self._apply_glass_material()
        self.after(80, self._apply_glass_material)
        self.app_usage_tracker.start()

    def _record_app_usage(
        self,
        app_name: str,
        executable_path: str,
        duration_seconds: int,
    ) -> None:
        """Persist foreground application usage from the tracker thread."""
        try:
            self.database.add_app_usage(
                date.today(), app_name, executable_path, duration_seconds
            )
        except (OSError, sqlite3.Error, TypeError, ValueError):
            logger.debug("Could not persist application usage", exc_info=True)

    def _apply_glass_material(self) -> None:
        """Refresh the acrylic backdrop after the window or theme is ready."""
        if self._closing:
            return
        apply_glass_material(self)
        # Tab pages keep a concrete fill, so they do not follow the backdrop
        # color on their own. Redraw them or light mode stays black.
        draw_tabs = getattr(self.tabs, "_draw", None)
        if callable(draw_tabs):
            try:
                draw_tabs()
            except tk.TclError:
                logger.debug("Could not redraw the tab surface", exc_info=True)
        self._sync_glass_backgrounds(self)
        self._redraw_glass_surfaces(self)

    def _sync_glass_backgrounds(self, widget: tk.Misc) -> None:
        """Push the current backdrop color into transparent scroll areas."""
        if isinstance(widget, SwipeScrollableFrame):
            parent_frame = widget._parent_frame
            source = (
                parent_frame.cget("bg_color")
                if parent_frame.cget("fg_color") == "transparent"
                else parent_frame.cget("fg_color")
            )
            color = parent_frame._apply_appearance_mode(source)
            widget._parent_canvas.configure(bg=color)
            tk.Frame.configure(widget, bg=color)
        if isinstance(widget, ctk.CTkBaseClass):
            try:
                foreground = widget.cget("fg_color")
            except (tk.TclError, ValueError):
                foreground = None
            if foreground == "transparent":
                master_color = self._master_surface_color(widget.master)
                if master_color is not None:
                    widget.configure(bg_color=master_color)
        for child in widget.winfo_children():
            self._sync_glass_backgrounds(child)

    @staticmethod
    def _master_surface_color(master: tk.Misc) -> str | None:
        if isinstance(master, ctk.CTkBaseClass):
            foreground = master.cget("fg_color")
            source = foreground if foreground != "transparent" else master.cget("bg_color")
            if source == "transparent":
                return None
            return master._apply_appearance_mode(source)
        try:
            color = tk.Misc.cget(master, "bg")
        except (tk.TclError, ValueError):
            return None
        if isinstance(color, str) and color not in ("transparent", "systemTransparent"):
            return color
        return None

    def _redraw_glass_surfaces(self, widget: tk.Misc) -> None:
        draw = getattr(widget, "_draw", None)
        if callable(draw):
            try:
                draw()
            except tk.TclError:
                return
        for child in widget.winfo_children():
            self._redraw_glass_surfaces(child)

    def destroy(self) -> None:
        """Stop background workers and owned windows before closing the app."""
        if not self._closing:
            if not self._save_work_before_exit():
                return
            self._closing = True
            try:
                self.database.clear_session_checkpoint()
            except (OSError, sqlite3.Error, RuntimeError, ValueError):
                logger.debug(
                    "Could not clear session checkpoint during shutdown",
                    exc_info=True,
                )
            if self._greeting_refresh_after_id is not None:
                self.after_cancel(self._greeting_refresh_after_id)
                self._greeting_refresh_after_id = None
            if self._onboarding_animation_after_id is not None:
                try:
                    self.after_cancel(self._onboarding_animation_after_id)
                except tk.TclError:
                    pass
                self._onboarding_animation_after_id = None
            if self._progress_animation_after_id is not None:
                try:
                    self.after_cancel(self._progress_animation_after_id)
                except tk.TclError:
                    pass
                self._progress_animation_after_id = None
            if self._session_checkpoint_after_id is not None:
                try:
                    self.after_cancel(self._session_checkpoint_after_id)
                except tk.TclError:
                    pass
                self._session_checkpoint_after_id = None
            if self._schedule_after_id is not None:
                try:
                    self.after_cancel(self._schedule_after_id)
                except tk.TclError:
                    pass
                self._schedule_after_id = None
            self._stop_countdown_pulse()
            chart_after_id = getattr(self, "_week_chart_animation_after_id", None)
            if chart_after_id is not None:
                try:
                    self.after_cancel(chart_after_id)
                except tk.TclError:
                    pass
                self._week_chart_animation_after_id = None
            self.timer_manager.stop(timeout=1)
            self.window_tracker.stop(timeout=1)
            self.app_usage_tracker.stop(timeout=1)
            if self._digital_wellbeing_after_id is not None:
                try:
                    self.after_cancel(self._digital_wellbeing_after_id)
                except tk.TclError:
                    pass
                self._digital_wellbeing_after_id = None
            if self._hotkey_listener is not None:
                self._hotkey_listener.stop()
            if self.tray_manager is not None:
                self.tray_manager.stop()
            if self._overlay is not None:
                self._close_break_overlay()
        super().destroy()
