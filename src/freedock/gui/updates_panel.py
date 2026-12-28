"""Settings -> Updates panel and background QThread workers for checking & installing GitHub updates."""
from __future__ import annotations

import time
import webbrowser
from pathlib import Path

from PySide6.QtCore import Qt, QThread, Signal
from shiboken6 import isValid as _qt_valid
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QFrame, QHBoxLayout, QLabel,
                               QPlainTextEdit, QProgressBar, QPushButton, QVBoxLayout, QWidget)

from .. import __version__, updater
from ..i18n import tr
from .editors import section


class UpdateCheckThread(QThread):
    finished_check = Signal(object)  # UpdateResult

    def __init__(self, channel: str, parent=None):
        super().__init__(parent)
        self.channel = channel

    def run(self) -> None:
        res = updater.check_for_update(channel=self.channel)
        self.finished_check.emit(res)


class UpdateInstallThread(QThread):
    progress = Signal(int, int)       # done, total
    stage = Signal(str)
    finished_install = Signal(bool, str)

    def __init__(self, release: updater.ReleaseInfo, relaunch: bool = True, parent=None):
        super().__init__(parent)
        self.release = release
        self.relaunch = relaunch

    def run(self) -> None:
        try:
            self.stage.emit("downloading")
            downloaded: Path = updater.download_and_verify(
                self.release,
                progress_cb=lambda d, t: self.progress.emit(d, t),
            )
            self.stage.emit("installing")
            ok, msg = updater.apply_update(downloaded, relaunch=self.relaunch)
            self.finished_install.emit(ok, msg)
        except Exception as exc:  # noqa: BLE001
            self.finished_install.emit(False, str(exc))


class UpdatesPanel(QWidget):
    """Updates configuration + manual check & force-update actions inside Settings."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self._check_thread: UpdateCheckThread | None = None
        self._install_thread: UpdateInstallThread | None = None
        self._last_release: updater.ReleaseInfo | None = None
        self._force_after_check = False

        ucfg = win.settings.updates or {}
        kind = updater.detect_install_kind()
        info = updater.current_build_info()

        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        # Card 1: Current version & status
        card1 = QFrame()
        card1.setObjectName("card")
        c1 = QVBoxLayout(card1)
        c1.setContentsMargins(14, 12, 14, 14)
        c1.setSpacing(8)
        top = QHBoxLayout()
        ver_str = f"v{info.get('version') or __version__}"
        if info.get("commit"):
            ver_str += f" ({info['commit'][:7]})"
        lbl_ver = QLabel(f"{tr('update.current_version')}: <b>{ver_str}</b>")
        top.addWidget(lbl_ver, 1)
        kind_pill = QLabel(kind.value.replace("_", " ").upper())
        kind_pill.setObjectName("pill")
        top.addWidget(kind_pill)
        c1.addLayout(top)

        self.status_lbl = QLabel(tr("update.up_to_date", ver=info.get("version") or __version__))
        self.status_lbl.setObjectName("muted")
        self.status_lbl.setWordWrap(True)
        c1.addWidget(self.status_lbl)

        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setVisible(False)
        c1.addWidget(self.progress)

        btn_row = QHBoxLayout()
        self.check_btn = QPushButton(tr("update.check_now"))
        self.check_btn.clicked.connect(lambda: self.check_now(force_download=False))
        self.force_btn = QPushButton(tr("update.force_now"))
        self.force_btn.setObjectName("primary")
        self.force_btn.clicked.connect(self.force_update)
        self.releases_btn = QPushButton(tr("update.open_releases"))
        self.releases_btn.clicked.connect(lambda: webbrowser.open(updater.RELEASES_URL))
        btn_row.addWidget(self.check_btn)
        btn_row.addWidget(self.force_btn)
        btn_row.addWidget(self.releases_btn)
        btn_row.addStretch()
        c1.addLayout(btn_row)

        if kind == updater.InstallKind.SOURCE:
            hint = QLabel(tr("update.source_hint"))
            hint.setObjectName("muted")
            hint.setWordWrap(True)
            c1.addWidget(hint)
        lay.addWidget(card1)

        # Card 2: Channel & automatic behavior
        card2 = QFrame()
        card2.setObjectName("card")
        c2 = QVBoxLayout(card2)
        c2.setContentsMargins(14, 12, 14, 14)
        c2.setSpacing(8)
        form = QFormLayout()
        self.channel = QComboBox()
        self.channel.addItem(tr("update.channel.stable"), "stable")
        self.channel.addItem(tr("update.channel.nightly"), "nightly")
        self.channel.setCurrentIndex(max(0, self.channel.findData(ucfg.get("channel", "stable"))))
        self.channel.currentIndexChanged.connect(lambda _=0: setattr(self, "_last_release", None))
        form.addRow(tr("update.channel"), self.channel)
        c2.addLayout(form)

        self.auto_check = QCheckBox(tr("update.auto_check"))
        self.auto_check.setChecked(bool(ucfg.get("enabled", True)))
        c2.addWidget(self.auto_check)

        self.auto_download = QCheckBox(tr("update.auto_download"))
        self.auto_download.setChecked(bool(ucfg.get("auto_download", True)))
        c2.addWidget(self.auto_download)
        lay.addWidget(card2)

        # Card 3: Release notes
        lay.addWidget(section(tr("update.release_notes")))
        self.notes = QPlainTextEdit()
        self.notes.setReadOnly(True)
        self.notes.setMinimumHeight(130)
        self.notes.setPlaceholderText("—")
        lay.addWidget(self.notes, 1)

    def apply(self) -> None:
        s = self.win.settings
        s.updates = {
            **(s.updates or {}),
            "enabled": self.auto_check.isChecked(),
            "auto_download": self.auto_download.isChecked(),
            "channel": self.channel.currentData() or "stable",
        }

    def _set_busy(self, busy: bool) -> None:
        self.check_btn.setEnabled(not busy)
        self.force_btn.setEnabled(not busy)

    def _track_thread(self, th: QThread) -> None:
        pool = getattr(self.win, "_update_threads", None)
        if isinstance(pool, list):
            pool.append(th)
            th.finished.connect(lambda t=th: pool.remove(t) if t in pool else None)

    def check_now(self, force_download: bool = False) -> None:
        if self._check_thread and self._check_thread.isRunning():
            return
        self._force_after_check = force_download
        self._set_busy(True)
        self.status_lbl.setText(tr("update.checking"))
        self.progress.setVisible(False)
        ch = self.channel.currentData() or "stable"
        th = UpdateCheckThread(ch, self.win)
        self._check_thread = th
        self._track_thread(th)
        th.finished_check.connect(lambda res: self._on_checked(res) if _qt_valid(self) else None)
        th.start()

    def force_update(self) -> None:
        if self._last_release is not None and self._last_release.asset_url:
            self._start_install(self._last_release)
        else:
            self.check_now(force_download=True)

    def _on_checked(self, res: updater.UpdateResult) -> None:
        self._set_busy(False)
        self.win.settings.updates = {**(self.win.settings.updates or {}), "last_check": int(time.time())}
        if res.status == "error":
            self.status_lbl.setText(tr("update.failed", err=res.error))
            return
        self._last_release = res.release
        if res.release and res.release.notes:
            self.notes.setPlainText(res.release.notes)
        if res.status == "available" and res.release is not None:
            self.status_lbl.setText(tr("update.available", title=res.release.title))
            if self._force_after_check or self.auto_download.isChecked():
                self._start_install(res.release)
        else:
            self.status_lbl.setText(tr("update.up_to_date", ver=res.current_version))
            if self._force_after_check and res.release is not None:
                self._start_install(res.release)
        self._force_after_check = False

    def _start_install(self, release: updater.ReleaseInfo) -> None:
        kind = updater.detect_install_kind()
        if kind in (updater.InstallKind.SOURCE, updater.InstallKind.VENV):
            self.status_lbl.setText(tr("update.source_hint"))
            webbrowser.open(release.html_url or updater.RELEASES_URL)
            return
        if self._install_thread and self._install_thread.isRunning():
            return
        self._set_busy(True)
        self.progress.setVisible(True)
        self.progress.setValue(0)
        th = UpdateInstallThread(release, relaunch=True, parent=self.win)
        self._install_thread = th
        self._track_thread(th)
        th.progress.connect(lambda d, t: self._on_progress(d, t) if _qt_valid(self) else None)
        th.stage.connect(lambda st: self._on_stage(st) if _qt_valid(self) else None)
        th.finished_install.connect(lambda ok, msg: self._on_installed(ok, msg) if _qt_valid(self) else None)
        th.start()

    def _on_progress(self, done: int, total: int) -> None:
        pct = int(done * 100 / total) if total > 0 else 0
        self.progress.setValue(min(100, pct))
        name = self._last_release.asset_name if self._last_release else "FreeDock"
        self.status_lbl.setText(tr("update.downloading", name=name or "FreeDock", pct=pct))

    def _on_stage(self, stage: str) -> None:
        if stage == "installing":
            self.progress.setValue(100)
            self.status_lbl.setText(tr("update.installing"))

    def _on_installed(self, ok: bool, msg: str) -> None:
        self._set_busy(False)
        if ok:
            self.status_lbl.setText(tr("update.ready_restart"))
            self.win.quit()
        else:
            self.progress.setVisible(False)
            self.status_lbl.setText(tr("update.failed", err=msg))
