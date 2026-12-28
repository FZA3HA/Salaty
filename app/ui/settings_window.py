"""نافذة الإعدادات."""

from __future__ import annotations

import copy
import json
import os
import shutil
import threading
import webbrowser
from datetime import datetime
from pathlib import Path
from tkinter import filedialog
from urllib.parse import quote
from zoneinfo import ZoneInfo

import customtkinter as ctk
from PIL import Image

from .. import audio, autostart, geolocation, i18n
from ..config import AppConfig
from ..config import config_path as resolve_config_path
from ..config import save as save_config
from ..constants import (
    APP_VERSION,
    CONTACT_EMAIL,
    OBLIGATORY_KEYS,
    app_data_dir,
    assets_dir,
    user_audio_dir,
)
from ..fullscreen import work_area
from ..hotkey import normalize as normalize_hotkey
from . import theme

LANG_LABELS = {"ar": "العربية", "en": "English"}


class SettingsWindow(ctk.CTkToplevel):
    def __init__(self, main) -> None:
        super().__init__(main)
        self.main = main
        self.config: AppConfig = main.config
        self.draft: AppConfig = copy.deepcopy(self.config)
        self._detecting = False
        self._status_job = None
        self._logo_image = None
        self._rtl = i18n.is_rtl()

        theme.init_window(self)
        self.title(i18n.t("settings"))
        scale = self._ui_scale()
        _, _, available_w, available_h = work_area()
        width = max(360, min(760, int(available_w * 0.94 / scale)))
        height = max(300, min(720, int(available_h * 0.92 / scale)))
        physical_w = max(1, round(width * scale))
        physical_h = max(1, round(height * scale))
        left = max(0, (available_w - physical_w) // 2)
        top = max(0, (available_h - physical_h) // 2)
        self.geometry(f"{width}x{height}+{left}+{top}")
        self.minsize(min(width, 520), min(height, 420))
        self.resizable(True, True)
        self.transient(main)

        self._build()
        self._load_values()

    def _ui_scale(self) -> float:
        try:
            return float(ctk.ScalingTracker.get_window_scaling(self))
        except Exception:
            pass
        try:
            return max(1.0, float(self.winfo_fpixels("1i")) / 96.0)
        except Exception:
            return 1.0

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=1)

        header = ctk.CTkFrame(self, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=22, pady=(18, 6))
        header.grid_columnconfigure(0, weight=1)

        head_anchor = "e" if self._rtl else "w"
        head_sticky = "e" if self._rtl else "w"
        ctk.CTkLabel(
            header,
            text=i18n.t("settings"),
            font=theme.Fonts.title,
            text_color=theme.TEXT,
            anchor=head_anchor,
        ).grid(row=0, column=0, sticky=head_sticky)
        ctk.CTkLabel(
            header,
            text=i18n.t("offline_note"),
            font=theme.Fonts.small,
            text_color=theme.TEXT_DIM,
            anchor=head_anchor,
        ).grid(row=1, column=0, sticky=head_sticky)

        self.tabs = ctk.CTkTabview(
            self,
            corner_radius=theme.RADIUS,
            fg_color=theme.SURFACE,
            border_width=1,
            border_color=theme.BORDER_SOFT,
            segmented_button_fg_color=theme.SURFACE_ALT,
            segmented_button_selected_color=theme.GOLD_DIM,
            segmented_button_selected_hover_color=theme.GOLD_DIM_HOVER,
            segmented_button_unselected_color=theme.SURFACE_ALT,
            segmented_button_unselected_hover_color=theme.SURFACE_HOVER,
            text_color=theme.GOLD,
        )
        self.tabs.grid(row=1, column=0, sticky="nsew", padx=22, pady=(4, 0))
        names = (
            i18n.t("tab_general"),
            i18n.t("tab_location"),
            i18n.t("tab_times"),
            i18n.t("tab_reminders"),
            i18n.t("tab_audio"),
            i18n.t("tab_about"),
        )
        for name in names:
            self.tabs.add(name)

        self._build_general(self.tabs.tab(names[0]))
        self._build_location(self.tabs.tab(names[1]))
        self._build_times(self.tabs.tab(names[2]))
        self._build_reminders(self.tabs.tab(names[3]))
        self._build_audio(self.tabs.tab(names[4]))
        self._build_about(self.tabs.tab(names[5]))

        footer = ctk.CTkFrame(self, fg_color="transparent")
        footer.grid(row=2, column=0, sticky="ew", padx=22, pady=(12, 16))
        footer.grid_columnconfigure(1, weight=1)

        theme.ghost_button(footer, text=i18n.t("cancel"), command=self.destroy).grid(
            row=0, column=0, sticky="w"
        )
        self.status = ctk.CTkLabel(
            footer,
            text="",
            font=theme.Fonts.small,
            text_color=theme.TEXT_MUTED,
            anchor="w",
        )
        self.status.grid(row=0, column=1, sticky="w", padx=14)
        theme.gold_button(footer, text=i18n.t("save"), command=self._save).grid(
            row=0, column=2, sticky="e"
        )

    def _scroll(self, tab):
        body = ctk.CTkScrollableFrame(
            tab,
            fg_color="transparent",
            scrollbar_button_color=theme.BORDER,
            scrollbar_button_hover_color=theme.TEXT_DIM,
        )
        body.pack(fill="both", expand=True, padx=6, pady=6)
        body.grid_columnconfigure(0, weight=1)
        return body

    # ------------------------------------------------------------------ #
    def _menu(self, parent, values, variable, width: int = 210):
        return ctk.CTkOptionMenu(
            parent,
            values=list(values),
            variable=variable,
            width=width,
            height=34,
            corner_radius=8,
            fg_color=theme.SURFACE_ALT,
            button_color=theme.SURFACE_ALT,
            button_hover_color=theme.SURFACE_HOVER,
            text_color=theme.TEXT,
            font=theme.Fonts.body,
            dropdown_fg_color=theme.SURFACE_ALT,
            dropdown_text_color=theme.TEXT,
        )

    def _prayer_row(self, parent, key: str, row: int) -> None:
        """صف صلاة واحد: مفتاح تفعيل + تنبيه قبلي (دقائق) + إقامة (دقائق)."""
        frame = ctk.CTkFrame(
            parent,
            fg_color=theme.SURFACE_ALT,
            corner_radius=12,
            border_width=1,
            border_color=theme.BORDER_SOFT,
        )
        frame.grid(row=row, column=0, sticky="ew", pady=4)

        switch = theme.switch(frame, i18n.prayer_name(key), True)
        self.notify_switches[key] = switch

        pre_var = ctk.StringVar(value="10")
        iqama_var = ctk.StringVar(value="15")
        self.pre_vars[key] = pre_var
        self.iqama_vars[key] = iqama_var

        pre_label = ctk.CTkLabel(
            frame, text=i18n.t("pre_short"), font=theme.Fonts.small, text_color=theme.TEXT_DIM
        )
        iqama_label = ctk.CTkLabel(
            frame, text=i18n.t("iqama_short"), font=theme.Fonts.small, text_color=theme.TEXT_DIM
        )
        pre_field = theme.entry(frame, pre_var, 64)
        iqama_field = theme.entry(frame, iqama_var, 64)

        if self._rtl:
            switch.grid(row=0, column=4, sticky="e", padx=(10, 14), pady=8)
            iqama_label.grid(row=0, column=3, sticky="e", padx=(6, 0))
            iqama_field.grid(row=0, column=2)
            pre_label.grid(row=0, column=1, sticky="e", padx=(10, 0))
            pre_field.grid(row=0, column=0, padx=(0, 10))
        else:
            switch.grid(row=0, column=0, sticky="w", padx=(14, 10), pady=8)
            pre_label.grid(row=0, column=1, sticky="w", padx=(10, 0))
            pre_field.grid(row=0, column=2)
            iqama_label.grid(row=0, column=3, sticky="w", padx=(10, 0))
            iqama_field.grid(row=0, column=4, padx=(0, 10))

    def _build_location(self, tab) -> None:
        body = self._scroll(tab)
        row = 0
        theme.section_title(body, i18n.t("current_location")).grid(
            row=row, column=0, sticky="w", pady=(8, 4)
        )
        row += 1
        self.current_label = ctk.CTkLabel(
            body, text="", font=theme.Fonts.body, text_color=theme.TEXT_MUTED, anchor="w"
        )
        self.current_label.grid(row=row, column=0, sticky="w", pady=(0, 12))
        row += 1

        detect_row = ctk.CTkFrame(body, fg_color="transparent")
        detect_row.grid(row=row, column=0, sticky="w", pady=(0, 6))
        self.detect_button = theme.secondary_button(
            detect_row, text=i18n.t("auto_detect"), command=self._detect, width=190
        )
        self.detect_button.grid(row=0, column=0, sticky="w")
        self.detect_status = ctk.CTkLabel(
            detect_row,
            text="",
            font=theme.Fonts.small,
            text_color=theme.TEXT_DIM,
            anchor="w",
        )
        self.detect_status.grid(row=0, column=1, sticky="w", padx=12)
        row += 1

        theme.hint(body, i18n.t("location_manual_hint")).grid(
            row=row, column=0, sticky="w", pady=(0, 14)
        )
        row += 1
        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(0, 14))
        row += 1

        form = ctk.CTkFrame(body, fg_color="transparent")
        form.grid(row=row, column=0, sticky="e" if self._rtl else "w")
        form.grid_columnconfigure(1, weight=0)
        row += 1

        self.city_var = ctk.StringVar()
        self.country_var = ctk.StringVar()
        self.lat_var = ctk.StringVar()
        self.lon_var = ctk.StringVar()
        self.tz_var = ctk.StringVar()

        fields = (
            (i18n.t("city"), self.city_var, 260),
            (i18n.t("country"), self.country_var, 200),
            (i18n.t("latitude"), self.lat_var, 160),
            (i18n.t("longitude"), self.lon_var, 160),
            (i18n.t("timezone"), self.tz_var, 220),
        )
        for index, (label, variable, width) in enumerate(fields):
            field = theme.entry(form, variable, width)
            text = ctk.CTkLabel(
                form,
                text=label,
                font=theme.Fonts.body,
                text_color=theme.TEXT_MUTED,
                anchor="e",
                width=110,
            )
            if self._rtl:
                field.grid(row=index, column=0, sticky="w", pady=6)
                text.grid(row=index, column=1, sticky="e", pady=6, padx=(16, 0))
            else:
                text.grid(row=index, column=0, sticky="e", pady=6, padx=(0, 16))
                field.grid(row=index, column=1, sticky="w", pady=6)

        row += 1

    # ------------------------------------------------------------------ #
    def _build_general(self, tab) -> None:
        body = self._scroll(tab)
        row = 0

        theme.section_title(body, i18n.t("language")).grid(
            row=row, column=0, sticky="w", pady=(8, 4)
        )
        row += 1
        self.lang_var = ctk.StringVar()
        self.lang_menu = ctk.CTkOptionMenu(
            body,
            values=list(LANG_LABELS.values()),
            variable=self.lang_var,
            width=180,
            height=34,
            corner_radius=8,
            fg_color=theme.SURFACE_ALT,
            button_color=theme.SURFACE_ALT,
            button_hover_color=theme.SURFACE_HOVER,
            text_color=theme.TEXT,
            font=theme.Fonts.body,
            dropdown_fg_color=theme.SURFACE_ALT,
            dropdown_text_color=theme.TEXT,
        )
        self.lang_menu.grid(row=row, column=0, sticky="w")
        row += 1
        theme.hint(body, i18n.t("language_hint")).grid(
            row=row, column=0, sticky="w", pady=(4, 10)
        )
        row += 1

        theme.section_title(body, i18n.t("appearance")).grid(
            row=row, column=0, sticky="w", pady=(0, 4)
        )
        row += 1
        self._appearance_by_label = {
            i18n.t("appearance_dark"): "dark",
            i18n.t("appearance_light"): "light",
            i18n.t("appearance_auto"): "auto",
        }
        self.appearance_var = ctk.StringVar()
        self._menu(body, list(self._appearance_by_label), self.appearance_var).grid(
            row=row, column=0, sticky="w"
        )
        row += 1
        theme.section_title(body, i18n.t("ui_scale")).grid(
            row=row, column=0, sticky="w", pady=(10, 4)
        )
        row += 1
        self._scale_by_label = {"100%": 1.0, "115%": 1.15, "130%": 1.3}
        self.ui_scale_var = ctk.StringVar()
        self._menu(body, list(self._scale_by_label), self.ui_scale_var, width=120).grid(
            row=row, column=0, sticky="w"
        )
        row += 1
        theme.hint(body, i18n.t("appearance_hint")).grid(
            row=row, column=0, sticky="w", pady=(4, 10)
        )
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(10, 14))
        row += 1
        theme.section_title(body, i18n.t("startup")).grid(
            row=row, column=0, sticky="w", pady=(0, 4)
        )
        row += 1
        theme.hint(body, i18n.t("startup_hint")).grid(
            row=row, column=0, sticky="w", pady=(0, 10)
        )
        row += 1

        self.autostart_switch = theme.switch(body, i18n.t("autostart"), True)
        self.autostart_switch.grid(row=row, column=0, sticky="w", pady=(0, 8))
        row += 1
        self.minimized_switch = theme.switch(body, i18n.t("start_minimized"), True)
        self.minimized_switch.grid(row=row, column=0, sticky="w", pady=(0, 8))
        row += 1
        self.auto_update_switch = theme.switch(body, i18n.t("auto_update"), True)
        self.auto_update_switch.grid(row=row, column=0, sticky="w", pady=(0, 8))
        row += 1

        self.startup_status = ctk.CTkLabel(
            body,
            text="",
            font=theme.Fonts.small,
            text_color=theme.TEXT_DIM,
            anchor="w",
        )
        self.startup_status.grid(row=row, column=0, sticky="w", pady=(2, 0))

    def _refresh_startup_status(self) -> None:
        registered = autostart.is_enabled()
        self.startup_status.configure(
            text=i18n.t("startup_registered" if registered else "startup_missing"),
            text_color=theme.SUCCESS if registered else theme.TEXT_DIM,
        )

    # ------------------------------------------------------------------ #
    def _build_times(self, tab) -> None:
        body = self._scroll(tab)
        row = 0
        theme.section_title(body, i18n.t("method")).grid(
            row=row, column=0, sticky="w", pady=(8, 4)
        )
        row += 1
        ctk.CTkLabel(
            body,
            text=i18n.t("method_egyptian"),
            font=theme.Fonts.body_bold,
            text_color=theme.GOLD,
            anchor="w",
        ).grid(row=row, column=0, sticky="w", pady=(0, 2))
        row += 1
        theme.hint(body, i18n.t("method_hint")).grid(row=row, column=0, sticky="w", pady=(0, 16))
        row += 1
        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(0, 14))
        row += 1

        theme.section_title(body, i18n.t("offsets")).grid(
            row=row, column=0, sticky="w", pady=(0, 4)
        )
        row += 1
        theme.hint(body, i18n.t("offsets_hint")).grid(row=row, column=0, sticky="w", pady=(0, 12))
        row += 1

        form = ctk.CTkFrame(body, fg_color="transparent")
        form.grid(row=row, column=0, sticky="e" if self._rtl else "w")
        row += 1
        self.offset_vars: dict[str, ctk.StringVar] = {}
        for index, key in enumerate(("fajr", "sunrise", "dhuhr", "asr", "maghrib", "isha")):
            unit = ctk.CTkLabel(
                form,
                text=i18n.t("minutes"),
                font=theme.Fonts.small,
                text_color=theme.TEXT_DIM,
                anchor="w",
                width=50,
            )
            variable = ctk.StringVar(value="0")
            self.offset_vars[key] = variable
            field = theme.entry(form, variable, 80)
            name = ctk.CTkLabel(
                form,
                text=i18n.prayer_name(key),
                font=theme.Fonts.body,
                text_color=theme.TEXT_MUTED,
                anchor="e",
                width=90,
            )
            if self._rtl:
                unit.grid(row=index, column=0, sticky="w", padx=(0, 8), pady=5)
                field.grid(row=index, column=1, sticky="w", pady=5)
                name.grid(row=index, column=2, sticky="e", padx=(12, 0), pady=5)
            else:
                name.grid(row=index, column=0, sticky="w", padx=(0, 12), pady=5)
                field.grid(row=index, column=1, sticky="w", pady=5)
                unit.grid(row=index, column=2, sticky="w", padx=(8, 0), pady=5)

        row += 1
        theme.secondary_button(
            body, text=i18n.t("reset"), command=self._reset_offsets, width=100
        ).grid(row=row, column=0, sticky="w", pady=(14, 0))

    def _reset_offsets(self) -> None:
        for variable in self.offset_vars.values():
            variable.set("0")

    # ------------------------------------------------------------------ #
    def _build_reminders(self, tab) -> None:
        body = self._scroll(tab)
        row = 0
        theme.section_title(body, i18n.t("tab_reminders")).grid(
            row=row, column=0, sticky="w", pady=(8, 10)
        )
        row += 1

        self.enabled_switch = theme.switch(body, i18n.t("enabled"), True)
        self.enabled_switch.grid(row=row, column=0, sticky="w", pady=(0, 10))
        row += 1

        self.pre_var = ctk.StringVar(value="10")
        self._number_row(body, i18n.t("pre_minutes"), self.pre_var, row)
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(12, 12))
        row += 1
        theme.section_title(body, i18n.t("per_prayer")).grid(
            row=row, column=0, sticky="w", pady=(0, 2)
        )
        row += 1
        theme.hint(body, i18n.t("per_prayer_hint")).grid(
            row=row, column=0, sticky="w", pady=(0, 8)
        )
        row += 1
        self.notify_switches: dict[str, ctk.CTkSwitch] = {}
        self.pre_vars: dict[str, ctk.StringVar] = {}
        self.iqama_vars: dict[str, ctk.StringVar] = {}
        for key in OBLIGATORY_KEYS:
            self._prayer_row(body, key, row)
            row += 1

        theme.section_title(body, i18n.t("jumuah_name")).grid(
            row=row, column=0, sticky="w", pady=(10, 2)
        )
        row += 1
        self.jumuah_pre_var = ctk.StringVar(value="")
        self._number_row(body, i18n.t("jumuah_pre"), self.jumuah_pre_var, row)
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(12, 12))
        row += 1
        self.missed1_var = ctk.StringVar(value="15")
        self._number_row(body, i18n.t("missed_first"), self.missed1_var, row)
        row += 1
        self.missed2_var = ctk.StringVar(value="30")
        self._number_row(body, i18n.t("missed_second"), self.missed2_var, row)
        row += 1
        self.snooze_var = ctk.StringVar(value="10")
        self._number_row(body, i18n.t("snooze_minutes"), self.snooze_var, row)
        row += 1
        self.catchup_var = ctk.StringVar(value="120")
        self._number_row(body, i18n.t("catchup_minutes"), self.catchup_var, row)
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(12, 12))
        row += 1
        self.salawat_switch = theme.switch(body, i18n.t("salawat"), True)
        self.salawat_switch.grid(row=row, column=0, sticky="w", pady=(0, 10))
        row += 1
        self.salawat_interval_var = ctk.StringVar(value="30")
        self._number_row(body, i18n.t("salawat_interval"), self.salawat_interval_var, row)
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(12, 12))
        row += 1
        theme.section_title(body, i18n.t("volume")).grid(
            row=row, column=0, sticky="w", pady=(0, 6)
        )
        row += 1
        self.volume_slider = self._slider(body, self._on_volume)
        self.volume_slider.grid(row=row, column=0, sticky="ew", pady=(0, 2))
        row += 1
        self.volume_label = ctk.CTkLabel(
            body, text="80%", font=theme.Fonts.small, text_color=theme.TEXT_DIM, anchor="w"
        )
        self.volume_label.grid(row=row, column=0, sticky="w", pady=(0, 12))
        row += 1

        theme.section_title(body, i18n.t("fullscreen_volume")).grid(
            row=row, column=0, sticky="w", pady=(0, 6)
        )
        row += 1
        self.fullscreen_slider = self._slider(body, self._on_fullscreen_volume)
        self.fullscreen_slider.grid(row=row, column=0, sticky="ew", pady=(0, 2))
        row += 1
        self.fullscreen_label = ctk.CTkLabel(
            body, text="30%", font=theme.Fonts.small, text_color=theme.TEXT_DIM, anchor="w"
        )
        self.fullscreen_label.grid(row=row, column=0, sticky="w", pady=(0, 10))
        row += 1
        self.duck_switch = theme.switch(body, i18n.t("fullscreen_volume"), True)
        self.duck_switch.grid(row=row, column=0, sticky="w", pady=(0, 12))
        row += 1

    def _number_row(self, parent, label: str, variable: ctk.StringVar, row: int) -> None:
        frame = ctk.CTkFrame(parent, fg_color="transparent")
        frame.grid(row=row, column=0, sticky="ew", pady=4)
        unit = ctk.CTkLabel(
            frame,
            text=i18n.t("minutes"),
            font=theme.Fonts.small,
            text_color=theme.TEXT_DIM,
            anchor="w",
            width=50,
        )
        field = theme.entry(frame, variable, 80)
        text = ctk.CTkLabel(
            frame,
            text=label,
            font=theme.Fonts.body,
            text_color=theme.TEXT_MUTED,
            anchor="e",
        )
        if self._rtl:
            frame.grid_columnconfigure(2, weight=1)
            unit.grid(row=0, column=0, sticky="w", padx=(0, 8))
            field.grid(row=0, column=1, sticky="w")
            text.grid(row=0, column=2, sticky="e", padx=(12, 0))
        else:
            frame.grid_columnconfigure(0, weight=1)
            text.grid(row=0, column=0, sticky="w")
            field.grid(row=0, column=1, sticky="w")
            unit.grid(row=0, column=2, sticky="w", padx=(8, 0))

    def _slider(self, parent, command):
        slider = ctk.CTkSlider(
            parent,
            from_=0,
            to=100,
            number_of_steps=20,
            command=command,
            progress_color=theme.GOLD,
            button_color=theme.GOLD,
            button_hover_color=theme.GOLD_HOVER,
            fg_color=theme.BORDER,
            height=16,
        )
        return slider

    def _on_volume(self, value) -> None:
        self.volume_label.configure(
            text=i18n.localize_digits(f"{int(float(value))}%")
        )

    def _on_fullscreen_volume(self, value) -> None:
        self.fullscreen_label.configure(
            text=i18n.localize_digits(f"{int(float(value))}%")
        )

    # ------------------------------------------------------------------ #
    def _build_audio(self, tab) -> None:
        body = self._scroll(tab)
        row = 0
        theme.section_title(body, i18n.t("tab_audio")).grid(
            row=row, column=0, sticky="w", pady=(8, 4)
        )
        row += 1
        theme.hint(body, i18n.t("audio_hint")).grid(row=row, column=0, sticky="w", pady=(0, 14))
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(0, 14))
        row += 1
        theme.section_title(body, i18n.t("stop_hotkey")).grid(
            row=row, column=0, sticky="w", pady=(0, 4)
        )
        row += 1
        hotkey_row = ctk.CTkFrame(body, fg_color="transparent")
        hotkey_row.grid(row=row, column=0, sticky="w", pady=(0, 6))
        self.hotkey_var = ctk.StringVar(value="Ctrl+H")
        theme.entry(hotkey_row, self.hotkey_var, 180).grid(
            row=0, column=0, sticky="w"
        )
        theme.hint(body, i18n.t("stop_hotkey_hint")).grid(
            row=row + 1, column=0, sticky="w", pady=(0, 14)
        )
        row += 2

        self.audio_labels: dict[str, ctk.CTkLabel] = {}
        for kind, label in (
            ("adhan", i18n.t("adhan_file")),
            ("fajr", i18n.t("fajr_file")),
            ("dua", i18n.t("dua_file")),
        ):
            frame = ctk.CTkFrame(
                body,
                fg_color=theme.SURFACE_ALT,
                corner_radius=12,
                border_width=1,
                border_color=theme.BORDER_SOFT,
            )
            frame.grid(row=row, column=0, sticky="ew", pady=6)
            value_label = ctk.CTkLabel(
                frame,
                text="—",
                font=theme.Fonts.small,
                text_color=theme.TEXT_MUTED,
                anchor="w",
            )
            self.audio_labels[kind] = value_label
            clear = theme.ghost_button(
                frame,
                text=i18n.t("clear"),
                command=lambda k=kind: self._clear_audio(k),
                width=80,
                height=30,
            )
            browse = theme.secondary_button(
                frame,
                text=i18n.t("browse"),
                command=lambda k=kind: self._choose_audio(k),
                width=90,
                height=30,
            )
            title = ctk.CTkLabel(
                frame,
                text=label,
                font=theme.Fonts.body_bold,
                text_color=theme.TEXT,
                anchor="e",
                width=130,
            )
            if self._rtl:
                frame.grid_columnconfigure(2, weight=1)
                clear.grid(row=0, column=0, sticky="w", padx=(12, 6))
                browse.grid(row=0, column=1, sticky="w")
                value_label.grid(row=0, column=2, sticky="w", pady=12, padx=(10, 10))
                title.grid(row=0, column=3, sticky="e", padx=(10, 14), pady=12)
            else:
                frame.grid_columnconfigure(1, weight=1)
                title.grid(row=0, column=0, sticky="w", padx=(14, 10), pady=12)
                value_label.grid(row=0, column=1, sticky="w", pady=12, padx=(0, 10))
                browse.grid(row=0, column=2, sticky="e", padx=(0, 6))
                clear.grid(row=0, column=3, sticky="e", padx=(0, 12))
            row += 1

        buttons = ctk.CTkFrame(body, fg_color="transparent")
        buttons.grid(row=row, column=0, sticky="w", pady=(12, 8))
        row += 1
        theme.secondary_button(
            buttons, text=i18n.t("test"), command=lambda: self._test("adhan"), width=100
        ).grid(row=0, column=0, padx=(0, 8))
        theme.secondary_button(
            buttons, text=i18n.t("test") + " " + i18n.prayer_name("fajr"),
            command=lambda: self._test("fajr"), width=130
        ).grid(row=0, column=1, padx=(0, 8))
        theme.secondary_button(
            buttons, text=i18n.t("default_alert"), command=self._test_alert, width=130
        ).grid(row=0, column=2, padx=(0, 8))
        theme.ghost_button(
            buttons, text=i18n.t("stop"), command=self.main.audio.stop, width=90
        ).grid(row=0, column=3)

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(8, 14))
        row += 1
        theme.secondary_button(
            body, text=i18n.t("open_audio_folder"), command=self._open_audio_folder, width=180
        ).grid(row=row, column=0, sticky="w")
        row += 1
        ctk.CTkLabel(
            body,
            text=audio.status_text(),
            font=theme.Fonts.tiny,
            text_color=theme.TEXT_DIM,
            anchor="w",
        ).grid(row=row, column=0, sticky="w", pady=(10, 0))

    def _choose_audio(self, kind: str) -> None:
        path = filedialog.askopenfilename(
            title=i18n.t("browse"),
            filetypes=[("Audio", "*.mp3 *.wav *.ogg *.flac *.m4a"), ("All files", "*.*")],
        )
        if not path:
            return
        source = Path(path)
        if source.suffix.lower() not in audio.SUPPORTED:
            self._set_status(i18n.t("audio_hint"), error=True)
            return
        names = {"adhan": "adhan", "fajr": "adhan_fajr", "dua": "dua"}
        destination = user_audio_dir() / f"{names[kind]}{source.suffix.lower()}"
        try:
            destination.parent.mkdir(parents=True, exist_ok=True)
            if source.resolve() != destination.resolve():
                shutil.copy2(source, destination)
        except OSError as error:
            self._set_status(str(error), error=True)
            return
        setattr(self.draft.audio, f"{kind}_file", "")
        self._refresh_audio_labels()
        self._set_status(i18n.t("saved"))

    def _clear_audio(self, kind: str) -> None:
        setattr(self.draft.audio, f"{kind}_file", "")
        names = {"adhan": "adhan", "fajr": "adhan_fajr", "dua": "dua"}
        for suffix in audio.SUPPORTED:
            target = user_audio_dir() / f"{names[kind]}{suffix}"
            if target.is_file():
                try:
                    target.unlink()
                except OSError:
                    pass
        self._refresh_audio_labels()

    def _refresh_audio_labels(self) -> None:
        for kind, label in self.audio_labels.items():
            if kind == "adhan":
                path = audio.adhan_path(self.draft)
            elif kind == "fajr":
                path = audio.fajr_path(self.draft)
            else:
                path = audio.dua_path(self.draft)
            label.configure(text=path.name if path else "—")

    def _test(self, kind: str) -> None:
        if kind == "adhan":
            path = audio.adhan_path(self.draft)
        elif kind == "fajr":
            path = audio.fajr_path(self.draft)
        else:
            path = audio.dua_path(self.draft)
        if path is None:
            self.main.audio.play_alert()
        else:
            self.main.audio.set_volume(int(self.volume_slider.get()))
            self.main.audio.play([path])
        self._set_status(i18n.t("test_played"))

    def _test_alert(self) -> None:
        self.main.audio.play_alert(int(self.volume_slider.get()))
        self._set_status(i18n.t("test_played"))

    def _open_audio_folder(self) -> None:
        try:
            user_audio_dir().mkdir(parents=True, exist_ok=True)
            os.startfile(str(user_audio_dir()))
        except Exception as error:
            self._set_status(str(error), error=True)

    # ------------------------------------------------------------------ #
    def _build_about(self, tab) -> None:
        body = self._scroll(tab)
        row = 0
        logo_path = assets_dir() / "img" / "emblem.png"
        if logo_path.is_file():
            try:
                image = Image.open(logo_path)
                self._logo_image = ctk.CTkImage(light_image=image, dark_image=image, size=(96, 96))
                ctk.CTkLabel(body, text="", image=self._logo_image).grid(
                    row=row, column=0, pady=(8, 4)
                )
                row += 1
            except Exception:
                pass

        ctk.CTkLabel(
            body,
            text=i18n.t("app_name"),
            font=theme.Fonts.title,
            text_color=theme.TEXT,
        ).grid(row=row, column=0, pady=(2, 0))
        row += 1
        ctk.CTkLabel(
            body,
            text=f"{i18n.t('version')} {APP_VERSION}",
            font=theme.Fonts.small,
            text_color=theme.GOLD,
        ).grid(row=row, column=0, pady=(0, 2))
        row += 1
        created_label = ctk.CTkLabel(
            body,
            text="Created by FZA3HA",
            font=theme.Fonts.body_bold,
            text_color=theme.TEXT,
        )
        created_label.grid(row=row, column=0, pady=(0, 0))
        created_label.bind(
            "<Button-1>", lambda _e: self._open_url("https://fza3ha.github.io/")
        )
        created_label.configure(cursor="hand2")
        row += 1
        ctk.CTkLabel(
            body,
            text="FZA3HA — Software Engineer",
            font=theme.Fonts.small,
            text_color=theme.TEXT_DIM,
        ).grid(row=row, column=0, pady=(0, 4))
        row += 1
        links = ctk.CTkFrame(body, fg_color="transparent")
        links.grid(row=row, column=0, pady=(0, 2))
        theme.ghost_button(
            links,
            text=i18n.t("portfolio"),
            command=lambda: self._open_url("https://fza3ha.github.io/"),
            width=130,
            height=32,
        ).grid(row=0, column=0, padx=(0, 6))
        theme.ghost_button(
            links,
            text=i18n.t("github"),
            command=lambda: self._open_url("https://github.com/FZA3HA"),
            width=110,
            height=32,
        ).grid(row=0, column=1)
        row += 1
        ctk.CTkLabel(
            body,
            text="WhatsApp: @fza_3_haa",
            font=theme.Fonts.tiny,
            text_color=theme.TEXT_DIM,
        ).grid(row=row, column=0, pady=(0, 8))
        row += 1

        wrap = int(540 * self._ui_scale())
        ctk.CTkLabel(
            body,
            text=i18n.t("about_text"),
            font=theme.Fonts.body,
            text_color=theme.TEXT_MUTED,
            justify="center",
            wraplength=wrap,
        ).grid(row=row, column=0, pady=(0, 10))
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(0, 10))
        row += 1
        theme.section_title(body, i18n.t("contact")).grid(
            row=row, column=0, pady=(0, 2)
        )
        row += 1
        theme.link_button(body, CONTACT_EMAIL, self._open_email, width=300).grid(
            row=row, column=0, pady=(0, 2)
        )
        row += 1
        theme.hint(body, i18n.t("contact_hint")).grid(
            row=row, column=0, pady=(0, 8)
        )
        row += 1

        config_file = resolve_config_path()
        ctk.CTkLabel(
            body,
            text=f"{i18n.t('data_folder')}: {config_file.parent}",
            font=theme.Fonts.tiny,
            text_color=theme.TEXT_DIM,
            wraplength=wrap,
        ).grid(row=row, column=0, pady=(0, 6))
        row += 1
        theme.secondary_button(
            body, text=i18n.t("config_folder"), command=self._open_config_folder, width=190
        ).grid(row=row, column=0, pady=(0, 6))
        row += 1

        theme.divider(body).grid(row=row, column=0, sticky="ew", pady=(8, 10))
        row += 1
        theme.section_title(body, i18n.t("feedback_title")).grid(
            row=row, column=0, sticky="w", pady=(0, 2)
        )
        row += 1
        theme.hint(body, i18n.t("feedback_hint")).grid(
            row=row, column=0, sticky="w", pady=(0, 6)
        )
        row += 1
        self.feedback_box = ctk.CTkTextbox(
            body,
            height=86,
            corner_radius=12,
            fg_color=theme.SURFACE_ALT,
            border_width=1,
            border_color=theme.BORDER,
            text_color=theme.TEXT,
            font=theme.Fonts.body,
        )
        self.feedback_box.grid(row=row, column=0, sticky="ew", pady=(0, 8))
        row += 1
        theme.gold_button(
            body, text=i18n.t("feedback_send"), command=self._send_feedback, width=170
        ).grid(row=row, column=0, sticky="w", pady=(0, 6))

    def _send_feedback(self) -> None:
        text = self.feedback_box.get("1.0", "end").strip()
        if not text:
            self._set_status(i18n.t("feedback_empty"), error=True)
            return
        # نسخة محلية دائماً (حتى بلا إنترنت)، ثم فتح Gmail برسالة مملوءة.
        try:
            folder = app_data_dir()
            folder.mkdir(parents=True, exist_ok=True)
            record = {
                "at": datetime.now().isoformat(timespec="seconds"),
                "version": APP_VERSION,
                "text": text,
            }
            with (folder / "feedback.jsonl").open("a", encoding="utf-8") as handle:
                handle.write(json.dumps(record, ensure_ascii=False) + "\n")
        except Exception:
            pass
        subject = quote("Salaty feedback")
        body_text = quote(f"{text}\n\n— Salaty {APP_VERSION}")
        gmail = (
            "https://mail.google.com/mail/?view=cm&fs=1"
            f"&to={CONTACT_EMAIL}&su={subject}&body={body_text}"
        )
        try:
            if not webbrowser.open(gmail):
                webbrowser.open(f"mailto:{CONTACT_EMAIL}?subject={subject}&body={body_text}")
        except Exception:
            try:
                webbrowser.open(f"mailto:{CONTACT_EMAIL}?subject={subject}&body={body_text}")
            except Exception as error:
                self._set_status(str(error), error=True)
                return
        self.feedback_box.delete("1.0", "end")
        self._set_status(i18n.t("feedback_saved"))

    def _open_url(self, url: str) -> None:
        try:
            webbrowser.open(url)
        except Exception as error:
            self._set_status(str(error), error=True)

    def _open_email(self) -> None:
        address = CONTACT_EMAIL
        gmail = (
            "https://mail.google.com/mail/?view=cm&fs=1"
            f"&to={address}&su=Salaty"
        )
        try:
            if not webbrowser.open(gmail):
                webbrowser.open(f"mailto:{address}")
        except Exception:
            try:
                webbrowser.open(f"mailto:{address}")
            except Exception as error:
                self._set_status(str(error), error=True)

    def _open_config_folder(self) -> None:
        try:
            folder = resolve_config_path().parent
            folder.mkdir(parents=True, exist_ok=True)
            os.startfile(str(folder))
        except Exception as error:
            self._set_status(str(error), error=True)

    # ------------------------------------------------------------------ #
    def _load_values(self) -> None:
        location = self.draft.location
        self.current_label.configure(text=location.label() or i18n.t("location_unknown"))
        self.city_var.set(location.city)
        self.country_var.set(location.country)
        self.lat_var.set(f"{location.latitude:.5f}")
        self.lon_var.set(f"{location.longitude:.5f}")
        self.tz_var.set(location.timezone)
        self.lang_var.set(LANG_LABELS.get(self.draft.ui.language, LANG_LABELS["ar"]))
        appearance_label = next(
            (
                label
                for label, value in self._appearance_by_label.items()
                if value == self.draft.ui.appearance
            ),
            i18n.t("appearance_auto"),
        )
        self.appearance_var.set(appearance_label)
        scale_label = min(
            self._scale_by_label,
            key=lambda label: abs(self._scale_by_label[label] - self.draft.ui.ui_scale),
        )
        self.ui_scale_var.set(scale_label)

        for key, variable in self.offset_vars.items():
            variable.set(str(self.draft.times.for_key(key)))

        reminders = self.draft.reminders
        if reminders.enabled:
            self.enabled_switch.select()
        else:
            self.enabled_switch.deselect()
        self.pre_var.set(str(reminders.pre_minutes))
        for key, variable in self.iqama_vars.items():
            variable.set(str(reminders.iqama_for(key)))
        for key, variable in self.pre_vars.items():
            variable.set(str(reminders.pre_for(key)))
        self.jumuah_pre_var.set(
            "" if reminders.pre_jumuah < 0 else str(reminders.pre_jumuah)
        )
        for key, switch in self.notify_switches.items():
            if reminders.notify_for(key):
                switch.select()
            else:
                switch.deselect()
        self.missed1_var.set(str(reminders.missed_first_minutes))
        self.missed2_var.set(str(reminders.missed_second_minutes))
        self.snooze_var.set(str(reminders.snooze_minutes))
        self.catchup_var.set(str(reminders.catchup_minutes))
        if reminders.salawat_enabled:
            self.salawat_switch.select()
        else:
            self.salawat_switch.deselect()
        self.salawat_interval_var.set(str(reminders.salawat_interval_minutes))

        self.volume_slider.set(self.draft.audio.volume)
        self.volume_label.configure(
            text=i18n.localize_digits(f"{self.draft.audio.volume}%")
        )
        self.fullscreen_slider.set(self.draft.audio.fullscreen_volume)
        self.fullscreen_label.configure(
            text=i18n.localize_digits(f"{self.draft.audio.fullscreen_volume}%")
        )
        self.hotkey_var.set(self.draft.audio.stop_hotkey or "Ctrl+H")
        if self.draft.audio.duck_in_fullscreen:
            self.duck_switch.select()
        else:
            self.duck_switch.deselect()

        if self.draft.ui.autostart:
            self.autostart_switch.select()
        else:
            self.autostart_switch.deselect()
        if self.draft.ui.start_minimized:
            self.minimized_switch.select()
        else:
            self.minimized_switch.deselect()
        if self.draft.ui.auto_update:
            self.auto_update_switch.select()
        else:
            self.auto_update_switch.deselect()
        self._refresh_startup_status()

        self._refresh_audio_labels()

    # ------------------------------------------------------------------ #
    def _detect(self) -> None:
        if self._detecting:
            return
        self._detecting = True
        self.detect_button.configure(state="disabled", text=i18n.t("detecting"))
        self.detect_status.configure(text="", text_color=theme.TEXT_DIM)

        def worker() -> None:
            result = geolocation.detect()
            self.after(0, lambda: self._detected(result))

        threading.Thread(target=worker, daemon=True).start()

    def _detected(self, result) -> None:
        self._detecting = False
        self.detect_button.configure(state="normal", text=i18n.t("auto_detect"))
        if result is None:
            self.detect_status.configure(text=i18n.t("detect_failed"), text_color=theme.DANGER)
            return
        geolocation.apply(self.draft, result)
        self.city_var.set(result.city)
        self.country_var.set(result.country)
        self.lat_var.set(f"{result.latitude:.5f}")
        self.lon_var.set(f"{result.longitude:.5f}")
        self.tz_var.set(result.timezone)
        self.current_label.configure(
            text=f"{result.city} — {result.country}  ·  {result.timezone}"
        )
        self.detect_status.configure(text=i18n.t("detect_ok"), text_color=theme.SUCCESS)

    # ------------------------------------------------------------------ #
    def _number(self, variable: ctk.StringVar, default: int, low: int, high: int) -> int:
        try:
            value = int(float(variable.get().strip()))
        except (TypeError, ValueError):
            return default
        return max(low, min(high, value))

    def _save(self) -> None:
        draft = self.draft
        try:
            latitude = float(self.lat_var.get().strip())
            longitude = float(self.lon_var.get().strip())
        except ValueError:
            self._set_status(i18n.t("latitude") + " / " + i18n.t("longitude"), error=True)
            return
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            self._set_status(i18n.t("error"), error=True)
            return
        zone = self.tz_var.get().strip()
        try:
            ZoneInfo(zone)
        except Exception:
            self._set_status(i18n.t("timezone"), error=True)
            return

        draft.location.latitude = latitude
        draft.location.longitude = longitude
        draft.location.timezone = zone
        draft.location.city = self.city_var.get().strip()
        draft.location.country = self.country_var.get().strip()

        for key, variable in self.offset_vars.items():
            setattr(draft.times, f"offset_{key}", self._number(variable, 0, -30, 30))

        reminders = draft.reminders
        reminders.enabled = bool(self.enabled_switch.get())
        reminders.pre_minutes = self._number(self.pre_var, 10, 0, 60)
        for key, variable in self.iqama_vars.items():
            setattr(reminders, f"iqama_{key}", self._number(variable, 15, 0, 90))
        for key, variable in self.pre_vars.items():
            setattr(
                reminders,
                f"pre_{key}",
                self._number(variable, reminders.pre_minutes, 0, 60),
            )
        jumuah_text = self.jumuah_pre_var.get().strip()
        reminders.pre_jumuah = (
            -1 if not jumuah_text else self._number(self.jumuah_pre_var, 60, 0, 240)
        )
        for key, switch in self.notify_switches.items():
            setattr(reminders, f"notify_{key}", bool(switch.get()))
        reminders.missed_first_minutes = self._number(self.missed1_var, 15, 1, 180)
        reminders.missed_second_minutes = self._number(self.missed2_var, 30, 2, 360)
        reminders.snooze_minutes = self._number(self.snooze_var, 10, 1, 120)
        reminders.catchup_minutes = self._number(self.catchup_var, 120, 5, 720)
        reminders.salawat_enabled = bool(self.salawat_switch.get())
        reminders.salawat_interval_minutes = self._number(
            self.salawat_interval_var, 30, 5, 240
        )

        draft.audio.volume = int(float(self.volume_slider.get()))
        draft.audio.fullscreen_volume = int(float(self.fullscreen_slider.get()))
        draft.audio.duck_in_fullscreen = bool(self.duck_switch.get())
        hotkey = normalize_hotkey(self.hotkey_var.get().strip())
        if not hotkey:
            self._set_status(i18n.t("hotkey_invalid"), error=True)
            return
        draft.audio.stop_hotkey = hotkey

        language = "en" if self.lang_var.get() == LANG_LABELS["en"] else "ar"
        language_changed = language != draft.ui.language
        draft.ui.language = language
        appearance = self._appearance_by_label.get(self.appearance_var.get(), "auto")
        ui_scale = float(self._scale_by_label.get(self.ui_scale_var.get(), 1.0))
        appearance_changed = appearance != draft.ui.appearance or abs(
            ui_scale - float(draft.ui.ui_scale)
        ) > 0.001
        draft.ui.appearance = appearance
        draft.ui.ui_scale = ui_scale
        draft.ui.autostart = bool(self.autostart_switch.get())
        draft.ui.start_minimized = bool(self.minimized_switch.get())
        draft.ui.auto_update = bool(self.auto_update_switch.get())
        draft.state = self.config.state
        draft.sanitize()

        if not save_config(draft, self.main.config_path):
            self._set_status(i18n.t("save_failed"), error=True)
            return

        self.config.location = draft.location
        self.config.times = draft.times
        self.config.reminders = draft.reminders
        self.config.audio = draft.audio
        self.config.ui = draft.ui
        if not autostart.apply(draft.ui.autostart):
            self._refresh_startup_status()
            self._set_status(i18n.t("startup_failed"), error=True)
            return
        self._refresh_startup_status()
        self.main.apply_settings()

        if language_changed or appearance_changed:
            self._set_status(i18n.t("restart_needed"), error=False)
            from tkinter import messagebox

            messagebox.showinfo(i18n.t("settings"), i18n.t("restart_needed"), parent=self)
        else:
            self._set_status(i18n.t("saved"))
        self.after(900, self.destroy)

    def _set_status(self, text: str, error: bool = False) -> None:
        if self._status_job is not None:
            try:
                self.after_cancel(self._status_job)
            except Exception:
                pass
            self._status_job = None
        self.status.configure(text=text, text_color=theme.DANGER if error else theme.SUCCESS)
