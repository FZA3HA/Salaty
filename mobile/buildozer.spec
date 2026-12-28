[app]

# يُنسخ مجلدا app/ و assets/ بجانب main.py أولاً (بـ Workflow أو يدوياً) انظر CROSS_PLATFORM.md
title = Salaty
package.name = salaty
package.domain = org.fza3ha

source.dir = .
source.include_exts = py,png,mp3,wav,json,ttf,otf
source.exclude_dirs = build,bin,.buildozer,__pycache__

version = 2.2.20

requirements = python3,kivy,arabic-reshaper,python-bidi,adhanpy,hijridate,tzdata

orientation = portrait
fullscreen = 1
icon.filename = icon.png

android.permissions = POST_NOTIFICATIONS
android.archs = arm64-v8a,armeabi-v7a
# إصدارات مثبّتة معروفة: أحدث Buildozer يطلب build-tools RC غير موجود (38.0.0rc2)
android.api = 35
android.minapi = 21
android.ndk = 28.2.13676358
p4a.branch = v2026.05.09

[buildozer]

# إعدادات البناء المحلية (SDK/NDK تُدار عبر buildozer)
log_level = 2
