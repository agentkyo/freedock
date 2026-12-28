"""Linux backend: uinput (evdev) for keys, PipeWire/PulseAudio CLIs for audio. Works on X11 and Wayland."""
from __future__ import annotations

import logging
import os
import re
import shutil
import subprocess
import time

from .keys import parse_combo

log = logging.getLogger(__name__)


def host_env(extra: dict[str, str] | None = None) -> dict[str, str]:
    """Environment safe for launching host OS binaries from inside a PyInstaller AppImage.

    PyInstaller prepends its bundled Ubuntu ``_internal`` directory to ``LD_LIBRARY_PATH``, which
    causes host tools like ``wpctl``, ``pactl``, ``paplay``, and ``hyprctl`` to link mismatched
    libraries and hang or crash on Arch/Omarchy/Fedora/openSUSE.
    """
    env = dict(os.environ)
    orig = env.get("FREEDOCK_ORIG_LD_LIBRARY_PATH")
    if orig is not None:
        if orig:
            env["LD_LIBRARY_PATH"] = orig
        else:
            env.pop("LD_LIBRARY_PATH", None)
    elif "LD_LIBRARY_PATH" in env:
        parts = [p for p in env["LD_LIBRARY_PATH"].split(":")
                 if p and "/tmp/.mount_" not in p and "/_internal" not in p]
        if parts:
            env["LD_LIBRARY_PATH"] = ":".join(parts)
        else:
            env.pop("LD_LIBRARY_PATH", None)
    for k in ("QT_PLUGIN_PATH", "QT_QPA_PLATFORM_PLUGIN_PATH"):
        if k in env and ("/tmp/.mount_" in env[k] or "/_internal" in env[k]):
            env.pop(k, None)
    if extra:
        env.update(extra)
    return env


_UI = None
_ecodes = None


def _uinput():
    global _UI, _ecodes
    if _UI is None:
        from evdev import UInput, ecodes
        _ecodes = ecodes
        keys = [v for k, v in ecodes.ecodes.items() if k.startswith(("KEY_", "BTN_LEFT", "BTN_RIGHT"))]
        caps = {ecodes.EV_KEY: sorted(set(keys)), ecodes.EV_REL: [ecodes.REL_WHEEL, ecodes.REL_HWHEEL,
                                                                   ecodes.REL_X, ecodes.REL_Y]}
        _UI = UInput(caps, name="FreeDock virtual keyboard")
        time.sleep(0.2)  # let the compositor pick up the new device
    return _UI, _ecodes


NAMES = {
    "ctrl": "KEY_LEFTCTRL", "shift": "KEY_LEFTSHIFT", "alt": "KEY_LEFTALT", "win": "KEY_LEFTMETA",
    "rctrl": "KEY_RIGHTCTRL", "rshift": "KEY_RIGHTSHIFT", "ralt": "KEY_RIGHTALT",
    "esc": "KEY_ESC", "enter": "KEY_ENTER", "tab": "KEY_TAB", "space": "KEY_SPACE",
    "backspace": "KEY_BACKSPACE", "delete": "KEY_DELETE", "insert": "KEY_INSERT", "home": "KEY_HOME",
    "end": "KEY_END", "pageup": "KEY_PAGEUP", "pagedown": "KEY_PAGEDOWN", "up": "KEY_UP",
    "down": "KEY_DOWN", "left": "KEY_LEFT", "right": "KEY_RIGHT", "printscreen": "KEY_SYSRQ",
    "pause": "KEY_PAUSE", "capslock": "KEY_CAPSLOCK", "numlock": "KEY_NUMLOCK",
    "scrolllock": "KEY_SCROLLLOCK", "apps": "KEY_COMPOSE", "minus": "KEY_MINUS", "equal": "KEY_EQUAL",
    "plus": "KEY_EQUAL", "comma": "KEY_COMMA", "period": "KEY_DOT", "slash": "KEY_SLASH",
    "backslash": "KEY_BACKSLASH", "semicolon": "KEY_SEMICOLON", "quote": "KEY_APOSTROPHE",
    "bracketleft": "KEY_LEFTBRACE", "bracketright": "KEY_RIGHTBRACE", "grave": "KEY_GRAVE",
    "numadd": "KEY_KPPLUS", "numsub": "KEY_KPMINUS", "nummul": "KEY_KPASTERISK",
    "numdiv": "KEY_KPSLASH", "numdec": "KEY_KPDOT", "numenter": "KEY_KPENTER",
    "playpause": "KEY_PLAYPAUSE", "nexttrack": "KEY_NEXTSONG", "prevtrack": "KEY_PREVIOUSSONG",
    "stop": "KEY_STOPCD", "mute": "KEY_MUTE", "volumedown": "KEY_VOLUMEDOWN", "volumeup": "KEY_VOLUMEUP",
    "browserback": "KEY_BACK", "browserforward": "KEY_FORWARD", "browserrefresh": "KEY_REFRESH",
    "browserhome": "KEY_HOMEPAGE", "mail": "KEY_MAIL", "calculator": "KEY_CALC",
}
NAMES.update({chr(c): f"KEY_{chr(c)}" for c in range(ord("0"), ord("9") + 1)})
NAMES.update({chr(c).lower(): f"KEY_{chr(c)}" for c in range(ord("A"), ord("Z") + 1)})
NAMES.update({f"f{i}": f"KEY_F{i}" for i in range(1, 25)})
NAMES.update({f"num{i}": f"KEY_KP{i}" for i in range(10)})


def _code(name: str) -> int:
    ui, ec = _uinput()
    if name not in NAMES:
        raise ValueError(f"unknown key '{name}'")
    return ec.ecodes[NAMES[name]]


def _emit(code: int, value: int) -> None:
    ui, ec = _uinput()
    ui.write(ec.EV_KEY, code, value)
    ui.syn()


def key_down(name: str) -> None:
    _emit(_code(name), 1)


def key_up(name: str) -> None:
    _emit(_code(name), 0)


def press_combo(combo: str | list[str], hold_ms: int = 30) -> None:
    keys = parse_combo(combo) if isinstance(combo, str) else combo
    codes = [_code(k) for k in keys]
    for c in codes:
        _emit(c, 1)
    time.sleep(hold_ms / 1000)
    for c in reversed(codes):
        _emit(c, 0)


def type_text(text: str) -> None:
    for tool, args in (("wtype", [text]), ("ydotool", ["type", text]), ("xdotool", ["type", "--", text])):
        if shutil.which(tool):
            subprocess.run([tool, *args], check=False, env=host_env())
            return
    # last resort: US-layout ASCII through uinput
    shifted = {'"': "quote", ":": "semicolon", "<": "comma", ">": "period", "?": "slash", "!": "1",
               "@": "2", "#": "3", "$": "4", "%": "5", "^": "6", "&": "7", "*": "8", "(": "9", ")": "0",
               "_": "minus", "+": "equal", "{": "bracketleft", "}": "bracketright", "|": "backslash", "~": "grave"}
    plain = {" ": "space", "\n": "enter", "\t": "tab", "-": "minus", "=": "equal", ",": "comma", ".": "period",
             "/": "slash", ";": "semicolon", "'": "quote", "[": "bracketleft", "]": "bracketright",
             "\\": "backslash", "`": "grave"}
    for ch in text:
        if ch.isalpha() and ch.isascii():
            press_combo(["shift", ch.lower()] if ch.isupper() else [ch], 5)
        elif ch.isdigit():
            press_combo([ch], 5)
        elif ch in plain:
            press_combo([plain[ch]], 5)
        elif ch in shifted:
            press_combo(["shift", shifted[ch]], 5)


def scroll(steps: int, horizontal: bool = False) -> None:
    ui, ec = _uinput()
    ui.write(ec.EV_REL, ec.REL_HWHEEL if horizontal else ec.REL_WHEEL, int(steps))
    ui.syn()


def open_target(target: str) -> None:
    subprocess.Popen(["xdg-open", target], start_new_session=True, env=host_env(),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def launch(path: str, args: str = "", cwd: str | None = None) -> None:
    import shlex
    subprocess.Popen([path, *shlex.split(args)], cwd=cwd or None, start_new_session=True, env=host_env(),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def run_command(cmd: str) -> None:
    subprocess.Popen(cmd, shell=True, start_new_session=True, env=host_env(),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def _pid_name(pid: int | str | None) -> str | None:
    import psutil
    if pid is None:
        return None
    try:
        return psutil.Process(int(pid)).name()
    except (ValueError, TypeError, psutil.Error):
        return None


def _sway_focused_pid(node: dict) -> int | None:
    if node.get("focused") and node.get("pid"):
        return int(node["pid"])
    for key in ("nodes", "floating_nodes"):
        for child in node.get(key) or ():
            pid = _sway_focused_pid(child)
            if pid:
                return pid
    return None


def foreground_process() -> str | None:
    """Best effort across Wayland (Hyprland, Sway, Niri, KDE, GNOME) and X11 (xdotool, xprop)."""
    import json

    def _run_json(cmd: list[str]) -> dict | None:
        try:
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=1, env=host_env()).stdout
            data = json.loads(out) if out.strip() else None
            return data if isinstance(data, dict) else None
        except (OSError, subprocess.SubprocessError, ValueError):
            return None

    if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE") and shutil.which("hyprctl"):
        data = _run_json(["hyprctl", "activewindow", "-j"])
        if data and (name := _pid_name(data.get("pid"))):
            return name
    if os.environ.get("SWAYSOCK") and shutil.which("swaymsg"):
        data = _run_json(["swaymsg", "-t", "get_tree"])
        if data and (name := _pid_name(_sway_focused_pid(data))):
            return name
    if os.environ.get("NIRI_SOCKET") and shutil.which("niri"):
        data = _run_json(["niri", "msg", "-j", "focused-window"])
        if data:
            return _pid_name(data.get("pid")) or (str(data["app_id"]) if data.get("app_id") else None)
    for cmd in (["kdotool", "getactivewindow", "getwindowpid"], ["xdotool", "getactivewindow", "getwindowpid"]):
        if shutil.which(cmd[0]):
            try:
                out = subprocess.run(cmd, capture_output=True, text=True, timeout=1).stdout.strip()
                if out.isdigit() and (name := _pid_name(int(out))):
                    return name
            except (OSError, subprocess.SubprocessError):
                pass
    if os.environ.get("DISPLAY") and shutil.which("xprop"):
        try:
            root = subprocess.run(["xprop", "-root", "_NET_ACTIVE_WINDOW"], capture_output=True, text=True, timeout=1).stdout
            m = re.search(r"0x[0-9a-fA-F]+", root)
            if m and m.group(0) != "0x0":
                win = subprocess.run(["xprop", "-id", m.group(0), "_NET_WM_PID"], capture_output=True, text=True, timeout=1).stdout
                pm = re.search(r"=\s*(\d+)", win)
                if pm and (name := _pid_name(int(pm.group(1)))):
                    return name
        except (OSError, subprocess.SubprocessError):
            pass
    if "gnome" in (os.environ.get("XDG_CURRENT_DESKTOP") or "").lower() and shutil.which("gdbus"):
        try:
            out = subprocess.run(
                ["gdbus", "call", "--session", "--dest", "org.gnome.Shell", "--object-path", "/org/gnome/Shell",
                 "--method", "org.gnome.Shell.Eval", "global.display.focus_window?.get_pid()"],
                capture_output=True, text=True, timeout=1).stdout
            m = re.search(r"'(\d+)'", out)
            if m:
                return _pid_name(int(m.group(1)))
        except (OSError, subprocess.SubprocessError):
            pass
    return None


# ------------------------------------------------------------------------- audio
def _wpctl(*args: str) -> str:
    return subprocess.run(["wpctl", *args], capture_output=True, text=True, timeout=2, env=host_env()).stdout


def _get(target: str) -> tuple[float | None, bool | None]:
    if shutil.which("wpctl"):
        try:
            out = _wpctl("get-volume", target)
            m = re.search(r"Volume:\s*([\d.]+)", out)
            if m:
                return float(m.group(1)), "MUTED" in out
        except (OSError, subprocess.SubprocessError):
            pass
    if shutil.which("pactl"):
        kind = "sink" if "SINK" in target else "source"
        dflt = f"@DEFAULT_{kind.upper()}@"
        env = host_env({"LC_ALL": "C"})
        vol = subprocess.run(["pactl", f"get-{kind}-volume", dflt], capture_output=True, text=True, timeout=2, env=env).stdout
        mute = subprocess.run(["pactl", f"get-{kind}-mute", dflt], capture_output=True, text=True, timeout=2, env=env).stdout
        m = re.search(r"(\d+)%", vol)
        if m:
            return int(m.group(1)) / 100, "yes" in mute
    return None, None


SINK, SOURCE = "@DEFAULT_AUDIO_SINK@", "@DEFAULT_AUDIO_SOURCE@"


def volume() -> tuple[float | None, bool | None]:
    return _get(SINK)


def change_volume(step: float) -> None:
    pct = f"{abs(step) * 100:.0f}%{'+' if step > 0 else '-'}"
    if shutil.which("wpctl"):
        _wpctl("set-volume", "-l", "1.0", SINK, pct)
    elif shutil.which("pactl"):
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{'+' if step > 0 else '-'}{abs(step) * 100:.0f}%"],
                       check=False, env=host_env())
    else:
        press_combo("volumeup" if step > 0 else "volumedown")


def set_volume(level: float) -> None:
    clamped = max(0.0, min(1.0, level))
    if shutil.which("wpctl"):
        _wpctl("set-volume", SINK, f"{clamped:.2f}")
    elif shutil.which("pactl"):
        subprocess.run(["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{round(clamped * 100)}%"],
                       check=False, env=host_env())


def toggle_mute() -> None:
    if shutil.which("wpctl"):
        _wpctl("set-mute", SINK, "toggle")
    elif shutil.which("pactl"):
        subprocess.run(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"], check=False, env=host_env())
    else:
        press_combo("mute")


def mic_state() -> bool | None:
    return _get(SOURCE)[1]


def toggle_mic() -> None:
    if shutil.which("wpctl"):
        _wpctl("set-mute", SOURCE, "toggle")
    elif shutil.which("pactl"):
        subprocess.run(["pactl", "set-source-mute", "@DEFAULT_SOURCE@", "toggle"], check=False, env=host_env())


def mic_level() -> float | None:
    return _get(SOURCE)[0]


def change_mic_volume(step: float) -> None:
    pct = f"{abs(step) * 100:.0f}%{'+' if step > 0 else '-'}"
    if shutil.which("wpctl"):
        _wpctl("set-volume", "-l", "1.0", SOURCE, pct)
    elif shutil.which("pactl"):
        subprocess.run(["pactl", "set-source-volume", "@DEFAULT_SOURCE@", f"{'+' if step > 0 else '-'}{abs(step) * 100:.0f}%"],
                       check=False, env=host_env())


def set_capture_level(name_part: str, db: float = 0.0, timeout: float = 5.0) -> list:
    return []


# ------------------------------------------------------------------------- playback devices
def parse_pactl_sinks(text: str) -> list:
    """`pactl list sinks` -> [Output(id=sink name, name=description)]."""
    from ..audio_outputs import Output
    out, name = [], None
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("Name:"):
            name = line.split(":", 1)[1].strip()
        elif line.startswith("Description:") and name:
            desc = line.split(":", 1)[1].strip()
            out.append(Output(name, desc, desc, ""))
            name = None
    return out


_outputs_cache: dict = {"at": -1e9, "list": [], "default": None, "busy": False}


def _refresh_outputs() -> None:
    try:
        if not shutil.which("pactl"):
            return
        env = host_env({"LC_ALL": "C"})
        text = subprocess.run(["pactl", "list", "sinks"], capture_output=True, text=True, timeout=3, env=env).stdout
        default = subprocess.run(["pactl", "get-default-sink"], capture_output=True, text=True,
                                 timeout=2, env=env).stdout.strip()
        _outputs_cache.update(list=parse_pactl_sinks(text), default=default or None)
    except (OSError, subprocess.SubprocessError) as exc:
        log.debug("pactl: %s", exc)
    finally:
        _outputs_cache.update(at=time.monotonic(), busy=False)


def refresh_outputs() -> None:
    if _outputs_cache["busy"]:
        return
    import threading
    _outputs_cache["busy"] = True
    threading.Thread(target=_refresh_outputs, name="pactl-sinks", daemon=True).start()


def audio_outputs() -> tuple[list, str | None]:
    """([Output], default sink name). Cached; a stale cache is refreshed in the background."""
    if time.monotonic() - _outputs_cache["at"] > 3.0:
        refresh_outputs()
    return list(_outputs_cache["list"]), _outputs_cache["default"]


def set_default_output(dev_id: str, comms: bool = False, timeout: float = 3.0) -> bool:
    """Default sink + move the streams already playing (PulseAudio leaves them on the old sink)."""
    if not shutil.which("pactl"):
        return False
    env = host_env()
    try:
        ok = subprocess.run(["pactl", "set-default-sink", dev_id], timeout=timeout, env=env).returncode == 0
        streams = subprocess.run(["pactl", "list", "short", "sink-inputs"], capture_output=True, text=True,
                                 timeout=timeout, env=env).stdout
        for line in streams.splitlines():
            parts = line.split()
            if parts and "freedock_virtual_mic" not in line:
                subprocess.run(["pactl", "move-sink-input", parts[0], dev_id], timeout=timeout, env=env)
    except (OSError, subprocess.SubprocessError) as exc:
        log.warning("cannot switch the output to %s: %s", dev_id, exc)
        return False
    _refresh_outputs()
    return ok
