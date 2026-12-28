"""Tests for universal Linux platform backend, terminals, volume fallback, and temp sensors."""
from unittest.mock import MagicMock, patch

from freedock.integrations import ai, system_stats
from freedock.platform import linux


def _proc(name: str):
    m = MagicMock()
    m.name.return_value = name
    return m


def test_foreground_process_hyprland():
    with patch.dict("os.environ", {"HYPRLAND_INSTANCE_SIGNATURE": "sig"}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/hyprctl" if x == "hyprctl" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout='{"pid": 4242}')), \
         patch("psutil.Process", return_value=_proc("firefox")):
        assert linux.foreground_process() == "firefox"


def test_foreground_process_sway():
    tree = '{"focused": false, "nodes": [{"focused": true, "pid": 777}]}'
    with patch.dict("os.environ", {"SWAYSOCK": "/run/sway.sock"}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/swaymsg" if x == "swaymsg" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout=tree)), \
         patch("psutil.Process", return_value=_proc("kitty")):
        assert linux.foreground_process() == "kitty"


def test_foreground_process_niri():
    out = '{"pid": 888, "app_id": "steam"}'
    with patch.dict("os.environ", {"NIRI_SOCKET": "/run/niri.sock"}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/niri" if x == "niri" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout=out)), \
         patch("psutil.Process", return_value=_proc("steam")):
        assert linux.foreground_process() == "steam"


def test_foreground_process_no_tools():
    with patch.dict("os.environ", {}, clear=True), patch("shutil.which", return_value=None):
        assert linux.foreground_process() is None


def test_set_volume_pactl_fallback():
    with patch("shutil.which", side_effect=lambda x: "/usr/bin/pactl" if x == "pactl" else None), \
         patch("subprocess.run") as run:
        linux.set_volume(0.65)
        assert run.call_count == 1
        assert run.call_args.args[0] == ["pactl", "set-sink-volume", "@DEFAULT_SINK@", "65%"]
        assert "env" in run.call_args.kwargs


def test_in_terminal_linux_prefers_modern_terminals():
    with patch.dict("os.environ", {}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/ghostty" if x == "ghostty" else None):
        cmd = ai._in_terminal_linux("Claude Code", ["claude"])
        assert cmd == ["ghostty", "--title=Claude Code", "-e", "claude"]


def test_read_linux_temps_extracts_cpu_and_gpu():
    entry = MagicMock(current=62.5)
    gpu_entry = MagicMock(current=54.0)
    fake = {"k10temp": [entry], "amdgpu": [gpu_entry]}
    with patch("psutil.sensors_temperatures", return_value=fake, create=True):
        cpu_t, gpu_t = system_stats.read_linux_temps()
        assert cpu_t == 62.5 and gpu_t == 54.0


def test_host_env_strips_appimage_ld_library_path():
    dirty = {
        "PATH": "/usr/bin",
        "LD_LIBRARY_PATH": "/tmp/.mount_FreeDoABC/usr/bin/FreeDock/_internal:/usr/local/lib",
        "FREEDOCK_ORIG_LD_LIBRARY_PATH": "/usr/local/lib",
        "QT_PLUGIN_PATH": "/tmp/.mount_FreeDoABC/qt",
    }
    with patch.dict("os.environ", dirty, clear=True):
        clean = linux.host_env()
        assert clean["LD_LIBRARY_PATH"] == "/usr/local/lib"
        assert "QT_PLUGIN_PATH" not in clean

    dirty_no_orig = {
        "PATH": "/usr/bin",
        "LD_LIBRARY_PATH": "/tmp/.mount_FreeDoABC/usr/bin/FreeDock/_internal",
    }
    with patch.dict("os.environ", dirty_no_orig, clear=True):
        clean2 = linux.host_env()
        assert "LD_LIBRARY_PATH" not in clean2
