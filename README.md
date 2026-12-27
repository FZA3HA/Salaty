# صلاتي — Salaty

تطبيق مواقيت صلاة لويندوز يعمل في شريط المهام، بواجهة عربية/إنجليزية، وحساب محلي بدون إنترنت بعد تحديد الموقع أول مرة.

A Windows prayer-times tray app with Arabic/English UI and fully offline calculations after the first online location lookup.

---

## التشغيل السريع / Quick start

1. شغّل `setup.bat` مرة واحدة.
2. سينشئ بيئة بايثون، يثبّت المكتبات، ويبني `dist\Salaty.exe`.
3. شغّل `Salaty.exe`. عند أول تشغيل يحدد موقعك عبر الإنترنت ويحفظه.

Run `setup.bat` once. It creates a virtual environment, installs dependencies and builds `dist\Salaty.exe`. Run the exe; the first launch detects and saves your location.

---

## المزايا / Features

- مواقيت بطريقة **الهيئة المصرية العامة للمساحة** مع تعديل دقائق مستقل لكل صلاة.
- التاريخ الميلادي و**الهجري (أم القرى)** معاً في الشاشة الرئيسية.
- واجهة تتكيّف مع حجم الشاشة وتكبير ويندوز، ويمكن تصغير/تكبير النافذة بحرية.
- تحديد الموقع تلقائياً عبر الإنترنت أول مرة، ثم حساب محلي بالكامل (بدون إنترنت).
- تذكير قبل الأذان بـ 10 دقائق: نافذة فوق كل البرامج + صوت تنبيه.
- أذان مشترك، وأذان مختلف للفجر (`adhan_fajr`)، ثم دعاء الأذان تلقائياً بعده.
- **إيقاف الأذان فوراً** بالضغط على `Ctrl+H` من أي مكان في ويندوز (الاختصار قابل للتعديل من الإعدادات)، أو من قائمة أيقونة شريط المهام ← **إيقاف الأذان** بمجرد الضغط عليه، مع تمرير المفتاح لبقية البرامج.
- رسالة «قوم صلِّ» تأتي بعد الأذان بـ 15 دقيقة (قابلة للتعديل)، أما نافذة الأذان فتعرض الوقت وموعد الإقامة فقط.
- تذكير الإقامة بعد الأذان: فجر 20، ظهر 15، عصر 15، مغرب 5، عشاء 15 دقيقة (قابلة للتعديل).
- نافذة التنبيه بتصميم أسود/أبيض وزجاجي (Glass) شفاف، والإعدادات بنفس الطابع.
- الصلاة على النبي ﷺ كل نصف ساعة كإشعار نصي صامت وبصيغ متنوعة.
- أثناء برنامج بملء الشاشة: النافذة تظهر والأذان بصوت منخفض.
- إذا كان الجهاز نائماً وقت الأذان: تنبيه «فاتتك صلاة … أو لسه وقتها موجود» بدون تشغيل الأذان.
- تشغيل تلقائي مع ويندوز، وبدء مخفي في شريط المهام.
- تبويب «حول» يحتوي على بريد المطوّر `fza3ha10@gmail.com`؛ الضغط عليه يفتح محادثة Gmail مباشرة.

---

## التشغيل مع ويندوز / Start with Windows

من **الإعدادات ← عام**:

- **التشغيل مع ويندوز**: يضيف البرنامج إلى بدء تشغيل ويندوز تلقائياً.
- **البدء مخفياً في شريط المهام**: يبدأ بدون فتح النافذة، وتظهر أيقونته بجوار الساعة.

الحالة تظهر أسفل الخيارين: «مسجّل في بدء تشغيل ويندوز» أو «غير مسجّل». لو نُقل ملف `Salaty.exe` بعد التسجيل، يصلح البرنامج المسار تلقائياً عند أول تشغيل.

In **Settings → General**, enable *Start with Windows* and *Start hidden in the tray*. The status line shows whether the startup entry is registered. If the exe is moved, the entry is repaired on the next launch.

Windows may place new tray icons in the hidden overflow area (^) — drag the Salaty icon onto the taskbar to keep it visible.

---

## ملفات الصوت / Audio files

ضع الملفات في `%APPDATA%\Salaty\audio` أو استوردها من **الإعدادات ← الصوت**.

| الملف | الاستخدام |
|---|---|
| `adhan.mp3` | الأذان المشترك لكل الصلوات (مرفق افتراضياً) |
| `adhan_fajr.mp3` | أذان الفجر (اختياري؛ إن لم يوجد يُستخدم `adhan.mp3`) |
| `dua.mp3` | دعاء ما بعد الأذان (مرفق افتراضياً) |

الصيغ المدعومة: MP3 / WAV / OGG / FLAC / M4A. حتى تضع الملفات، يعمل تنبيه قصير بدلاً من الأذان.

Supported formats: MP3 / WAV / OGG / FLAC / M4A. Until you provide files, a short chime is used instead.

---

## الإعدادات / Settings

تُحفظ في `%APPDATA%\Salaty\config.json`. يمكن فتح المجلد من تبويب «حول».

اختصار إيقاف الأذان الافتراضي `Ctrl+H`، ويمكن تغييره من **الإعدادات ← الصوت**. الاختصار يعمل في أي مكان داخل ويندوز ولا يمنع المتصفح أو أي برنامج آخر من استخدام نفس المفتاح.

Stored in `%APPDATA%\Salaty\config.json`. The default stop-adhan hotkey is `Ctrl+H` and can be changed in **Settings → Audio**; it is global and still passed through to other apps.

---

## التشغيل من المصدر / Run from source

```bat
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

خيارات: `--minimized` للبدء مخفياً، `--config PATH` لملف إعدادات مخصص.

---

## بنية المشروع / Project layout

```
main.py                 نقطة التشغيل / entry point
app/
  config.py             الإعدادات والحفظ الذرّي
  prayer_times.py       حساب المواقيت + التعديلات
  reminders.py          تسلسل التذكيرات والإقامة والفائتة والصلاة على النبي
  audio.py              تشغيل الأذان والدعاء والتنبيه
  geolocation.py        تحديد الموقع عبر الإنترنت
  fullscreen.py         كشف ملء الشاشة + مساحة العمل
  notifier.py           إشعارات نصية صامتة
  tray.py               أيقونة شريط المهام
  autostart.py          التشغيل مع ويندوز
  single_instance.py    نسخة واحدة فقط
  hijri.py              التاريخ الهجري (أم القرى)
  hotkey.py             اختصار Ctrl+H العام لإيقاف الأذان
  glass.py              تأثير الزجاج لنافذة التنبيه
  ui/                   الواجهة (النافذة، الإعدادات، النافذة المنبثقة)
assets/
  adhan/                ملفات الأذان والدعاء
  img/                  الشعار والأيقونة
  sounds/alert.wav      التنبيه الافتراضي
setup.bat               تثبيت + بناء exe
build_exe.py            PyInstaller
```

---

## ملاحظات / Notes

- التطبيق لا يحتاج إنترنت بعد حفظ الموقع.
- تغيير اللغة يحتاج إعادة تشغيل التطبيق.
- على ويندوز 10/11 قد يظهر إشعار «Salaty» باسم PowerShell في مركز الإشعارات؛ هذا طبيعي للإشعارات غير المسجّلة.

---

## المطوّر / Developer

**Created by FZA3HA** — Software Engineer

- الموقع الشخصي / Portfolio: https://fza3ha.github.io/
- GitHub: https://github.com/FZA3HA
- البريد / Email: fza3ha10@gmail.com
- WhatsApp: @fza_3_haa
