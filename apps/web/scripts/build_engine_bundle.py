"""Zip the pure-Python analytics package for the in-browser (Pyodide) engine. Deterministic. Run from repo root or here."""
import pathlib, zipfile
ROOT = pathlib.Path(__file__).resolve().parents[3]
OUT = ROOT / "apps/web/public/engine/analytics.zip"

# Training-only modules. They need the licensed dataset, nothing in the browser imports them, and shipping them put
# a stale copy of their source (and its counts) inside a public artifact.
TRAINING_ONLY = {
    "analytics/model/train_winprob.py",
}

def files():
    for p in sorted((ROOT / "analytics").rglob("*.py")):
        rel = p.relative_to(ROOT)
        if "__pycache__" in rel.parts or "tests" in rel.parts or p.name.startswith("test_") or p.name == "testing.py":
            continue
        if rel.as_posix() in TRAINING_ONLY:
            continue
        yield rel, p

def build():
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
        for rel, p in files():
            zi = zipfile.ZipInfo(rel.as_posix(), date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(zi, p.read_bytes())
    return OUT

if __name__ == "__main__":
    print(build(), len(list(files())), "files")
