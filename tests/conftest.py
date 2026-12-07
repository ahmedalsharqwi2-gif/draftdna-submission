import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


def pytest_addoption(parser):
    parser.addoption("--require-no-skips", action="store_true",
                     help="fail the run if any test was skipped (used by the mandatory training CI job)")


def pytest_terminal_summary(terminalreporter, exitstatus, config):
    skipped = terminalreporter.stats.get("skipped", [])
    terminalreporter.write_line(f"SKIPPED TESTS: {len(skipped)}")
    if config.getoption("--require-no-skips") and skipped:
        terminalreporter._session.exitstatus = 1
