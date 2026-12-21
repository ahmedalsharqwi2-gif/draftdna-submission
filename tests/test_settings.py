"""Settings come from configs/default.json, not from code edits.

The numbers in the file are the same ones the code used to hardcode, so these
tests also guard that a config file cannot silently change a shipped default.
"""
from __future__ import annotations

import json

import pytest

import draftdna_settings as settings_mod
from draftdna_settings import ConfigError, load_settings


def test_defaults_match_the_shipped_config_file():
    s = load_settings()
    assert s.config_path is not None and s.config_path.name == "default.json"
    assert s.synthetic_seed == 20270112
    assert s.synthetic_series == 24
    assert s.api_max_upload_bytes == 25 * 1024 * 1024
    assert s.api_store_root is None
    assert s.draft_small_sample_games == 5
    assert s.draft_form_shrink_games == 2


def test_config_file_overrides_only_what_it_sets(tmp_path):
    path = tmp_path / "alt.json"
    path.write_text(json.dumps({"synthetic": {"series": 3}}), encoding="utf-8")
    s = load_settings(path)
    assert s.synthetic_series == 3
    assert s.synthetic_seed == 20270112, "an unset key keeps its default"


def test_env_var_points_at_the_config_file(tmp_path, monkeypatch):
    path = tmp_path / "env.json"
    path.write_text(json.dumps({"api": {"max_upload_bytes": 1024}}), encoding="utf-8")
    monkeypatch.setenv(settings_mod.CONFIG_ENV_VAR, str(path))
    assert load_settings().api_max_upload_bytes == 1024


def test_missing_explicit_config_file_is_an_error(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_settings(tmp_path / "nope.json")


def test_wrong_type_is_rejected(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text(json.dumps({"synthetic": {"seed": "twenty"}}), encoding="utf-8")
    with pytest.raises(ConfigError):
        load_settings(path)

