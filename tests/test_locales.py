"""Tests verifying EN/PT/ES translation completeness and v0.4 keys."""
import json
from pathlib import Path


def test_locales_complete_and_include_v05_keys():
    loc_dir = Path(__file__).resolve().parents[1] / "src" / "freedock" / "locales"
    data = {lang: json.loads((loc_dir / f"{lang}.json").read_text(encoding="utf-8")) for lang in ("en", "pt", "es")}
    assert set(data["en"]) == set(data["pt"]) == set(data["es"])
    required = {
        "anim.neon", "anim.bounce", "anim.glitch", "anim.equalizer",
        "ui.updates", "update.check_now", "update.force_now", "update.channel.stable", "update.channel.nightly",
        "icon.cat.all", "icon.cat.favorites", "icon.cat.recent", "ui.theme_presets", "ui.anim_gallery",
    }
    assert required <= set(data["en"])
    assert ".exe" not in data["en"]["ui.process"]
    assert ".exe" not in data["pt"]["ui.process"]
    assert ".exe" not in data["es"]["ui.process"]
