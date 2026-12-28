"""Dark design system shared by every FreeDock window, plus curated key palettes and global themes."""
from __future__ import annotations

ACCENT = "#5b8cff"
ACCENT_HOVER = "#749eff"

STYLE = f"""
* {{ font-family: "Inter", "Segoe UI", sans-serif; font-size: 13px; color: #e8ecf4; }}
QMainWindow, QDialog, QWidget#root {{ background: #0b0e14; }}
QWidget#panel, QScrollArea#panel > QWidget > QWidget {{ background: #121620; }}
QFrame#card, QWidget#card {{
    background: #171c28;
    border: 1px solid #242c3e;
    border-radius: 12px;
}}
QWidget#banner {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #15223d, stop:1 #1b1636);
    border-bottom: 1px solid #2f4578;
}}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: #0b0e14; }}
QScrollArea#panel > QWidget > QWidget {{ background: #121620; }}
QLabel#h1 {{ font-size: 19px; font-weight: 800; letter-spacing: 0.3px; color: #f4f7fc; }}
QLabel#h2 {{ font-size: 11px; font-weight: 700; color: #8b95ad; text-transform: uppercase; letter-spacing: 1.1px; padding-top: 8px; }}
QLabel#muted {{ color: #8b95ad; }}
QLabel#pill {{ background: #1c2231; border: 1px solid #2a3348; border-radius: 11px; padding: 4px 11px; color: #95a0b8; font-weight: 600; }}
QLabel#pillok {{ background: #0e2e1c; border: 1px solid #1d5c38; border-radius: 11px; padding: 4px 11px; color: #4ade80; font-weight: 600; }}
QLabel#pillwarn {{ background: #332409; border: 1px solid #6b4b12; border-radius: 11px; padding: 4px 11px; color: #facc15; font-weight: 600; }}

QLineEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: #0d1017;
    border: 1px solid #262e42;
    border-radius: 8px;
    padding: 6px 9px;
    selection-background-color: {ACCENT};
}}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border-color: {ACCENT};
    background: #101520;
}}
QComboBox::drop-down {{ border: none; width: 22px; }}
QComboBox QAbstractItemView {{
    background: #141925;
    border: 1px solid #2a3348;
    border-radius: 8px;
    padding: 4px;
    selection-background-color: #263454;
}}

QPushButton {{
    background: #1b2130;
    border: 1px solid #2a3348;
    border-radius: 8px;
    padding: 7px 12px;
    font-weight: 500;
}}
QPushButton:hover {{ background: #232b3e; border-color: #3d4a66; }}
QPushButton:pressed {{ background: #161b27; }}
QPushButton:disabled {{ color: #5b6478; background: #141822; border-color: #1f2534; }}
QPushButton#primary {{ background: {ACCENT}; border-color: {ACCENT}; color: white; font-weight: 700; }}
QPushButton#primary:hover {{ background: {ACCENT_HOVER}; border-color: {ACCENT_HOVER}; }}
QPushButton#danger {{ color: #f87171; border-color: #3b2026; background: #201418; }}
QPushButton#danger:hover {{ background: #2d181e; border-color: #7f2b36; }}
QPushButton#link {{
    background: transparent; border: none; text-align: left; color: #8fb2ff; font-weight: 600; padding: 6px 2px;
}}
QPushButton#link:hover {{ color: #b5ceff; }}
QPushButton#chip {{
    background: #161b27;
    border: 1px solid #262e42;
    border-radius: 13px;
    padding: 4px 11px;
    font-size: 12px;
    color: #9aa5bd;
}}
QPushButton#chip:hover {{ background: #1e2536; color: #e8ecf4; }}
QPushButton#chip:checked {{ background: #21345c; border-color: {ACCENT}; color: #ffffff; font-weight: 700; }}
QPushButton:checked {{ background: #233357; border-color: {ACCENT}; color: #ffffff; }}

QListWidget, QListView {{ background: #121620; border: none; outline: none; }}
QListWidget::item, QListView::item {{ padding: 8px 10px; border-radius: 8px; margin: 2px 6px; }}
QListWidget::item:selected, QListView::item:selected {{ background: #22304e; color: white; font-weight: 600; }}
QListWidget::item:hover, QListView::item:hover {{ background: #1a2030; }}

QListWidget#sidebar {{
    background: #0e121a;
    border-right: 1px solid #1f2636;
    padding: 8px 4px;
}}
QListWidget#sidebar::item {{
    padding: 10px 12px;
    border-radius: 9px;
    margin: 2px 6px;
    color: #9ba5bc;
}}
QListWidget#sidebar::item:selected {{
    background: #1e2b48;
    color: #ffffff;
    font-weight: 700;
}}
QListWidget#sidebar::item:hover {{ background: #161d2d; color: #e8ecf4; }}

QGroupBox {{ border: 1px solid #242c3e; border-radius: 10px; margin-top: 14px; padding: 12px 10px 10px 10px; }}
QGroupBox::title {{ subcontrol-origin: margin; left: 10px; padding: 0 6px; color: #8b95ad; font-weight: 700; }}
QSlider::groove:horizontal {{ height: 5px; background: #232a3c; border-radius: 2px; }}
QSlider::handle:horizontal {{ background: #ffffff; border: 2px solid {ACCENT}; width: 14px; height: 14px; margin: -6px 0; border-radius: 8px; }}
QSlider::sub-page:horizontal {{ background: {ACCENT}; border-radius: 2px; }}
QProgressBar {{
    background: #141925; border: 1px solid #262e42; border-radius: 6px; text-align: center; height: 14px; font-size: 11px;
}}
QProgressBar::chunk {{ background: {ACCENT}; border-radius: 5px; }}
QCheckBox::indicator {{ width: 17px; height: 17px; border-radius: 5px; border: 1px solid #3a455e; background: #0d1017; }}
QCheckBox::indicator:checked {{ background: {ACCENT}; border-color: {ACCENT}; }}
QToolTip {{ background: #1b2233; border: 1px solid #33405c; border-radius: 6px; padding: 6px 8px; color: #f4f7fc; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #2c354b; border-radius: 4px; min-height: 30px; }}
QScrollBar::handle:vertical:hover {{ background: #3e4b69; }}
QScrollBar::add-line, QScrollBar::sub-line {{ height: 0; }}
QMenu {{ background: #141925; border: 1px solid #2a3348; border-radius: 8px; padding: 5px; }}
QMenu::item {{ padding: 6px 18px; border-radius: 6px; }}
QMenu::item:selected {{ background: #233357; }}
QStatusBar {{ background: #090b10; color: #8b95ad; border-top: 1px solid #1b2130; }}
QTabBar::tab {{ background: transparent; padding: 8px 14px; color: #8b95ad; }}
QTabBar::tab:selected {{ color: white; border-bottom: 2px solid {ACCENT}; }}
"""

# 16 curated one-click key palettes: (name, bg, bg2, accent)
PALETTES: list[tuple[str, str, str, str]] = [
    ("Midnight", "#1d2b53", "#0b1020", "#5b8cff"),
    ("Neon", "#3b1d6e", "#160b2e", "#a855f7"),
    ("Cyberpunk", "#2c0735", "#090b1c", "#00f5d4"),
    ("Catppuccin", "#313244", "#181825", "#cba6f7"),
    ("Nord", "#2e3440", "#1b2029", "#88c0d0"),
    ("Mint", "#0f2a1d", "#07130d", "#22c55e"),
    ("Ember", "#431407", "#1c0802", "#f97316"),
    ("Racing", "#3a0d14", "#1a0609", "#f43f5e"),
    ("Gold", "#3a2a05", "#1a1302", "#facc15"),
    ("Ocean", "#062a33", "#03161b", "#22d3ee"),
    ("Sunset", "#4a1942", "#1f0c24", "#fb7185"),
    ("Sakura", "#3d182d", "#180a14", "#f472b6"),
    ("Matrix", "#062411", "#020d06", "#10b981"),
    ("Crimson", "#450a0a", "#180303", "#ef4444"),
    ("Carbon", "#1e2533", "#0d1118", "#94a3b8"),
    ("Mono", "#121212", "#000000", "#ffffff"),
]

# 1-click global theme presets for profile.theme (Settings -> Theme & Looks)
THEME_PRESETS: list[dict] = [
    {
        "id": "default_dark",
        "name": "Midnight Glass",
        "style": {
            "bg": "#161a24", "bg2": "#0d1018", "grad": "diag", "accent": "#5b8cff",
            "fg": "#f5f7fb", "radius": 1.0, "border": "auto", "sheen": True,
            "active_anim": "glow", "change": "fade",
        },
    },
    {
        "id": "cyberpunk",
        "name": "Cyberpunk Neon",
        "style": {
            "bg": "#240a34", "bg2": "#070b1a", "grad": "diag", "accent": "#00f5d4",
            "fg": "#f8fafc", "radius": 0.6, "border": "accent", "sheen": True,
            "active_anim": "neon", "change": "zoom",
        },
    },
    {
        "id": "nord_frost",
        "name": "Nord Frost",
        "style": {
            "bg": "#2e3440", "bg2": "#1c212b", "grad": "vertical", "accent": "#88c0d0",
            "fg": "#eceff4", "radius": 1.15, "border": "auto", "sheen": False,
            "active_anim": "breathe", "change": "fade",
        },
    },
    {
        "id": "racing_carbon",
        "name": "Racing Carbon",
        "style": {
            "bg": "#18181b", "bg2": "#09090b", "grad": "vertical", "accent": "#ef4444",
            "fg": "#fafafa", "radius": 0.45, "border": "accent", "sheen": True,
            "active_anim": "pulse", "change": "zoom",
        },
    },
    {
        "id": "minimal_matte",
        "name": "Minimal Matte",
        "style": {
            "bg": "#17191f", "bg2": "#17191f", "grad": "vertical", "accent": "#e2e8f0",
            "fg": "#f1f5f9", "radius": 1.35, "border": "none", "sheen": False,
            "active_anim": "glow", "change": "slide",
        },
    },
    {
        "id": "sunset_glass",
        "name": "Sunset Aurora",
        "style": {
            "bg": "#3b1436", "bg2": "#130b24", "grad": "radial", "accent": "#fb7185",
            "fg": "#fff1f2", "radius": 1.2, "border": "auto", "sheen": True,
            "active_anim": "shimmer", "change": "fade",
        },
    },
]
