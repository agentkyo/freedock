# FreeDock v0.4 — Universal Linux & Windows, Redesigned Customization UI, and GitHub Auto-Updater Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Upgrade FreeDock to v0.4.0 with full universal Linux + Windows parity (including AppImage distribution), a redesigned customization & settings UI (categories/favorites icon picker, 16 palettes + global themes, visual gradient picker, 4 new animations with live animated gallery, sidebar settings), and a built-in GitHub Releases auto-updater (startup check, auto-download/install, manual & force update).

**Architecture:** Three cohesive pillars layered cleanly onto the existing Python 3.11 + PySide6 codebase without breaking existing profiles or settings: (1) cross-platform Linux runtime parity (multi-compositor window detection, `USBDEVFS_RESET` ioctl, PipeWire/PulseAudio virtual mic sink, Proton/Linux process matching, built-in `linux` preset page, AppImage packaging + dual-OS release CI), (2) a pure-stdlib `updater.py` engine backed by GitHub Releases + `SHA256SUMS.txt` with atomic AppImage replacement on Linux and detached staging swap on Windows, and (3) modular PySide6 customization widgets (`icon_picker.py`, `style_widgets.py`, `updates_panel.py`) integrated into a refreshed layered-dark `MainWindow`, `Inspector`, and sidebar `SettingsDialog`.

**Tech Stack:** Python 3.11+, PySide6, psutil, evdev (Linux), sounddevice, numpy, PyInstaller + appimagetool (CI packaging), pytest (`QT_QPA_PLATFORM=offscreen`).

**Spec:** [2026-12-28-linux-ui-updater-design.md](file:///home/agentkyo/Projects/freedock/docs/superpowers/specs/2026-12-28-linux-ui-updater-design.md)

## Global Constraints

- Python `>=3.11`, PySide6 `>=6.6`; do **not** add mandatory third-party runtime dependencies (`urllib.request`, `hashlib`, `zipfile`, `fcntl`, `tempfile`, `subprocess`, `json` from stdlib only).
- 100% backward compatibility with existing v0.3.1 `profile.json` and `settings.json` files (missing keys fall back to sensible defaults).
- Every new UI string must exist in English (`en`), Portuguese (`pt`), and Spanish (`es`) via `tools/locales_v05.py` + `tools/gen_locales.py`.
- All unit and GUI tests must run headless with `QT_QPA_PLATFORM=offscreen` and must never open real USB devices, audio devices, or live network connections.
- Never mutate or overwrite a git source checkout during auto-update.

## Review Focus

- **Corrupted or tampered update download:** SHA-256 mismatch or truncated AppImage/zip must abort before touching the running binary — pinned in Task 4 (`test_download_rejects_bad_sha256`, `test_apply_rejects_corrupt_archive`).
- **Source/git checkout protection during self-update:** Running from a git checkout must report `InstallKind.SOURCE` and never overwrite source files — pinned in Task 4 (`test_detect_install_kind_source`, `test_apply_update_refuses_source_checkout`).
- **Linux Proton/Wine process matching & missing compositor tools:** `running_process_names()` must match `.exe` names inside `cmdline` even when `name` is `wine64-preloader` or truncated to 15 chars, and `foreground_process()` must return `None` cleanly when no compositor CLI is installed — pinned in Task 1 (`test_foreground_process_no_tools`) and Task 2 (`test_running_process_names_matches_proton_cmdline`).
- **Offline / GitHub API rate-limit / malformed release JSON:** Startup check must return a structured error or `None` cleanly without raising, blocking, or corrupting settings — pinned in Task 4 (`test_check_for_update_offline_and_http_error`).
- **Legacy v0.3.1 `settings.json` and `profile.json` loading:** Loading older config files without `updates`, `favorite_icons`, `recent_icons`, or the `linux` preset page must preserve existing data and populate new defaults cleanly — pinned in Task 2 (`test_add_new_presets_adds_linux_page`) and Task 4 (`test_settings_legacy_load_defaults`).

---

### Task 1: Universal Linux Platform Backend, Terminals & Temperature Sensors

**Files:**
- Modify: `src/freedock/platform/linux.py`
- Modify: `src/freedock/integrations/ai.py`
- Modify: `src/freedock/integrations/system_stats.py`
- Test: `tests/test_linux_platform.py`

**Interfaces:**
- Consumes: existing `freedock.platform.linux`, `freedock.integrations.ai._in_terminal_linux`, `freedock.integrations.system_stats.SystemStats`.
- Produces:
  - `linux.foreground_process() -> str | None` supporting Hyprland (`hyprctl`), Sway (`swaymsg`), Niri (`niri msg`), KDE (`kdotool`), GNOME Wayland (`gdbus`), and X11 (`xdotool`, `xprop`).
  - `linux.set_volume(level: float) -> None` supporting both `wpctl` and `pactl`.
  - `ai._in_terminal_linux(title: str, cmd: list[str]) -> list[str]` recognizing `ghostty`, `foot`, `wezterm`, `kitty`, `alacritty`, `konsole`, `gnome-terminal`, `xfce4-terminal`, `x-terminal-emulator`, `xterm`.
  - `system_stats.read_linux_temps() -> tuple[float | None, float | None]` returning `(cpu_temp, gpu_temp)` from `psutil.sensors_temperatures()`.

- [ ] **Step 1: Write failing tests in `tests/test_linux_platform.py`**

```python
from unittest.mock import patch, MagicMock
from freedock.platform import linux
from freedock.integrations import ai, system_stats


def test_foreground_process_hyprland():
    with patch.dict("os.environ", {"HYPRLAND_INSTANCE_SIGNATURE": "sig"}, clear=False), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/hyprctl" if x == "hyprctl" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout='{"pid": 4242}')), \
         patch("psutil.Process", return_value=MagicMock(name=lambda: "firefox")):
        assert linux.foreground_process() == "firefox"


def test_foreground_process_sway():
    tree = '{"focused": false, "nodes": [{"focused": true, "pid": 777}]}'
    with patch.dict("os.environ", {"SWAYSOCK": "/run/sway.sock"}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/swaymsg" if x == "swaymsg" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout=tree)), \
         patch("psutil.Process", return_value=MagicMock(name=lambda: "kitty")):
        assert linux.foreground_process() == "kitty"


def test_foreground_process_niri():
    out = '{"pid": 888, "app_id": "steam"}'
    with patch.dict("os.environ", {"NIRI_SOCKET": "/run/niri.sock"}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/niri" if x == "niri" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout=out)), \
         patch("psutil.Process", return_value=MagicMock(name=lambda: "steam")):
        assert linux.foreground_process() == "steam"


def test_foreground_process_no_tools():
    with patch.dict("os.environ", {}, clear=True), patch("shutil.which", return_value=None):
        assert linux.foreground_process() is None


def test_set_volume_pactl_fallback():
    with patch("shutil.which", side_effect=lambda x: "/usr/bin/pactl" if x == "pactl" else None), \
         patch("subprocess.run") as run:
        linux.set_volume(0.65)
        run.assert_called_once_with(["pactl", "set-sink-volume", "@DEFAULT_SINK@", "65%"], check=False)


def test_in_terminal_linux_prefers_modern_terminals():
    with patch("shutil.which", side_effect=lambda x: "/usr/bin/ghostty" if x == "ghostty" else None):
        cmd = ai._in_terminal_linux("Claude Code", ["claude"])
        assert cmd == ["ghostty", "--title=Claude Code", "-e", "claude"]


def test_read_linux_temps_extracts_cpu_and_gpu():
    entry = MagicMock(current=62.5)
    gpu_entry = MagicMock(current=54.0)
    fake = {"k10temp": [entry], "amdgpu": [gpu_entry]}
    with patch("psutil.sensors_temperatures", return_value=fake, create=True):
        cpu_t, gpu_t = system_stats.read_linux_temps()
        assert cpu_t == 62.5 and gpu_t == 54.0
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_linux_platform.py -v`
Expected: FAIL on Sway/Niri foreground detection, `pactl` fallback, `ghostty` terminal, and `read_linux_temps`.

- [ ] **Step 3: Implement multi-compositor `foreground_process()`, `set_volume()` pactl fallback, modern Linux terminals, and `read_linux_temps()`**

- In `src/freedock/platform/linux.py`:
  - Check compositor-specific fast paths first based on env vars (`HYPRLAND_INSTANCE_SIGNATURE` -> `hyprctl activewindow -j`, `SWAYSOCK` -> recursive focused-node search on `swaymsg -t get_tree`, `NIRI_SOCKET` -> `niri msg -j focused-window`), then `kdotool`, `xdotool`, `xprop` (`_NET_ACTIVE_WINDOW` + `_NET_WM_PID`), and finally GNOME Shell `gdbus` if `GNOME` in `XDG_CURRENT_DESKTOP`. Wrap subprocess calls with `timeout=1` and catch `(OSError, subprocess.SubprocessError, ValueError, KeyError, psutil.Error)`.
  - In `set_volume(level: float)`: clamp `0.0..1.0`; use `wpctl` if present, else `pactl set-sink-volume @DEFAULT_SINK@ <pct>%`.
- In `src/freedock/integrations/ai.py`:
  - Update `_in_terminal_linux` to check `$TERMINAL` if set, then `ghostty`, `foot`, `wezterm`, `kitty`, `alacritty`, `konsole`, `gnome-terminal`, `xfce4-terminal`, `x-terminal-emulator`, `xterm` with accurate flags per terminal.
- In `src/freedock/integrations/system_stats.py`:
  - Add `read_linux_temps() -> tuple[float | None, float | None]` reading `psutil.sensors_temperatures()` (matching CPU keys `coretemp`, `k10temp`, `zenpower`, `acpitz`, `cpu_thermal`; GPU keys `amdgpu`, `nouveau`, `radeon`, `i915`, `xe`), and populate `self.data["cpu_temp"]` and fallback `self.data["gpu_temp"]` in `_run()`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_linux_platform.py -v`
Expected: All 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_linux_platform.py src/freedock/platform/linux.py src/freedock/integrations/ai.py src/freedock/integrations/system_stats.py
git commit -m "feat(linux): expand compositor detection, terminal list, pactl volume, and temp sensors"
```

---

### Task 2: Linux USB Reset, Proton/Linux Process Matching & Built-in Linux Preset Page

**Files:**
- Modify: `src/freedock/device/usbreset.py`
- Modify: `src/freedock/engine.py`
- Modify: `src/freedock/presets.py`
- Test: `tests/test_linux_parity.py`

**Interfaces:**
- Consumes: `freedock.device.layout.Model`, `freedock.profile.Profile`, `freedock.presets.NEW_PAGES`.
- Produces:
  - `usbreset.find_linux_usb_devnodes(model: Model, sysfs_root: Path = Path("/sys/bus/usb/devices")) -> list[Path]`
  - `usbreset.restart(model: Model) -> bool` working on both Windows (`pnputil`) and Linux (`USBDEVFS_RESET` ioctl, with `pkexec` sysfs fallback).
  - `engine.running_process_names() -> set[str]` returning lowercased process names AND executable basenames from `cmdline` (e.g. `acs.exe` from `Z:\...\acs.exe` or `/.../acs.exe`).
  - `presets.linux(lang: str) -> Page` (`id="linux"`, `platform="linux"`) registered in `NEW_PAGES["linux"]` and included in `build_default_profile(lang)`.

- [ ] **Step 1: Write failing tests in `tests/test_linux_parity.py`**

```python
from pathlib import Path
from unittest.mock import patch, MagicMock
from freedock.device.layout import N4
from freedock.device import usbreset
from freedock import engine, presets
from freedock.profile import Profile


def test_find_linux_usb_devnodes(tmp_path):
    dev = tmp_path / "1-4"
    dev.mkdir()
    (dev / "idVendor").write_text("6602\n")
    (dev / "idProduct").write_text("1001\n")
    (dev / "busnum").write_text("1\n")
    (dev / "devnum").write_text("12\n")
    nodes = usbreset.find_linux_usb_devnodes(N4, sysfs_root=tmp_path)
    assert nodes == [Path("/dev/bus/usb/001/012")]


def test_linux_usb_restart_calls_ioctl(tmp_path):
    fake_node = tmp_path / "usb001"
    fake_node.write_bytes(b"")
    with patch("sys.platform", "linux"), \
         patch.object(usbreset, "find_linux_usb_devnodes", return_value=[fake_node]), \
         patch("fcntl.ioctl", create=True) as ioctl:
        assert usbreset.restart(N4) is True
        assert ioctl.call_count == 1
        assert ioctl.call_args.args[1] == usbreset.USBDEVFS_RESET


def test_running_process_names_matches_proton_cmdline():
    p1 = MagicMock(info={"name": "wine64-preloader", "cmdline": ["Z:\\Games\\AssettoCorsa\\acs.exe", "--race"]})
    p2 = MagicMock(info={"name": "EuroTrucks2.exe"[:15], "cmdline": ["/steam/eurotrucks2.exe"]})
    p3 = MagicMock(info={"name": "firefox", "cmdline": ["/usr/lib/firefox/firefox"]})
    with patch("psutil.process_iter", return_value=[p1, p2, p3]):
        names = engine.running_process_names()
        assert "acs.exe" in names
        assert "eurotrucks2.exe" in names
        assert "firefox" in names


def test_linux_preset_page_exists_and_migrates():
    p = presets.linux("pt")
    assert p.id == "linux"
    assert p.platform == "linux"
    assert len(p.keys) == 10 and len(p.zones) == 4 and len(p.knobs) == 4
    legacy = Profile(pages=[presets.daily("en")], seen_presets=["daily"])
    assert presets.add_new_presets(legacy, "en") is True
    assert any(pg.id == "linux" for pg in legacy.pages)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_linux_parity.py -v`
Expected: FAIL (`find_linux_usb_devnodes`, `running_process_names`, `presets.linux` not defined).

- [ ] **Step 3: Implement Linux USB reset, `running_process_names()`, and `presets.linux()`**

- In `src/freedock/device/usbreset.py`:
  - Define `USBDEVFS_RESET = 21780` (`_IO('U', 20)`).
  - Implement `find_linux_usb_devnodes(model, sysfs_root=Path("/sys/bus/usb/devices"))`: scan children with `idVendor`, `idProduct`, `busnum`, `devnum`; match `int(vid, 16) == model.vendor_id` and `int(pid, 16) == model.product_id`; return `[Path(f"/dev/bus/usb/{bus:03d}/{dev:03d}")]`.
  - In `restart(model)`: on Linux, open each node with `os.O_WRONLY` and run `fcntl.ioctl(fd, USBDEVFS_RESET, 0)`. If `PermissionError` and `pkexec` is available, fall back to toggling `authorized` (`0` then `1`) via `pkexec sh -c ...`.
- In `src/freedock/engine.py`:
  - Implement `running_process_names() -> set[str]` iterating `psutil.process_iter(["name", "cmdline"])`, collecting lowercased `name`, plus for each arg in `cmdline` that looks like a path or ends with `.exe` (splitting on both `/` and `\`), collecting its lowercased basename.
  - Use `running_process_names()` in `Engine._auto_switch()`.
- In `src/freedock/presets.py`:
  - Add `linux(lang: str) -> Page` with `id="linux"`, `platform="linux"`, `icon="terminal"`, `accent="#22c55e"`, with keys for Terminal, Files, Launcher, Screenshot, Lock, Clipboard, System Monitor, Kill/Close Window, Show Desktop/Overview, Browser; zones for Workspaces, Zoom, Window Tile, Page Name; and matching knobs.
  - Register `NEW_PAGES["linux"] = linux` and ensure `build_default_profile()` includes `linux` (via `NEW_PAGES`).

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_linux_parity.py tests/test_model.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_linux_parity.py src/freedock/device/usbreset.py src/freedock/engine.py src/freedock/presets.py
git commit -m "feat(linux): add USBDEVFS_RESET, Proton process matching, and Linux preset page"
```

---

### Task 3: Zero-Config PipeWire/PulseAudio Virtual Cable for Linux Soundboard

**Files:**
- Modify: `src/freedock/soundboard/mixer.py`
- Test: `tests/test_linux_soundboard.py`

**Interfaces:**
- Consumes: `freedock.soundboard.mixer.Mixer`, `pactl` CLI on Linux.
- Produces:
  - `mixer.LINUX_VIRTUAL_SINK = "freedock_virtual_mic"`
  - `mixer.LINUX_VIRTUAL_DESC = "FreeDock Virtual Mic"`
  - `mixer.ensure_linux_virtual_cable() -> int | None` (returns loaded module index if newly created, `None` if already exists or `pactl` unavailable).
  - `mixer.teardown_linux_virtual_cable(module_id: int | None) -> None`
  - `Mixer.find_cable()` recognizes `FreeDock Virtual Mic` / `freedock_virtual_mic` and creates it automatically on Linux when no cable is present.
  - `Mixer.cable_capture_name(render_name)` maps `FreeDock Virtual Mic` -> `Monitor of FreeDock Virtual Mic`.

- [ ] **Step 1: Write failing tests in `tests/test_linux_soundboard.py`**

```python
from unittest.mock import patch, MagicMock
from freedock.soundboard import mixer


def test_ensure_linux_virtual_cable_loads_null_sink_when_absent():
    with patch("shutil.which", return_value="/usr/bin/pactl"), \
         patch("subprocess.run", side_effect=[
             MagicMock(stdout="1\talsa_output.pci\t...\n", returncode=0),
             MagicMock(stdout="42\n", returncode=0),
         ]) as run:
        mod_id = mixer.ensure_linux_virtual_cable()
        assert mod_id == 42
        assert "module-null-sink" in run.call_args_list[1].args[0]


def test_ensure_linux_virtual_cable_reuses_existing():
    with patch("shutil.which", return_value="/usr/bin/pactl"), \
         patch("subprocess.run", return_value=MagicMock(stdout="5\tfreedock_virtual_mic\t...\n", returncode=0)) as run:
        assert mixer.ensure_linux_virtual_cable() is None
        assert run.call_count == 1


def test_cable_capture_name_linux():
    assert mixer.Mixer.cable_capture_name("FreeDock Virtual Mic") == "Monitor of FreeDock Virtual Mic"


def test_teardown_linux_virtual_cable_unloads_module():
    with patch("shutil.which", return_value="/usr/bin/pactl"), patch("subprocess.run") as run:
        mixer.teardown_linux_virtual_cable(42)
        run.assert_called_once_with(["pactl", "unload-module", "42"], capture_output=True, text=True, timeout=3, check=False)
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_linux_soundboard.py -v`
Expected: FAIL (`ensure_linux_virtual_cable` not defined).

- [ ] **Step 3: Implement Linux virtual cable lifecycle in `src/freedock/soundboard/mixer.py`**

- Add `"FreeDock Virtual Mic"` and `"freedock_virtual_mic"` to `CABLES`.
- Implement `ensure_linux_virtual_cable()` checking `pactl list short sinks` and running `pactl load-module module-null-sink sink_name=freedock_virtual_mic sink_properties=device.description=FreeDock_Virtual_Mic` if absent; implement `teardown_linux_virtual_cable(module_id)`.
- In `Mixer.start()` (on Linux, when not in `FREEDOCK_NO_AUDIO`), call `ensure_linux_virtual_cable()` and store `self._linux_cable_module`. In `Mixer.stop()`, call `teardown_linux_virtual_cable(self._linux_cable_module)` and clear it.
- Update `Mixer.cable_capture_name()` for `FreeDock Virtual Mic` / `freedock_virtual_mic`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_linux_soundboard.py tests/test_soundboard.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_linux_soundboard.py src/freedock/soundboard/mixer.py
git commit -m "feat(linux): auto-create PipeWire/PulseAudio virtual mic sink for soundboard"
```

---

### Task 4: GitHub Releases Auto-Updater Engine & Settings Persistence

**Files:**
- Create: `src/freedock/updater.py`
- Modify: `src/freedock/settings.py`
- Test: `tests/test_updater.py`

**Interfaces:**
- Consumes: `freedock.__version__`, `freedock.settings.Settings`, stdlib (`urllib.request`, `hashlib`, `zipfile`, `tempfile`, `subprocess`, `json`).
- Produces:
  - `Settings.updates: dict[str, Any]` (`{"enabled": True, "auto_download": True, "channel": "stable", "last_check": 0}`)
  - `Settings.favorite_icons: list[str]` and `Settings.recent_icons: list[str]` (used by Task 7)
  - `updater.InstallKind` (`Enum`: `APPIMAGE`, `WINDOWS_FROZEN`, `VENV`, `SOURCE`)
  - `updater.ReleaseInfo` (dataclass: `tag`, `version`, `title`, `notes`, `published_at`, `prerelease`, `commit`, `asset_name`, `asset_url`, `asset_size`, `checksum_url`, `html_url`)
  - `updater.UpdateResult` (dataclass: `status`: `"up_to_date" | "available" | "error"`, `current_version`, `release: ReleaseInfo | None`, `error: str = ""`)
  - `updater.parse_version(tag: str) -> tuple[int, ...]`
  - `updater.is_newer(current_version: str, release: ReleaseInfo, current_commit: str = "") -> bool`
  - `updater.detect_install_kind() -> InstallKind`
  - `updater.parse_sha256sums(text: str) -> dict[str, str]`
  - `updater.check_for_update(channel: str = "stable", current_version: str = ..., current_commit: str = ..., fetcher=...) -> UpdateResult`
  - `updater.download_and_verify(release: ReleaseInfo, dest_dir: Path, progress_cb=None, downloader=...) -> Path`
  - `updater.apply_update(downloaded: Path, install_kind: InstallKind | None = None, target_path: Path | None = None, relaunch: bool = True) -> tuple[bool, str]`

- [ ] **Step 1: Write failing tests in `tests/test_updater.py`**

```python
import hashlib
import json
import zipfile
from pathlib import Path
from unittest.mock import patch
import pytest

from freedock.settings import Settings
from freedock import updater


def test_settings_legacy_load_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr("freedock.settings.config_dir", lambda: tmp_path)
    (tmp_path / "settings.json").write_text(json.dumps({"language": "pt"}), encoding="utf-8")
    s = Settings.load()
    assert s.language == "pt"
    assert s.updates["enabled"] is True
    assert s.updates["channel"] == "stable"
    assert s.favorite_icons == []
    assert s.recent_icons == []


def test_parse_version_and_is_newer():
    assert updater.parse_version("v0.4.0") == (0, 4, 0)
    assert updater.parse_version("0.3.1") == (0, 3, 1)
    rel = updater.ReleaseInfo("v0.4.0", "0.4.0", "FreeDock v0.4.0", "notes", "2026-12-28T00:00:00Z",
                              False, "", "FreeDock-linux-x86_64.AppImage", "https://example/app", 100, None, "https://example")
    assert updater.is_newer("0.3.1", rel) is True
    assert updater.is_newer("0.4.0", rel) is False
    nightly = updater.ReleaseInfo("nightly", "nightly", "Nightly build (abcdef1)", "", "2026-12-28T00:00:00Z",
                                  True, "abcdef1", "FreeDock-linux-x86_64.AppImage", "https://example/app", 100, None, "https://example")
    assert updater.is_newer("0.4.0", nightly, current_commit="1234567") is True
    assert updater.is_newer("0.4.0", nightly, current_commit="abcdef1") is False


def test_check_for_update_selects_platform_asset():
    payload = [
        {"tag_name": "v0.5.0", "name": "FreeDock v0.5.0", "body": "Changelog", "published_at": "2026-12-29T00:00:00Z",
         "prerelease": False, "draft": False, "target_commitish": "main", "html_url": "https://github.com/agentkyo/freedock/releases/tag/v0.5.0",
         "assets": [
             {"name": "FreeDock-windows-x64.zip", "browser_download_url": "https://dl/win.zip", "size": 50},
             {"name": "FreeDock-linux-x86_64.AppImage", "browser_download_url": "https://dl/linux.AppImage", "size": 60},
             {"name": "SHA256SUMS.txt", "browser_download_url": "https://dl/SHA256SUMS.txt", "size": 20},
         ]}
    ]
    with patch("sys.platform", "linux"):
        res = updater.check_for_update("stable", current_version="0.4.0", fetcher=lambda _u: json.dumps(payload).encode())
        assert res.status == "available"
        assert res.release.asset_name == "FreeDock-linux-x86_64.AppImage"
        assert res.release.checksum_url == "https://dl/SHA256SUMS.txt"


def test_check_for_update_offline_and_http_error():
    def boom(_url):
        raise OSError("network unreachable")
    res = updater.check_for_update("stable", current_version="0.4.0", fetcher=boom)
    assert res.status == "error" and "unreachable" in res.error


def test_download_rejects_bad_sha256(tmp_path):
    content = b"\x7fELFfake-appimage-bytes"
    bad_sums = f"{'0' * 64}  FreeDock-linux-x86_64.AppImage\n".encode()
    rel = updater.ReleaseInfo("v0.5.0", "0.5.0", "v0.5.0", "", "", False, "",
                              "FreeDock-linux-x86_64.AppImage", "https://dl/app", len(content), "https://dl/sums", "")

    def fake_dl(url, dest, cb):
        data = bad_sums if url.endswith("sums") else content
        dest.write_bytes(data)
        if cb:
            cb(len(data), len(data))

    with pytest.raises(updater.UpdateError, match="SHA-256"):
        updater.download_and_verify(rel, tmp_path, downloader=fake_dl)


def test_apply_update_appimage_atomic_replace(tmp_path):
    target = tmp_path / "FreeDock.AppImage"
    target.write_bytes(b"\x7fELFold")
    new_bin = tmp_path / "staging" / "FreeDock-linux-x86_64.AppImage"
    new_bin.parent.mkdir()
    new_bin.write_bytes(b"\x7fELFnew-version")
    ok, msg = updater.apply_update(new_bin, install_kind=updater.InstallKind.APPIMAGE, target_path=target, relaunch=False)
    assert ok is True
    assert target.read_bytes() == b"\x7fELFnew-version"
    assert target.stat().st_mode & 0o111


def test_apply_rejects_corrupt_archive(tmp_path):
    bad_zip = tmp_path / "FreeDock-windows-x64.zip"
    bad_zip.write_bytes(b"not a zip")
    ok, msg = updater.apply_update(bad_zip, install_kind=updater.InstallKind.WINDOWS_FROZEN, target_path=tmp_path / "app", relaunch=False)
    assert ok is False
    bad_elf = tmp_path / "FreeDock-linux-x86_64.AppImage"
    bad_elf.write_bytes(b"<html>404</html>")
    ok2, _ = updater.apply_update(bad_elf, install_kind=updater.InstallKind.APPIMAGE, target_path=tmp_path / "old.AppImage", relaunch=False)
    assert ok2 is False


def test_detect_install_kind_source_and_refuses_overwrite(tmp_path):
    with patch.dict("os.environ", {}, clear=False), patch("sys.frozen", False, create=True):
        kind = updater.detect_install_kind()
        assert kind in (updater.InstallKind.SOURCE, updater.InstallKind.VENV)
    dummy = tmp_path / "FreeDock.AppImage"
    dummy.write_bytes(b"\x7fELFok")
    ok, msg = updater.apply_update(dummy, install_kind=updater.InstallKind.SOURCE, relaunch=False)
    assert ok is False and "source" in msg.lower()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `pytest tests/test_updater.py -v`
Expected: FAIL (`No module named 'freedock.updater'`).

- [ ] **Step 3: Add Settings fields and implement `src/freedock/updater.py`**

- In `src/freedock/settings.py`:
  - Add `updates: dict[str, Any] = field(default_factory=lambda: {"enabled": True, "auto_download": True, "channel": "stable", "last_check": 0})`
  - Add `favorite_icons: list[str] = field(default_factory=list)`
  - Add `recent_icons: list[str] = field(default_factory=list)`
  - In `Settings.load()`, merge default keys into `s.updates` so partial dicts never miss keys.
- Create `src/freedock/updater.py`:
  - `REPO = "agentkyo/freedock"`, `RELEASES_API = f"https://api.github.com/repos/{REPO}/releases?per_page=15"`.
  - Read optional `build_info.json` next to `sys.executable` or package root via `current_build_info() -> dict` (`{"version": __version__, "commit": ""}`).
  - Implement `parse_version`, `is_newer`, `detect_install_kind` (checks `os.environ.get("APPIMAGE")` -> `APPIMAGE`, `getattr(sys, "frozen", False)` and `win32` -> `WINDOWS_FROZEN`, git repo root containing `.git` -> `SOURCE`, else `VENV`), `parse_sha256sums`, `check_for_update`, `download_and_verify` (streams in 64 KB chunks with `progress_cb(done, total)`, verifies SHA-256 if `checksum_url` exists), and `apply_update`:
    - `APPIMAGE`: validate ELF magic (`b"\x7fELF"`), copy into temp file in `target.parent`, `chmod 0o755`, `os.replace(tmp, target)`, optionally `subprocess.Popen([str(target)], start_new_session=True)`.
    - `WINDOWS_FROZEN`: validate `zipfile.ZipFile` contains `FreeDock.exe`, extract to staging folder, write a detached PowerShell/batch script that waits for `os.getpid()` to exit, mirrors extracted folder into `target_path`, relaunches `FreeDock.exe`, and removes staging.
    - `VENV`: if `pip` can upgrade from tag tarball, support clean upgrade; if `SOURCE`: refuse cleanly and return `(False, "Running from source checkout; update with git pull or download from GitHub Releases.")`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `pytest tests/test_updater.py -v`
Expected: All 7 tests PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_updater.py src/freedock/updater.py src/freedock/settings.py
git commit -m "feat: add GitHub Releases auto-updater core and settings fields"
```

---

### Task 5: New Tile Animations (`neon`, `bounce`, `glitch`, `equalizer`) & Modernized Theme System

**Files:**
- Modify: `src/freedock/render/painter.py`
- Modify: `src/freedock/gui/theme.py`
- Test: `tests/test_animations_and_themes.py`

**Interfaces:**
- Consumes: `freedock.render.painter.Visual`, `freedock.render.painter.ANIMATIONS`, `freedock.style.ANIM_CHOICES` (auto-derived from `ANIMATIONS`).
- Produces:
  - 4 new animations in `painter.ANIMATIONS`: `"neon": 2.0`, `"bounce": 1.4`, `"glitch": 1.6`, `"equalizer": 1.2` (18 animations total).
  - `theme.PALETTES`: 16 `(name, bg, bg2, accent)` tuples.
  - `theme.THEME_PRESETS`: 6 dicts `{"id", "name", "preview", "style"}` for 1-click global theme switching.
  - Updated layered-dark `theme.STYLE` QSS (including `#card`, `#sidebar`, `#banner`, `#chip`, `#chip:checked` selectors used by Tasks 7–9).

- [ ] **Step 1: Write failing tests in `tests/test_animations_and_themes.py`**

```python
from PySide6.QtGui import QGuiApplication
from freedock.render.painter import ANIMATIONS, Visual, render
from freedock import style
from freedock.gui import theme


def _ensure_app():
    return QGuiApplication.instance() or QGuiApplication([])


def test_new_animations_registered_and_render_distinct_frames():
    _ensure_app()
    for name in ("neon", "bounce", "glitch", "equalizer"):
        assert name in ANIMATIONS
        assert name in style.ANIM_CHOICES
        v0 = Visual(bg="#111827", bg2="#0b1020", accent="#5b8cff", icon="zap", label="Test", anim=name, anim_t=0.05)
        v1 = v0.with_(anim_t=0.45)
        img0 = render(v0, 112, 112)
        img1 = render(v1, 112, 112)
        assert img0.width() == 112 and img0.height() == 112
        assert img0 != img1


def test_palettes_and_global_theme_presets():
    assert len(theme.PALETTES) >= 16
    assert len(theme.THEME_PRESETS) >= 6
    for preset in theme.THEME_PRESETS:
        assert {"id", "name", "style"} <= preset.keys()
        assert preset["style"].get("bg") and preset["style"].get("accent")
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_animations_and_themes.py -v`
Expected: FAIL (`neon`, `bounce`, `glitch`, `equalizer` missing; `PALETTES` has 9; `THEME_PRESETS` missing).

- [ ] **Step 3: Implement the 4 new animations in `painter.py` and refresh `gui/theme.py`**

- In `src/freedock/render/painter.py`:
  - Add `"neon": 2.0, "bounce": 1.4, "glitch": 1.6, "equalizer": 1.2` to `ANIMATIONS`.
  - `bounce`: apply damped parabolic vertical hop in `draw_icon` (`-abs(math.sin(2 * math.pi * t)) * h * 0.08`).
  - `neon`: dual-stroke glowing border in `_anim_border` + subtle inner corner halo in `_anim_overlay`.
  - `glitch`: brief deterministic horizontal cyan/magenta slice accents in `_anim_overlay` synced to `t`.
  - `equalizer`: 7 rounded vertical accent bars pulsing at different harmonic phases along the bottom of the tile in `_anim_overlay`.
- In `src/freedock/gui/theme.py`:
  - Expand `PALETTES` to 16 rich palettes (Midnight, Neon, Cyberpunk, Catppuccin, Nord, Mint, Ember, Racing, Gold, Ocean, Sunset, Sakura, Matrix, Crimson, Carbon, Mono).
  - Add `THEME_PRESETS` (Default Dark, Cyberpunk Neon, Nord Frost, Racing Carbon, Minimal Matte, Sunset Glass) with full `style` dicts (`bg`, `bg2`, `grad`, `accent`, `fg`, `radius`, `border`, `sheen`, `active_anim`, `change`).
  - Refresh `STYLE` QSS with layered dark surfaces (`#0b0e14`, `#121620`, `#191f2e`), crisp `#262e42` borders, `#card` QFrame styling, `#sidebar` nav list styling, `#banner` top notification bar styling, `#chip` filter pill styling, and polished sliders/scrollbars/buttons.

- [ ] **Step 4: Run tests to verify they pass**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_animations_and_themes.py tests/test_render.py tests/test_looks.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_animations_and_themes.py src/freedock/render/painter.py src/freedock/gui/theme.py
git commit -m "feat(ui): add neon/bounce/glitch/equalizer animations, 16 palettes, and refreshed dark theme"
```

---

### Task 6: Translations & Locales (`tools/locales_v05.py` -> `en/pt/es.json`)

**Files:**
- Create: `tools/locales_v05.py`
- Modify: `tools/gen_locales.py`
- Modify: `src/freedock/locales/en.json`, `src/freedock/locales/pt.json`, `src/freedock/locales/es.json`
- Test: `tests/test_locales.py`

**Interfaces:**
- Consumes: `tools/gen_locales.py`, `src/freedock/i18n.py`.
- Produces: Complete EN/PT-BR/ES translations for:
  - New animations: `anim.neon`, `anim.bounce`, `anim.glitch`, `anim.equalizer`
  - Platform-neutral process header: `ui.process` -> `"Process"` / `"Processo"` / `"Proceso"`
  - Icon picker: `icon.cat.all`, `icon.cat.favorites`, `icon.cat.recent`, `icon.cat.media`, `icon.cat.system`, `icon.cat.games`, `icon.cat.navigation`, `icon.cat.communication`, `icon.cat.weather`, `icon.cat.dev`, `icon.favorite_tip`, `icon.tint_color`, `icon.count`
  - Customization UI: `ui.theme_presets`, `ui.anim_gallery`, `ui.hex_color`, `ui.reset_style`, `ui.appearance_basic`, `ui.appearance_style`, `ui.appearance_anim`
  - Updater UI: `ui.updates`, `update.current_version`, `update.channel`, `update.channel.stable`, `update.channel.nightly`, `update.auto_check`, `update.auto_download`, `update.check_now`, `update.force_now`, `update.checking`, `update.up_to_date`, `update.available`, `update.downloading`, `update.installing`, `update.ready_restart`, `update.failed`, `update.source_hint`, `update.open_releases`, `update.banner_available`, `update.banner_install`, `update.release_notes`
  - Linux setup: `ui.linux_setup`, `ui.linux_setup_hint`

- [ ] **Step 1: Write failing test in `tests/test_locales.py`**

```python
import json
from pathlib import Path


def test_locales_complete_and_include_v05_keys():
    loc_dir = Path(__file__).resolve().parents[1] / "src" / "freedock" / "locales"
    data = {lang: json.loads((loc_dir / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", "pt", "es")}
    assert set(data["en"]) == set(data["pt"]) == set(data["es"])
    required = {
        "anim.neon", "anim.bounce", "anim.glitch", "anim.equalizer",
        "ui.updates", "update.check_now", "update.force_now", "update.channel.stable", "update.channel.nightly",
        "icon.cat.all", "icon.cat.favorites", "icon.cat.recent", "ui.theme_presets", "ui.anim_gallery",
    }
    assert required <= set(data["en"])
    assert ".exe" not in data["en"]["ui.process"]
    assert ".exe" not in data["pt"]["ui.process"]
```

- [ ] **Step 2: Run test to verify it fails**

Run: `pytest tests/test_locales.py -v`
Expected: FAIL (missing keys and `.exe` still in `ui.process`).

- [ ] **Step 3: Create `tools/locales_v05.py`, wire into `tools/gen_locales.py`, and regenerate JSON files**

- Create `tools/locales_v05.py` with `EXTRA5` containing all EN/PT/ES tuples listed above (including overriding `ui.process`).
- Import and `T.update(EXTRA5)` in `tools/gen_locales.py`.
- Run `python3 tools/gen_locales.py`.

- [ ] **Step 4: Run test to verify it passes**

Run: `pytest tests/test_locales.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_locales.py tools/locales_v05.py tools/gen_locales.py src/freedock/locales/
git commit -m "i18n: add v0.4 translations for animations, icon picker, themes, and updater"
```

---

### Task 7: Upgraded Icon Picker (Categories, Multilingual Search, Tint Preview & Favorites/Recents)

**Files:**
- Create: `src/freedock/gui/icon_picker.py`
- Modify: `src/freedock/gui/editors.py` (re-export `IconPicker` from `icon_picker.py`)
- Test: `tests/test_icon_picker.py`

**Interfaces:**
- Consumes: `freedock.render.painter.available_icons`, `icon_image`, `ICON_DIR`, `freedock.settings.Settings`, `freedock.i18n.tr`.
- Produces:
  - `icon_picker.CATEGORIES: tuple[str, ...]` (`all`, `favorites`, `recent`, `media`, `system`, `games`, `navigation`, `communication`, `weather`, `dev`)
  - `icon_picker.categorize_icon(name: str, tags: str) -> set[str]`
  - `icon_picker.search_blob(name: str, tags: str) -> str` (includes PT/ES search aliases)
  - `icon_picker.IconPicker(parent=None, current: str | None = None, settings: Settings | None = None, initial_color: str = "#e6e9f0")`
    - Attributes: `choice: str | None`, `chosen_color: str | None`

- [ ] **Step 1: Write failing tests in `tests/test_icon_picker.py`**

```python
from PySide6.QtWidgets import QApplication
from freedock.gui.icon_picker import IconPicker, categorize_icon, search_blob
from freedock.settings import Settings


def _app():
    return QApplication.instance() or QApplication([])


def test_categorize_and_multilingual_search():
    assert "media" in categorize_icon("volume-2", "sound audio speaker")
    assert "games" in categorize_icon("gamepad-2", "controller game")
    blob = search_blob("volume-2", "sound audio speaker")
    assert "som" in blob and "volumen" in blob
    blob_car = search_blob("car", "vehicle drive")
    assert "carro" in blob_car and "coche" in blob_car


def test_icon_picker_filters_categories_and_favorites():
    _app()
    s = Settings(favorite_icons=["sun", "zap"], recent_icons=["car"])
    dlg = IconPicker(current="sun", settings=s)
    total = dlg.proxy.rowCount()
    assert total > 500
    dlg.set_category("favorites")
    assert dlg.proxy.rowCount() == 2
    dlg.set_category("recent")
    assert dlg.proxy.rowCount() == 1
    dlg.set_category("all")
    dlg.search.setText("carro")
    assert dlg.proxy.rowCount() >= 1
    dlg.toggle_favorite("car")
    assert "car" in s.favorite_icons
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_icon_picker.py -v`
Expected: FAIL (`No module named 'freedock.gui.icon_picker'`).

- [ ] **Step 3: Implement `src/freedock/gui/icon_picker.py` and re-export from `gui/editors.py`**

- Build curated PT/ES/EN alias table (`MULTILINGUAL_ALIASES`) mapping common Portuguese & Spanish keywords (e.g., `som`/`volume`/`áudio`, `carro`/`volante`/`corrida`, `avião`/`voo`, `jogo`/`controle`, `pasta`/`arquivo`, `lixo`/`apagar`, `luz`/`brilho`, `clima`/`chuva`/`sol`, `relógio`/`tempo`, `microfone`/`falar`, `tela`/`monitor`, `teclado`/`atalho`, `configuração`/`engrenagem`, `cadeado`/`bloquear`, `música`/`tocar`/`pausar`, `câmera`/`vídeo`, `rede`/`wifi`, `ia`/`robô`) onto matching Lucide tokens.
- Build `IconPicker(QDialog)` with:
  - Top bar: search input + result count badge + color tint swatches (`#e6e9f0`, `#5b8cff`, `#22c55e`, `#f43f5e`, `#facc15`, `#a855f7`, `#22d3ee`, custom picker).
  - Horizontal category filter chip row (`#chip`, checkable exclusive buttons).
  - High-DPI icon grid showing icon + subtle name tooltip, star button/context toggle for Favorites, and automatic recording into `settings.recent_icons` (capped at 24) on accept.
- Replace the old `IconPicker` in `src/freedock/gui/editors.py` with `from .icon_picker import IconPicker`.

- [ ] **Step 4: Run tests to verify they pass**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_icon_picker.py tests/test_editor_save.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_icon_picker.py src/freedock/gui/icon_picker.py src/freedock/gui/editors.py
git commit -m "feat(ui): upgrade IconPicker with categories, multilingual search, tint preview, and favorites"
```

---

### Task 8: Visual Customization Widgets (`GradientPicker`, `AnimationGallery`, `ThemePresetBar`) & Redesigned `Inspector`

**Files:**
- Create: `src/freedock/gui/style_widgets.py`
- Modify: `src/freedock/gui/editors.py`
- Modify: `src/freedock/gui/inspector.py`
- Test: `tests/test_style_widgets.py`

**Interfaces:**
- Consumes: `freedock.render.painter.render`, `Visual`, `ANIMATIONS`, `freedock.gui.theme.PALETTES`, `THEME_PRESETS`.
- Produces:
  - `style_widgets.GradientPicker(value: str | None, allow_inherit: bool = True)` with `changed = Signal(object)` emitting `"diag" | "vertical" | "horizontal" | "radial" | None`.
  - `style_widgets.AnimationGallery(value: str | None, accent: str = "#5b8cff", allow_inherit: bool = True)` with `changed = Signal(object)` and live preview timer paused automatically when hidden.
  - `style_widgets.ThemePresetBar(on_pick: Callable[[dict], None])` displaying 1-click global theme cards.
  - Upgraded `ColorButton` (displays hex tooltip + inline hex edit on middle/Ctrl-click or via color dialog, right-click clears).
  - Redesigned `Inspector` grouped into clean `#card` panels with 16-palette grid (4x4), live gradient/animation widgets, and clear reset controls.

- [ ] **Step 1: Write failing tests in `tests/test_style_widgets.py`**

```python
from PySide6.QtWidgets import QApplication
from freedock.gui.style_widgets import AnimationGallery, GradientPicker, ThemePresetBar
from freedock.gui.editors import StyleEditor
from freedock.render.painter import ANIMATIONS


def _app():
    return QApplication.instance() or QApplication([])


def test_gradient_picker_emits_selected_direction():
    _app()
    picked = []
    gp = GradientPicker("diag")
    gp.changed.connect(picked.append)
    gp.select("radial")
    assert picked == ["radial"]
    gp.select(None)
    assert picked[-1] is None


def test_animation_gallery_lists_all_animations_and_selects():
    _app()
    picked = []
    gal = AnimationGallery("none", accent="#a855f7")
    gal.changed.connect(picked.append)
    assert len(gal.buttons) >= len(ANIMATIONS) + 1
    gal.select("neon")
    assert picked == ["neon"]
    gal._tick()  # renders animated frame thumbnails without crashing


def test_theme_preset_bar_applies_preset():
    _app()
    applied = []
    bar = ThemePresetBar(applied.append)
    assert len(bar.buttons) >= 6
    bar.buttons[0].click()
    assert len(applied) == 1 and "bg" in applied[0]


def test_style_editor_updates_style_dict():
    _app()
    st = {}
    ed = StyleEditor(st)
    ed._set("grad", "horizontal")
    ed._set("anim", "equalizer")
    assert st["grad"] == "horizontal" and st["anim"] == "equalizer"
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_style_widgets.py -v`
Expected: FAIL (`No module named 'freedock.gui.style_widgets'`).

- [ ] **Step 3: Implement `style_widgets.py`, integrate into `editors.py` and redesign `inspector.py`**

- Create `src/freedock/gui/style_widgets.py`:
  - `GradientPicker`: row of small custom-painted or CSS-gradient buttons (Inherit, Diagonal, Vertical, Horizontal, Radial) with clear active border highlight.
  - `AnimationGallery`: 3-column grid of compact tile preview buttons (`58x58` icon rendered live with `painter.render(Visual(...), 56, 56)` + short localized label underneath), driven by a single `QTimer` at ~12 fps that starts on `showEvent` and stops on `hideEvent` (zero CPU cost when closed).
  - `ThemePresetBar`: 3-column grid of visual theme cards showing each preset's gradient, accent border, and name.
- Update `StyleEditor` in `src/freedock/gui/editors.py` to use `GradientPicker` for `grad` and `AnimationGallery` for `anim` (keeping `QComboBox` for `active_anim` and `change` so the dialog stays compact and responsive).
- Update `src/freedock/gui/inspector.py`:
  - Organize sections into crisp rounded `#card` frames (Basic Info & Icon/Image, Colors & 16 Palettes, Style & Animations collapsible card, Live Widget card, Actions card).
  - Pass `self.context.settings` and current icon color to `IconPicker` so favorites/recents and tint color work seamlessly.

- [ ] **Step 4: Run tests to verify they pass**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_style_widgets.py tests/test_editor_save.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/test_style_widgets.py src/freedock/gui/style_widgets.py src/freedock/gui/editors.py src/freedock/gui/inspector.py
git commit -m "feat(ui): add GradientPicker, live AnimationGallery, ThemePresetBar, and card-based Inspector"
```

---

### Task 9: Sidebar Settings Dialog, Updates Panel & Startup Auto-Update Banner

**Files:**
- Create: `src/freedock/gui/updates_panel.py`
- Modify: `src/freedock/gui/main_window.py`
- Test: `tests/test_gui_updates.py`

**Interfaces:**
- Consumes: `freedock.updater`, `freedock.gui.style_widgets.ThemePresetBar`, `freedock.settings.Settings`.
- Produces:
  - `updates_panel.UpdatesPanel(win: MainWindow)` with `check_now(force_download: bool = False)`, `force_update()`, channel selector (`stable`/`nightly`), auto-check & auto-download toggles, changelog viewer, progress bar, and background `QThread` workers.
  - `MainWindow` top-bar `#banner` update notification widget (`_show_update_banner(release)`, `_start_startup_update_check()`).
  - Sidebar-navigated `SettingsDialog` (`QListWidget#sidebar` + `QStackedWidget`) with 7 sections: General, Theme & Looks (with `ThemePresetBar`), Updates, Integrations, Notifications & Lights, Soundboard, Weather.

- [ ] **Step 1: Write failing tests in `tests/test_gui_updates.py`**

```python
from unittest.mock import patch
from PySide6.QtWidgets import QApplication
from freedock.engine import Engine
from freedock.gui.main_window import MainWindow, SettingsDialog
from freedock.presets import build_default_profile
from freedock.settings import Settings
from freedock.updater import ReleaseInfo, UpdateResult


def _app():
    return QApplication.instance() or QApplication([])


def test_settings_dialog_has_sidebar_and_updates_panel():
    _app()
    settings = Settings()
    profile = build_default_profile("en")
    engine = Engine(profile, settings)
    win = MainWindow(engine, profile, settings)
    dlg = SettingsDialog(win)
    assert dlg.nav.count() == 7
    assert dlg.stack.count() == 7
    assert hasattr(dlg, "updates_panel")
    dlg.updates_panel.channel.setCurrentIndex(1)  # nightly
    dlg.updates_panel.auto_download.setChecked(False)
    dlg.apply()
    assert settings.updates["channel"] == "nightly"
    assert settings.updates["auto_download"] is False
    engine.stop()


def test_main_window_shows_update_banner_on_available_release():
    _app()
    settings = Settings()
    profile = build_default_profile("en")
    engine = Engine(profile, settings)
    win = MainWindow(engine, profile, settings)
    rel = ReleaseInfo("v9.9.9", "9.9.9", "FreeDock v9.9.9", "New stuff", "2026-12-28T00:00:00Z",
                      False, "", "FreeDock-linux-x86_64.AppImage", "https://dl/app", 100, None, "https://gh")
    win._on_update_checked(UpdateResult("available", "0.4.0", rel))
    assert not win.update_banner.isHidden()
    assert "9.9.9" in win.update_banner_label.text()
    engine.stop()
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_gui_updates.py -v`
Expected: FAIL (`SettingsDialog` still uses `QTabWidget`, `updates_panel` and `update_banner` missing).

- [ ] **Step 3: Implement `updates_panel.py` and refactor `SettingsDialog` & `MainWindow`**

- Create `src/freedock/gui/updates_panel.py`:
  - Background `QObject` / `QThread` workers (`CheckWorker`, `DownloadWorker`) so network I/O never freezes Qt.
  - `UpdatesPanel` UI:
    - Version card: current version + install type badge (`AppImage`, `Windows`, `Source`) + status pill.
    - Controls card: Channel dropdown (`Stable` / `Nightly`), Check on startup checkbox, Auto-download & install checkbox.
    - Action row: **"Check for updates"** button + **"Force update now"** primary button (forces download & install of latest release on selected channel even if same version, e.g. to repair/re-sync nightly) + optional "Open GitHub Releases" button for source checkouts.
    - Progress bar (hidden when idle) + Release notes scrollable preview box.
- Update `src/freedock/gui/main_window.py`:
  - Refactor `SettingsDialog` from `QTabWidget` to `QHBoxLayout` with a fixed-width (`190px`) icon+label `QListWidget` (`self.nav`, objectName `"sidebar"`) driving a `QStackedWidget` (`self.stack`) with 7 well-padded sections: General, Theme & Looks (with `ThemePresetBar` applying presets live + `StyleEditor`), Updates (`UpdatesPanel`), Integrations, Notifications & Lights, Soundboard, Weather. Resize dialog to `760 x 580`.
  - Add a subtle collapsible `self.update_banner` directly under the top bar in `MainWindow` (hidden by default) with message label, progress bar, **"Update & Restart"** button, and dismiss `×` button.
  - Schedule `_start_startup_update_check()` via `QTimer.singleShot(4000, ...)` when `settings.updates.get("enabled", True)` and not in tests (`FREEDOCK_NO_UPDATES` env var guard in `tests/conftest.py`!). If `auto_download` is enabled and `detect_install_kind()` supports self-update, auto-download in background and prompt/offer 1-click restart (or apply cleanly).
  - Pass `self.settings` to `IconPicker` in `PagePanel._pick_icon()`.
- Add `os.environ["FREEDOCK_NO_UPDATES"] = "1"` in `tests/conftest.py` so tests never make live GitHub requests.

- [ ] **Step 4: Run tests to verify they pass**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_gui_updates.py tests/test_editor_save.py -v`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add tests/conftest.py tests/test_gui_updates.py src/freedock/gui/updates_panel.py src/freedock/gui/main_window.py
git commit -m "feat(ui): add sidebar SettingsDialog, Updates panel, and startup update banner"
```

---

### Task 10: Linux AppImage Builder, `setup-linux` CLI, Dual-OS Release CI & v0.4.0 Release Prep

**Files:**
- Create: `packaging/linux/build_appimage.py`
- Modify: `packaging/windows/build_exe.py`
- Modify: `packaging/linux/install.sh`
- Modify: `packaging/linux/freedock.desktop`
- Modify: `src/freedock/cli.py`
- Modify: `.github/workflows/release.yml`
- Modify: `src/freedock/__init__.py`, `pyproject.toml`, `README.md`, `README.pt-BR.md`, `README.es.md`
- Test: `tests/test_packaging.py`

**Interfaces:**
- Consumes: `freedock.__version__`, `freedock.render.painter.icon_image`, `packaging/linux/70-freedock.rules`, `packaging/linux/freedock.desktop`.
- Produces:
  - `packaging/linux/build_appimage.py` building `dist/FreeDock-linux-x86_64.AppImage` with bundled `build_info.json`, `freedock.png`, `freedock.desktop`, `AppRun`.
  - `packaging/windows/build_exe.py` also writing `dist/FreeDock/build_info.json` (`version`, `commit`, `built_at`).
  - `freedock setup-linux` CLI command installing udev rules, PNG icon (`~/.local/share/icons/hicolor/256x256/apps/freedock.png`), and `.desktop` launcher pointing to `$APPIMAGE` (if running as AppImage) or `freedock`.
  - Dual-OS `.github/workflows/release.yml` publishing `FreeDock-windows-x64.zip`, `FreeDock-linux-x86_64.AppImage`, and `SHA256SUMS.txt`.

- [ ] **Step 1: Write failing tests in `tests/test_packaging.py`**

```python
from pathlib import Path
from unittest.mock import patch
from freedock import __version__, cli


def test_version_is_0_4_0():
    assert __version__ == "0.4.0"


def test_setup_linux_writes_desktop_and_icon(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPIMAGE", "/opt/FreeDock.AppImage")
    with patch("subprocess.run") as run:
        rc = cli.cmd_setup_linux(type("A", (), {"no_udev": True})())
        assert rc == 0
        assert not run.called
    desktop = tmp_path / ".local" / "share" / "applications" / "freedock.desktop"
    icon = tmp_path / ".local" / "share" / "icons" / "hicolor" / "256x256" / "apps" / "freedock.png"
    assert desktop.is_file()
    assert "Exec=/opt/FreeDock.AppImage" in desktop.read_text(encoding="utf-8")
    assert "Icon=freedock" in desktop.read_text(encoding="utf-8")
    assert icon.is_file() and icon.stat().st_size > 100


def test_release_workflow_builds_windows_and_linux_appimage():
    wf = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "FreeDock-windows-x64.zip" in wf
    assert "FreeDock-linux-x86_64.AppImage" in wf
    assert "SHA256SUMS.txt" in wf
    assert "build_appimage.py" in wf
```

- [ ] **Step 2: Run tests to verify they fail**

Run: `QT_QPA_PLATFORM=offscreen pytest tests/test_packaging.py -v`
Expected: FAIL (version is `0.3.1`, `cmd_setup_linux` missing, `release.yml` only builds Windows).

- [ ] **Step 3: Implement packaging scripts, `setup-linux` CLI, dual-OS `release.yml`, version bump, and README updates**

- Create `packaging/linux/build_appimage.py`:
  - Renders `freedock.png` (256x256) using `icon_image("layout-grid", "#5b8cff", 256, 2.4)`.
  - Builds PyInstaller `--onedir` bundle (same exclusions as Windows to stay lean, collecting `freedock`, `assets`, `locales`, `PySide6.QtMultimedia`, `evdev`, `hid`).
  - Writes `build_info.json` (`version`, `commit`, `built_at`) inside the bundle.
  - Assembles `build/appimage/FreeDock.AppDir/` with `AppRun`, `freedock.desktop` (`Icon=freedock`), `freedock.png`, `.DirIcon`, and `usr/bin/FreeDock/`.
  - Invokes `appimagetool` (from PATH or `$APPIMAGETOOL`) with `ARCH=x86_64` to produce `dist/FreeDock-linux-x86_64.AppImage`.
- Update `packaging/windows/build_exe.py` to also write `dist/FreeDock/build_info.json`.
- Add `cmd_setup_linux` and `setup-linux` subparser (with `--no-udev`) to `src/freedock/cli.py`.
- Update `packaging/linux/freedock.desktop` (`Icon=freedock`) and `packaging/linux/install.sh` (add `zypper` for openSUSE, `portaudio` for Fedora, install `freedock.png` icon).
- Update `.github/workflows/release.yml` with 3 jobs:
  1. `windows` (`windows-latest`): pytest + `build_exe.py` + smoke test + zip `FreeDock-windows-x64.zip` + upload artifact.
  2. `linux` (`ubuntu-latest`): install libs (`libhidapi-hidraw0`, `libusb-1.0-0`, `libportaudio2`, `libegl1`, `libxkbcommon0`, `libfontconfig1`, `libfuse2`), pytest + download `appimagetool` + `build_appimage.py` + smoke test (`--appimage-extract-and-run` with `QT_QPA_PLATFORM=offscreen` running `list` / `--version`) + upload artifact.
  3. `publish` (`ubuntu-latest`, `needs: [windows, linux]`): download both artifacts, generate `SHA256SUMS.txt`, publish `nightly` pre-release on `main` or versioned release on `v*` tags.
- Bump `__version__ = "0.4.0"` in `src/freedock/__init__.py` and `version = "0.4.0"` in `pyproject.toml`.
- Update `README.md`, `README.pt-BR.md`, and `README.es.md` with AppImage download instructions, `freedock setup-linux`, new UI highlights, and auto-updater documentation.

- [ ] **Step 4: Run full verification suite**

Run: `QT_QPA_PLATFORM=offscreen pytest -q && QT_QPA_PLATFORM=offscreen python3 -m freedock preview --demo --out /tmp/freedock-preview --lang pt`
Expected: Full test suite passes with 0 failures; all page previews (including `linux.png`) render cleanly.

- [ ] **Step 5: Commit**

```bash
git add tests/test_packaging.py packaging/ src/freedock/cli.py src/freedock/__init__.py pyproject.toml .github/workflows/release.yml README*.md
git commit -m "feat: add Linux AppImage builder, setup-linux CLI, dual-OS release CI, and bump to 0.4.0"
```
