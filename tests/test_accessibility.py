import sys, pathlib
import pytest
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import a11y_check as A

GOOD = """<!doctype html><html lang="en"><head><title>DraftDNA (SYNTHETIC demo)</title></head><body><main>
<h1>Scouting</h1><h2>Findings</h2><label for="t">Team</label><select id="t" name="t"><option>A</option></select>
<button>Run</button><a href="#x">Evidence</a><img src="a.png" alt="chart"><table><tr><th>Team</th></tr></table></main></body></html>"""
BAD = "<html><body><h2>x</h2><img src=a.png><input name=q><button></button><div id=a></div><div id=a></div></body></html>"


def test_checker_accepts_good():
    assert A.check(GOOD) == []


def test_checker_flags_bad():
    joined = " ".join(A.check(BAD))
    for s in ("lang", "title", "h1", "alt", "label", "accessible name", "duplicate id", "main"):
        assert s in joined, s


def test_repo_html_is_accessible():
    files = A.find_html(pathlib.Path(__file__).resolve().parents[1])
    if not files: pytest.skip("no HTML in repo yet (app stream not merged)")
    problems = {str(f): A.check(f.read_text(errors="replace")) for f in files}
    assert not any(problems.values()), problems
