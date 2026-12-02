"""Independent recomputation from raw JSON (scripts/independent_validation.py) must match the engine."""
import subprocess, sys
from pathlib import Path

def test_independent_recomputation_matches():
    r = subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "scripts/independent_validation.py")], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "0 mismatches" in r.stdout
