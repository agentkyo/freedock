# FreeDock v0.4 — Universal Linux & Windows, Redesigned Customization UI, and GitHub Auto-Updater

**Date:** 2026-12-28
**Target version:** `0.4.0`

## Intent & Why

FreeDock (v0.3.1) was built and tested primarily on Windows. The goal of this milestone is to make FreeDock work seamlessly on **both Windows 10/11 and any Linux distribution (X11 and Wayland)**, significantly elevate the **configuration and customization experience** (icons, colors, gradients, animations, settings layout), and add **automatic & manual updates directly from GitHub Releases**.

## Approaches Considered

### Linux Packaging & Self-Update Distribution
1. **Universal AppImage (Linux x86_64) + Portable `.zip` (Windows x64) — Chosen**
   - *Pros:* Runs on any Linux distro (Arch/Omarchy, Ubuntu/Debian, Fedora, openSUSE, NixOS, etc.) with zero Python/Qt/PortAudio dependency conflicts; self-updating is a single atomic file replacement on Linux (`APPIMAGE`) and a clean folder swap on Windows.
   - *Trade-offs:* Larger download (~90–120 MB) and dual-OS build jobs in GitHub Actions.
2. **Managed Python `venv` on Linux + `.zip` on Windows — Rejected**
   - *Trade-offs:* Fragile across distros (Python versions, PEP 668, missing `libportaudio`/`libhidapi`/Qt system libraries).
3. **Flatpak on Linux + `.zip` on Windows — Rejected**
   - *Trade-offs:* Sandbox blocks direct `/dev/hidraw`, `/dev/uinput`, compositor IPC (`hyprctl`, `swaymsg`, `niri`), and direct GitHub Releases self-updating.

## Goals

### 1. Universal Linux & Windows Parity
- **Multi-compositor Linux backend (`src/freedock/platform/linux.py`):**
  - Expand `foreground_process()` to support Hyprland (`hyprctl`), Sway (`swaymsg`), Niri (`niri msg`), KDE Wayland (`kdotool`), GNOME Wayland (`gdbus` / `org.gnome.Shell`), and X11 (`xdotool`, `xprop`).
  - Expand terminal detection in `integrations/ai.py` (`ghostty`, `foot`, `wezterm`, `kitty`, `alacritty`, `konsole`, `gnome-terminal`, `xfce4-terminal`, `xterm`, `x-terminal-emulator`).
  - Add `pactl` fallback to `set_volume()` alongside `wpctl`.
  - Read Linux CPU/GPU temperatures in `integrations/system_stats.py` via `psutil.sensors_temperatures()` and sysfs `hwmon`.
- **Cross-platform USB software reset (`src/freedock/device/usbreset.py`):**
  - Implement Linux USB reset via `USBDEVFS_RESET` ioctl on `/dev/bus/usb/<bus>/<dev>` matching the N4 VID:PID (works without root with the udev rule `TAG+="uaccess"` on `SUBSYSTEM=="usb"`), with `pkexec` fallback if permission is denied.
- **Zero-config Linux Soundboard (`src/freedock/soundboard/mixer.py`):**
  - On Linux (PipeWire/PulseAudio), auto-create/reuse a virtual null-sink (`FreeDock Virtual Mic`, `pactl load-module module-null-sink`) and clean it up on exit so Soundboard works out-of-the-box without external virtual cable software.
- **Cross-platform Process & Game Matching (`src/freedock/engine.py`):**
  - Match `auto_switch` rules and `GAME_PROCESSES` against both process `name` and `cmdline` executable basenames (case-insensitive) so Steam/Proton `.exe` games and native Linux processes trigger automatic page switches and game lighting reliably.
- **Built-in Linux Preset Page (`src/freedock/presets.py`):**
  - Add a dedicated `linux` preset page (`platform="linux"`, registered in `NEW_PAGES`) with universal Linux actions (Terminal, Files, Overview/Launcher, Screenshot, Lock, Clipboard, System Monitor, Workspaces, Zoom, Window snap/tile).
- **Linux AppImage Packaging & Unified Release CI:**
  - Add `packaging/linux/build_appimage.py` (PyInstaller onedir + AppDir + `appimagetool` -> `FreeDock-linux-x86_64.AppImage`) with proper PNG icon, `freedock.desktop`, and `AppRun`.
  - Add `freedock setup-linux` CLI helper (installs udev rules, desktop entry, and icon even when running from an AppImage).
  - Update `.github/workflows/release.yml` to build and publish `FreeDock-windows-x64.zip`, `FreeDock-linux-x86_64.AppImage`, and `SHA256SUMS.txt` on both `main` (nightly) and `v*` tags (stable).
  - Update `packaging/linux/install.sh` (add `zypper`, Fedora `portaudio`, install PNG app icon, fix `.desktop` `Icon=freedock`).

### 2. GitHub Auto-Updater (Windows & Linux)
- **Updater engine (`src/freedock/updater.py`):**
  - Checks GitHub Releases API (`https://api.github.com/repos/agentkyo/freedock/releases`) for the configured channel (`stable` or `nightly`).
  - Semantic version comparison for `stable` (`vX.Y.Z`); commit/published timestamp comparison for `nightly` (using `build_info.json` embedded at build time).
  - Selects the right asset for the current OS (`FreeDock-linux-x86_64.AppImage` on Linux, `FreeDock-windows-x64.zip` on Windows) and verifies SHA-256 against `SHA256SUMS.txt` when present.
  - Streams download with progress callback and validates file integrity (ELF/AppImage magic on Linux; valid zip containing `FreeDock.exe` on Windows).
  - Safe self-replacement and relaunch:
    - **Linux AppImage (`APPIMAGE` env var):** atomic `os.replace` with `chmod +x` and relaunch.
    - **Windows frozen exe (`sys.frozen`):** extract to staging folder, spawn detached updater helper that waits for current PID to exit, replaces binaries (preserving `%APPDATA%\FreeDock`), and relaunches `FreeDock.exe`.
    - **Source / editable checkout:** never clobbers git working trees; informs user / offers release download link (or updates cleanly only in managed venvs).
- **Settings & UX:**
  - Persist `settings.updates`: `{"enabled": True, "auto_download": True, "channel": "stable", "last_check": 0}`.
  - Silent background check ~4 seconds after GUI launch (never blocks startup; fails quietly when offline).
  - Non-intrusive top-bar update banner when a new version is ready or downloading.
  - Dedicated **Settings → Updates** panel showing current vs available version, release notes, channel selector (`Stable` / `Nightly`), auto-check & auto-install toggles, progress bar, **"Check for updates"** button, and **"Force update now"** button.

### 3. Upgraded Configuration & Customization UX/UI
- **Visual design refresh (`src/freedock/gui/theme.py`, `src/freedock/gui/main_window.py`):**
  - Refined layered dark design system (`#0b0e14` base, `#121620` panels, `#191f2e` elevated cards, crisp `#262e42` hairline borders, improved typography hierarchy, pill badges, smooth focus/hover states).
  - **Sidebar Settings Dialog:** replace the cramped horizontal tab bar with a left navigation rail (Lucide icons + labels: General, Theme & Looks, Updates, Integrations, Notifications & Lights, Soundboard, Weather) paired with a spacious scrollable content stack.
- **Upgraded Icon Picker (`src/freedock/gui/icon_picker.py`):**
  - Category filter chips (All, Favorites, Recent, Media, System, Games, Navigation, Devices, Communication, Weather, Shapes, Dev & AI).
  - Multilingual keyword search (PT/ES/EN aliases mapped onto Lucide names and tags).
  - Interactive icon tint color preview, Favorites (star toggle), and Recently Used icons persisted in `settings.json`.
- **Expanded Colors, Gradients & Theme Presets (`src/freedock/gui/theme.py`, `src/freedock/gui/style_widgets.py`):**
  - 16 curated key color palettes (Midnight, Neon, Cyberpunk, Catppuccin, Nord, Mint, Ember, Racing, Gold, Ocean, Sunset, Sakura, Matrix, Crimson, Carbon, Mono).
  - 1-click **Global Theme Presets** in Settings → Theme & Looks (Default Dark, Cyberpunk Neon, Nord Frost, Racing Carbon, Minimal Matte, Sunset Glass).
  - Visual **Gradient Direction Picker** (4 graphical buttons: Diagonal, Vertical, Horizontal, Radial) and enhanced `ColorButton` with hex display & quick hex edit.
- **New Animations & Live Animated Gallery (`src/freedock/render/painter.py`, `src/freedock/style.py`, `src/freedock/gui/style_widgets.py`):**
  - Add 4 new tile animations (18 total): `neon`, `bounce`, `glitch`, `equalizer`.
  - Add `AnimationGallery` widget showing clickable live-animated miniature previews rendered with `painter.render()` so users see each animation in real time before selecting it.
  - Reorganize the right-hand `Inspector` into clean card sections (Appearance, Style & Animation, Live Widget, Actions) with clearer visual grouping.

## Non-Goals & Anti-Goals
- **Non-goals:** macOS support, new hardware deck protocols (N3/AKP05), paid code-signing certificates.
- **Anti-goals:** Breaking v0.3.1 `profile.json` or `settings.json` compatibility; blocking GUI startup on network requests; mutating a developer's git working tree during auto-update.

## Left to the Builder
- Exact widget pixel dimensions and animation frame intervals within the design system tokens.
- Exact Lucide icon category heuristic rules and PT/ES search alias dictionary coverage.
- Exact PyInstaller hidden imports for Linux AppImage bundling.
