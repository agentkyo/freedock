"""Tests for sidebar SettingsDialog, UpdatesPanel, and MainWindow update banner."""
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
