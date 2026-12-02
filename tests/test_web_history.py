"""Runs the Draft Lab undo/redo logic test with Node (skipped when Node is unavailable)."""
import shutil, subprocess
from pathlib import Path
import pytest

WEB = Path(__file__).resolve().parents[1] / "apps" / "web"

@pytest.mark.skipif(shutil.which("node") is None, reason="node not installed")
def test_history_undo_redo():
    r = subprocess.run(["node", "--experimental-strip-types", "src/lib/history.test.mjs"], cwd=WEB, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "6 checks ok" in r.stdout
