[app]

# يُنسخ مجلدا app/ و assets/ بجانب main.py أولاً (بـ Workflow أو يدوياً) انظر CROSS_PLATFORM.md
title = Salaty
package.name = salaty
package.domain = org.fza3ha

source.dir = .
source.include_exts = py,png,mp3,wav,json,ttf,otf
source.exclude_dirs = build,bin,.buildozer,__pycache__

version = 2.2.0

requirements = python3,kivy,arabic-reshaper,python-bidi,adhanpy,hijridate,tzdata

orientation = portrait
fullscreen = 1

android.permissions = POST_NOTIFICATIONS
android.arch = arm64-v8a,armeabi-v7a

[buildozer]

# إعدادات البناء المحلية (SDK/NDK تُدار عبر buildozer)
log_level = 2
