"""Build dist/FreeDock-linux-x86_64.AppImage (PyInstaller onedir + appimagetool).

    python3 -m pip install -e ".[dev]" pyinstaller
    python3 packaging/linux/build_appimage.py

Requires ``appimagetool`` on PATH (or via $APPIMAGETOOL).
"""
from __future__ import annotations

import datetime
import json
import os
import shutil
import stat
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BUILD = ROOT / "build" / "appimage"
APPDIR = BUILD / "FreeDock.AppDir"


def _git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    except (OSError, subprocess.SubprocessError):
        return os.environ.get("GITHUB_SHA", "")[:7]


def make_icon(path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    sys.path.insert(0, str(ROOT / "src"))
    from PySide6.QtGui import QGuiApplication
    app = QGuiApplication.instance() or QGuiApplication([])
    _ = app
    from freedock.render.painter import icon_image
    img = icon_image("layout-grid", "#5b8cff", 256, 2.4)
    if img is None or not img.save(str(path), "PNG"):
        raise SystemExit("could not write freedock.png")


def write_build_info(dest_dir: Path) -> None:
    sys.path.insert(0, str(ROOT / "src"))
    from freedock import __version__
    info = {
        "version": __version__,
        "commit": _git_sha(),
        "built_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    (dest_dir / "build_info.json").write_text(json.dumps(info, indent=2) + "\n", encoding="utf-8")


def main() -> int:
    BUILD.mkdir(parents=True, exist_ok=True)
    icon_png = BUILD / "freedock.png"
    make_icon(icon_png)

    entry = BUILD / "freedock_entry.py"
    entry.write_text("import sys\nfrom freedock.cli import main\nsys.exit(main())\n", encoding="utf-8")
    sep = os.pathsep
    src = ROOT / "src" / "freedock"
    cmd = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--name", "FreeDock",
        "--distpath", str(BUILD / "dist"),
        "--workpath", str(BUILD / "work"),
        "--specpath", str(BUILD),
        "--paths", str(ROOT / "src"),
        "--collect-submodules", "freedock",
        "--add-data", f"{src / 'assets'}{sep}freedock/assets",
        "--add-data", f"{src / 'locales'}{sep}freedock/locales",
        "--collect-data", "certifi",
        "--hidden-import", "certifi",
        "--hidden-import", "PySide6.QtMultimedia",
        "--hidden-import", "evdev",
        "--hidden-import", "hid",
        *[a for m in ("QtWebEngineCore", "QtWebEngineWidgets", "Qt3DCore", "QtQuick", "QtQml",
                      "QtCharts", "QtDataVisualization", "QtPdf", "QtSql", "QtTest")
          for a in ("--exclude-module", f"PySide6.{m}")],
        str(entry),
    ]
    shutil.rmtree(BUILD / "dist" / "FreeDock", ignore_errors=True)
    subprocess.check_call(cmd, cwd=ROOT)

    bundle = BUILD / "dist" / "FreeDock"
    write_build_info(bundle)

    shutil.rmtree(APPDIR, ignore_errors=True)
    (APPDIR / "usr" / "bin").mkdir(parents=True, exist_ok=True)
    shutil.copytree(bundle, APPDIR / "usr" / "bin" / "FreeDock")
    shutil.copy2(icon_png, APPDIR / "freedock.png")
    shutil.copy2(icon_png, APPDIR / ".DirIcon")

    desktop_src = HERE / "freedock.desktop"
    desktop_txt = desktop_src.read_text(encoding="utf-8").replace("Exec=freedock", "Exec=FreeDock")
    (APPDIR / "freedock.desktop").write_text(desktop_txt, encoding="utf-8")

    apprun = APPDIR / "AppRun"
    apprun.write_text(
        "#!/usr/bin/env bash\n"
        "export FREEDOCK_ORIG_LD_LIBRARY_PATH=\"${LD_LIBRARY_PATH:-}\"\n"
        "HERE=\"$(dirname \"$(readlink -f \"$0\")\")\"\n"
        "exec \"$HERE/usr/bin/FreeDock/FreeDock\" \"$@\"\n",
        encoding="utf-8",
    )
    apprun.chmod(apprun.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    out_dir = ROOT / "dist"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_appimage = out_dir / "FreeDock-linux-x86_64.AppImage"
    tool = os.environ.get("APPIMAGETOOL") or shutil.which("appimagetool")
    if not tool:
        raise SystemExit("appimagetool not found on PATH (or set APPIMAGETOOL)")
    env = dict(os.environ, ARCH="x86_64")
    subprocess.check_call([tool, str(APPDIR), str(out_appimage)], env=env, cwd=ROOT)
    print(f"built {out_appimage}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
