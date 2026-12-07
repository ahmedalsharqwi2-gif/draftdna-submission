"""Load a directory of entity JSONs (as produced by scripts/import_oracles_elixir.py)
into a Dataset. Read-only; files are never modified."""
from __future__ import annotations
import json
from pathlib import Path
from analytics.providers.base import Dataset
from analytics.schemas import (Tournament, Series, Team, Player, Champion, PatchMetadata,
                               Match, PlayerMatchStats, TeamMatchStats, DraftEvent, ObjectiveEvent,
                               GoldSnapshot, PositionEvent, VisionEvent, DataSourceType)

_MODELS = {"tournaments": Tournament, "series": Series, "teams": Team, "players": Player,
           "champions": Champion, "patches": PatchMetadata, "matches": Match,
           "stats": PlayerMatchStats, "teamstats": TeamMatchStats,
           "drafts": DraftEvent, "objectives": ObjectiveEvent,
           "golds": GoldSnapshot, "positions": PositionEvent, "visions": VisionEvent}


class JsonDirProvider:
    """Not a DataProvider subclass on purpose: it mirrors an already-ingested,
    already-labeled dataset directory rather than a live source."""

    def __init__(self, path: str | Path, source_type: DataSourceType = DataSourceType.PUBLIC_DATASET):
        self.path = Path(path)
        self.source_type = source_type

    def load(self) -> Dataset:
        ds = Dataset(source_type=self.source_type)
        for stem, model in _MODELS.items():
            fp = self.path / f"{stem}.json"
            if fp.exists():
                setattr(ds, stem, [model(**row) for row in json.loads(fp.read_text())])
        return ds

    def license_note(self) -> str:
        notice = self.path / "REAL_DATA_NOTICE.txt"
        return notice.read_text() if notice.exists() else ""
