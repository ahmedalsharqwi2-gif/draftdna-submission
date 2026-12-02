"""Static accessibility check for HTML (stdlib only). WCAG 2.1 A/AA subset that is checkable without a browser:
lang, title, one h1, heading order, img alt, labelled form controls, button/link names, unique ids,
no positive tabindex, no autoplay, table headers, landmark main. Contrast needs a browser: see tests/SECURITY_REVIEW.md.
Usage: python tests/a11y_check.py [paths...]  (default: every .html/.htm in repo)"""
import sys, re
from html.parser import HTMLParser
from pathlib import Path


class P(HTMLParser):
    def __init__(s):
        super().__init__(); s.issues = []; s.ids = {}; s.labels_for = set(); s.controls = []
        s.headings = []; s.stack = []; s.has = set(); s.text = {}
        s.cur = None

    def err(s, m): s.issues.append(m)

    def handle_starttag(s, tag, attrs):
        a = dict(attrs); s.has.add(tag)
        if tag == "html" and not a.get("lang"): s.err("<html> missing lang")
        if "id" in a:
            s.ids[a["id"]] = s.ids.get(a["id"], 0) + 1
        if tag == "img" and "alt" not in a: s.err(f"<img src={a.get('src')}> missing alt")
        if tag == "label" and a.get("for"): s.labels_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button"):
            s.controls.append(a)
        if tag == "input" and a.get("type") in ("submit", "button") and not (a.get("value") or a.get("aria-label")):
            s.err("button input without value/aria-label")
        if tag in ("h1", "h2", "h3", "h4", "h5", "h6"): s.headings.append(int(tag[1]))
        if a.get("tabindex", "0").lstrip("-").isdigit() and int(a.get("tabindex", "0")) > 0: s.err("positive tabindex")
        if tag in ("video", "audio") and "autoplay" in a: s.err("autoplay media")
        if tag == "a" and not a.get("href") and not a.get("role"): s.err("<a> without href")
        if tag in ("button", "a", "label", "title", "th"):
            s.stack.append((tag, a, [])); 
        elif tag == "svg" and not (a.get("aria-label") or a.get("aria-hidden") or a.get("role")):
            s.err("<svg> without aria-label, role or aria-hidden")

    def handle_data(s, d):
        if s.stack: s.stack[-1][2].append(d)

    def handle_endtag(s, tag):
        if s.stack and s.stack[-1][0] == tag:
            t, a, buf = s.stack.pop(); name = "".join(buf).strip() or a.get("aria-label") or a.get("title")
            if t in ("button", "a") and not name: s.err(f"<{t}> has no accessible name")
            if t == "title" and not name: s.err("empty <title>")


def check(html: str):
    p = P(); p.feed(html)
    i = p.issues
    if "title" not in p.has: i.append("missing <title>")
    if p.headings.count(1) != 1: i.append(f"expected exactly one h1, found {p.headings.count(1)}")
    for a, b in zip(p.headings, p.headings[1:]):
        if b - a > 1: i.append(f"heading level skipped h{a}->h{b}")
    for k, n in p.ids.items():
        if n > 1: i.append(f"duplicate id {k}")
    for c in p.controls:
        if not (c.get("aria-label") or c.get("aria-labelledby") or (c.get("id") in p.labels_for)):
            i.append(f"form control without label: {c.get('name') or c.get('id')}")
    if "table" in p.has and "th" not in p.has: i.append("table without <th>")
    if "main" not in p.has and "[role=main]" not in html and 'role="main"' not in html: i.append("no <main> landmark")
    return i


def find_html(root: Path):
    skip = {".git", "node_modules", "bad_fixtures", "a11y_fixtures_bad"}
    return [p for p in root.rglob("*") if p.suffix in (".html", ".htm") and not skip & set(p.parts)]


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    files = [Path(x) for x in sys.argv[1:]] or find_html(root)
    bad = 0
    for f in files:
        iss = check(f.read_text(errors="replace"))
        bad += bool(iss)
        print(f"{'FAIL' if iss else 'ok  '} {f}"); [print("   -", x) for x in iss]
    print(f"{len(files)} file(s), {bad} with issues"); sys.exit(1 if bad else 0)
