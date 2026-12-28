"""Visual customization controls: GradientPicker, live AnimationGallery, and 1-click ThemePresetBar."""
from __future__ import annotations

import copy
import time
from typing import Callable

from PySide6.QtCore import QSize, Qt, QTimer, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QPushButton, QToolButton, QWidget

from ..i18n import tr
from ..render.painter import ANIMATIONS, Visual, render
from .theme import THEME_PRESETS

_GRAD_OPTIONS: tuple[tuple[str | None, str, str], ...] = (
    (None, "↺", "background: #141925;"),
    ("diag", "↘", "background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 #5b8cff, stop:1 #0b1020);"),
    ("vertical", "↓", "background: qlineargradient(x1:0,y1:0,x2:0,y2:1, stop:0 #5b8cff, stop:1 #0b1020);"),
    ("horizontal", "→", "background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #5b8cff, stop:1 #0b1020);"),
    ("radial", "◎", "background: qradialgradient(cx:0.5,cy:0.4,radius:0.7, stop:0 #5b8cff, stop:1 #0b1020);"),
)


class GradientPicker(QWidget):
    """Graphical direction picker for key/page/theme gradients."""
    changed = Signal(object)

    def __init__(self, value: str | None = None, allow_inherit: bool = True, inherit_label: str | None = None):
        super().__init__()
        self.value = value
        self.buttons: dict[str | None, QPushButton] = {}
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        for key, glyph, css in _GRAD_OPTIONS:
            if key is None and not allow_inherit:
                continue
            b = QPushButton(glyph)
            b.setCheckable(True)
            b.setFixedSize(36, 30)
            tip = (inherit_label or tr("style.inherit")) if key is None else tr(f"style.grad.{key}")
            b.setToolTip(tip)
            b.setProperty("_grad_css", css)
            b.clicked.connect(lambda _=False, k=key: self.select(k))
            row.addWidget(b)
            self.buttons[key] = b
        row.addStretch()
        self._sync_styles()

    def _sync_styles(self) -> None:
        for k, b in self.buttons.items():
            active = k == self.value
            b.setChecked(active)
            border = "2px solid #5b8cff" if active else "1px solid #2a3348"
            css = b.property("_grad_css") or ""
            b.setStyleSheet(f"{css} border: {border}; border-radius: 7px; color: #ffffff; font-weight: 700; padding: 0;")

    def select(self, key: str | None) -> None:
        self.value = key
        self._sync_styles()
        self.changed.emit(key)


class AnimationGallery(QWidget):
    """Clickable grid of live-animated tile previews rendered via painter.render()."""
    changed = Signal(object)

    def __init__(
        self,
        value: str | None = None,
        accent: str = "#5b8cff",
        allow_inherit: bool = True,
        inherit_label: str | None = None,
    ):
        super().__init__()
        self.value = value
        self.accent = accent or "#5b8cff"
        self.buttons: dict[str | None, QToolButton] = {}
        self._t0 = time.monotonic()

        grid = QGridLayout(self)
        grid.setContentsMargins(0, 4, 0, 4)
        grid.setSpacing(6)

        items: list[tuple[str | None, str]] = []
        if allow_inherit:
            items.append((None, inherit_label or tr("style.inherit")))
        items.append(("none", tr("anim.none")))
        for anim in ANIMATIONS:
            items.append((anim, tr(f"anim.{anim}")))

        cols = 3
        for idx, (key, label) in enumerate(items):
            btn = QToolButton()
            btn.setCheckable(True)
            btn.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextUnderIcon)
            btn.setText(label)
            btn.setIconSize(QSize(48, 48))
            btn.setMinimumSize(86, 74)
            btn.setToolTip(label)
            btn.clicked.connect(lambda _=False, k=key: self.select(k))
            grid.addWidget(btn, idx // cols, idx % cols)
            self.buttons[key] = btn

        self._timer = QTimer(self)
        self._timer.setInterval(95)  # ~10.5 fps smooth preview while visible
        self._timer.timeout.connect(self._tick)
        self._sync_styles()
        self._tick()

    def showEvent(self, event) -> None:
        super().showEvent(event)
        self._timer.start()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def _sync_styles(self) -> None:
        for k, b in self.buttons.items():
            active = k == self.value
            b.setChecked(active)
            border = "2px solid #5b8cff" if active else "1px solid #242c3e"
            bg = "#1d2944" if active else "#131722"
            b.setStyleSheet(
                f"QToolButton {{ background: {bg}; border: {border}; border-radius: 9px; padding: 4px; "
                f"font-size: 11px; color: #dbe3f2; }} QToolButton:hover {{ border-color: #4b6599; }}"
            )

    def select(self, key: str | None) -> None:
        self.value = key
        self._sync_styles()
        self.changed.emit(key)

    def _tick(self) -> None:
        elapsed = time.monotonic() - self._t0
        for key, btn in self.buttons.items():
            if key in (None, "none"):
                if not btn.icon().isNull():
                    continue
                v = Visual(bg="#171d2c", bg2="#0d1018", accent=self.accent, icon="sparkles" if key is None else "ban")
            else:
                per = ANIMATIONS.get(key, 2.0)
                phase = (elapsed / per) % 1.0
                v = Visual(bg="#192136", bg2="#0b101d", accent=self.accent, icon="sparkles", anim=key, anim_t=phase)
            img = render(v, 52, 52)
            btn.setIcon(QIcon(QPixmap.fromImage(img)))


class ThemePresetBar(QWidget):
    """One-click global theme preset cards for profile.theme."""

    def __init__(self, on_pick: Callable[[dict], None]):
        super().__init__()
        self._on_pick = on_pick
        self.buttons: list[QPushButton] = []
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 4, 0, 4)
        grid.setSpacing(8)
        for idx, preset in enumerate(THEME_PRESETS):
            st = preset["style"]
            bg = st.get("bg", "#161a24")
            bg2 = st.get("bg2", bg)
            acc = st.get("accent", "#5b8cff")
            fg = st.get("fg", "#f5f7fb")
            btn = QPushButton(preset["name"])
            btn.setMinimumHeight(46)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setStyleSheet(
                f"QPushButton {{ background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {bg}, stop:1 {bg2}); "
                f"border: 2px solid {acc}; border-radius: 10px; color: {fg}; font-weight: 700; padding: 8px 10px; }}"
                f"QPushButton:hover {{ border-color: #ffffff; }}"
            )
            btn.clicked.connect(lambda _=False, s=st: self._on_pick(copy.deepcopy(s)))
            grid.addWidget(btn, idx // 3, idx % 3)
            self.buttons.append(btn)
