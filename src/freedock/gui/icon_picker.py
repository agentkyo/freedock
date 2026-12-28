"""Upgraded IconPicker: category chips, PT/ES/EN keyword search, live tint preview, favorites & recents."""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache

from PySide6.QtCore import QAbstractListModel, QModelIndex, QSize, QSortFilterProxyModel, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QColorDialog, QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QLineEdit,
                               QListView, QPushButton, QVBoxLayout, QWidget)

from ..i18n import tr
from ..render.painter import ICON_DIR, available_icons, icon_image

CATEGORIES: tuple[str, ...] = (
    "all", "favorites", "recent", "media", "system", "games", "navigation", "communication", "weather", "dev",
)

# English token -> PT/ES search aliases so Portuguese/Spanish users can search naturally
MULTILINGUAL_ALIASES: dict[str, str] = {
    "volume": "som audio volume volumen sonido altavoz caixa",
    "sound": "som audio sonido barulho",
    "speaker": "som caixa alto-falante altavoz",
    "mic": "microfone voz gravar microfono falar",
    "music": "musica cancao song tocar",
    "play": "tocar reproduzir iniciar play",
    "pause": "pausar parar pausa",
    "skip": "proxima anterior pular saltar faixa pista",
    "video": "video camera gravar film",
    "camera": "camera foto captura screenshot",
    "car": "carro veiculo auto coche corrida dirigir",
    "truck": "caminhao camion carga",
    "plane": "aviao voo voar avion vuelo",
    "gamepad": "jogo controle joystick mando gamer",
    "trophy": "trofeu vitoria conquista premio",
    "gauge": "velocimetro painel rpm turbo",
    "flame": "fogo chama calor turbo",
    "zap": "raio energia eletrico flash luz",
    "sun": "sol brilho claro dia luz",
    "moon": "lua noite escuro tema",
    "cloud": "nuvem clima tempo chuva lluvia",
    "rain": "chuva lluvia agua",
    "snow": "neve nieve frio",
    "wind": "vento viento ar",
    "thermometer": "temperatura calor frio grau",
    "clock": "relogio hora tempo reloj",
    "timer": "cronometro temporizador pomodoro",
    "calendar": "calendario data dia fecha",
    "folder": "pasta diretorio arquivo carpeta",
    "file": "arquivo documento fichero",
    "trash": "lixo lixeira apagar excluir borrar",
    "save": "salvar guardar disco",
    "download": "baixar download descargar atualizar",
    "upload": "enviar subir upload",
    "settings": "configuracoes ajustes engrenagem opcoes",
    "lock": "cadeado bloquear senha trancar",
    "unlock": "desbloquear abrir",
    "power": "desligar ligar energia botao",
    "monitor": "tela monitor desktop janela pantalla",
    "keyboard": "teclado atalho tecla",
    "mouse": "mouse raton rolagem",
    "cpu": "processador cpu chip sistema",
    "wifi": "wifi rede internet sinal",
    "globe": "web site navegador internet mundo",
    "terminal": "terminal console comando shell linux",
    "code": "codigo programar dev script",
    "bot": "ia robo assistente ai claude codex",
    "sparkles": "ia magia brilho efeito animacao",
    "bell": "notificacao sino alerta aviso",
    "mail": "email correio mensagem carta",
    "message": "mensagem chat conversa discord",
    "phone": "telefone chamada ligacao",
    "arrow": "seta flecha direcao mover",
    "home": "inicio casa principal",
    "search": "buscar procurar lupa pesquisar",
    "heart": "coracao favorito curtir amor",
    "star": "estrela favorito destaque",
    "lightbulb": "lampada farol luz ideia",
    "scissors": "tesoura recorte cortar",
    "clipboard": "area transferencia colar copiar",
    "refresh": "atualizar recarregar sincronizar",
}

_CAT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "media": ("volume", "music", "play", "pause", "skip", "mic", "headphone", "speaker", "audio", "radio",
              "video", "film", "tv", "disc", "cast", "airplay", "repeat", "shuffle", "clapperboard", "podcast"),
    "system": ("settings", "sliders", "monitor", "laptop", "cpu", "hard-drive", "memory", "battery", "power",
               "lock", "unlock", "shield", "key", "folder", "file", "trash", "save", "download", "upload",
               "clipboard", "printer", "keyboard", "mouse", "usb", "bluetooth", "wifi", "bell", "refresh", "wrench"),
    "games": ("gamepad", "joystick", "dice", "trophy", "medal", "sword", "swords", "target", "crosshair",
              "car", "truck", "bus", "plane", "rocket", "gauge", "flag", "flame", "zap", "skull", "crown", "ghost"),
    "navigation": ("arrow", "chevron", "corner", "move", "compass", "map", "navigation", "home", "menu",
                   "layout", "grid", "panel", "layers", "sidebar", "maximize", "minimize", "external-link", "search"),
    "communication": ("message", "mail", "send", "phone", "video", "users", "user", "share", "at-sign",
                      "inbox", "megaphone", "radio", "rss", "globe", "link"),
    "weather": ("sun", "moon", "cloud", "rain", "snow", "wind", "thermometer", "droplet", "umbrella",
                "sunrise", "sunset", "rainbow", "tornado", "snowflake", "clock", "timer", "calendar", "alarm"),
    "dev": ("terminal", "code", "git", "branch", "bug", "database", "server", "bot", "brain", "sparkles",
            "webhook", "braces", "brackets", "binary", "container", "package", "workflow", "command"),
}

TINT_SWATCHES: tuple[str, ...] = (
    "#e6e9f0", "#5b8cff", "#22c55e", "#f43f5e", "#facc15", "#a855f7", "#22d3ee", "#f97316",
)


@lru_cache(maxsize=1)
def _icon_tags() -> dict[str, str]:
    try:
        tags = json.loads((ICON_DIR / "tags.json").read_text(encoding="utf-8"))
        return {k: " ".join(v) for k, v in tags.items()}
    except (OSError, ValueError):
        return {}


@lru_cache(maxsize=2048)
def categorize_icon(name: str, tags: str = "") -> set[str]:
    tokens = f"{name} {tags}".lower()
    cats = {"all"}
    for cat, words in _CAT_KEYWORDS.items():
        if any(w in tokens for w in words):
            cats.add(cat)
    return cats


def _strip_accents(text: str) -> str:
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join(ch for ch in nfkd if not unicodedata.combining(ch))


@lru_cache(maxsize=2048)
def search_blob(name: str, tags: str = "") -> str:
    base = _strip_accents(f"{name} {tags}".lower())
    parts = re.split(r"[^a-z0-9]+", base)
    extras = [MULTILINGUAL_ALIASES[p] for p in parts if p in MULTILINGUAL_ALIASES]
    if extras:
        return base + " " + " ".join(extras)
    return base


class _IconModel(QAbstractListModel):
    def __init__(self, tint: str = "#e6e9f0", favorites: set[str] | None = None):
        super().__init__()
        self.names = available_icons()
        self.tags = _icon_tags()
        self.tint = tint
        self.favorites = favorites if favorites is not None else set()
        self._cache: dict[tuple[str, str], QIcon] = {}
        self._cats = {n: categorize_icon(n, self.tags.get(n, "")) for n in self.names}
        self._blobs = {n: search_blob(n, self.tags.get(n, "")) for n in self.names}

    def set_tint(self, color: str) -> None:
        if color != self.tint:
            self.tint = color
            self.dataChanged.emit(self.index(0), self.index(len(self.names) - 1), [Qt.ItemDataRole.DecorationRole])

    def rowCount(self, parent=QModelIndex()):
        return len(self.names)

    def data(self, index, role):
        name = self.names[index.row()]
        if role == Qt.ItemDataRole.DecorationRole:
            key = (name, self.tint)
            if key not in self._cache:
                img = icon_image(name, self.tint, 36)
                self._cache[key] = QIcon(QPixmap.fromImage(img)) if img else QIcon()
            return self._cache[key]
        if role == Qt.ItemDataRole.ToolTipRole:
            star = " ★" if name in self.favorites else ""
            return f"{name}{star}"
        if role == Qt.ItemDataRole.UserRole:
            return self._blobs[name]
        if role == Qt.ItemDataRole.UserRole + 1:
            return self._cats[name]
        if role == Qt.ItemDataRole.UserRole + 2:
            return name
        return None


class _IconFilterProxy(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.category = "all"
        self.query = ""
        self.favorites: set[str] = set()
        self.recent: list[str] = []

    def filterAcceptsRow(self, source_row: int, source_parent: QModelIndex) -> bool:
        m: _IconModel = self.sourceModel()
        name = m.names[source_row]
        if self.category == "favorites":
            if name not in self.favorites:
                return False
        elif self.category == "recent":
            if name not in self.recent:
                return False
        elif self.category != "all":
            if self.category not in m._cats[name]:
                return False
        if self.query:
            blob = m._blobs[name]
            for term in self.query.split():
                if term not in blob:
                    return False
        return True


class IconPicker(QDialog):
    def __init__(self, parent=None, current: str | None = None, settings=None, initial_color: str = "#e6e9f0"):
        super().__init__(parent)
        self.setWindowTitle(tr("ui.choose_icon"))
        self.resize(740, 620)
        self.settings = settings
        self.choice: str | None = current
        self.chosen_color: str | None = None
        self._tint = initial_color or "#e6e9f0"
        favs = set(getattr(settings, "favorite_icons", []) or [])
        recents = list(getattr(settings, "recent_icons", []) or [])

        lay = QVBoxLayout(self)
        lay.setSpacing(10)

        # Top search + count + favorite toggle
        top = QHBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(tr("ui.search_icons"))
        top.addWidget(self.search, 1)
        self.count_lbl = QLabel()
        self.count_lbl.setObjectName("pill")
        top.addWidget(self.count_lbl)
        self.fav_btn = QPushButton("★")
        self.fav_btn.setToolTip(tr("icon.favorite_tip"))
        self.fav_btn.setFixedWidth(38)
        self.fav_btn.clicked.connect(self._toggle_selected_favorite)
        top.addWidget(self.fav_btn)
        lay.addLayout(top)

        # Category chips
        cats_row = QHBoxLayout()
        cats_row.setSpacing(6)
        self._cat_btns: dict[str, QPushButton] = {}
        for cat in CATEGORIES:
            b = QPushButton(tr(f"icon.cat.{cat}"))
            b.setObjectName("chip")
            b.setCheckable(True)
            b.setChecked(cat == "all")
            b.clicked.connect(lambda _=False, c=cat: self.set_category(c))
            cats_row.addWidget(b)
            self._cat_btns[cat] = b
        cats_row.addStretch()
        lay.addLayout(cats_row)

        # Preview color tint row
        tint_row = QHBoxLayout()
        tint_lbl = QLabel(tr("icon.tint_color") + ":")
        tint_lbl.setObjectName("muted")
        tint_row.addWidget(tint_lbl)
        for col in TINT_SWATCHES:
            sw = QPushButton()
            sw.setFixedSize(22, 22)
            sw.setToolTip(col)
            sw.setStyleSheet(f"background:{col}; border: 2px solid #2a3348; border-radius: 11px; padding: 0;")
            sw.clicked.connect(lambda _=False, c=col: self.set_tint(c))
            tint_row.addWidget(sw)
        custom_tint = QPushButton("…")
        custom_tint.setFixedSize(26, 22)
        custom_tint.setStyleSheet("padding: 0;")
        custom_tint.setToolTip(tr("ui.pick_color"))
        custom_tint.clicked.connect(self._pick_custom_tint)
        tint_row.addWidget(custom_tint)
        tint_row.addStretch()
        self.selected_lbl = QLabel(current or "")
        self.selected_lbl.setObjectName("muted")
        tint_row.addWidget(self.selected_lbl)
        lay.addLayout(tint_row)

        # Icon grid
        self.model = _IconModel(tint=self._tint, favorites=favs)
        self.proxy = _IconFilterProxy(self)
        self.proxy.favorites = favs
        self.proxy.recent = recents
        self.proxy.setSourceModel(self.model)

        self.view = QListView()
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setIconSize(QSize(36, 36))
        self.view.setGridSize(QSize(68, 68))
        self.view.setUniformItemSizes(True)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setModel(self.proxy)
        lay.addWidget(self.view, 1)

        bb = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        clear = bb.addButton(tr("ui.no_icon"), QDialogButtonBox.ButtonRole.ResetRole)
        lay.addWidget(bb)

        self.search.textChanged.connect(self._on_search)
        self.view.doubleClicked.connect(self._accept_index)
        self.view.clicked.connect(self._on_clicked)
        bb.accepted.connect(lambda: self._accept_index(self.view.currentIndex()))
        bb.rejected.connect(self.reject)
        clear.clicked.connect(self._clear)
        self._update_count()
        self.search.setFocus()

    def _refilter(self) -> None:
        if hasattr(self.proxy, "beginFilterChange"):
            self.proxy.beginFilterChange()
            self.proxy.endFilterChange()
        else:
            self.proxy.invalidate()

    def set_category(self, category: str) -> None:
        self.proxy.category = category
        for c, btn in self._cat_btns.items():
            btn.setChecked(c == category)
        self._refilter()
        self._update_count()

    def set_tint(self, color: str) -> None:
        self._tint = color
        self.chosen_color = color
        self.model.set_tint(color)

    def _pick_custom_tint(self) -> None:
        c = QColorDialog.getColor(QColor(self._tint), self, tr("ui.pick_color"))
        if c.isValid():
            self.set_tint(c.name())

    def _on_search(self, text: str) -> None:
        self.proxy.query = _strip_accents(text.strip().lower())
        self._refilter()
        self._update_count()

    def _update_count(self) -> None:
        self.count_lbl.setText(tr("icon.count", n=self.proxy.rowCount()))

    def _on_clicked(self, idx: QModelIndex) -> None:
        if idx.isValid():
            name = self.model.names[self.proxy.mapToSource(idx).row()]
            self.selected_lbl.setText(name)
            self.fav_btn.setText("★" if name in self.proxy.favorites else "☆")

    def toggle_favorite(self, name: str) -> None:
        if not name:
            return
        if name in self.proxy.favorites:
            self.proxy.favorites.remove(name)
        else:
            self.proxy.favorites.add(name)
        if self.settings is not None:
            self.settings.favorite_icons = sorted(self.proxy.favorites)
            try:
                self.settings.save()
            except OSError:
                pass
        if self.proxy.category == "favorites":
            self._refilter()
            self._update_count()

    def _toggle_selected_favorite(self) -> None:
        idx = self.view.currentIndex()
        name = self.model.names[self.proxy.mapToSource(idx).row()] if idx.isValid() else self.choice
        if name:
            self.toggle_favorite(name)
            self.fav_btn.setText("★" if name in self.proxy.favorites else "☆")

    def _record_recent(self, name: str) -> None:
        if self.settings is None or not name:
            return
        rec = [r for r in (self.settings.recent_icons or []) if r != name]
        rec.insert(0, name)
        self.settings.recent_icons = rec[:24]
        try:
            self.settings.save()
        except OSError:
            pass

    def _accept_index(self, idx: QModelIndex) -> None:
        if idx.isValid():
            self.choice = self.model.names[self.proxy.mapToSource(idx).row()]
            self._record_recent(self.choice)
            self.accept()
        elif self.choice:
            self.accept()

    def _clear(self) -> None:
        self.choice = None
        self.chosen_color = None
        self.accept()
