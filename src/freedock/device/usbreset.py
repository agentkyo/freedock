"""Software replug: ask the OS to restart the deck's USB device node.

Sometimes the N4 stays on the bus but refuses every transfer (its USB link drops under marginal
power or cabling - see docs/PROTOCOL.md). Restarting FreeDock cannot fix that; pulling the cable
does, because the port gets reset. Restarting the device node does the same without touching the
cable. Windows elevates with one UAC prompt; Linux issues USBDEVFS_RESET (works without root when
70-freedock.rules grants uaccess on SUBSYSTEM=="usb", falling back to pkexec sysfs re-authorize).
"""
from __future__ import annotations

import base64
import logging
import os
import shutil
import subprocess
import sys
from pathlib import Path

from .layout import Model

log = logging.getLogger(__name__)

# Linux <linux/usbdevice_fs.h>: _IO('U', 20)
USBDEVFS_RESET = 21780


def instance_pattern(model: Model) -> str:
    """PnP instance-id pattern of the composite USB device (the parent of both HID interfaces)."""
    return f"USB\\VID_{model.vendor_id:04X}&PID_{model.product_id:04X}\\*"


def restart_script(model: Model) -> str:
    """PowerShell that restarts every present device node matching the model."""
    return ("Get-PnpDevice -PresentOnly | Where-Object { $_.InstanceId -like '%s' } | "
            "ForEach-Object { pnputil.exe /restart-device $_.InstanceId }" % instance_pattern(model))


def _matching_linux_sysfs(model: Model, sysfs_root: Path = Path("/sys/bus/usb/devices")) -> list[Path]:
    if not sysfs_root.is_dir():
        return []
    matches: list[Path] = []
    for dev in sorted(sysfs_root.iterdir()):
        vid_f, pid_f = dev / "idVendor", dev / "idProduct"
        if not (vid_f.is_file() and pid_f.is_file()):
            continue
        try:
            vid = int(vid_f.read_text(encoding="ascii").strip(), 16)
            pid = int(pid_f.read_text(encoding="ascii").strip(), 16)
        except (OSError, ValueError):
            continue
        if vid == model.vendor_id and pid == model.product_id:
            matches.append(dev)
    return matches


def find_linux_usb_devnodes(model: Model, sysfs_root: Path = Path("/sys/bus/usb/devices")) -> list[Path]:
    """Return /dev/bus/usb/<bus>/<dev> paths for every connected Linux USB device matching model."""
    nodes: list[Path] = []
    for dev in _matching_linux_sysfs(model, sysfs_root):
        try:
            bus = int((dev / "busnum").read_text(encoding="ascii").strip())
            num = int((dev / "devnum").read_text(encoding="ascii").strip())
        except (OSError, ValueError):
            continue
        nodes.append(Path(f"/dev/bus/usb/{bus:03d}/{num:03d}"))
    return nodes


def _restart_linux(model: Model) -> bool:
    import fcntl
    nodes = find_linux_usb_devnodes(model)
    if not nodes:
        log.warning("USB restart: no Linux USB node found for %04x:%04x", model.vendor_id, model.product_id)
        return False
    reset_ok = False
    denied = False
    for node in nodes:
        fd = None
        try:
            fd = os.open(str(node), os.O_WRONLY)
            fcntl.ioctl(fd, USBDEVFS_RESET, 0)
            log.info("USBDEVFS_RESET sent to %s", node)
            reset_ok = True
        except PermissionError:
            denied = True
        except OSError as exc:
            log.warning("USBDEVFS_RESET failed on %s: %s", node, exc)
        finally:
            if fd is not None:
                os.close(fd)
    if reset_ok:
        return True
    if denied and shutil.which("pkexec"):
        dirs = _matching_linux_sysfs(model)
        if dirs:
            cmds = " && ".join(f"echo 0 > '{d}/authorized' && sleep 0.4 && echo 1 > '{d}/authorized'" for d in dirs)
            try:
                subprocess.Popen(["pkexec", "sh", "-c", cmds], start_new_session=True,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                log.info("USB restart requested via pkexec for %04x:%04x", model.vendor_id, model.product_id)
                return True
            except OSError as exc:
                log.warning("pkexec USB restart failed: %s", exc)
    return False


def restart(model: Model) -> bool:
    """Start the software USB restart. True when launched.

    The deck disappears for a couple of seconds and comes back; the hotplug loop reconnects by itself.
    """
    if sys.platform.startswith("linux"):
        return _restart_linux(model)
    if sys.platform != "win32":
        log.info("USB restart is not implemented on %s; replug the deck", sys.platform)
        return False
    import ctypes
    encoded = base64.b64encode(restart_script(model).encode("utf-16-le")).decode("ascii")
    args = f"-NoProfile -NonInteractive -WindowStyle Hidden -EncodedCommand {encoded}"
    rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", "powershell.exe", args, None, 0)
    if rc <= 32:
        log.warning("USB restart not started (ShellExecute returned %s - prompt declined?)", rc)
        return False
    log.info("USB restart requested for %s", instance_pattern(model))
    return True
