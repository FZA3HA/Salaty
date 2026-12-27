# Salaty — one repo, every platform

Salaty is a prayer-times tray app (Egyptian General Authority of Survey method,
fully offline after the first location lookup). This repository is structured so
**one codebase** ships to every desktop OS, and the same core engine is reused
for mobile.

## Repository layout

| Path | What |
| --- | --- |
| `main.py` | Desktop entry point (Windows / Linux / macOS) |
| `app/` | Shared core + UI: `prayer_times.py`, `reminders.py`, `hijri.py`, `config.py`, `ui/` |
| `app/ui/` | Main window, Settings, glass popup, full-screen adhan screen |
| `app/autostart.py` | Platform autostart: Windows registry, Linux `.desktop`, macOS LaunchAgent |
| `build_exe.py` | PyInstaller build for the current desktop OS |
| `.github/workflows/build.yml` | CI: builds Windows + Linux + macOS binaries on every `v*` tag |
| `mobile/` | Kivy skeleton for Android sharing the same `app/` core |
| `assets/` | Logo (transparent PNG), icons, bundled adhan audio |

## Desktop builds

```bash
pip install -r requirements.txt pyinstaller
python build_exe.py        # dist/Salaty.exe on Windows, dist/Salaty elsewhere
```

Or push a tag and let GitHub Actions build all three operating systems:

```bash
git tag v2.2.0 && git push origin v2.2.0
```

### Platform notes

- **Windows** — tray icon, registry autostart, acrylic glass popups, global
  stop-adhan hotkey (default `Ctrl+H`).
- **Linux** — autostart via `~/.config/autostart/salaty.desktop`; tray uses
  AppIndicator (install `libappindicator3-1` on Debian/Ubuntu). Glass/acrylic
  and the global hotkey are Windows-only and degrade gracefully.
- **macOS** — autostart via a LaunchAgent plist in
  `~/Library/LaunchAgents/com.fza3ha.salaty.plist`; tray via pystray.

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
Linux/macOS (needs the Android SDK/NDK), or the **Build Android APK**
GitHub Actions workflow (`.github/workflows/android.yml`), which copies
`app/` + `assets/` beside the entry point, runs `buildozer android debug`,
and uploads the APK as a workflow artifact. Remaining mobile work:

- background adhan playback + exact alarm scheduling (Android 12+ needs
  `SCHEDULE_EXACT_ALARM` permission)
- local notifications when the app is closed
- packaging `assets/` audio with the app

### iOS

The same Kivy app (`mobile/main.py`) targets iOS through
[kivy-ios](https://github.com/kivy/kivy-ios): the `.github/workflows/ios.yml`
workflow runs on a macOS runner, builds the Kivy recipes, generates the Xcode
project, and packages an **unsigned** `.ipa` artifact (usable via sideload
resigning). Installing on a real device, TestFlight, and the App Store
require a Mac with Xcode and a paid Apple Developer account for signing.
The app core (`app/`) is platform-independent Python, so the timing engine
carries over unchanged; the tray, autostart, and glass code paths are
desktop-only and are already guarded by platform checks.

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
git commit -m "Salaty 2.2.0 — prayer times for Windows, Linux, macOS, Android"
git branch -M main
git remote add origin https://github.com/<your-username>/Salaty.git
git push -u origin main
```

Create `Salaty` as a **public** repository on GitHub first (or with
`gh repo create Salaty --public --source=. --push` if the GitHub CLI is
installed), then tag `v2.2.0` to trigger the three-OS build.
