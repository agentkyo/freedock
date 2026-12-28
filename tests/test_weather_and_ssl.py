"""Tests for cross-distro SSL context and weather refresh interval + rain/storm alerts."""
import ssl
from unittest.mock import patch

from PySide6.QtWidgets import QApplication

from freedock import net
from freedock.engine import Engine
from freedock.gui.main_window import MainWindow, SettingsDialog
from freedock.integrations.system_stats import Weather, classify_weather_alert
from freedock.presets import build_default_profile
from freedock.render.painter import Visual
from freedock.settings import Settings
from freedock.widgets import WIDGETS


def _app():
    return QApplication.instance() or QApplication([])


def test_ssl_context_returns_valid_verified_context():
    ctx = net.ssl_context()
    assert isinstance(ctx, ssl.SSLContext)
    assert ctx.verify_mode == ssl.CERT_REQUIRED


def test_classify_weather_alert_current_and_approaching():
    # Clear skies -> no alert
    assert classify_weather_alert(0, [1, 2, 3], [10, 20, 15], alert_hours=3) is None
    # Active thunderstorm -> storm alert now
    a1 = classify_weather_alert(95, [95, 61, 3], [90, 60, 10], alert_hours=3)
    assert a1 is not None and a1["level"] == "storm" and a1["approaching"] is False
    # Active heavy rain -> heavy_rain alert now
    a2 = classify_weather_alert(65, [65, 61], [80, 50], alert_hours=3)
    assert a2 is not None and a2["level"] == "heavy_rain" and a2["approaching"] is False
    # Clear now, thunderstorm in 2 hours -> approaching storm alert
    a3 = classify_weather_alert(1, [1, 3, 96, 61], [10, 20, 85, 40], alert_hours=3)
    assert a3 is not None and a3["level"] == "storm" and a3["approaching"] is True and a3["in_hours"] == 2
    # Clear now, thunderstorm in 5 hours (outside alert_hours=3) -> no alert
    assert classify_weather_alert(1, [1, 1, 1, 1, 1, 95], [0, 0, 0, 0, 0, 90], alert_hours=3) is None
    # High rain probability approaching in 1 hour -> rain alert
    a4 = classify_weather_alert(3, [3, 61, 3], [20, 80, 10], alert_hours=3)
    assert a4 is not None and a4["level"] == "rain" and a4["approaching"] is True and a4["in_hours"] == 1


def test_weather_poll_respects_refresh_minutes():
    w = Weather()
    w.where = (-23.5, -46.8)
    w._last = 1000.0
    w.data = {"temp": 25.0}
    with patch("time.time", return_value=1400.0), patch("threading.Thread") as th:
        # 400s elapsed < 15 min (900s) -> no refresh
        w.poll(-23.5, -46.8, refresh_minutes=15)
        assert not th.called
        # 400s elapsed > 5 min (300s) -> triggers refresh
        w.poll(-23.5, -46.8, refresh_minutes=5)
        assert th.called


def test_weather_widget_blinks_on_storm_alert():
    _app()
    s = Settings()
    s.weather.update({"city": "Barueri", "lat": -23.5, "lon": -46.8, "storm_alert": True})
    p = build_default_profile("pt")
    eng = Engine(p, s)
    storm_data = {
        "temp": 22.0, "icon": "cloud-lightning", "text": "Storm",
        "alert": {"level": "storm", "approaching": True, "in_hours": 1, "icon": "cloud-lightning", "accent": "#ef4444"},
    }
    with patch.object(eng, "weather_data", return_value=storm_data):
        v = WIDGETS["weather"].fn(eng, None, {}, Visual())
        assert v.anim == "alert"
        assert v.accent == "#ef4444"
        assert v.badge is not None

    s.weather["storm_alert"] = False
    with patch.object(eng, "weather_data", return_value=storm_data):
        v2 = WIDGETS["weather"].fn(eng, None, {}, Visual())
        assert v2.anim == "float"
    eng.stop()


def test_settings_dialog_saves_weather_refresh_and_storm_alert():
    _app()
    s = Settings()
    p = build_default_profile("pt")
    eng = Engine(p, s)
    win = MainWindow(eng, p, s)
    dlg = SettingsDialog(win)
    dlg.weather_refresh.setValue(10)
    dlg.weather_alert.setChecked(True)
    dlg.weather_alert_hours.setValue(2)
    dlg.apply()
    assert s.weather["refresh_minutes"] == 10
    assert s.weather["storm_alert"] is True
    assert s.weather["alert_hours"] == 2
    eng.stop()
