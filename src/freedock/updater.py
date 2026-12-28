"""Self-updater backed by GitHub Releases (Windows portable zip & Linux universal AppImage)."""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Callable

from . import APP_NAME, __version__

log = logging.getLogger(__name__)

REPO = "agentkyo/freedock"
RELEASES_API = f"https://api.github.com/repos/{REPO}/releases?per_page=15"
RELEASES_URL = f"https://github.com/{REPO}/releases"
USER_AGENT = f"{APP_NAME}/{__version__}"


class UpdateError(RuntimeError):
    """Raised when downloading, verifying, or applying an update fails."""


class InstallKind(str, Enum):
    APPIMAGE = "appimage"
    WINDOWS_FROZEN = "windows_frozen"
    VENV = "venv"
    SOURCE = "source"


@dataclass(frozen=True)
class ReleaseInfo:
    tag: str
    version: str
    title: str
    notes: str
    published_at: str
    prerelease: bool
    commit: str
    asset_name: str | None
    asset_url: str | None
    asset_size: int
    checksum_url: str | None
    html_url: str


@dataclass(frozen=True)
class UpdateResult:
    status: str                     # "up_to_date" | "available" | "error"
    current_version: str
    release: ReleaseInfo | None = None
    error: str = ""


def current_build_info() -> dict[str, str]:
    """Read build_info.json embedded next to frozen binaries, or return defaults."""
    candidates: list[Path] = []
    if getattr(sys, "frozen", False):
        candidates.append(Path(sys.executable).resolve().parent / "build_info.json")
    candidates.append(Path(__file__).resolve().parent / "build_info.json")
    for p in candidates:
        if p.is_file():
            try:
                data = json.loads(p.read_text(encoding="utf-8"))
                return {
                    "version": str(data.get("version") or __version__),
                    "commit": str(data.get("commit") or ""),
                    "built_at": str(data.get("built_at") or ""),
                }
            except (OSError, ValueError):
                pass
    return {"version": __version__, "commit": "", "built_at": ""}


def detect_install_kind() -> InstallKind:
    """Identify how FreeDock was launched so self-update chooses the safe replacement path."""
    if os.environ.get("APPIMAGE"):
        return InstallKind.APPIMAGE
    if getattr(sys, "frozen", False):
        return InstallKind.WINDOWS_FROZEN if sys.platform == "win32" else InstallKind.APPIMAGE
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / ".git").exists():
            return InstallKind.SOURCE
    return InstallKind.VENV


def parse_version(tag: str) -> tuple[int, ...]:
    nums = re.findall(r"\d+", (tag or "").lstrip("vV"))
    return tuple(int(n) for n in nums) if nums else (0,)


def _extract_commit(release_obj: dict) -> str:
    title = str(release_obj.get("name") or "")
    m = re.search(r"\(([0-9a-fA-F]{7,40})\)", title)
    if m:
        return m.group(1).lower()
    body = str(release_obj.get("body") or "")
    m = re.search(r"\b([0-9a-fA-F]{7,40})\b", body)
    if m:
        return m.group(1).lower()
    tc = str(release_obj.get("target_commitish") or "")
    return tc[:7].lower() if re.fullmatch(r"[0-9a-fA-F]{7,40}", tc) else ""


def is_newer(current_version: str, release: ReleaseInfo, current_commit: str = "") -> bool:
    """Return True if ``release`` is newer than the currently installed build."""
    if release.tag.lower() == "nightly" or release.prerelease and release.version.lower() == "nightly":
        if not release.commit:
            return True
        if not current_commit:
            return True
        return not release.commit.lower().startswith(current_commit.lower()[:7])
    return parse_version(release.version) > parse_version(current_version)


def _select_platform_asset(assets: list[dict], platform: str | None = None) -> tuple[str | None, str | None, int, str | None]:
    plat = platform or sys.platform
    checksum_url = None
    for a in assets:
        name = str(a.get("name") or "")
        if name.lower() in ("sha256sums.txt", "checksums.txt"):
            checksum_url = a.get("browser_download_url")
    for a in assets:
        name = str(a.get("name") or "")
        low = name.lower()
        if plat == "win32" and low.endswith(".zip") and "win" in low:
            return name, a.get("browser_download_url"), int(a.get("size") or 0), checksum_url
        if plat.startswith("linux") and low.endswith(".appimage"):
            return name, a.get("browser_download_url"), int(a.get("size") or 0), checksum_url
    return None, None, 0, checksum_url


def _default_fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=12) as resp:  # noqa: S310 - fixed GitHub API URL
        return resp.read()


def _pick_release(releases: list[dict], channel: str) -> dict | None:
    valid = [r for r in releases if not r.get("draft")]
    if channel == "nightly":
        for r in valid:
            if str(r.get("tag_name") or "").lower() == "nightly":
                return r
        return valid[0] if valid else None
    for r in valid:
        if not r.get("prerelease") and str(r.get("tag_name") or "").lower() != "nightly":
            return r
    return None


def check_for_update(
    channel: str = "stable",
    current_version: str | None = None,
    current_commit: str | None = None,
    fetcher: Callable[[str], bytes] | None = None,
) -> UpdateResult:
    """Query GitHub Releases and determine whether an update is available."""
    info = current_build_info()
    cur_ver = current_version or info["version"]
    cur_commit = info["commit"] if current_commit is None else current_commit
    fetch = fetcher or _default_fetch
    try:
        raw = fetch(RELEASES_API)
        data = json.loads(raw.decode("utf-8"))
        if not isinstance(data, list):
            return UpdateResult("error", cur_ver, error="Unexpected GitHub API response")
    except (OSError, urllib.error.URLError, ValueError, KeyError) as exc:
        return UpdateResult("error", cur_ver, error=str(exc))

    chosen = _pick_release(data, channel)
    if chosen is None:
        return UpdateResult("up_to_date", cur_ver)

    tag = str(chosen.get("tag_name") or "")
    version = tag.lstrip("vV") or tag
    asset_name, asset_url, asset_size, checksum_url = _select_platform_asset(chosen.get("assets") or [])
    rel = ReleaseInfo(
        tag=tag,
        version=version,
        title=str(chosen.get("name") or tag),
        notes=str(chosen.get("body") or ""),
        published_at=str(chosen.get("published_at") or ""),
        prerelease=bool(chosen.get("prerelease")),
        commit=_extract_commit(chosen),
        asset_name=asset_name,
        asset_url=asset_url,
        asset_size=asset_size,
        checksum_url=checksum_url,
        html_url=str(chosen.get("html_url") or RELEASES_URL),
    )
    if is_newer(cur_ver, rel, cur_commit):
        return UpdateResult("available", cur_ver, rel)
    return UpdateResult("up_to_date", cur_ver, rel)


def parse_sha256sums(text: str) -> dict[str, str]:
    sums: dict[str, str] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split()
        if len(parts) >= 2 and re.fullmatch(r"[0-9a-fA-F]{64}", parts[0]):
            fname = parts[-1].lstrip("*")
            sums[Path(fname).name] = parts[0].lower()
    return sums


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()


def _default_download(url: str, dest: Path, progress_cb: Callable[[int, int], None] | None) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=60) as resp:  # noqa: S310 - GitHub Releases download
        total = int(resp.headers.get("Content-Length") or 0)
        done = 0
        with dest.open("wb") as out:
            while chunk := resp.read(65536):
                out.write(chunk)
                done += len(chunk)
                if progress_cb:
                    progress_cb(done, total)


def download_and_verify(
    release: ReleaseInfo,
    dest_dir: Path | None = None,
    progress_cb: Callable[[int, int], None] | None = None,
    downloader: Callable[[str, Path, Callable[[int, int], None] | None], None] | None = None,
) -> Path:
    """Download the platform asset for ``release`` and verify its SHA-256 when checksums exist."""
    if not release.asset_url or not release.asset_name:
        raise UpdateError(f"No downloadable package found for this OS in release {release.tag}")
    dl = downloader or _default_download
    folder = Path(dest_dir) if dest_dir else Path(tempfile.mkdtemp(prefix="freedock-update-"))
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / release.asset_name
    dl(release.asset_url, target, progress_cb)
    if not target.is_file() or target.stat().st_size == 0:
        raise UpdateError("Downloaded update file is empty")
    if release.checksum_url:
        sums_path = folder / "SHA256SUMS.txt"
        try:
            dl(release.checksum_url, sums_path, None)
            sums = parse_sha256sums(sums_path.read_text(encoding="utf-8", errors="ignore"))
        except OSError as exc:
            raise UpdateError(f"Failed to download SHA-256 checksums: {exc}") from exc
        expected = sums.get(release.asset_name)
        if expected:
            actual = _sha256_file(target)
            if actual != expected:
                target.unlink(missing_ok=True)
                raise UpdateError(f"SHA-256 verification failed for {release.asset_name}")
    return target


def _validate_elf(path: Path) -> bool:
    try:
        return path.read_bytes()[:4] == b"\x7fELF"
    except OSError:
        return False


def _validate_windows_zip(path: Path) -> bool:
    if not zipfile.is_zipfile(path):
        return False
    try:
        with zipfile.ZipFile(path) as zf:
            names = [n.replace("\\", "/") for n in zf.namelist()]
            return any(n.lower().endswith("freedock.exe") for n in names)
    except (zipfile.BadZipFile, OSError):
        return False


def _spawn_windows_updater(staging_src: Path, install_dir: Path, relaunch: bool) -> None:
    script = Path(tempfile.mkdtemp(prefix="freedock-swap-")) / "apply_update.ps1"
    pid = os.getpid()
    exe_path = install_dir / "FreeDock.exe"
    relaunch_line = f'Start-Process -FilePath "{exe_path}"' if relaunch else ""
    ps = (
        f"$ErrorActionPreference = 'SilentlyContinue'\n"
        f"for ($i = 0; $i -lt 60; $i++) {{\n"
        f"  if (-not (Get-Process -Id {pid})) {{ break }}\n"
        f"  Start-Sleep -Milliseconds 500\n"
        f"}}\n"
        f"Copy-Item -Path \"{staging_src}\\*\" -Destination \"{install_dir}\" -Recurse -Force\n"
        f"{relaunch_line}\n"
        f"Remove-Item -Path \"{staging_src.parent}\" -Recurse -Force\n"
    )
    script.write_text(ps, encoding="utf-8")
    flags = 0x08000000 | 0x00000008  # CREATE_NO_WINDOW | DETACHED_PROCESS
    subprocess.Popen(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-WindowStyle", "Hidden", "-File", str(script)],
        creationflags=flags, close_fds=True,
    )


def apply_update(
    downloaded: Path,
    install_kind: InstallKind | None = None,
    target_path: Path | None = None,
    relaunch: bool = True,
) -> tuple[bool, str]:
    """Safely install a downloaded update artifact and optionally relaunch FreeDock."""
    kind = install_kind or detect_install_kind()
    if kind == InstallKind.SOURCE:
        return False, "Running from a source checkout; update via git pull or download from GitHub Releases."

    if kind == InstallKind.APPIMAGE:
        if not _validate_elf(downloaded):
            return False, "Downloaded AppImage is invalid or corrupted (missing ELF header)."
        target = target_path or (Path(os.environ["APPIMAGE"]) if os.environ.get("APPIMAGE") else Path(sys.executable))
        target = target.resolve()
        target.parent.mkdir(parents=True, exist_ok=True)
        tmp_dst = target.with_name(f".{target.name}.new")
        try:
            shutil.copy2(downloaded, tmp_dst)
            tmp_dst.chmod(tmp_dst.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
            os.replace(tmp_dst, target)
        except OSError as exc:
            tmp_dst.unlink(missing_ok=True)
            return False, f"Could not replace AppImage at {target}: {exc}"
        if relaunch:
            subprocess.Popen([str(target)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return True, f"Updated {target.name}"

    if kind == InstallKind.WINDOWS_FROZEN:
        if not _validate_windows_zip(downloaded):
            return False, "Downloaded Windows archive is invalid or missing FreeDock.exe."
        install_dir = (target_path or Path(sys.executable).resolve().parent).resolve()
        staging = Path(tempfile.mkdtemp(prefix="freedock-win-update-"))
        with zipfile.ZipFile(downloaded) as zf:
            zf.extractall(staging)
        inner = staging / "FreeDock" if (staging / "FreeDock" / "FreeDock.exe").is_file() else staging
        if relaunch:
            _spawn_windows_updater(inner, install_dir, relaunch=True)
        return True, f"Update staged for {install_dir}"

    # VENV install: open/download is done; upgrade via pip if possible or report location
    return False, f"Downloaded update to {downloaded}. Re-run installer or use the AppImage for 1-click self-updates."
