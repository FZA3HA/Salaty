# Salaty — one repo: Windows, Linux and Android

Salaty is a prayer-times tray app (Egyptian General Authority of Survey method,
fully offline after the first location lookup). This repository ships to
Windows and Linux desktops, and the same core engine is reused for Android.

## Repository layout

| Path | What |
| --- | --- |
| `main.py` | Desktop entry point (Windows / Linux) |
| `app/` | Shared core + UI: `prayer_times.py`, `reminders.py`, `hijri.py`, `config.py`, `ui/` |
| `app/ui/` | Main window, Settings, glass popup, full-screen adhan screen |
| `app/autostart.py` | Platform autostart: Windows registry, Linux `.desktop` |
| `build_exe.py` | PyInstaller build for the current desktop OS |
| `.github/workflows/build.yml` | CI: builds Windows + Linux binaries on every `v*` tag |
| `.github/workflows/android.yml` | CI: builds the Android APK on every `v*` tag |
| `mobile/` | Kivy app for Android sharing the same `app/` core |
| `assets/` | Logo (transparent PNG), icons, bundled adhan audio |

## Desktop builds

```bash
pip install -r requirements.txt pyinstaller
python build_exe.py        # dist/Salaty.exe on Windows, dist/Salaty elsewhere
```

Or push a tag and let GitHub Actions build both operating systems:

```bash
git tag v2.2.0 && git push origin v2.2.0
```

### Platform notes

- **Windows** — tray icon, registry autostart, acrylic glass popups, global
  stop-adhan hotkey (default `Ctrl+H`).
- **Linux** — autostart via `~/.config/autostart/salaty.desktop`; tray uses
  AppIndicator (install `libappindicator3-1` on Debian/Ubuntu). Glass/acrylic
  and the global hotkey are Windows-only and degrade gracefully.

## Mobile

### Android (Kivy — shares the Python core)

`mobile/main.py` is the mobile app (Kivy): today's times with the next prayer
highlighted, a live countdown, Gregorian + Hijri dates, per-device location
settings persisted on the device, and an Arabic/English toggle. Arabic is
shaped with `arabic_reshaper` + `python-bidi` and rendered with the bundled
Amiri font (`mobile/fonts/`). It imports the exact same `app/` engine.

```bash
pip install -r mobile/requirements.txt
python mobile/main.py      # preview on desktop
```

APK packaging uses [Buildozer](https://github.com/kivy/buildozer) on
Linux (needs the Android SDK/NDK), or the **Build Android APK**
GitHub Actions workflow (`.github/workflows/android.yml`), which copies
`app/` + `assets/` beside the entry point, runs `buildozer android debug`,
and uploads the APK as a workflow artifact. Remaining mobile work:

- background adhan playback + exact alarm scheduling (Android 12+ needs
  `SCHEDULE_EXACT_ALARM` permission)
- local notifications when the app is closed
- packaging `assets/` audio with the app

### iOS

iOS is **intentionally not included** in this repository for now — only
Windows, Linux and Android are shipped. The `mobile/` Kivy app is packaged
for Android only (see the Android workflow above).

## Sharing one engine everywhere

`app/prayer_times.py`, `app/hijri.py`, `app/reminders.py` and `app/config.py`
have **no GUI or OS dependencies** — they are the single source of truth for
times, Hijri dates, reminders and settings on every platform. UI layers
(CustomTkinter on desktop, Kivy on mobile) only render what the core computes.

## Publishing this repository

This folder is ready to push as-is:

```bash
git init
git add -A
git commit -m "Salaty 2.2.0 — prayer times for Windows, Linux and Android"
git branch -M main
git remote add origin https://github.com/<your-username>/Salaty.git
git push -u origin main
```

Create `Salaty` as a **public** repository on GitHub first (or with
`gh repo create Salaty --public --source=. --push` if the GitHub CLI is
installed), then tag `v2.2.0` to trigger the Windows/Linux desktop builds
and the Android APK build.
