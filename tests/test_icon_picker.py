"""Tests for the upgraded IconPicker with categories, multilingual search, tint preview, and favorites."""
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
    dlg.toggle_favorite("car")
    assert "car" not in s.favorite_icons
