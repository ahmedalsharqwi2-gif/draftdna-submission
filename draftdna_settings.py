"""Runtime settings, read from a config file.

A run should not need a code edit to change its parameters, so the values a
run depends on live in ``configs/default.json`` and are read here. The defaults
in this module are the same numbers the constants used to hold, so behaviour is
unchanged unless a config file says otherwise.

Point ``DRAFTDNA_CONFIG`` at another JSON file (or pass ``path=``) to override.
Unknown keys are ignored; a known key with the wrong type raises ConfigError.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG_PATH = REPO_ROOT / "configs" / "default.json"
CONFIG_ENV_VAR = "DRAFTDNA_CONFIG"

# Built-in fallback, used when no config file exists. These are the historical
# constants: the synthetic demo seed, the API upload cap and the draft
# heuristics' sample-size knobs.
BUILTIN_DEFAULTS: dict[str, Any] = {
    "synthetic": {"seed": 20270112, "series": 24},
    "api": {"store_root": None, "max_upload_bytes": 25 * 1024 * 1024},
    "draft": {"small_sample_games": 5, "form_shrink_games": 2},
}


class ConfigError(ValueError):
    """A config file exists but a value in it cannot be used."""


@dataclass(frozen=True)
class Settings:
    """Resolved settings for one run."""

    config_path: Path | None
    synthetic_seed: int
    synthetic_series: int
    api_store_root: Path | None
    api_max_upload_bytes: int
    draft_small_sample_games: int
    draft_form_shrink_games: int


def _merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    merged = {k: dict(v) if isinstance(v, dict) else v for k, v in base.items()}
    for key, value in override.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = _merge(merged[key], value)
        else:
            merged[key] = value
    return merged


def _as_int(section: str, key: str, value: Any) -> int:
    if isinstance(value, bool) or not isinstance(value, int):
        raise ConfigError(f"{section}.{key} must be an integer, got {value!r}")
    return value


def _resolve_config_path(path: str | Path | None) -> Path | None:
    if path is not None:
        candidate = Path(path)
        if not candidate.exists():
            raise FileNotFoundError(f"config file not found: {candidate}")
        return candidate
    env_path = os.environ.get(CONFIG_ENV_VAR)
    if env_path:
        candidate = Path(env_path)
        if not candidate.exists():
            raise FileNotFoundError(f"{CONFIG_ENV_VAR} points at a missing file: {candidate}")
        return candidate
    return DEFAULT_CONFIG_PATH if DEFAULT_CONFIG_PATH.exists() else None


def load_settings(path: str | Path | None = None) -> Settings:
    """Read the config file (if any) and return resolved settings."""
    config_path = _resolve_config_path(path)
    data: dict[str, Any] = {}
    if config_path is not None:
        try:
            data = json.loads(config_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ConfigError(f"{config_path} is not valid JSON: {exc}") from exc
        if not isinstance(data, dict):
            raise ConfigError(f"{config_path} must contain a JSON object")

    merged = _merge(BUILTIN_DEFAULTS, data)
    api = merged["api"]
    store_root = api.get("store_root")
    return Settings(
        config_path=config_path,
        synthetic_seed=_as_int("synthetic", "seed", merged["synthetic"]["seed"]),
        synthetic_series=_as_int("synthetic", "series", merged["synthetic"]["series"]),
        api_store_root=Path(store_root) if store_root else None,
        api_max_upload_bytes=_as_int("api", "max_upload_bytes", api["max_upload_bytes"]),
        draft_small_sample_games=_as_int("draft", "small_sample_games", merged["draft"]["small_sample_games"]),
        draft_form_shrink_games=_as_int("draft", "form_shrink_games", merged["draft"]["form_shrink_games"]),
    )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Cached settings for the current process. Call ``get_settings.cache_clear()`` after a change."""
    return load_settings()
