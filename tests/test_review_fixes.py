"""Regression tests for whole-branch review findings (Critical + Important)."""
import json
import zipfile
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest
from PySide6.QtWidgets import QApplication

from freedock import cli, engine, updater
from freedock.gui.icon_picker import IconPicker
from freedock.gui.main_window import MainWindow, SettingsDialog
from freedock.platform import linux
from freedock.presets import build_default_profile
from freedock.settings import Settings
from freedock.soundboard import mixer


def _app():
    return QApplication.instance() or QApplication([])


# --- Critical 1: Windows updater never deletes %TEMP% and uses safe PS single-quoting
def test_windows_updater_script_targets_explicit_staging_root_not_temp(tmp_path):
    staging = tmp_path / "freedock-win-update-abc"
    staging.mkdir()
    (staging / "FreeDock.exe").write_bytes(b"MZ")
    install_dir = tmp_path / "O'Brien $App"
    install_dir.mkdir()
    script_text = updater._build_windows_swap_script(
        staging_src=staging, staging_root=staging, install_dir=install_dir, pid=1234, ppid=None, relaunch=True
    )
    assert "freedock-win-update-abc" in script_text.split("Remove-Item")[1]
    assert f"'{install_dir}'".replace("O'Brien", "O''Brien") in script_text


# --- Critical 2: AppImage relaunch uses delayed clean-env helper (waits for old PID)
def test_appimage_relaunch_uses_delayed_clean_env(tmp_path):
    target = tmp_path / "FreeDock.AppImage"
    target.write_bytes(b"\x7fELFold")
    new_bin = tmp_path / "new.AppImage"
    new_bin.write_bytes(b"\x7fELFnew")
    fake_env = {
        "PATH": "/usr/bin",
        "APPIMAGE": str(target),
        "APPDIR": "/tmp/.mount_old",
        "FREEDOCK_CHILD": "1",
        "LD_LIBRARY_PATH": "/tmp/.mount_old/usr/lib",
    }
    with patch.dict("os.environ", fake_env, clear=True), \
         patch("shutil.which", return_value=None), \
         patch.object(updater.subprocess, "Popen") as popen:
        ok, _ = updater.apply_update(new_bin, install_kind=updater.InstallKind.APPIMAGE, target_path=target, relaunch=True)
        assert ok is True
        sh_calls = [c for c in popen.call_args_list if c.args and c.args[0] and c.args[0][0] == "sh"]
        assert len(sh_calls) == 1
        cmd = sh_calls[0].args[0]
        env = sh_calls[0].kwargs.get("env") or {}
        assert cmd[0] == "sh" and "kill -0" in cmd[2]
        assert "FREEDOCK_CHILD" not in env
        assert "APPDIR" not in env
        assert "APPIMAGE" not in env
        assert "LD_LIBRARY_PATH" not in env


def test_appimage_relaunch_escapes_systemd_cgroup(tmp_path):
    target = tmp_path / "FreeDock.AppImage"
    target.write_bytes(b"\x7fELFold")
    new_bin = tmp_path / "new.AppImage"
    new_bin.write_bytes(b"\x7fELFnew")
    fake_env = {
        "PATH": "/usr/bin",
        "XDG_RUNTIME_DIR": "/run/user/1000",
        "WAYLAND_DISPLAY": "wayland-1",
    }
    with patch.dict("os.environ", fake_env, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/systemd-run" if x == "systemd-run" else None), \
         patch.object(updater.subprocess, "Popen") as popen:
        ok, _ = updater.apply_update(new_bin, install_kind=updater.InstallKind.APPIMAGE, target_path=target, relaunch=True)
        assert ok is True
        sd_calls = [c for c in popen.call_args_list if c.args and c.args[0] and c.args[0][0] == "systemd-run"]
        assert len(sd_calls) == 1
        assert "--user" in sd_calls[0].args[0]
        assert "--setenv=WAYLAND_DISPLAY=wayland-1" in sd_calls[0].args[0]


# --- Critical 3: Missing asset entry in SHA256SUMS.txt must fail closed
def test_download_fails_closed_when_asset_missing_from_sha256sums(tmp_path):
    content = b"\x7fELFpayload"
    rel = updater.ReleaseInfo("v0.5.0", "0.5.0", "v0.5.0", "", "", False, "",
                              "FreeDock-linux-x86_64.AppImage", "https://dl/app", len(content), "https://dl/sums", "")

    def fake_dl(url, dest, cb):
        data = b"deadbeef" if url.endswith("sums") else content
        dest.write_bytes(data)

    with pytest.raises(updater.UpdateError, match="SHA-256"):
        updater.download_and_verify(rel, tmp_path, downloader=fake_dl)
    assert not (tmp_path / "FreeDock-linux-x86_64.AppImage").exists()


# --- Important 5: Inherited APPIMAGE env var must not override source checkout when not frozen
def test_detect_install_kind_ignores_appimage_env_when_not_frozen():
    with patch.dict("os.environ", {"APPIMAGE": "/opt/FreeDock.AppImage"}, clear=False), \
         patch("sys.frozen", False, create=True):
        assert updater.detect_install_kind() == updater.InstallKind.SOURCE


# --- Important 6: Truncated download rejected when asset_size > 0
def test_download_rejects_truncated_file_by_size(tmp_path):
    rel = updater.ReleaseInfo("v0.5.0", "0.5.0", "v0.5.0", "", "", False, "",
                              "FreeDock-linux-x86_64.AppImage", "https://dl/app", 5000, None, "")

    def fake_dl(_url, dest, _cb):
        dest.write_bytes(b"\x7fELFshort")

    with pytest.raises(updater.UpdateError, match="size"):
        updater.download_and_verify(rel, tmp_path, downloader=fake_dl)


# --- Important 7: Malformed GitHub release JSON returns UpdateResult("error") instead of raising
def test_check_for_update_handles_malformed_release_entries():
    bad_payload = json.dumps([None, {"tag_name": "v0.5.0", "assets": [{"name": "x", "size": "NaN"}]}]).encode()
    res = updater.check_for_update("stable", current_version="0.4.0", fetcher=lambda _u: bad_payload)
    assert res.status == "available" and res.release.asset_size == 0
    only_junk = json.dumps([None, 123, "bad"]).encode()
    res2 = updater.check_for_update("stable", current_version="0.4.0", fetcher=lambda _u: only_junk)
    assert res2.status == "up_to_date"
    res3 = updater.check_for_update("stable", current_version="0.4.0", fetcher=lambda _u: b"{broken json")
    assert res3.status == "error"


# --- Important 8 & Minor->Important: setup-linux quotes Exec with spaces & launch_command uses APPIMAGE
def test_setup_linux_quotes_spaces_in_appimage_path(tmp_path, monkeypatch):
    _app()
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPIMAGE", "/opt/My Apps/FreeDock.AppImage")
    rc = cli.cmd_setup_linux(type("A", (), {"no_udev": True})())
    assert rc == 0
    txt = (tmp_path / ".local" / "share" / "applications" / "freedock.desktop").read_text(encoding="utf-8")
    assert 'Exec="/opt/My Apps/FreeDock.AppImage"' in txt


def test_launch_command_uses_appimage_when_frozen():
    with patch.dict("os.environ", {"APPIMAGE": "/opt/FreeDock.AppImage"}, clear=False), \
         patch("sys.frozen", True, create=True):
        assert cli.launch_command() == ["/opt/FreeDock.AppImage"]


# --- Important 9: Linux virtual mic included in _same_cable feedback guard & description matching
def test_same_cable_blocks_linux_virtual_mic_loop():
    assert mixer._same_cable("Monitor of FreeDock Virtual Mic", "FreeDock Virtual Mic") is True
    assert mixer._same_cable("freedock_virtual_mic.monitor", "FreeDock_Virtual_Mic") is True


# --- Important 10: foreground_process handles Niri JSON null cleanly and falls through on errors
def test_foreground_process_niri_null_returns_none():
    with patch.dict("os.environ", {"NIRI_SOCKET": "/run/niri.sock"}, clear=True), \
         patch("shutil.which", side_effect=lambda x: "/usr/bin/niri" if x == "niri" else None), \
         patch("subprocess.run", return_value=MagicMock(stdout="null\n")):
        assert linux.foreground_process() is None


# --- Important 11: running_process_names finds Proton .exe deep in cmdline
def test_running_process_names_finds_deep_proton_exe():
    p = MagicMock(info={
        "name": "reaper",
        "cmdline": [
            "/steam/reaper", "SteamLaunch", "AppId=244210", "--",
            "/steam/proton", "waitforexitandrun", "Z:\\Games\\AssettoCorsa\\acs.exe",
        ],
    })
    with patch("psutil.process_iter", return_value=[p]):
        assert "acs.exe" in engine.running_process_names()


# --- Important 12 & 4: Channel switch clears cached release; SOURCE/VENV gated before download; threads not parented to modal dialog
def test_updates_panel_channel_switch_and_source_gate():
    _app()
    settings = Settings()
    profile = build_default_profile("en")
    eng = engine.Engine(profile, settings)
    win = MainWindow(eng, profile, settings)
    dlg = SettingsDialog(win)
    panel = dlg.updates_panel
    rel = updater.ReleaseInfo("v0.5.0", "0.5.0", "v0.5.0", "", "", False, "",
                              "FreeDock-linux-x86_64.AppImage", "https://dl/app", 100, None, "https://gh")
    panel._last_release = rel
    panel.channel.setCurrentIndex(1)
    assert panel._last_release is None
    with patch("webbrowser.open") as wb, patch.object(updater, "detect_install_kind", return_value=updater.InstallKind.SOURCE):
        panel._start_install(rel)
        assert panel._install_thread is None
        wb.assert_called_once_with("https://gh")
    eng.stop()


# --- Important 13 & Minor->Important: IconPicker accented PT/ES search & No-icon clears chosen_color
def test_icon_picker_accented_search_and_clear_resets_color():
    _app()
    dlg = IconPicker(current="sun")
    dlg.search.setText("relógio")
    assert dlg.proxy.rowCount() >= 1
    dlg.set_tint("#22c55e")
    assert dlg.chosen_color == "#22c55e"
    dlg._clear()
    assert dlg.choice is None
    assert dlg.chosen_color is None


# --- Minor->Important: CI AppImage smoke test exercises Qt/assets via preview
def test_ci_appimage_smoke_test_runs_preview():
    wf = (Path(__file__).resolve().parents[1] / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "preview --demo" in wf
