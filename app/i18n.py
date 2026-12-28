"""نصوص الواجهة بالعربية والإنجليزية."""

from __future__ import annotations

from .constants import APP_TITLE_AR, APP_TITLE_EN

_LANG = "ar"

STRINGS: dict[str, dict[str, str]] = {
    "ar": {
        "app_name": APP_TITLE_AR,
        "tagline": "مواقيت الصلاة — بدون إنترنت",
        "next_prayer": "الصلاة القادمة",
        "subtitle": "مواقيت الصلاة بكل سهولة",
        "brand": "صلاتي .. حياة أطمن بها",
        "footer_qibla": "اتجاه القبلة",
        "footer_location": "الموقع",
        "footer_date": "التاريخ",
        "reminder_before": "تذكير قبل الأذان بـ:",
        "reminder_phrase": "«حي على الصلاة»!",
        "current_prayer": "الصلاة الحالية",
        "starts_in": "متبقٍ",
        "adhan_at": "الأذان",
        "today": "مواقيت اليوم",
        "tomorrow_fajr": "فجر الغد",
        "settings": "الإعدادات",
        "about": "حول",
        "minimize": "إخفاء",
        "close": "إغلاق",
        "save": "حفظ",
        "cancel": "إلغاء",
        "saved": "تم الحفظ",
        "save_failed": "تعذّر حفظ الإعدادات",
        "notifications_on": "التذكيرات مفعّلة",
        "notifications_off": "التذكيرات متوقفة",
        "offline_note": "الحساب يتم محلياً بدون إنترنت",
        "pre_note": "تذكير قبل الأذان: {minutes} دقائق",
        "location_unknown": "الموقع غير محدد",
        "salat": "الصلاة",
        "tab_location": "الموقع",
        "tab_general": "عام",
        "startup": "التشغيل مع ويندوز",
        "startup_hint": "يبدأ صلاتي تلقائياً بعد تسجيل الدخول، بدون فتح النافذة.",
        "startup_registered": "مسجّل في بدء تشغيل ويندوز",
        "startup_missing": "غير مسجّل — اضغط حفظ لتفعيله",
        "startup_failed": "تعذّر التسجيل في بدء تشغيل ويندوز",
        "tab_times": "المواقيت",
        "tab_reminders": "التذكيرات",
        "tab_audio": "الصوت",
        "tab_about": "حول",
        "language": "اللغة",
        "language_hint": "يتطلب تغيير اللغة إعادة تشغيل البرنامج.",
        "restart_needed": "أعد تشغيل البرنامج لتطبيق اللغة الجديدة.",
        "current_location": "الموقع الحالي",
        "auto_detect": "تحديد موقعي تلقائياً",
        "detecting": "جارٍ التحديد…",
        "detect_ok": "تم تحديد الموقع وحفظه",
        "detect_failed": "تعذّر تحديد الموقع، تحقق من الاتصال أو أدخله يدوياً",
        "latitude": "خط العرض",
        "longitude": "خط الطول",
        "timezone": "المنطقة الزمنية",
        "city": "المدينة",
        "country": "الدولة",
        "location_manual_hint": "يُستخدم الموقع المحفوظ للحساب محلياً دون إنترنت.",
        "method": "طريقة الحساب",
        "method_egyptian": "الهيئة المصرية العامة للمساحة",
        "method_hint": "الفجر 19.5° — العشاء 17.5° — مذهب الجمهور في العصر.",
        "offsets": "تعديل دقائق لكل صلاة",
        "minutes": "دقيقة",
        "reset": "تصفير",
        "offsets_hint": "القيمة الموجبة تؤخّر الموعد، والسالبة تُقدّمه.",
        "pre_minutes": "التذكير قبل الأذان",
        "iqama_times": "مدة الإقامة بعد الأذان",
        "missed_first": "التذكير بالصلاة بعد الأذان",
        "missed_second": "التذكير الثاني",
        "snooze_minutes": "مدة «ذكّرني بعد»",
        "catchup_minutes": "نطاق تنبيه الصلاة الفائتة",
        "salawat": "الصلاة على النبي ﷺ كل نصف ساعة",
        "salawat_interval": "الفاصل بين رسائل الصلاة على النبي",
        "enabled": "تفعيل التذكيرات",
        "volume": "مستوى صوت الأذان",
        "fullscreen_volume": "الصوت أثناء برنامج بملء الشاشة",
        "autostart": "التشغيل مع الويندوز",
        "start_minimized": "البدء مخفياً في شريط المهام",
        "reminders_hint": "التذكيرات تعمل والتطبيق مخفي في شريط المهام.",
        "adhan_file": "ملف الأذان",
        "fajr_file": "ملف أذان الفجر",
        "dua_file": "ملف دعاء بعد الأذان",
        "browse": "اختيار…",
        "clear": "افتراضي",
        "test": "تجربة",
        "stop": "إيقاف",
        "audio_hint": " MP3 / WAV. إن لم توجد الملفات يعمل تنبيه بسيط بدلاً من الأذان.",
        "default_alert": "تنبيه افتراضي",
        "open_audio_folder": "فتح مجلد الصوت",
        "about_text": "تطبيق مواقيت صلاة يعمل في شريط المهام، يحسب المواقيت محلياً بطريقة الهيئة المصرية العامة للمساحة، ويذكّرك بالأذان والإقامة والصلاة على النبي ﷺ.",
        "version": "الإصدار",
        "data_folder": "مجلد البيانات",
        "config_folder": "فتح مجلد الإعدادات",
        "pre_title": "اقترب أذان {prayer}",
        "pre_body": "باقي {duration} على أذان {prayer} — {time}",
        "adhan_title": "الأذان — {prayer}",
        "adhan_body": "الله أكبر — {time}\nالإقامة بعد {iqama}",
        "iqama_title": "الإقامة — {prayer}",
        "iqama_body": "أقيمت صلاة {prayer}. لا تنسَ الصلاة.",
        "missed_title": "قوم صلِّ — {prayer}",
        "missed_body": "مرّ {duration} على الأذان. قم للصلاة الآن.",
        "missed2_title": "تذكير أخير — {prayer}",
        "missed2_body": "مرّ {duration} على الأذان. اضغط «صليت» لإيقاف التذكير.",
        "catchup_title": "فاتتك صلاة {prayer}",
        "catchup_body": "الوقت: {time} — لو لسه وقتها موجود، صلِّ الآن.",
        "prayed": "صليت",
        "snooze": "ذكّرني بعد {minutes} دقائق",
        "ok": "حسناً",
        "prayed_thanks": "تقبّل الله",
        "snoozed_toast": "سنذكّرك بعد {minutes} دقائق",
        "salawat_title": "الصلاة على النبي ﷺ",
        "tray_open": "فتح التطبيق",
        "tray_settings": "الإعدادات",
        "tray_stop_adhan": "إيقاف الأذان",
        "tray_pause": "إيقاف التذكيرات",
        "tray_resume": "تشغيل التذكيرات",
        "tray_quit": "خروج",
        "tray_hint": "التطبيق يعمل في الخلفية. لإغلاقه: أيقونة شريط المهام ← خروج.",
        "audio_missing": "لا يوجد ملف أذان — يعمل التنبيه الافتراضي.",
        "test_played": "جارٍ تشغيل الصوت…",
        "stop_hotkey": "اختصار إيقاف الأذان",
        "stop_hotkey_hint": "يعمل في أي مكان داخل ويندوز، ولا يمنع البرامج الأخرى من استخدامه. الافتراضي: Ctrl+H",
        "hotkey_invalid": "اختصار غير صالح. اكتبه بهذا الشكل: Ctrl+H",
        "hotkey_failed": "تعذّر تسجيل اختصار إيقاف الأذان.",
        "adhan_stopped": "تم إيقاف الأذان",
        "contact": "للتواصل مع المطوّر",
        "contact_hint": "اضغط على البريد الإلكتروني لبدء محادثة على Gmail.",
        "portfolio": "الموقع الشخصي",
        "github": "GitHub",
        "per_prayer": "إعدادات كل صلاة",
        "per_prayer_hint": "لكل صلاة: التفعيل، والتنبيه قبلها (دقائق)، والإقامة بعدها (دقائق).",
        "pre_short": "قبل الأذان",
        "iqama_short": "الإقامة",
        "jumuah_name": "صلاة الجمعة",
        "jumuah_pre": "التذكير قبل صلاة الجمعة (دقائق) — فارغ = نفس الظهر",
        "appearance": "المظهر",
        "appearance_dark": "غامق",
        "appearance_light": "فاتح",
        "appearance_auto": "تلقائي حسب Windows",
        "appearance_hint": "يتطلب تغيير المظهر أو حجم الواجهة إعادة تشغيل البرنامج.",
        "auto_update": "التحديث التلقائي عند توفر نسخة جديدة",
        "update_available": "توجد نسخة أحدث",
        "update_prompt": "يوجد تحديث جديد للبرنامج. هل تريد تنزيله وتثبيته الآن؟",
        "update_downloading": "جارٍ تنزيل التحديث…",
        "update_failed": "تعذّر تنزيل التحديث — يمكنك التحديث لاحقاً من صفحة الإصدارات",
        "update_restarting": "سيُعاد تشغيل البرنامج لتطبيق التحديث…",
        "ui_scale": "حجم الخطوط والواجهة",
        "feedback_title": "رأيك يهمنا",
        "feedback_hint": "اكتب رأيك أو اقتراحك هنا، وسيُرسل إلى المطوّر عبر Gmail وتُحفظ نسخة منه على جهازك.",
        "feedback_send": "إرسال الرأي",
        "feedback_empty": "اكتب رأيك الأول",
        "feedback_saved": "تم حفظ رأيك محلياً وفتح Gmail للإرسال",
        "continue_background": "متابعة في الخلفية",
        "iqama_phrase": "قد قامت الصلاة، قد قامت الصلاة",
        "iqama_in": "الإقامة بعد",
        "error": "خطأ",
        "already_running": "البرنامج يعمل بالفعل.",
    },
    "en": {
        "app_name": APP_TITLE_EN,
        "tagline": "Prayer times — fully offline",
        "next_prayer": "Next prayer",
        "subtitle": "Prayer times, made easy",
        "brand": "Salaty .. a calmer life",
        "footer_qibla": "Qibla",
        "footer_location": "Location",
        "footer_date": "Date",
        "reminder_before": "Reminder before adhan:",
        "reminder_phrase": "\"Hayya 'ala as-salah\"!",
        "current_prayer": "Current prayer",
        "starts_in": "Remaining",
        "adhan_at": "Adhan",
        "today": "Today's times",
        "tomorrow_fajr": "Tomorrow's Fajr",
        "settings": "Settings",
        "about": "About",
        "minimize": "Hide",
        "close": "Close",
        "save": "Save",
        "cancel": "Cancel",
        "saved": "Saved",
        "save_failed": "Could not save settings",
        "notifications_on": "Reminders on",
        "notifications_off": "Reminders paused",
        "offline_note": "Calculated locally, no internet needed",
        "pre_note": "Reminder {minutes} minutes before adhan",
        "location_unknown": "Location not set",
        "salat": "Prayer",
        "tab_location": "Location",
        "tab_general": "General",
        "startup": "Startup with Windows",
        "startup_hint": "Launches Salaty automatically after sign-in without opening the window.",
        "startup_registered": "Registered in Windows startup",
        "startup_missing": "Not registered — press Save to enable it",
        "startup_failed": "Could not register in Windows startup",
        "tab_times": "Times",
        "tab_reminders": "Reminders",
        "tab_audio": "Audio",
        "tab_about": "About",
        "language": "Language",
        "language_hint": "Restart the app to apply the new language.",
        "restart_needed": "Restart the app to apply the new language.",
        "current_location": "Current location",
        "auto_detect": "Detect my location",
        "detecting": "Detecting…",
        "detect_ok": "Location detected and saved",
        "detect_failed": "Could not detect location. Check your connection or enter it manually.",
        "latitude": "Latitude",
        "longitude": "Longitude",
        "timezone": "Time zone",
        "city": "City",
        "country": "Country",
        "location_manual_hint": "The saved location is used for offline calculations.",
        "method": "Calculation method",
        "method_egyptian": "Egyptian General Authority of Survey",
        "method_hint": "Fajr 19.5° — Isha 17.5° — standard Asr.",
        "offsets": "Per-prayer minute adjustment",
        "minutes": "min",
        "reset": "Reset",
        "offsets_hint": "Positive delays the time, negative advances it.",
        "pre_minutes": "Reminder before adhan",
        "iqama_times": "Iqama delay after adhan",
        "missed_first": "Prayer reminder after the adhan",
        "missed_second": "Second reminder",
        "snooze_minutes": "Snooze duration",
        "catchup_minutes": "Missed prayer alert window",
        "salawat": "Salawat every 30 minutes",
        "salawat_interval": "Salawat interval",
        "enabled": "Enable reminders",
        "volume": "Adhan volume",
        "fullscreen_volume": "Volume in fullscreen apps",
        "autostart": "Start with Windows",
        "start_minimized": "Start hidden in the tray",
        "reminders_hint": "Reminders keep working while the app is in the tray.",
        "adhan_file": "Adhan file",
        "fajr_file": "Fajr adhan file",
        "dua_file": "Dua after adhan",
        "browse": "Browse…",
        "clear": "Default",
        "test": "Test",
        "stop": "Stop",
        "audio_hint": "MP3 / WAV. If files are missing, a simple alert is used instead.",
        "default_alert": "Default alert",
        "open_audio_folder": "Open audio folder",
        "about_text": "A tray prayer-times app that calculates locally with the Egyptian General Authority of Survey method and reminds you of adhan, iqama and salawat.",
        "version": "Version",
        "data_folder": "Data folder",
        "config_folder": "Open settings folder",
        "pre_title": "Adhan soon: {prayer}",
        "pre_body": "{duration} until {prayer} — {time}",
        "adhan_title": "Adhan — {prayer}",
        "adhan_body": "Allahu Akbar — {time}\nIqama in {iqama}",
        "iqama_title": "Iqama — {prayer}",
        "iqama_body": "It is time to pray {prayer}.",
        "missed_title": "Time to pray — {prayer}",
        "missed_body": "{duration} since the adhan. Get up and pray now.",
        "missed2_title": "Final reminder — {prayer}",
        "missed2_body": "{duration} since the adhan. Tap “I prayed” to stop reminders.",
        "catchup_title": "You missed {prayer}",
        "catchup_body": "{time} — if its time is still valid, pray now.",
        "prayed": "I prayed",
        "snooze": "Remind me in {minutes} min",
        "ok": "OK",
        "prayed_thanks": "May Allah accept",
        "snoozed_toast": "We will remind you in {minutes} minutes",
        "salawat_title": "Salawat upon the Prophet ﷺ",
        "tray_open": "Open app",
        "tray_settings": "Settings",
        "tray_stop_adhan": "Stop adhan",
        "tray_pause": "Pause reminders",
        "tray_resume": "Resume reminders",
        "tray_quit": "Quit",
        "tray_hint": "App is running in the background. To quit: tray icon → Quit.",
        "audio_missing": "No adhan file — using the default alert.",
        "test_played": "Playing audio…",
        "stop_hotkey": "Stop-adhan hotkey",
        "stop_hotkey_hint": "Works anywhere in Windows and is still passed to other apps. Default: Ctrl+H",
        "hotkey_invalid": "Invalid hotkey. Use a format like Ctrl+H",
        "hotkey_failed": "Could not register the stop-adhan hotkey.",
        "adhan_stopped": "Adhan stopped",
        "contact": "Contact the developer",
        "contact_hint": "Click the email address to start a chat on Gmail.",
        "portfolio": "Portfolio",
        "github": "GitHub",
        "per_prayer": "Settings for each prayer",
        "per_prayer_hint": "For every prayer: enable it, reminder before it (minutes), and iqama after it (minutes).",
        "pre_short": "Before",
        "iqama_short": "Iqama",
        "jumuah_name": "Jumu'ah prayer",
        "jumuah_pre": "Reminder before Jumu'ah (minutes) — empty = same as Dhuhr",
        "appearance": "Appearance",
        "appearance_dark": "Dark",
        "appearance_light": "Light",
        "appearance_auto": "Auto (follow Windows)",
        "appearance_hint": "Changing appearance or UI size takes effect after restarting the app.",
        "auto_update": "Auto-update when a new version is available",
        "update_available": "A newer version is available",
        "update_prompt": "A new version is available. Download and install it now?",
        "update_downloading": "Downloading update…",
        "update_failed": "Could not download the update — try again later from the releases page",
        "update_restarting": "Restarting to apply the update…",
        "ui_scale": "Text and UI size",
        "feedback_title": "Your feedback matters",
        "feedback_hint": "Write your opinion or suggestion here; it opens Gmail to the developer and a copy is kept on your device.",
        "feedback_send": "Send feedback",
        "feedback_empty": "Write your feedback first",
        "feedback_saved": "Feedback saved locally; Gmail opened to send it",
        "continue_background": "Continue in background",
        "iqama_phrase": "The prayer has begun, the prayer has begun",
        "iqama_in": "Iqama in",
        "error": "Error",
        "already_running": "The app is already running.",
    },
}

SALAWAT = {
    "ar": (
        "اللهم صلِّ وسلِّم على نبينا محمد ﷺ",
        "صلّوا على الحبيب ﷺ",
        "اللهم صلِّ على محمد وعلى آل محمد ﷺ",
        "أكثر من الصلاة على النبي ﷺ",
        "صلاة الله وسلامه على نبينا محمد ﷺ",
        "اللهم صلِّ على محمد كما صليت على إبراهيم ﷺ",
        "ﷺ — لا تنسَ الصلاة على النبي",
        "اللهم صلِّ على سيدنا محمد ﷺ",
    ),
    "en": (
        "Peace and blessings upon Prophet Muhammad ﷺ",
        "Send salawat upon the Prophet ﷺ",
        "O Allah, send blessings upon Muhammad and his family ﷺ",
        "Remember the Prophet ﷺ with salawat",
        "Blessings and peace upon Prophet Muhammad ﷺ",
        "O Allah, bless Muhammad as You blessed Ibrahim ﷺ",
        "ﷺ — a moment of salawat",
        "Peace be upon the Prophet ﷺ",
    ),
}


def set_language(lang: str) -> None:
    global _LANG
    _LANG = "en" if str(lang).lower().startswith("en") else "ar"


def language() -> str:
    return _LANG


def is_rtl() -> bool:
    return _LANG == "ar"


def t(key: str, **kwargs) -> str:
    text = STRINGS.get(_LANG, STRINGS["ar"]).get(key) or STRINGS["ar"].get(key, key)
    if kwargs:
        try:
            return text.format(**kwargs)
        except (KeyError, ValueError):
            return text
    return text


def prayer_name(key: str) -> str:
    from .constants import PRAYER_NAMES

    return PRAYER_NAMES.get(_LANG, PRAYER_NAMES["ar"]).get(key, key)


def prayer_name_for(key: str, moment=None) -> str:
    """اسم الصلاة في سياق يومها: ظهر الجمعة يُسمى «صلاة الجمعة»."""
    if key == "dhuhr" and moment is not None:
        try:
            if moment.weekday() == 4:  # الجمعة
                return t("jumuah_name")
        except Exception:
            pass
    return prayer_name(key)


_AR_DIGITS = str.maketrans("0123456789", "٠١٢٣٤٥٦٧٨٩")


def localize_digits(text: str) -> str:
    """الأرقام المعروضة بالعربية تصبح ٠١٢٣، وتبقى غربية 0123 في الإنجليزية."""
    if _LANG == "en":
        return text
    return text.translate(_AR_DIGITS)


def salawat_text(index: int) -> str:
    items = SALAWAT.get(_LANG, SALAWAT["ar"])
    return items[index % len(items)]


def minutes_text(count: int) -> str:
    """صياغة المدة بصيغة صحيحة: ``5 دقائق`` / ``15 دقيقة`` / ``5 minutes``."""
    try:
        value = max(0, int(count))
    except (TypeError, ValueError):
        value = 0
    if _LANG == "en":
        return f"{value} minute" if value == 1 else f"{value} minutes"
    if value == 1:
        return "دقيقة واحدة"
    if value == 2:
        return "دقيقتين"
    if 3 <= value <= 10:
        return f"{localize_digits(str(value))} دقائق"
    return f"{localize_digits(str(value))} دقيقة"


_WEEKDAY_SHORT = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")
_MONTH_SHORT = (
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
)


def weekday_name(index: int, short: bool = False) -> str:
    from .constants import WEEKDAYS

    if short and _LANG == "en":
        return _WEEKDAY_SHORT[index]
    return WEEKDAYS.get(_LANG, WEEKDAYS["ar"])[index]


def month_name(index: int, short: bool = False) -> str:
    from .constants import MONTHS

    if short and _LANG == "en":
        return _MONTH_SHORT[index]
    return MONTHS.get(_LANG, MONTHS["ar"])[index]
