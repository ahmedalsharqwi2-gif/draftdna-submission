"""Build DraftDNA_Independent_Audit_Package.zip (brief section 44). Honest: empty sections say so.
Usage: python3 scripts/build_audit_package.py [outdir]   (needs git, pytest)"""
import hashlib, json, pathlib, shutil, subprocess, sys, zipfile, datetime, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else ROOT / "dist_audit")
SECTIONS = ["01_Source_Code", "02_Test_Outputs", "03_Data_Provenance", "04_Analytical_Validation", "05_Draft_Rules_Engine",
            "06_AI_Verification", "07_JetBrains_Workflow", "08_Security", "09_Deployment", "10_Screenshots_Recordings",
            "11_Competition_Package", "12_Known_Limitations"]
sh = lambda *a: subprocess.run(a, cwd=ROOT, capture_output=True, text=True)

def main():
    sha = sh("git", "rev-parse", "HEAD").stdout.strip()
    dirty = bool(sh("git", "status", "--porcelain").stdout.strip())
    stage = pathlib.Path(tempfile.mkdtemp()) / "audit"
    for s in SECTIONS: (stage / s).mkdir(parents=True)
    def put(sec, src, name=None):
        src = pathlib.Path(src)
        if src.exists():
            dst = stage / sec / (name or src.name); dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "node_modules", "dist")) if src.is_dir() else shutil.copy(src, dst)
    # 01 source: tracked files only, from git archive (no secrets, no untracked files)
    arc = stage / "01_Source_Code" / "source.zip"
    subprocess.run(["git", "archive", "--format=zip", "-o", str(arc), "HEAD"], cwd=ROOT, check=True)
    # 02 tests: real run, raw output
    r = sh(sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider")
    (stage / "02_Test_Outputs" / "pytest_output.txt").write_text(r.stdout + r.stderr)
    r2 = sh(sys.executable, "-m", "pytest", "--collect-only", "-q", "-p", "no:cacheprovider")
    (stage / "02_Test_Outputs" / "test_inventory.txt").write_text(r2.stdout)
    # 03 data
    for f in ["DATA_LICENSES.md", "DATA_PROVENANCE.md", "docs/DATA_PROVENANCE.md"]: put("03_Data_Provenance", ROOT / f, f.replace("/", "_"))
    put("03_Data_Provenance", ROOT / "data/demo/quality_report.json"); put("03_Data_Provenance", ROOT / "data/demo/quality_demo_report.json")
    # 04 validation: fixtures + metric tests
    put("04_Analytical_Validation", ROOT / "analytics/metrics/test_metrics.py"); put("04_Analytical_Validation", ROOT / "analytics/fingerprint/test_fingerprint.py")
    put("04_Analytical_Validation", ROOT / "analytics/macro/test_macro.py")
    # 05 draft rules
    put("05_Draft_Rules_Engine", ROOT / "analytics/draft", "draft")
    # 06 AI verification (rule-based analyst, no LLM)
    put("06_AI_Verification", ROOT / "analytics/analyst", "analyst")
    (stage / "06_AI_Verification" / "NOTE.txt").write_text("The analyst is rule-based. No LLM or external AI service is used. BYO-key stub is off by default and makes no network calls.\n")
    # 07 JetBrains: nothing yet
    (stage / "07_JetBrains_Workflow" / "STATUS.txt").write_text("NO JETBRAINS USAGE HAS HAPPENED YET. Gate open. Nothing here is evidence. Do not claim JetBrains use until real artifacts (.idea/.junie/.air, screenshots, dated logs) are added.\n")
    put("08_Security", ROOT / "tests/SECURITY_REVIEW.md"); put("08_Security", ROOT / "tests/test_security.py")
    for f in ["DEPLOY.md", "Dockerfile", "docker-compose.yml"]: put("09_Deployment", ROOT / f)
    (stage / "09_Deployment" / "STATUS.txt").write_text("No deployed demo exists yet. Docker image build has not been verified.\n")
    (stage / "10_Screenshots_Recordings" / "STATUS.txt").write_text("Add real UI screenshots and the recorded video here. None bundled by this script.\n")
    put("11_Competition_Package", ROOT / "docs/drafts", "drafts"); put("11_Competition_Package", ROOT / "docs/RULES_CHECK.md")
    put("11_Competition_Package", ROOT / "docs/COMPLETION_MATRIX.md")
    (stage / "12_Known_Limitations" / "LIMITATIONS.md").write_text(
        "- All data is synthetic and fictional. No GRID or Riot data.\n- Heuristic indices are not probabilities.\n- Fingerprint covers 7 of 10 dimensions.\n"
        "- Draft is simplified (6 bans, 10 picks); Fearless rule cited from the hackathon Resources page only.\n- No JetBrains usage yet.\n- Docker build and public deployment unverified.\n")
    idx = [f"# Audit index\nCommit: {sha}{' (WORKING TREE HAD UNCOMMITTED CHANGES)' if dirty else ''}\nBuilt: {datetime.datetime.utcnow().isoformat()}Z\n",
           "Verify: `sha256sum -c SHA256SUMS` then unzip 01_Source_Code/source.zip and run `pip install -r requirements.txt && pytest -q`.\n",
           "Synthetic fixtures are labelled SYNTHETIC in every data file and UI badge. No real match results exist in this package.\n", "## Sections"]
    for s in SECTIONS: idx.append(f"- {s}: {len(list((stage / s).rglob('*')))} entries")
    (stage / "AUDIT_INDEX.md").write_text("\n".join(idx) + "\n")
    sums = []
    for p in sorted(stage.rglob("*")):
        if p.is_file(): sums.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(stage)}")
    (stage / "SHA256SUMS").write_text("\n".join(sums) + "\n")
    OUT.mkdir(parents=True, exist_ok=True)
    zp = OUT / "DraftDNA_Independent_Audit_Package.zip"
    with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(stage.rglob("*")):
            if p.is_file(): z.write(p, p.relative_to(stage))
    print(zp, zp.stat().st_size, "bytes", "commit", sha[:7], "dirty" if dirty else "clean")

main()
