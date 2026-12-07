"""Metric definitions registry. Each definition pins down the numerator, the
denominator and the zero-denominator policy so a number is never ambiguous.
"""
from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, ConfigDict

METRICS_VERSION = "0.1.0"


class MetricDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    metric_id: str
    name: str
    definition: str            # what the number means, in one sentence
    numerator: str             # what is counted on top
    denominator: str           # what it is divided by
    unit: str                  # ratio | gold | seconds | per_minute | count
    subject: str               # team | player
    zero_denominator: str      # policy when the denominator is 0 or missing


_DEFS: list[MetricDefinition] = [
    MetricDefinition(
        metric_id="games_played", name="Games played",
        definition="Number of recorded matches the team participated in.",
        numerator="matches involving the team", denominator="none (count)",
        unit="count", subject="team", zero_denominator="not applicable"),
    MetricDefinition(
        metric_id="win_rate", name="Win rate",
        definition="Share of completed matches the team won.",
        numerator="matches with winner_team_id == team",
        denominator="matches involving the team with a recorded winner; matches with no winner are excluded",
        unit="ratio", subject="team", zero_denominator="value None, caveat no_completed_matches"),
    MetricDefinition(
        metric_id="first_blood_rate", name="First blood rate",
        definition="Share of matches in which the team secured the first_blood objective.",
        numerator="matches with a first_blood ObjectiveEvent by the team",
        denominator="matches involving the team that contain a first_blood event; matches with none are excluded",
        unit="ratio", subject="team", zero_denominator="value None, caveat no_first_blood_events"),
    MetricDefinition(
        metric_id="gold_diff_15", name="Mean gold difference at 15:00",
        definition="Mean of (team gold minus opponent gold) at the 900-second snapshot.",
        numerator="sum of per-match gold differences at t_s=900",
        denominator="matches where both teams have a 900s GoldSnapshot; other matches are excluded",
        unit="gold", subject="team", zero_denominator="value None, caveat no_gold_snapshots_at_900"),
    MetricDefinition(
        metric_id="gold_diff_10", name="Mean gold difference at 10:00",
        definition="Mean of the team's Oracle's Elixir team-level gold difference at 10:00.",
        numerator="sum of per-match TeamMatchStats.gold_diff_10 values",
        denominator="matches with a gold_diff_10 team statistic; missing matches are excluded",
        unit="gold", subject="team", zero_denominator="value None, caveat no_team_stats_gold_diff_at_10"),
    MetricDefinition(
        metric_id="objective_share", name="Objective share (patch-aware)",
        definition="Share of all events of one objective type secured by the team, counted only in matches whose patch defines that objective.",
        numerator="ObjectiveEvents of that type by the team",
        denominator="all ObjectiveEvents of that type in the team's matches whose patch metadata lists the objective",
        unit="ratio", subject="team", zero_denominator="value None, caveat no_events_for_objective"),
    MetricDefinition(
        metric_id="first_objective_rate", name="First-to-objective rate (patch-aware)",
        definition="Share of matches where the team's first event of an objective type came before the opponent's.",
        numerator="matches where the team's earliest event of that type precedes the opponent's earliest",
        denominator="matches with at least one event of that type, on patches that define it; ties on identical timestamps count for neither side and stay in the denominator",
        unit="ratio", subject="team", zero_denominator="value None, caveat no_events_for_objective"),
    MetricDefinition(
        metric_id="avg_duration_s", name="Mean game duration",
        definition="Mean duration of the team's matches in seconds.",
        numerator="sum of duration_s", denominator="matches with duration_s present; missing durations are excluded, never treated as 0",
        unit="seconds", subject="team", zero_denominator="value None, caveat no_durations"),
    MetricDefinition(
        metric_id="side_win_rate", name="Side win rate",
        definition="Share of completed matches the team won on one side (blue or red). Scope suffix :blue or :red.",
        numerator="wins on that side", denominator="completed matches the team played on that side",
        unit="ratio", subject="team", zero_denominator="value None, caveat no_games_on_side"),
    MetricDefinition(
        metric_id="kda", name="KDA ratio",
        definition="(kills + assists) per death across the player's matches.",
        numerator="sum of kills + assists", denominator="sum of deaths, clamped to a minimum of 1 so a deathless record yields kills+assists instead of an undefined ratio; the clamp is flagged in caveats",
        unit="ratio", subject="player", zero_denominator="deaths clamped to 1, caveat deaths_clamped; matches with missing kills/deaths/assists are excluded from both sums"),
    MetricDefinition(
        metric_id="kill_participation", name="Kill participation",
        definition="Mean share of the player's team kills in which the player had a kill or assist.",
        numerator="per match: player kills + assists", denominator="per match: team total kills; matches where the team has 0 kills or any side of the ratio is missing are excluded",
        unit="ratio", subject="player", zero_denominator="value None, caveat no_valid_matches"),
    MetricDefinition(
        metric_id="damage_per_gold", name="Damage per gold",
        definition="Champion damage dealt per gold earned.",
        numerator="sum of damage_to_champions", denominator="sum of gold; matches missing either field are excluded",
        unit="ratio", subject="player", zero_denominator="value None, caveat no_gold"),
    MetricDefinition(
        metric_id="vision_per_min", name="Vision score per minute",
        definition="Vision score per minute of game time.",
        numerator="sum of vision_score", denominator="sum of match durations in minutes for matches that have both a vision_score and a duration_s; other matches are excluded",
        unit="per_minute", subject="player", zero_denominator="value None, caveat no_valid_matches"),
]

DEFINITIONS: dict[str, MetricDefinition] = {d.metric_id: d for d in _DEFS}


def get_definition(metric_id: str) -> Optional[MetricDefinition]:
    return DEFINITIONS.get(metric_id)
