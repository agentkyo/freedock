"""Tests for Linux USB reset, Proton/Linux process matching, and built-in Linux preset page."""
from pathlib import Path
from unittest.mock import MagicMock, patch

from freedock import engine, presets
from freedock.device import usbreset
from freedock.device.layout import N4
from freedock.profile import Profile


def test_find_linux_usb_devnodes(tmp_path):
    dev = tmp_path / "1-4"
    dev.mkdir()
    (dev / "idVendor").write_text("6602\n")
    (dev / "idProduct").write_text("1001\n")
    (dev / "busnum").write_text("1\n")
    (dev / "devnum").write_text("12\n")
    nodes = usbreset.find_linux_usb_devnodes(N4, sysfs_root=tmp_path)
    assert nodes == [Path("/dev/bus/usb/001/012")]


def test_linux_usb_restart_calls_ioctl(tmp_path):
    fake_node = tmp_path / "usb001"
    fake_node.write_bytes(b"")
    fake_fcntl = MagicMock()
    with patch("sys.platform", "linux"), \
         patch.object(usbreset, "find_linux_usb_devnodes", return_value=[fake_node]), \
         patch.dict("sys.modules", {"fcntl": fake_fcntl}):
        assert usbreset.restart(N4) is True
        assert fake_fcntl.ioctl.call_count == 1
        assert fake_fcntl.ioctl.call_args.args[1] == usbreset.USBDEVFS_RESET


def test_running_process_names_matches_proton_cmdline():
    p1 = MagicMock(info={"name": "wine64-preloader", "cmdline": ["Z:\\Games\\AssettoCorsa\\acs.exe", "--race"]})
    p2 = MagicMock(info={"name": "EuroTrucks2.exe"[:15], "cmdline": ["/steam/eurotrucks2.exe"]})
    p3 = MagicMock(info={"name": "firefox", "cmdline": ["/usr/lib/firefox/firefox"]})
    with patch("psutil.process_iter", return_value=[p1, p2, p3]):
        names = engine.running_process_names()
        assert "acs.exe" in names
        assert "eurotrucks2.exe" in names
        assert "firefox" in names


def test_linux_preset_page_exists_and_migrates():
    from freedock.render.painter import available_icons
    icons = set(available_icons())
    p = presets.linux("pt")
    assert p.id == "linux"
    assert p.platform == "linux"
    assert len(p.keys) == 10 and len(p.zones) == 4 and len(p.knobs) == 4
    for slot in (*p.keys, *p.zones):
        if slot.icon:
            assert slot.icon in icons, f"missing icon {slot.icon}"
    legacy = Profile(pages=[presets.daily("en")], seen_presets=["daily"])
    assert presets.add_new_presets(legacy, "en") is True
    assert any(pg.id == "linux" for pg in legacy.pages)
