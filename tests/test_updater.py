"""Tests for GitHub Releases auto-updater engine and Settings defaults."""
import hashlib
import json
import sys
import zipfile
from unittest.mock import patch

import pytest

from freedock import updater
from freedock.settings import Settings


def test_settings_legacy_load_defaults(tmp_path, monkeypatch):
    monkeypatch.setattr("freedock.settings.config_dir", lambda: tmp_path)
    (tmp_path / "settings.json").write_text(json.dumps({"language": "pt"}), encoding="utf-8")
    s = Settings.load()
    assert s.language == "pt"
    assert s.updates["enabled"] is True
    assert s.updates["auto_download"] is True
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
         "prerelease": False, "draft": False, "target_commitish": "main",
         "html_url": "https://github.com/agentkyo/freedock/releases/tag/v0.5.0",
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


def test_download_verifies_and_rejects_bad_sha256(tmp_path):
    content = b"\x7fELFfake-appimage-bytes"
    good_hash = hashlib.sha256(content).hexdigest()
    good_sums = f"{good_hash}  FreeDock-linux-x86_64.AppImage\n".encode()
    bad_sums = f"{'0' * 64}  FreeDock-linux-x86_64.AppImage\n".encode()
    rel = updater.ReleaseInfo("v0.5.0", "0.5.0", "v0.5.0", "", "", False, "",
                              "FreeDock-linux-x86_64.AppImage", "https://dl/app", len(content), "https://dl/sums", "")

    def fake_bad(url, dest, cb):
        data = bad_sums if url.endswith("sums") else content
        dest.write_bytes(data)
        if cb:
            cb(len(data), len(data))

    with pytest.raises(updater.UpdateError, match="SHA-256"):
        updater.download_and_verify(rel, tmp_path / "bad", downloader=fake_bad)

    def fake_good(url, dest, cb):
        data = good_sums if url.endswith("sums") else content
        dest.write_bytes(data)
        if cb:
            cb(len(data), len(data))

    out = updater.download_and_verify(rel, tmp_path / "good", downloader=fake_good)
    assert out.read_bytes() == content


def test_apply_update_appimage_atomic_replace(tmp_path):
    target = tmp_path / "FreeDock.AppImage"
    target.write_bytes(b"\x7fELFold")
    new_bin = tmp_path / "staging" / "FreeDock-linux-x86_64.AppImage"
    new_bin.parent.mkdir()
    new_bin.write_bytes(b"\x7fELFnew-version")
    ok, _msg = updater.apply_update(new_bin, install_kind=updater.InstallKind.APPIMAGE, target_path=target, relaunch=False)
    assert ok is True
    assert target.read_bytes() == b"\x7fELFnew-version"
    if sys.platform != "win32":
        assert target.stat().st_mode & 0o111


def test_apply_rejects_corrupt_archive_and_validates_win_zip(tmp_path):
    bad_zip = tmp_path / "FreeDock-windows-x64.zip"
    bad_zip.write_bytes(b"not a zip")
    ok, _ = updater.apply_update(bad_zip, install_kind=updater.InstallKind.WINDOWS_FROZEN, target_path=tmp_path / "app", relaunch=False)
    assert ok is False

    bad_elf = tmp_path / "FreeDock-linux-x86_64.AppImage"
    bad_elf.write_bytes(b"<html>404</html>")
    ok2, _ = updater.apply_update(bad_elf, install_kind=updater.InstallKind.APPIMAGE, target_path=tmp_path / "old.AppImage", relaunch=False)
    assert ok2 is False

    good_zip = tmp_path / "good.zip"
    with zipfile.ZipFile(good_zip, "w") as zf:
        zf.writestr("FreeDock/FreeDock.exe", b"MZfake")
    ok3, _ = updater.apply_update(good_zip, install_kind=updater.InstallKind.WINDOWS_FROZEN, target_path=tmp_path / "app", relaunch=False)
    assert ok3 is True


def test_detect_install_kind_source_and_refuses_overwrite(tmp_path):
    with patch.dict("os.environ", {}, clear=False), patch("sys.frozen", False, create=True):
        kind = updater.detect_install_kind()
        assert kind in (updater.InstallKind.SOURCE, updater.InstallKind.VENV)
    dummy = tmp_path / "FreeDock.AppImage"
    dummy.write_bytes(b"\x7fELFok")
    ok, msg = updater.apply_update(dummy, install_kind=updater.InstallKind.SOURCE, relaunch=False)
    assert ok is False and "source" in msg.lower()
