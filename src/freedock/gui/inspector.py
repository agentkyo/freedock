"""Right-hand panel: card-based editor for the selected key, strip zone, knob, or swipe."""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import (QComboBox, QFileDialog, QFormLayout, QFrame, QGridLayout, QHBoxLayout, QLabel,
                               QLineEdit, QPushButton, QScrollArea, QVBoxLayout, QWidget)

from ..i18n import tr
from ..profile import Knob, Page, Slot
from ..render.painter import icon_image
from .editors import ActionEditor, ColorButton, IconPicker, StyleEditor, WidgetEditor, section
from .theme import PALETTES


def _card(title: str | None = None) -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("card")
    lay = QVBoxLayout(frame)
    lay.setContentsMargins(12, 10, 12, 12)
    lay.setSpacing(8)
    if title:
        lbl = section(title)
        lbl.setStyleSheet("padding-top: 0;")
        lay.addWidget(lbl)
    return frame, lay


class Inspector(QScrollArea):
    changed = Signal()
    advanced_open = False          # remembered while the app runs

    def __init__(self, context):
        super().__init__()
        self.context = context
        self.setObjectName("panel")
        self.setWidgetResizable(True)
        self.setMinimumWidth(390)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.target: str | None = None

    def show_target(self, page: Page, target: str) -> None:
        self.page, self.target = page, target
        body = QWidget()
        body.setObjectName("panel")
        lay = QVBoxLayout(body)
        lay.setContentsMargins(14, 12, 14, 16)
        lay.setSpacing(10)
        if target.startswith("key"):
            self._slot_ui(lay, page.keys[int(target[3:])], tr("ui.key_n", n=int(target[3:]) + 1), long_press=True)
        elif target.startswith("zone"):
            i = int(target[4:])
            self._slot_ui(lay, page.zones[i], tr("ui.zone_n", n=i + 1), long_press=False)
            hint = QLabel(tr("ui.zone_hint"))
            hint.setWordWrap(True)
            hint.setObjectName("muted")
            lay.addWidget(hint)
        elif target.startswith("knob"):
            self._knob_ui(lay, page.knobs[int(target[4:])], int(target[4:]))
        elif target == "swipe":
            self._swipe_ui(lay, page)
        lay.addStretch()
        for combo in body.findChildren(QComboBox):
            combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
            combo.setMinimumContentsLength(12)
        self.setWidget(body)

    # ------------------------------------------------------------------ slots
    def _slot_ui(self, lay: QVBoxLayout, slot: Slot, title: str, long_press: bool) -> None:
        header = QHBoxLayout()
        h = QLabel(title)
        h.setObjectName("h1")
        header.addWidget(h, 1)
        if slot.style:
            reset_st = QPushButton(tr("ui.reset_style"))
            reset_st.clicked.connect(lambda: self._reset_style(slot))
            header.addWidget(reset_st)
        lay.addLayout(header)

        # Card 1: Label & Icon / Picture
        c_basic, b_lay = _card(tr("ui.appearance_basic"))
        form = QFormLayout()
        form.setSpacing(8)
        label = QLineEdit(slot.label)
        label.setPlaceholderText(tr("ui.label_hint"))
        label.textChanged.connect(lambda t: self._edit(slot, "label", t))
        form.addRow(tr("ui.label"), label)

        icon_row = QHBoxLayout()
        icon_btn = QPushButton(slot.icon or tr("ui.choose_icon"))
        tint = slot.style.get("icon_color") or slot.style.get("fg") or "#e6e9f0"
        if slot.icon and (img := icon_image(slot.icon, tint, 18)):
            icon_btn.setIcon(QIcon(QPixmap.fromImage(img)))

        def pick_icon():
            settings = getattr(self.context, "settings", None)
            d = IconPicker(self, slot.icon, settings=settings, initial_color=tint)
            if d.exec():
                self._edit(slot, "icon", d.choice)
                if d.choice and d.chosen_color:
                    slot.style["icon_color"] = d.chosen_color
                    self.changed.emit()
                self.show_target(self.page, self.target)
        icon_btn.clicked.connect(pick_icon)

        img_btn = QPushButton(tr("ui.picture"))
        img_btn.setToolTip(slot.image or "")

        def pick_image():
            path, _ = QFileDialog.getOpenFileName(
                self, tr("ui.picture"), "",
                tr("ui.picture_filter") + " (*.png *.jpg *.jpeg *.bmp *.gif *.webp *.apng)",
            )
            self._edit(slot, "image", path or None)
        img_btn.clicked.connect(pick_image)
        icon_row.addWidget(icon_btn, 1)
        icon_row.addWidget(img_btn)
        form.addRow(tr("ui.icon"), icon_row)
        b_lay.addLayout(form)
        lay.addWidget(c_basic)

        # Card 2: Colors & 16 Curated Palettes
        c_col, col_lay = _card(tr("ui.appearance_style"))
        colors = QHBoxLayout()
        for key, tip in (("bg", "ui.color_bg"), ("bg2", "ui.color_bg2"), ("accent", "ui.color_accent"), ("fg", "ui.color_fg")):
            b = ColorButton(slot.style.get(key), allow_none=True)
            b.setToolTip(tr(tip))
            b.changed.connect(lambda c, k=key: self._style(slot, k, c))
            colors.addWidget(b)
        colors.addStretch()
        col_lay.addLayout(colors)

        pal = QGridLayout()
        pal.setSpacing(6)
        for i, (name, bg, bg2, accent) in enumerate(PALETTES):
            b = QPushButton()
            b.setFixedHeight(26)
            b.setToolTip(name)
            b.setCursor(Qt.CursorShape.PointingHandCursor)
            b.setStyleSheet(
                f"background: qlineargradient(x1:0,y1:0,x2:1,y2:1, stop:0 {bg}, stop:1 {bg2});"
                f"border: 2px solid {accent}; border-radius: 7px; padding: 0;"
            )
            b.clicked.connect(lambda _=False, bg=bg, bg2=bg2, a=accent: self._palette(slot, bg, bg2, a))
            pal.addWidget(b, i // 4, i % 4)
        col_lay.addLayout(pal)
        lay.addWidget(c_col)

        # Card 3: Style & Live Animations (collapsible)
        c_anim, a_lay = _card()
        more = QPushButton(("▾ " if Inspector.advanced_open else "▸ ") + tr("ui.appearance_anim"))
        more.setObjectName("link")
        a_lay.addWidget(more)
        looks = StyleEditor(slot.style)
        looks.changed.connect(self.changed.emit)
        looks.setVisible(Inspector.advanced_open)
        a_lay.addWidget(looks)

        def toggle_looks():
            Inspector.advanced_open = not Inspector.advanced_open
            looks.setVisible(Inspector.advanced_open)
            more.setText(("▾ " if Inspector.advanced_open else "▸ ") + tr("ui.appearance_anim"))
        more.clicked.connect(toggle_looks)
        lay.addWidget(c_anim)

        # Card 4: Live widget
        c_wid, w_lay = _card(tr("ui.live_widget"))
        we = WidgetEditor(slot.widget, self.context)
        we.changed.connect(lambda w: self._edit(slot, "widget", w))
        w_lay.addWidget(we)
        lay.addWidget(c_wid)

        # Card 5: Actions
        c_act, act_lay = _card(tr("ui.on_press"))
        ae = ActionEditor(slot.action, self.context)
        ae.changed.connect(lambda a: self._edit(slot, "action", a))
        act_lay.addWidget(ae)
        if long_press:
            act_lay.addWidget(section(tr("ui.on_long_press")))
            le = ActionEditor(slot.long_action, self.context)
            le.changed.connect(lambda a: self._edit(slot, "long_action", a))
            act_lay.addWidget(le)
        lay.addWidget(c_act)

        clear = QPushButton(tr("ui.clear_slot"))
        clear.setObjectName("danger")
        clear.clicked.connect(lambda: self._clear(slot))
        lay.addWidget(clear)

    def _knob_ui(self, lay, knob: Knob, i: int) -> None:
        h = QLabel(tr("ui.knob_n", n=i + 1))
        h.setObjectName("h1")
        lay.addWidget(h)
        hint = QLabel(tr("ui.knob_hint"))
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        lay.addWidget(hint)
        for attr, title in (("left", "ui.rotate_left"), ("right", "ui.rotate_right"), ("press", "ui.knob_press")):
            card, c_lay = _card(tr(title))
            ed = ActionEditor(getattr(knob, attr), self.context)
            ed.changed.connect(lambda a, attr=attr: self._edit(knob, attr, a))
            c_lay.addWidget(ed)
            lay.addWidget(card)

    def _swipe_ui(self, lay, page: Page) -> None:
        h = QLabel(tr("ui.swipe"))
        h.setObjectName("h1")
        lay.addWidget(h)
        hint = QLabel(tr("ui.swipe_hint"))
        hint.setWordWrap(True)
        hint.setObjectName("muted")
        lay.addWidget(hint)
        for attr, title in (("swipe_left", "ui.swipe_left"), ("swipe_right", "ui.swipe_right")):
            card, c_lay = _card(tr(title))
            ed = ActionEditor(getattr(page, attr), self.context)
            ed.changed.connect(lambda a, attr=attr: self._edit(page, attr, a))
            c_lay.addWidget(ed)
            lay.addWidget(card)

    # ------------------------------------------------------------------ mutations
    def _edit(self, obj, attr, value) -> None:
        setattr(obj, attr, value or None if attr != "label" else value)
        self.changed.emit()

    def _style(self, slot: Slot, key: str, color: str) -> None:
        if color:
            slot.style[key] = color
        else:
            slot.style.pop(key, None)
        self.changed.emit()

    def _palette(self, slot: Slot, bg: str, bg2: str, accent: str) -> None:
        slot.style.update(bg=bg, bg2=bg2, accent=accent)
        self.changed.emit()
        self.show_target(self.page, self.target)

    def _reset_style(self, slot: Slot) -> None:
        slot.style.clear()
        self.changed.emit()
        self.show_target(self.page, self.target)

    def _clear(self, slot: Slot) -> None:
        slot.label, slot.icon, slot.image = "", None, None
        slot.style, slot.action, slot.long_action, slot.widget = {}, None, None, None
        self.changed.emit()
        self.show_target(self.page, self.target)
