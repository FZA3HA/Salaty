"""شاشة الأذان الكاملة: تظهر وقت الأذان، وتتحول عند الإقامة إلى «قد قامت الصلاة»."""

from __future__ import annotations

import queue
import random
import tkinter as tk
from datetime import datetime

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFilter, ImageTk

from .. import i18n
from ..constants import assets_dir
from ..fullscreen import work_area
from ..reminders import ReminderEvent
from . import theme
from .video_bg import FrameProducer, video_playlist_for


class AdhanScreen(ctk.CTkToplevel):
    def __init__(
        self,
        master,
        event: ReminderEvent,
        iqama_at: datetime | None,
        gregorian_text: str,
        hijri_text: str,
        on_stop,
        on_iqama,
        ui_scale: float = 1.0,
        close_at: datetime | None = None,
    ) -> None:
        super().__init__(master)
        self._event = event
        self._iqama_at = iqama_at
        self._close_at = close_at  # موعد انتهاء صوت الأذان — تُقفل الشاشة عنده
        self._on_stop = on_stop
        self._on_iqama = on_iqama
        self._scale = ui_scale
        self._closed = False
        self._iqama_phase = False
        self._count_job = None
        self._close_job = None
        self._logo_image = None
        self._card = None
        self._scene_label = None
        self._video_canvas = None
        self._video_item = None
        self._video_photo = None
        self._video_thread = None
        self._video_job = None

        self.overrideredirect(True)
        self.attributes("-topmost", True)
        try:
            self.attributes("-toolwindow", True)
        except Exception:
            pass
        self.configure(fg_color=theme.BORDER)
        # حجم الشاشة المنطقي أولاً — الخلفية المشهدية وبطاقة المحتوى يُبنيان عليه.
        self.update_idletasks()
        try:
            _scale = max(0.5, float(ctk.ScalingTracker.get_window_scaling(self)))
        except Exception:
            _scale = 1.0
        self._logical_w = max(320, round(self.winfo_screenwidth() / _scale))
        self._logical_h = max(240, round(self.winfo_screenheight() / _scale))
        self._build(event, gregorian_text, hijri_text)
        self._place_fullscreen()
        self._start_video(event)
        self.lift()
        self.focus_force()
        self.bind("<Escape>", lambda _event: self.close())
        self._tick_count()
        if self._iqama_at is None:
            self._enter_iqama_phase()

    # ------------------------------------------------------------------ #
    def _font(self, size: int, bold: bool = False):
        return ctk.CTkFont(
            family=theme.FONT_FAMILY,
            size=max(10, int(round(size * self._scale))),
            weight="bold" if bold else "normal",
        )

    def _build(self, event: ReminderEvent, gregorian_text: str, hijri_text: str) -> None:
        rtl = i18n.is_rtl()
        outer = ctk.CTkFrame(self, fg_color=theme.BG, corner_radius=0)
        outer.pack(fill="both", expand=True)

        # خلفية مشهدية مرسومة برمجياً (سماء ونجوم وقمر وصورة جامع) خلف البطاقة،
        # وCanvas فارغ تحتها مخصص لفريمات فيديو الأذان إن وُجد (يُرفع عند أول فريم).
        self._video_canvas = tk.Canvas(outer, highlightthickness=0, bd=0, bg="#000000")
        self._video_canvas.place(x=0, y=0, relwidth=1, relheight=1)
        self._scene_ctk = self._make_scene_image()
        self._scene_label = ctk.CTkLabel(outer, text="", image=self._scene_ctk)
        self._scene_label.place(x=0, y=0, relwidth=1, relheight=1)

        card_w = min(700, max(340, self._logical_w - 72))
        card_h = min(720, max(420, self._logical_h - 72))
        card = ctk.CTkFrame(
            outer,
            fg_color=theme.SURFACE_ALT,
            corner_radius=28,
            border_width=1,
            border_color=theme.GOLD_LINE,
            width=card_w,
            height=card_h,
        )
        card.place(relx=0.5, rely=0.5, anchor="center")
        self._card = card
        card.grid_columnconfigure(0, weight=1)
        card.grid_rowconfigure(0, weight=1)  # صف مسافة مرن علوي لتوسيط المحتوى عمودياً

        row = 1  # الصف 0 مسافة فارغة، والمحتوى يبدأ من 1 ككتلة واحدة
        logo_path = assets_dir() / "img" / "emblem.png"  # شعار شفاف الخلفية أصلاً
        if logo_path.is_file():
            try:
                image = Image.open(logo_path)
                px = int(round(118 * self._scale))
                self._logo_image = ctk.CTkImage(
                    light_image=image, dark_image=image, size=(px, px)
                )
                ctk.CTkLabel(card, text="", image=self._logo_image).grid(
                    row=row, column=0, pady=(34, 2)
                )
                row += 1
            except Exception:
                pass

        ctk.CTkLabel(
            card,
            text=i18n.t("app_name"),
            font=self._font(15, bold=True),
            text_color=theme.GOLD,
        ).grid(row=row, column=0, pady=(0, 6))
        row += 1

        self.title_label = ctk.CTkLabel(
            card,
            text=i18n.prayer_name(event.prayer_key) if event.prayer_key else event.title,
            font=self._font(68, bold=True),
            text_color=theme.GOLD,
        )
        self.title_label.grid(row=row, column=0, padx=24, pady=(0, 2))
        row += 1

        self.clock_label = ctk.CTkLabel(
            card,
            text=f"{i18n.t('adhan_at')}  ·  {event.clock}" if event.clock else event.title,
            font=self._font(22),
            text_color=theme.TEXT_MUTED,
        )
        self.clock_label.grid(row=row, column=0, pady=(0, 4))
        row += 1

        self.count_label = ctk.CTkLabel(
            card,
            text="",
            font=self._font(24, bold=True),
            text_color=theme.TEXT,
        )
        self.count_label.grid(row=row, column=0, pady=(2, 6))
        row += 1

        ctk.CTkLabel(
            card,
            text=i18n.t("reminder_phrase"),
            font=self._font(18),
            text_color=theme.TEXT_MUTED,
        ).grid(row=row, column=0, pady=(0, 8))
        row += 1

        dates = "  ·  ".join(part for part in (gregorian_text, hijri_text) if part)
        if dates:
            ctk.CTkLabel(
                card,
                text=dates,
                font=self._font(15),
                text_color=theme.GOLD_SOFT,
                justify="center",
            ).grid(row=row, column=0, padx=24, pady=(0, 10))
            row += 1

        buttons = ctk.CTkFrame(card, fg_color="transparent")
        buttons.grid(row=row, column=0, pady=(8, 30))
        stop_button = theme.gold_button(
            buttons,
            text=i18n.t("tray_stop_adhan"),
            command=self._stop,
            width=int(round(200 * self._scale)),
            height=int(round(48 * self._scale)),
        )
        background_button = theme.secondary_button(
            buttons,
            text=i18n.t("continue_background"),
            command=self.close,
            width=int(round(220 * self._scale)),
            height=int(round(48 * self._scale)),
        )
        if rtl:
            stop_button.grid(row=0, column=1, padx=(10, 0))
            background_button.grid(row=0, column=0)
        else:
            background_button.grid(row=0, column=0, padx=(0, 10))
            stop_button.grid(row=0, column=1)
        card.grid_rowconfigure(row + 1, weight=1)  # مسافة مرنة سفلية متماثلة

    def _start_video(self, event: ReminderEvent) -> None:
        """يشغّل فيديو الأذان (إن وُجد) في الخلفية؛ عند أي فشل يبقى المشهد الثابت."""
        try:
            paths = video_playlist_for(event.prayer_key)
            if not paths:
                return
            phys_w = max(16, self.winfo_screenwidth())
            phys_h = max(16, self.winfo_screenheight())
            scale = min(1.0, 1920 / phys_w)
            width = max(16, int(phys_w * scale))
            height = max(16, int(phys_h * scale))
            self._video_thread = FrameProducer(paths, width, height)
            self._video_thread.start()
            self._video_job = self.after(50, self._poll_video)
        except Exception:
            self._video_thread = None

    def _poll_video(self) -> None:
        if self._closed or self._video_thread is None:
            return
        try:
            frame = self._video_thread.frames.get_nowait()
        except queue.Empty:
            frame = None
        if frame is not None:
            try:
                self._video_photo = ImageTk.PhotoImage(frame)
                if self._video_item is None:
                    # رفع الـ Canvas فوق صورة المشهد (Misc.tkraise لترتيب النوافذ، لأن Canvas.tkraise خاص بالعناصر)، والكارت يبقى فوقه
                    tk.Misc.tkraise(self._video_canvas)
                    self._video_item = self._video_canvas.create_image(
                        0, 0, anchor="nw", image=self._video_photo
                    )
                    if self._card is not None:
                        self._card.tkraise()
                else:
                    self._video_canvas.itemconfigure(self._video_item, image=self._video_photo)
            except Exception as exc:
                print("video frame error:", repr(exc), flush=True)
        if self._video_thread.is_alive():
            self._video_job = self.after(33, self._poll_video)
        else:
            self._video_job = None

    def _make_scene_image(self):
        phys_w = max(320, self.winfo_screenwidth())
        phys_h = max(240, self.winfo_screenheight())
        self._scene_pil = _paint_scene(phys_w, phys_h, theme.MODE)
        return ctk.CTkImage(
            light_image=self._scene_pil,
            dark_image=self._scene_pil,
            size=(self._logical_w, self._logical_h),
        )

    # ------------------------------------------------------------------ #
    def _place_fullscreen(self) -> None:
        self.update_idletasks()
        try:
            scale = max(0.5, float(ctk.ScalingTracker.get_window_scaling(self)))
        except Exception:
            scale = 1.0
        phys_w = self.winfo_screenwidth()
        phys_h = self.winfo_screenheight()
        logical_w = max(320, round(phys_w / scale))
        logical_h = max(240, round(phys_h / scale))
        work_x, work_y, _work_w, _work_h = work_area()
        self.geometry(f"{logical_w}x{logical_h}+{work_x}+{work_y}")

    def _tick_count(self) -> None:
        if self._closed or self._iqama_phase:
            return
        anchor = self._iqama_at or self._close_at
        now = datetime.now(tz=anchor.tzinfo) if anchor is not None else datetime.now().astimezone()
        if self._iqama_at is not None:
            remaining = int((self._iqama_at - now).total_seconds())
            if remaining <= 0:
                self._enter_iqama_phase()
                return
            hours, rest = divmod(remaining, 3600)
            minutes, seconds = divmod(rest, 60)
            clock = i18n.localize_digits(f"{hours:02d}:{minutes:02d}:{seconds:02d}")
            self.count_label.configure(text=f"{i18n.t('iqama_in')}  {clock}")
        # انتهى صوت الأذان والإقامة لم يحن وقتها بعد — تُقفل الشاشة الآن.
        if self._close_at is not None and now >= self._close_at:
            self.close()
            return
        self._count_job = self.after(500, self._tick_count)

    def _enter_iqama_phase(self) -> None:
        if self._closed or self._iqama_phase:
            return
        self._iqama_phase = True
        if self._count_job is not None:
            try:
                self.after_cancel(self._count_job)
            except Exception:
                pass
            self._count_job = None
        self.title_label.configure(text=i18n.t("iqama_phrase"), font=self._font(44, bold=True))
        self.clock_label.configure(
            text=i18n.t("iqama_title", prayer=i18n.prayer_name(self._event.prayer_key))
        )
        self.count_label.configure(text="")
        try:
            if self._on_iqama is not None:
                self._on_iqama()
        except Exception:
            pass
        # شاشة الإقامة معلوماتية: تختفي بعد 5 ثوانٍ مثل باقي النوافذ.
        self._close_job = self.after(5000, self.close)

    # ------------------------------------------------------------------ #
    def _stop(self) -> None:
        try:
            if self._on_stop is not None:
                self._on_stop()
        finally:
            self.close()

    def close(self) -> None:
        if self._closed:
            return
        self._closed = True
        if self._video_thread is not None:
            try:
                self._video_thread.stop()
            except Exception:
                pass
            self._video_thread = None
        for job in (self._count_job, self._close_job, self._video_job):
            if job is not None:
                try:
                    self.after_cancel(job)
                except Exception:
                    pass
        self._count_job = None
        self._close_job = None
        self._video_job = None
        try:
            if self.winfo_exists():
                self.destroy()
        except Exception:
            pass

    def is_open(self) -> bool:
        return not self._closed


def _lerp_color(a, b, t: float):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def _sky_color(stops, fraction: float):
    for (f0, c0), (f1, c1) in zip(stops, stops[1:]):
        if fraction <= f1:
            local = 0.0 if f1 == f0 else (fraction - f0) / (f1 - f0)
            return _lerp_color(c0, c1, max(0.0, min(1.0, local)))
    return stops[-1][1]


def _paint_scene(w: int, h: int, mode: str) -> Image.Image:
    """مشهد الأذان: سماء متدرجة + نجوم/قمر + توهج + صورة جامع — بلا أي صورة خارجية."""
    dark = mode != "light"
    stops = (
        [
            (0.0, (7, 11, 22)),
            (0.5, (16, 27, 48)),
            (0.78, (42, 58, 85)),
            (0.9, (74, 70, 62)),
            (1.0, (10, 13, 19)),
        ]
        if dark
        else [
            (0.0, (169, 200, 232)),
            (0.5, (220, 233, 243)),
            (0.8, (242, 227, 188)),
            (1.0, (233, 223, 200)),
        ]
    )
    hill = (13, 21, 36) if dark else (157, 180, 201)
    silh = (4, 6, 10) if dark else (110, 130, 153)
    glow_rgb = (232, 184, 107) if dark else (255, 214, 140)
    window_rgb = (240, 190, 110) if dark else (255, 243, 196)
    moon_rgb = (232, 217, 168) if dark else (255, 246, 216)

    img = Image.new("RGB", (w, h), stops[0][1])
    draw = ImageDraw.Draw(img)
    for y in range(h):
        draw.line([(0, y), (w, y)], fill=_sky_color(stops, y / max(1, h - 1)))

    cx = w // 2
    horizon = int(h * 0.80)
    # توهج دافئ خلف الجامع عند خط الأفق
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    for i in range(9, 0, -1):
        rx = int(w * 0.30 * i / 9)
        ry = int(h * 0.22 * i / 9)
        gdraw.ellipse(
            [cx - rx, horizon - ry, cx + rx, horizon + ry],
            fill=glow_rgb + (10,),
        )
    glow = glow.filter(ImageFilter.GaussianBlur(max(8, w // 90)))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))

    draw = ImageDraw.Draw(img)
    if dark:
        rng = random.Random(42)
        for _ in range(int(w * h / 9000)):
            x = rng.randrange(w)
            y = rng.randrange(int(h * 0.62))
            r = rng.choice((1, 1, 2))
            shade = rng.randrange(160, 256)
            draw.ellipse([x, y, x + r, y + r], fill=(shade, shade, shade))

    # القمر (ليلاً بهلال) أو الشمس الشاحبة (نهاراً) أعلى اليمين
    mx, my = int(w * 0.80), int(h * 0.15)
    mr = max(16, int(w * 0.030))
    moon = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon)
    md.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=moon_rgb + (255,))
    mask = Image.new("L", (w, h), 0)
    kd = ImageDraw.Draw(mask)
    kd.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=255)
    if dark:
        off = int(mr * 0.55)
        kd.ellipse(
            [mx - mr + off, my - mr - int(mr * 0.25), mx + mr + off, my + mr - int(mr * 0.25)],
            fill=0,
        )
    img.paste(moon, (0, 0), mask)

    draw = ImageDraw.Draw(img)
    # تلال بعيدة
    hills = [
        (0, int(h * 0.82)),
        (int(w * 0.25), int(h * 0.77)),
        (int(w * 0.5), int(h * 0.80)),
        (w, int(h * 0.78)),
        (w, h),
        (0, h),
    ]
    draw.polygon(hills, fill=hill)

    # الجامع: كتلة رئيسية + قباب + مئذنتان
    ground_y = int(h * 0.86)
    block_top = int(h * 0.80)
    draw.rectangle([cx - int(w * 0.17), block_top, cx + int(w * 0.17), h], fill=silh)
    draw.ellipse(
        [cx - int(w * 0.085), block_top - int(h * 0.13), cx + int(w * 0.085), block_top + int(h * 0.05)],
        fill=silh,
    )
    for side in (-1, 1):
        dc = cx + side * int(w * 0.125)
        draw.ellipse(
            [dc - int(w * 0.05), block_top - int(h * 0.075), dc + int(w * 0.05), block_top + int(h * 0.03)],
            fill=silh,
        )
        mc = cx + side * int(w * 0.30)
        mw2 = max(3, int(w * 0.008))
        draw.rectangle([mc - mw2, int(h * 0.60), mc + mw2, h], fill=silh)
        balc_w = mw2 * 2
        draw.rectangle(
            [mc - balc_w, int(h * 0.695), mc + balc_w, int(h * 0.725)], fill=silh
        )
        draw.polygon(
            [(mc - mw2 * 2, int(h * 0.60)), (mc + mw2 * 2, int(h * 0.60)), (mc, int(h * 0.53))],
            fill=silh,
        )
    # هلال القبة المركزية
    finial_y = block_top - int(h * 0.13)
    draw.line([(cx, finial_y), (cx, finial_y - int(h * 0.025))], fill=silh, width=max(2, w // 500))
    fr = max(3, int(w * 0.004))
    draw.ellipse([cx - fr, finial_y - int(h * 0.035), cx + fr, finial_y - int(h * 0.035) + 2 * fr], fill=silh)
    # نوافذ مضيئة صغيرة
    win_w = max(3, int(w * 0.006))
    win_h = max(5, int(h * 0.018))
    for fx in (-0.12, -0.06, 0.0, 0.06, 0.12):
        wx = cx + int(w * fx)
        draw.rounded_rectangle(
            [wx - win_w, ground_y + int(h * 0.03), wx + win_w, ground_y + int(h * 0.03) + win_h],
            radius=2,
            fill=window_rgb,
        )
    for side in (-1, 1):
        mc = cx + side * int(w * 0.30)
        for wy in (0.66, 0.76):
            draw.rounded_rectangle(
                [mc - win_w, int(h * wy), mc + win_w, int(h * wy) + win_h],
                radius=2,
                fill=window_rgb,
            )
    return img
