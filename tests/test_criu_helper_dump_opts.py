# Terminator by Chris Jones <cmsj@tenshu.net>
# GPL v2 only
"""Unit tests for the CRIU options cmd_dump hands to criu.

CriuClient is replaced with a fake that records opts, so no root or CRIU
daemon is needed. End-to-end dumps are covered by integration_tests/criu/.
"""
import importlib.util
import os
from importlib.machinery import SourceFileLoader

import pycriu
import pytest

_HELPER_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "libexec", "terminator-criu-helper")

_loader = SourceFileLoader("terminator_criu_helper", _HELPER_PATH)
_spec = importlib.util.spec_from_loader("terminator_criu_helper", _loader)
_helper = importlib.util.module_from_spec(_spec)
_loader.exec_module(_helper)


class _FakeCriu:
    instances = []

    def __init__(self):
        self.opts = pycriu.rpc.criu_opts()
        _FakeCriu.instances.append(self)

    def dump(self):
        pass


@pytest.fixture
def dumped_opts(tmp_path, monkeypatch):
    _FakeCriu.instances = []
    monkeypatch.setattr(_helper, "CriuClient", _FakeCriu)
    monkeypatch.setattr(_helper, "_write_tty_meta", lambda d: None)
    monkeypatch.setattr(_helper, "_chown_recursive", lambda *a: None)
    ckpt = tmp_path / "ckpt"
    state = tmp_path / "state"
    state.mkdir()
    with pytest.raises(SystemExit) as exc:
        _helper.cmd_dump(os.getuid(), os.getgid(), 1234,
                         str(ckpt), str(state), leave_running=True)
    assert exc.value.code == 0
    assert len(_FakeCriu.instances) == 1
    return _FakeCriu.instances[0].opts


def test_dump_raises_ghost_limit_above_criu_default(dumped_opts):
    # A deleted-on-disk locale-archive (~5.5 MiB after a libc-bin trigger)
    # must fit (CRIU's 1 MiB default rejected it), and so must a ~300 MiB
    # self-updating binary (Claude Code, Codex) whose old version was pruned.
    assert dumped_opts.ghost_limit == _helper._GHOST_LIMIT_BYTES
    assert dumped_opts.ghost_limit >= 512 << 20


def test_ghost_limit_fits_rpc_field():
    # criu_opts.ghost_limit is uint32; an overflow would fail at dump time.
    assert _helper._GHOST_LIMIT_BYTES < 1 << 32
