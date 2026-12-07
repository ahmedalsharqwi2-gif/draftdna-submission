"""Provider interface: the app is independent of any commercial data source."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from analytics.schemas import DataSourceType


@dataclass
class Dataset:
    source_type: DataSourceType
    teams: list = field(default_factory=list)
    players: list = field(default_factory=list)
    champions: list = field(default_factory=list)
    patches: list = field(default_factory=list)
    tournaments: list = field(default_factory=list)
    series: list = field(default_factory=list)
    matches: list = field(default_factory=list)
    stats: list = field(default_factory=list)
    teamstats: list = field(default_factory=list)
    drafts: list = field(default_factory=list)
    objectives: list = field(default_factory=list)
    golds: list = field(default_factory=list)
    positions: list = field(default_factory=list)
    visions: list = field(default_factory=list)


class DataProvider(ABC):
    source_type: DataSourceType

    @abstractmethod
    def load(self) -> Dataset: ...

    @abstractmethod
    def license_note(self) -> str: ...
