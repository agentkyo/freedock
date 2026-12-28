"""Tests for v0.4.0 version bump, setup-linux CLI, AppImage builder, and dual-OS release workflow."""
from pathlib import Path
from unittest.mock import patch

from freedock import __version__, cli


def test_version_matches_pyproject():
    toml = (Path(__file__).resolve().parents[1] / "pyproject.toml").read_text(encoding="utf-8")
    assert f'version = "{__version__}"' in toml


def test_setup_linux_writes_desktop_and_icon(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("APPIMAGE", "/opt/FreeDock.AppImage")
    with patch("subprocess.run") as run:
        rc = cli.cmd_setup_linux(type("A", (), {"no_udev": True})())
        assert rc == 0
        assert not any(tok in str(c) for c in run.call_args_list for tok in ("udev", "sudo", "pkexec"))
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
