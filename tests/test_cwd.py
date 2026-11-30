# Terminator by Chris Jones <cmsj@tenshu.net>
# GPL v2 only
"""get_pid_cwd must not leak the kernel's " (deleted)" marker.

The CRIU restart-fresh path persists the foreground cwd into session.json;
a raw readlink of /proc/<pid>/cwd for a removed directory returns
"<path> (deleted)", which is not a usable path.
"""
import os
import subprocess
import sys

from terminatorlib.cwd import get_pid_cwd


def test_deleted_cwd_has_no_deleted_marker(tmp_path):
    gone = tmp_path / "gone"
    gone.mkdir()
    proc = subprocess.Popen(
        [sys.executable, "-c", "import time; time.sleep(30)"], cwd=gone)
    try:
        os.rmdir(gone)
        assert os.readlink("/proc/%d/cwd" % proc.pid).endswith(" (deleted)")
        assert get_pid_cwd(proc.pid) == str(gone)
    finally:
        proc.kill()
        proc.wait()
