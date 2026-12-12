"""The dataset as it stood at a point in time.

One place for the rule the whole app follows: a score about a decision may only use games dated
strictly before that decision. `dataset_as_of` returns the dataset filtered to those earlier matches,
with every per-match table filtered to the same set, so callers cannot forget one table.

`as_of=None` is the whole-import view. It is legitimate for describing what the imported data contains,
but it is not a pre-match view, and `history_window_note` says so in words for display.
"""
from __future__ import annotations

from dataclasses import replace

from analytics.providers.base import Dataset

AS_OF_AUTO = "auto"


def series_first_game_date(ds: Dataset, series_id: str) -> str | None:
    """The date of this series' first recorded game: the moment the decision is made."""
    dates = [m.played_at for m in ds.matches if m.series_id == series_id and m.played_at]
    return min(dates) if dates else None


def dataset_as_of(ds: Dataset, as_of: str | None) -> Dataset:
    """The dataset as it stood strictly before ``as_of``: only earlier matches and their records."""
    if as_of is None:
        return ds
    keep = {m.match_id for m in ds.matches if m.played_at and m.played_at < as_of}

    def only(rows):
        return [r for r in rows if getattr(r, "match_id", None) in keep]

    return replace(ds, matches=only(ds.matches), stats=only(ds.stats), teamstats=only(ds.teamstats),
                   drafts=only(ds.drafts), objectives=only(ds.objectives), golds=only(ds.golds),
                   positions=only(ds.positions), visions=only(ds.visions))


def resolve_as_of(ds: Dataset, series_id: str, as_of: str | None) -> str | None:
    """``auto`` means the series' first game date; ``None`` means the whole import; a date is used as given."""
    if as_of is None:
        return None
    if as_of == AS_OF_AUTO:
        return series_first_game_date(ds, series_id)
    return as_of


def history_window_note(as_of: str | None, games: int) -> str:
    """One sentence naming the window a score was computed from, for display next to the score."""
    if as_of is None:
        return (f"History window: scored from the whole imported dataset ({games} recorded games), "
                f"including games played after this series - this is not a pre-match view.")
    if games == 0:
        return (f"History window: no game in this import is dated before {as_of} (this series' first "
                f"game), so every score here is a prior with no recorded game behind it.")
    plural = "game" if games == 1 else "games"
    return (f"History window: scored from the {games} recorded {plural} dated before {as_of}, the date "
            f"of this series' first game. Games from this series onward are excluded.")
