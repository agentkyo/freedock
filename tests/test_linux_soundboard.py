"""Tests for zero-config PipeWire/PulseAudio virtual cable on Linux."""
from unittest.mock import MagicMock, patch

from freedock.soundboard import mixer


def test_ensure_linux_virtual_cable_loads_null_sink_when_absent():
    with patch("shutil.which", return_value="/usr/bin/pactl"), \
         patch("subprocess.run", side_effect=[
             MagicMock(stdout="1\talsa_output.pci\t...\n", returncode=0),
             MagicMock(stdout="42\n", returncode=0),
         ]) as run:
        mod_id = mixer.ensure_linux_virtual_cable()
        assert mod_id == 42
        assert "module-null-sink" in run.call_args_list[1].args[0]


def test_ensure_linux_virtual_cable_reuses_existing():
    with patch("shutil.which", return_value="/usr/bin/pactl"), \
         patch("subprocess.run", return_value=MagicMock(stdout="5\tfreedock_virtual_mic\t...\n", returncode=0)) as run:
        assert mixer.ensure_linux_virtual_cable() is None
        assert run.call_count == 1


def test_cable_capture_name_linux():
    assert mixer.Mixer.cable_capture_name("FreeDock Virtual Mic") == "Monitor of FreeDock Virtual Mic"


def test_teardown_linux_virtual_cable_unloads_module():
    with patch("shutil.which", return_value="/usr/bin/pactl"), patch("subprocess.run") as run:
        mixer.teardown_linux_virtual_cable(42)
        assert run.call_count == 1
        assert run.call_args.args[0] == ["pactl", "unload-module", "42"]


def test_paplay_stream_command_and_monitor_default():
    cmd_local = mixer._paplay_cmd(device=None, client_name="FreeDock-Local")
    assert "--device" not in " ".join(cmd_local)
    assert "--client-name=FreeDock-Local" in cmd_local
    assert "--format=float32le" in cmd_local
    cmd_mic = mixer._paplay_cmd(device="freedock_virtual_mic", client_name="FreeDock-Mic")
    assert "--device=freedock_virtual_mic" in cmd_mic
    assert "--client-name=FreeDock-Mic" in cmd_mic
    m = mixer.Mixer(library=None)
    assert m.cfg["monitor"] is True
