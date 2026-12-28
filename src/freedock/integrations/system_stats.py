"""System metrics sampled on a background thread: CPU, RAM, GPU (NVIDIA / AMD), network, weather."""
from __future__ import annotations

import glob
import json
import logging
import shutil
import subprocess
import sys
import threading
import time
import urllib.request

import psutil

log = logging.getLogger(__name__)


_CPU_SENSOR_KEYS = ("k10temp", "coretemp", "zenpower", "cpu_thermal", "acpitz")
_GPU_SENSOR_KEYS = ("amdgpu", "nouveau", "radeon", "i915", "xe")


def read_linux_temps() -> tuple[float | None, float | None]:
    """Read (cpu_temp, gpu_temp) in Celsius via psutil.sensors_temperatures() when available."""
    fn = getattr(psutil, "sensors_temperatures", None)
    if fn is None:
        return None, None
    try:
        sensors = fn() or {}
    except (OSError, AttributeError):
        return None, None
    cpu_t = gpu_t = None
    for key in _CPU_SENSOR_KEYS:
        entries = sensors.get(key)
        if entries:
            cpu_t = float(entries[0].current)
            break
    for key in _GPU_SENSOR_KEYS:
        entries = sensors.get(key)
        if entries:
            gpu_t = float(entries[0].current)
            break
    return cpu_t, gpu_t


class SystemStats:
    def __init__(self):
        self.data: dict = {"cpu": 0.0, "ram": 0.0, "ram_used_gb": 0.0, "gpu": None, "gpu_temp": None,
                           "net_down": 0.0, "net_up": 0.0, "cpu_temp": None}
        self._thread: threading.Thread | None = None
        self._gpu_proc: subprocess.Popen | None = None
        self._stop = threading.Event()

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="sysstats", daemon=True)
        self._thread.start()
        threading.Thread(target=self._gpu_loop, name="gpustats", daemon=True).start()

    def stop(self) -> None:
        self._stop.set()
        if self._gpu_proc:
            self._gpu_proc.terminate()

    def _run(self) -> None:
        psutil.cpu_percent(None)
        last = psutil.net_io_counters()
        last_t = time.monotonic()
        while not self._stop.wait(1.0):
            vm = psutil.virtual_memory()
            now = psutil.net_io_counters()
            t = time.monotonic()
            dt = max(0.001, t - last_t)
            self.data.update(cpu=psutil.cpu_percent(None), ram=vm.percent, ram_used_gb=vm.used / 2**30,
                             net_down=(now.bytes_recv - last.bytes_recv) / dt,
                             net_up=(now.bytes_sent - last.bytes_sent) / dt)
            if sys.platform.startswith("linux"):
                cpu_t, gpu_t = read_linux_temps()
                if cpu_t is not None:
                    self.data["cpu_temp"] = cpu_t
                if gpu_t is not None and self._gpu_proc is None:
                    self.data["gpu_temp"] = gpu_t
            last, last_t = now, t

    def _gpu_loop(self) -> None:
        smi = shutil.which("nvidia-smi")
        if smi:
            flags = 0x08000000 if sys.platform == "win32" else 0
            try:
                self._gpu_proc = subprocess.Popen(
                    [smi, "--query-gpu=utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits", "-l", "1"],
                    stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, creationflags=flags)
                for line in self._gpu_proc.stdout:
                    if self._stop.is_set():
                        break
                    parts = [p.strip() for p in line.split(",")]
                    if len(parts) >= 2 and parts[0].isdigit():
                        self.data["gpu"], self.data["gpu_temp"] = float(parts[0]), float(parts[1])
                return
            except OSError:
                pass
        # AMD / Intel on Linux expose a busy percentage in sysfs
        files = glob.glob("/sys/class/drm/card*/device/gpu_busy_percent")
        while files and not self._stop.wait(1.0):
            try:
                self.data["gpu"] = float(open(files[0]).read().strip())
            except (OSError, ValueError):
                return


STORM_CODES = {95, 96, 99}
HEAVY_RAIN_CODES = {65, 75, 81, 82}
RAIN_CODES = {55, 61, 63, 71, 73, 80}

_ALERT_META = {
    "storm": ("cloud-lightning", "#ef4444"),
    "heavy_rain": ("cloud-rain", "#f97316"),
    "rain": ("cloud-rain", "#38bdf8"),
}
_SEVERITY = {"rain": 1, "heavy_rain": 2, "storm": 3}


def _code_level(code: int | None) -> str | None:
    if code is None:
        return None
    if code in STORM_CODES:
        return "storm"
    if code in HEAVY_RAIN_CODES:
        return "heavy_rain"
    if code in RAIN_CODES:
        return "rain"
    return None


def classify_weather_alert(
    current_code: int | None,
    hourly_codes: list | None = None,
    hourly_probs: list | None = None,
    alert_hours: int = 3,
) -> dict | None:
    """Return a structured alert dict if severe weather/rain is active or approaching within ``alert_hours``."""
    cur_lvl = _code_level(current_code)
    if cur_lvl is not None:
        icon, accent = _ALERT_META[cur_lvl]
        return {"level": cur_lvl, "approaching": False, "in_hours": 0, "icon": icon, "accent": accent}

    codes = list(hourly_codes or ())
    probs = list(hourly_probs or ())
    horizon = max(1, min(6, int(alert_hours or 3)))
    best: tuple[int, int, str] | None = None  # (severity, -hours, level)
    for h in range(1, min(horizon + 1, len(codes))):
        lvl = _code_level(codes[h])
        if lvl is None and h < len(probs) and probs[h] is not None and float(probs[h]) >= 70.0:
            lvl = "rain"
        if lvl is not None:
            cand = (_SEVERITY[lvl], -h, lvl)
            if best is None or cand > best:
                best = cand
    if best is None:
        return None
    _, neg_h, lvl = best
    icon, accent = _ALERT_META[lvl]
    return {"level": lvl, "approaching": True, "in_hours": -neg_h, "icon": icon, "accent": accent}


class Weather:
    """Current weather + short-term rain/storm forecast from Open-Meteo (free, no API key)."""

    CODES = {0: ("sun", "Clear"), 1: ("cloud-sun", "Mostly clear"), 2: ("cloud-sun", "Partly cloudy"),
             3: ("cloud", "Overcast"), 45: ("cloud-fog", "Fog"), 48: ("cloud-fog", "Fog"),
             51: ("cloud-drizzle", "Drizzle"), 53: ("cloud-drizzle", "Drizzle"), 55: ("cloud-drizzle", "Drizzle"),
             61: ("cloud-rain", "Rain"), 63: ("cloud-rain", "Rain"), 65: ("cloud-rain", "Heavy rain"),
             71: ("cloud-snow", "Snow"), 73: ("cloud-snow", "Snow"), 75: ("cloud-snow", "Snow"),
             80: ("cloud-rain", "Showers"), 81: ("cloud-rain", "Showers"), 82: ("cloud-rain", "Showers"),
             95: ("cloud-lightning", "Storm"), 96: ("cloud-lightning", "Storm"), 99: ("cloud-lightning", "Storm")}

    def __init__(self):
        self.data: dict = {}
        self.where: tuple[float, float] | None = None
        self._alert_hours: int = 3
        self._last = 0.0
        self._busy = False

    def poll(self, lat, lon, refresh_minutes: int = 15, alert_hours: int = 3) -> dict:
        if lat is None or lon is None:
            return {}
        ah = max(1, min(6, int(alert_hours or 3)))
        if (lat, lon) != self.where or ah != self._alert_hours:
            self.where, self._alert_hours, self._last, self.data = (lat, lon), ah, 0.0, {}
        interval_s = max(60, int(refresh_minutes or 15) * 60)
        if time.time() - self._last >= interval_s and not self._busy:
            self._busy = True
            threading.Thread(target=self._fetch, args=(lat, lon, ah), daemon=True).start()
        return self.data

    def _fetch(self, lat, lon, alert_hours: int = 3) -> None:
        from ..net import ssl_context
        url = (f"https://api.open-meteo.com/v1/forecast?latitude={lat}&longitude={lon}"
               "&current=temperature_2m,weather_code,relative_humidity_2m"
               "&hourly=weather_code,precipitation_probability&forecast_hours=7&timezone=auto")
        try:
            with urllib.request.urlopen(url, timeout=10, context=ssl_context()) as r:  # noqa: S310 - fixed https host
                payload = json.load(r)
            cur = payload["current"]
            hourly = payload.get("hourly") or {}
            code = int(cur["weather_code"])
            icon, text = self.CODES.get(code, ("cloud", ""))
            alert = classify_weather_alert(
                code,
                hourly.get("weather_code"),
                hourly.get("precipitation_probability"),
                alert_hours=alert_hours,
            )
            self.data = {
                "temp": cur["temperature_2m"],
                "humidity": cur.get("relative_humidity_2m"),
                "code": code,
                "icon": icon,
                "text": text,
                "alert": alert,
            }
            self._last = time.time()
        except Exception as exc:  # noqa: BLE001 - offline is normal
            log.info("weather fetch failed: %s", exc)
            self._last = time.time() - 600   # retry sooner on transient failure
        finally:
            self._busy = False


stats = SystemStats()
weather = Weather()
