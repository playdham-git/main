"""Shared engine for the four free-to-enter PlayDham Prize Worlds."""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timedelta, timezone
from typing import Any
from zoneinfo import ZoneInfo

from services.world_gc_competition import SUPPORTED_GAMES


WORLD_DEFINITIONS = {
    "mega": {"name": "Mega World", "levels": 30, "champion_prize": 10_000, "champion_increment": 0},
    "ultra": {"name": "Ultra World", "levels": 10, "champion_prize": 500, "champion_increment": 500},
    "legends": {"name": "Legends World", "levels": 15, "champion_prize": 1_000, "champion_increment": 1_000},
}
def _number(value: Any, label: str, *, minimum: int = 0, maximum: int = 10_000_000) -> int:
    try:
        value = int(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must be an integer") from exc
    if not minimum <= value <= maximum:
        raise ValueError(f"{label} must be between {minimum} and {maximum}")
    return value


def default_world_config(world_id: str) -> dict:
    definition = WORLD_DEFINITIONS[world_id]
    level_count = definition["levels"]
    return {
        "world_id": world_id,
        "name": definition["name"],
        "enabled": True,
        "preview_mode": True,
        "expansion_milestone_reached": False,
        "entry_free": True,
        "normal_level_count": level_count,
        "normal_level_duration_hours": 24,
        "champion_level_duration_hours": 48,
        "level_gap_seconds": 0,
        "championship_gap_seconds": 0,
        "starting_champion_prize": definition["champion_prize"],
        "champion_prize_increment": definition["champion_increment"],
        "maximum_championships": 100,
        "auto_approve_next": False,
        "prize_funding_balance": 0,
        "champion_winner_count": 5,
        "champion_rank_prizes": [0.5, 0.2, 0.15, 0.1, 0.05],
        "levels": [
            {
                "level": number,
                "game_id": "memory_match",
                "game_config": {"difficulty": min(10, 1 + number // 3)},
                "winner_count": 0,
                "rank_prizes": [],
            }
            for number in range(1, level_count + 1)
        ],
        "champion": {
            "game_id": "memory_match",
            "game_config": {"difficulty": 10},
            "winner_count": 5,
        },
        "monthly_leaderboard": {
            "enabled": False,
            "prize_pool": 0,
            "winner_count": 0,
            "rank_prizes": [],
        },
    }


def normalize_world_config(world_id: str, payload: dict, existing: dict | None = None) -> dict:
    if world_id not in WORLD_DEFINITIONS:
        raise ValueError("Unknown Prize World")
    if not isinstance(payload, dict):
        raise ValueError("Configuration must be an object")
    current = deepcopy(existing or default_world_config(world_id))
    merged = {**current, **payload, "world_id": world_id, "name": WORLD_DEFINITIONS[world_id]["name"]}

    for field in ("normal_level_count", "maximum_championships"):
        merged[field] = _number(merged.get(field), field, minimum=1, maximum=1000)
    expected_count = WORLD_DEFINITIONS[world_id]["levels"]
    if merged["normal_level_count"] != expected_count:
        raise ValueError(f"{merged['name']} requires exactly {expected_count} normal levels")
    for field in ("normal_level_duration_hours", "champion_level_duration_hours"):
        merged[field] = _number(merged.get(field), field, minimum=1, maximum=24 * 365)
    for field in ("level_gap_seconds", "championship_gap_seconds"):
        if _number(merged.get(field), field, minimum=0, maximum=60 * 60 * 24) != 0:
            raise ValueError(f"{field} must be zero; Prize World phases start immediately")
    for field in ("starting_champion_prize", "champion_prize_increment", "prize_funding_balance"):
        merged[field] = _number(merged.get(field), field)
    merged["champion_winner_count"] = _number(
        merged.get("champion_winner_count"), "champion_winner_count", minimum=1, maximum=100
    )

    levels = payload.get("levels", current.get("levels", []))
    if not isinstance(levels, list) or len(levels) != expected_count:
        raise ValueError(f"levels must configure all {expected_count} normal levels")
    normalized_levels = []
    seen = set()
    for row in levels:
        if not isinstance(row, dict):
            raise ValueError("Each level must be an object")
        level = _number(row.get("level"), "level", minimum=1, maximum=expected_count)
        if level in seen:
            raise ValueError("Level numbers must be unique")
        seen.add(level)
        normalized_levels.append(_normalize_game_row(row, f"Level {level}"))
    normalized_levels.sort(key=lambda row: row["level"])

    champion = _normalize_game_row(
        {**(current.get("champion") or {}), **(payload.get("champion") or {})}, "Champion Level"
    )
    champion.pop("level", None)
    champion["winner_count"] = merged["champion_winner_count"]

    monthly = _normalize_prize_row({
        **(current.get("monthly_leaderboard") or {}),
        **(payload.get("monthly_leaderboard") or {}),
    }, "Monthly leaderboard")
    monthly["enabled"] = bool(monthly.get("enabled", False))
    monthly["prize_pool"] = _number(monthly.get("prize_pool"), "Monthly prize_pool")

    overrides = merged.get("championship_overrides") or {}
    if not isinstance(overrides, dict):
        raise ValueError("championship_overrides must be an object")
    clean_overrides = {}
    for key, value in overrides.items():
        number = _number(key, "Championship number", minimum=1, maximum=merged["maximum_championships"])
        rows = []
        for row in (value or {}).get("levels") or []:
            level = _number(row.get("level"), "level", minimum=1, maximum=expected_count)
            rows.append({**_normalize_game_row(row, f"Championship {number} Level {level}"), "level": level})
        entry = {"levels": sorted(rows, key=lambda r: r["level"])}
        if (value or {}).get("champion"):
            champ = _normalize_game_row(value["champion"], f"Championship {number} Champion")
            champ.pop("level", None)
            champ["winner_count"] = merged["champion_winner_count"]
            entry["champion"] = champ
        if entry["levels"] or entry.get("champion"):
            clean_overrides[str(number)] = entry
    merged["championship_overrides"] = clean_overrides
    merged["enabled"] = bool(merged.get("enabled", False))
    merged["expansion_milestone_reached"] = bool(merged.get("expansion_milestone_reached", False))
    merged["auto_approve_next"] = bool(merged.get("auto_approve_next", False))
    merged["entry_free"] = True
    merged["levels"] = normalized_levels
    merged["champion"] = champion
    merged["monthly_leaderboard"] = monthly
    merged["champion_rank_prizes"] = _normalize_weights(
        merged.get("champion_rank_prizes"), merged["champion_winner_count"], "Champion rank_prizes"
    )
    return merged


def _normalize_game_row(row: dict, label: str) -> dict:
    game_id = str(row.get("game_id") or "").strip()
    if game_id not in SUPPORTED_GAMES:
        raise ValueError(f"{label} game_id is not supported")
    game_config = row.get("game_config") or {}
    if not isinstance(game_config, dict):
        raise ValueError(f"{label} game_config must be an object")
    from services import pro_games
    if game_id in pro_games.GAMES:
        try:
            pro_games.check_config(game_id, game_config)
        except ValueError as exc:
            raise ValueError(f"{label}: {exc}") from exc
    normalized = {**row, "game_id": game_id, "game_config": deepcopy(game_config)}
    return _normalize_prize_row(normalized, label)


def _normalize_prize_row(row: dict, label: str) -> dict:
    normalized = dict(row)
    normalized["winner_count"] = _number(
        normalized.get("winner_count", 0), f"{label} winner_count", minimum=0, maximum=100
    )
    rank_prizes = normalized.get("rank_prizes") or []
    if not isinstance(rank_prizes, list):
        raise ValueError(f"{label} rank_prizes must be a list")
    normalized["rank_prizes"] = [_number(value, f"{label} rank prize") for value in rank_prizes]
    if normalized["rank_prizes"] and len(normalized["rank_prizes"]) != normalized["winner_count"]:
        raise ValueError(f"{label} rank_prizes must match winner_count")
    return normalized


def _normalize_weights(values: Any, count: int, label: str) -> list[float]:
    if not isinstance(values, list) or len(values) != count:
        raise ValueError(f"{label} must contain one weight per winner")
    try:
        weights = [float(value) for value in values]
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{label} must contain numbers") from exc
    if any(value < 0 for value in weights) or not any(weights):
        raise ValueError(f"{label} must contain non-negative weights with a positive total")
    total = sum(weights)
    return [round(value / total, 8) for value in weights]


IST = ZoneInfo("Asia/Kolkata")


def championship_schedule(start_at: datetime, config: dict) -> dict:
    """Mini World rules: level N opens at 00:00 IST on day N; opened levels stay playable until the Champion closes."""
    if start_at.tzinfo is None:
        start_at = start_at.replace(tzinfo=timezone.utc)
    start_at = start_at.astimezone(timezone.utc)
    local = start_at.astimezone(IST)
    anchor = local.replace(hour=0, minute=0, second=0, microsecond=0)
    step = timedelta(hours=int(config["normal_level_duration_hours"]))
    count = int(config["normal_level_count"])
    champion_open = (anchor + step * count).astimezone(timezone.utc)
    champion_close = champion_open + timedelta(hours=int(config["champion_level_duration_hours"]))
    levels = [{"level": n, "opens_at": max(start_at, (anchor + step * (n - 1)).astimezone(timezone.utc)),
               "closes_at": champion_close} for n in range(1, count + 1)]
    return {"levels": levels, "champion": {"opens_at": champion_open, "closes_at": champion_close},
            "ends_at": champion_close}


def apply_championship_override(config: dict, number: int) -> dict:
    out = deepcopy(config)
    override = (config.get("championship_overrides") or {}).get(str(number)) or {}
    by_level = {int(r["level"]): r for r in override.get("levels") or []}
    out["levels"] = [{**row, **by_level.get(int(row["level"]), {})} for row in out["levels"]]
    if override.get("champion"):
        out["champion"] = {**out["champion"], **override["champion"]}
    return out


def champion_prize_for(config: dict, championship_number: int) -> int:
    return int(config["starting_champion_prize"]) + (
        int(championship_number) - 1
    ) * int(config["champion_prize_increment"])


def rank_prizes(total: int, weights: list[float]) -> list[int]:
    raw = [round(total * weight, 2) for weight in weights]
    correction = round(total - sum(raw), 2)
    if raw:
        raw[-1] = round(raw[-1] + correction, 2)
    return raw


def public_config(config: dict) -> dict:
    public = deepcopy(config)
    public.pop("prize_funding_balance", None)
    return public
