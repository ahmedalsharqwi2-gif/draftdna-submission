"""Team codes from the real-data importer: no invention, no collisions, aliases preserved."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.import_oracles_elixir import TEAM_CODES, assign_codes, code, usable_name  # noqa: E402


def test_cjk_only_name_is_not_usable():
    # observed in the 2026 Oracle's Elixir file, league WLRQ
    assert usable_name("我超威") is False
    assert usable_name("小爬虫") is False
    assert usable_name("Cloud9") is True
    assert usable_name("") is False
    assert usable_name(None) is False


def test_code_never_crashes_on_an_unusable_name():
    # it returns no code rather than inventing one; callers skip those games
    assert code("我超威") == ""


def test_colliding_initials_get_distinct_codes():
    names = ["Estral Esports", "EXILE esports", "EKO Esports", "Ethereal Enigmas"]
    mapping = assign_codes(names)
    codes = {mapping[n.lower()] for n in names}
    assert len(codes) == len(names), mapping
    assert all(c.startswith("EE") for c in codes)


def test_assignment_is_deterministic_regardless_of_input_order():
    names = ["Estral Esports", "EXILE esports", "EKO Esports"]
    assert assign_codes(names) == assign_codes(list(reversed(names)))


def test_documented_aliases_share_one_code():
    mapping = assign_codes(["SK Telecom T1", "T1"])
    assert mapping["sk telecom t1"] == mapping["t1"] == TEAM_CODES["t1"]


def test_explicit_codes_are_never_reassigned_to_another_org():
    # "C9" belongs to Cloud9; an unrelated org whose initials are C9 must not take it
    mapping = assign_codes(["Cloud9", "C9 Esports"])
    assert mapping["cloud9"] == "C9"
    assert mapping["c9 esports"] != "C9"
