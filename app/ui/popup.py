"""نافذة تذكير منبثقة فوق كل البرامج."""

from __future__ import annotations

import customtkinter as ctk

from .. import glass, i18n
from ..fullscreen import work_area
from ..reminders import ReminderEvent
from . import theme

WIDTH = 400


class ReminderPopup(ctk.CTkToplevel):
    def __init__(self, master, on_hide=None) -> None:
        super().__init__(master)
        self.withdraw()
        self.overrideredirect(True)
        self.attributes("-topmost", True)
        try:
            self.attributes("-toolwindow", True)
        except Exception:
            pass
        try:
            self.attributes("-alpha", 0.94)
        except Exception:
            pass
        self.configure(fg_color=theme.BORDER)
        self._event: ReminderEvent | None = None
        self._on_prayed = None
        self._on_snooze = None
        self._on_hide = on_hide
        self._snooze_minutes = 10
        self._hide_job = None
        self._visible = False
        self._build()

    # ------------------------------------------------------------------ #
    def _build(self) -> None:
        self.inner = ctk.CTkFrame(self, fg_color=theme.SURFACE, corner_radius=16)
        self.inner.pack(fill="both", expand=True, padx=1, pady=1)
        self.inner.grid_columnconfigure(0, weight=1)

        top = ctk.CTkFrame(self.inner, fg_color="transparent")
        top.grid(row=0, column=0, sticky="ew", padx=20, pady=(16, 0))
        top.grid_columnconfigure(0, weight=1)

        self.kind_pill = ctk.CTkFrame(
            top,
            fg_color=theme.GOLD_DIM,
            corner_radius=10,
            border_width=1,
            border_color=theme.GOLD_LINE,
        )
        self.kind_pill.grid(row=0, column=0, sticky="e")
        self.kind_label = ctk.CTkLabel(
            self.kind_pill,
            text="",
            font=theme.Fonts.small_bold,
            text_color=theme.GOLD,
        )
        self.kind_label.pack(padx=10, pady=3)

        self.close_button = ctk.CTkButton(
            top,
            text="×",
            width=28,
            height=28,
            corner_radius=14,
            fg_color="transparent",
            hover_color=theme.SURFACE_ALT,
            text_color=theme.TEXT_MUTED,
            font=theme.Fonts.body_bold,
            command=self.hide,
        )
        self.close_button.grid(row=0, column=1, sticky="e", padx=(8, 0))

        self.title_label = ctk.CTkLabel(
            self.inner,
            text="",
            font=theme.Fonts.subtitle,
            text_color=theme.TEXT,
            anchor="e",
            justify="right",
            wraplength=WIDTH - 40,
        )
        self.title_label.grid(row=1, column=0, sticky="ew", padx=20, pady=(12, 4))

        self.body_label = ctk.CTkLabel(
            self.inner,
            text="",
            font=theme.Fonts.body,
            text_color=theme.TEXT_MUTED,
            anchor="e",
            justify="right",
            wraplength=WIDTH - 40,
        )
        self.body_label.grid(row=2, column=0, sticky="ew", padx=20, pady=(0, 16))

        self.buttons = ctk.CTkFrame(self.inner, fg_color="transparent")
        self.buttons.grid(row=3, column=0, sticky="ew", padx=20, pady=(0, 18))
        self.buttons.grid_columnconfigure(0, weight=1)

        self.primary = theme.gold_button(
            self.buttons, text=i18n.t("prayed"), command=self._prayed, width=116
        )
        self.secondary = theme.secondary_button(
            self.buttons, text=i18n.t("snooze", minutes=10), command=self._snooze, width=170
        )
        self.ok = theme.secondary_button(
            self.buttons, text=i18n.t("ok"), command=self.hide, width=96
        )

    # ------------------------------------------------------------------ #
    def show_event(
        self, event: ReminderEvent, on_prayed, on_snooze, snooze_minutes: int
    ) -> None:
        self._event = event
        self._on_prayed = on_prayed
        self._on_snooze = on_snooze
        self._snooze_minutes = snooze_minutes

        rtl = i18n.is_rtl()
        anchor = "e" if rtl else "w"
        self.kind_pill.grid_configure(sticky="e" if rtl else "w")
        self.kind_label.configure(text=event.clock or i18n.t("app_name"))
        self.title_label.configure(
            text=event.title, anchor=anchor, justify="right" if rtl else "left"
        )
        self.body_label.configure(
            text=event.body, anchor=anchor, justify="right" if rtl else "left"
        )

        for widget in (self.primary, self.secondary, self.ok):
            widget.grid_forget()

        if event.actions:
            self.secondary.configure(text=i18n.t("snooze", minutes=snooze_minutes))
            self.primary.grid(row=0, column=2, sticky="e", padx=(8, 0))
            self.secondary.grid(row=0, column=1, sticky="e")
        else:
            self.ok.grid(row=0, column=2, sticky="e")

        self.deiconify()
        self._place()
        try:
            glass.apply(self)
        except Exception:
            pass
        self.lift()
        self.attributes("-topmost", True)
        self._visible = True

        if self._hide_job is not None:
            self.after_cancel(self._hide_job)
            self._hide_job = None
        if not event.actions:
            # كل النوافذ المعلوماتية تختفي بعد 5 ثوانٍ — عدا تذكير الصلاة (بأزرار) فيظل حتى الإغلاق.
            delay = 15000 if event.kind == "salawat" else 5000
            self._hide_job = self.after(delay, self.hide)

    def is_visible(self) -> bool:
        return self._visible

    def current_actions(self) -> bool:
        return bool(self._event and self._event.actions)

    def _place(self) -> None:
        self.update_idletasks()
        try:
            scale = max(0.5, float(ctk.ScalingTracker.get_window_scaling(self)))
        except Exception:
            scale = 1.0
        work_x, work_y, work_w, work_h = work_area()
        logical_width = max(260, min(WIDTH, int((work_w - 32) / scale)))
        width = max(1, round(logical_width * scale))
        wrap = max(200, width - 40)
        self.title_label.configure(wraplength=wrap)
        self.body_label.configure(wraplength=wrap)
        self.update_idletasks()
        logical_height = max(140, round(self.winfo_reqheight() / scale))
        height = max(1, round(logical_height * scale))
        x = work_x + max(10, work_w - width - 24)
        y = work_y + max(10, work_h - height - 24)
        self.geometry(f"{logical_width}x{logical_height}+{x}+{y}")

    # ------------------------------------------------------------------ #
    def _prayed(self) -> None:
        event = self._event
        self.hide()
        if event is not None and self._on_prayed is not None:
            self._on_prayed(event.key)

    def _snooze(self) -> None:
        event = self._event
        self.hide()
        if event is not None and self._on_snooze is not None:
            self._on_snooze(event.key)

    def hide(self) -> None:
        if self._hide_job is not None:
            try:
                self.after_cancel(self._hide_job)
            except Exception:
                pass
            self._hide_job = None
        was_visible = self._visible
        self._visible = False
        self.withdraw()
        if was_visible and self._on_hide is not None:
            self.after(50, self._on_hide)
