"""Roster-fit endpoints. Kept in its own module so main.py only gains an include line."""
from __future__ import annotations
from typing import Callable
from fastapi import APIRouter, HTTPException
from analytics.rosterfit import RosterFit, ChampionFit, RosterFitError, build_roster_fit, rank_players_for_champion


def make_router(get_dataset: Callable) -> APIRouter:
    r = APIRouter(tags=["roster-fit"])

    @r.get("/teams/{team_id}/roster-fit", response_model=RosterFit)
    def roster_fit(team_id: str):
        """Per-player role, pool and tag profile. OBSERVED counts plus labelled HEURISTIC indices; no win probability."""
        try:
            return build_roster_fit(get_dataset(), team_id)
        except RosterFitError as e:
            raise HTTPException(404, str(e))

    @r.get("/teams/{team_id}/roster-fit/champions/{champion_id}", response_model=list[ChampionFit])
    def champion_fit(team_id: str, champion_id: str):
        """Rank the team's players for one champion with a HEURISTIC fit index (components and evidence shown)."""
        try:
            return rank_players_for_champion(get_dataset(), team_id, champion_id)
        except RosterFitError as e:
            raise HTTPException(404, str(e))

    return r
