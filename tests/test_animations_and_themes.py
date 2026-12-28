"""Tests for new tile animations, 16 palettes, and 1-click global theme presets."""
from PySide6.QtGui import QGuiApplication

from freedock import style
from freedock.gui import theme
from freedock.render.painter import ANIMATIONS, Visual, render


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
