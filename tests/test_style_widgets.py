"""Tests for GradientPicker, live AnimationGallery, ThemePresetBar, and StyleEditor integration."""
from PySide6.QtWidgets import QApplication

from freedock.gui.editors import StyleEditor
from freedock.gui.style_widgets import AnimationGallery, GradientPicker, ThemePresetBar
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
