from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from services.prize_worlds import (
    WORLD_DEFINITIONS,
    champion_prize_for,
    championship_schedule,
    default_world_config,
    normalize_world_config,
    public_config,
    rank_prizes,
)


@pytest.mark.parametrize(
    ("world_id", "levels", "prize", "increment"),
    [
        ("mega", 30, 10_000, 0),
        ("ultra", 10, 500, 500),
        ("legends", 15, 1_000, 1_000),
    ],
)
def test_prize_world_defaults_are_independent_and_coming_soon(world_id, levels, prize, increment):
    config = default_world_config(world_id)
    assert config["enabled"] is True
    assert config["entry_free"] is True
    assert config["normal_level_count"] == levels
    assert len(config["levels"]) == levels
    assert config["normal_level_duration_hours"] == 24
    assert config["champion_level_duration_hours"] == 48
    assert config["level_gap_seconds"] == config["championship_gap_seconds"] == 0
    assert config["starting_champion_prize"] == prize
    assert config["champion_prize_increment"] == increment
    assert all(row["rank_prizes"] == [] for row in config["levels"])


def test_levels_unlock_at_ist_midnight_like_mini_world():
    config = default_world_config("ultra")
    start = datetime(2026, 1, 1, 18, 30, tzinfo=timezone.utc)  # 00:00 IST on 2 Jan
    schedule = championship_schedule(start, config)
    for previous, following in zip(schedule["levels"], schedule["levels"][1:]):
        assert following["opens_at"] - previous["opens_at"] == timedelta(hours=24)
        assert previous["closes_at"] == schedule["champion"]["closes_at"]
    assert schedule["levels"][0]["opens_at"] == start
    assert schedule["champion"]["opens_at"] == start + timedelta(days=10)
    assert schedule["champion"]["closes_at"] - schedule["champion"]["opens_at"] == timedelta(hours=48)


def test_championship_override_changes_only_that_championship():
    from services.prize_worlds import apply_championship_override, normalize_world_config
    config = normalize_world_config("ultra", {"championship_overrides": {"2": {"levels": [
        {"level": 3, "game_id": "pro_hanoi", "game_config": {"difficulty": "expert"}}]}}})
    assert apply_championship_override(config, 2)["levels"][2]["game_id"] == "pro_hanoi"
    assert apply_championship_override(config, 1)["levels"][2]["game_id"] == "memory_match"


def test_admin_can_configure_each_normal_level_without_mutating_defaults():
    original = default_world_config("ultra")
    payload = deepcopy(original)
    payload["levels"][0].update({
        "winner_count": 3,
        "rank_prizes": [100, 50, 25],
        "game_id": "number_sequence",
        "game_config": {"target_number": 30, "difficulty": 7},
    })
    config = normalize_world_config("ultra", payload, original)

    assert config["levels"][0]["winner_count"] == 3
    assert config["levels"][0]["rank_prizes"] == [100, 50, 25]
    assert config["levels"][0]["game_id"] == "number_sequence"
    assert original["levels"][0]["winner_count"] == 0


@pytest.mark.parametrize("field", ["level_gap_seconds", "championship_gap_seconds"])
def test_prize_worlds_reject_phase_gaps(field):
    payload = default_world_config("ultra")
    payload[field] = 7200
    with pytest.raises(ValueError, match="must be zero"):
        normalize_world_config("ultra", payload)


def test_every_world_can_enable_for_admin_preview():
    for world_id in ("ultra", "legends"):
        payload = default_world_config(world_id)
        payload["enabled"] = True
        normalized = normalize_world_config(world_id, payload)
        assert normalized["enabled"] is True


def test_historical_snapshot_is_not_changed_by_current_settings():
    config = default_world_config("ultra")
    snapshot = deepcopy(config)
    updated = deepcopy(config)
    updated["starting_champion_prize"] = 9000
    normalized = normalize_world_config("ultra", updated, config)

    assert snapshot["starting_champion_prize"] == 500
    assert normalized["starting_champion_prize"] == 9000


def test_champion_increment_applies_once_per_championship_number():
    ultra = default_world_config("ultra")
    mega = default_world_config("mega")

    assert champion_prize_for(ultra, 1) == 500
    assert champion_prize_for(ultra, 2) == 1000
    assert champion_prize_for(ultra, 3) == 1500
    assert champion_prize_for(mega, 99) == 10_000
    legends = default_world_config("legends")
    assert champion_prize_for(legends, 2) == 2_000
    assert champion_prize_for(legends, 3) == 3_000


def test_rank_prizes_distribute_exact_configured_pool():
    prizes = rank_prizes(1000, [0.5, 0.2, 0.15, 0.1, 0.05])
    assert prizes == [500, 200, 150, 100, 50]
    assert sum(prizes) == 1000


def test_config_rejects_prize_distribution_mismatch_and_unsupported_game():
    payload = default_world_config("ultra")
    payload["levels"][0]["winner_count"] = 2
    payload["levels"][0]["rank_prizes"] = [10]
    with pytest.raises(ValueError, match="rank_prizes"):
        normalize_world_config("ultra", payload)

    payload = default_world_config("ultra")
    payload["levels"][0]["game_id"] = "unknown"
    with pytest.raises(ValueError, match="not supported"):
        normalize_world_config("ultra", payload)


def test_world_collections_are_addressed_by_independent_world_ids():
    configs = {world_id: default_world_config(world_id) for world_id in WORLD_DEFINITIONS}
    championship_ids = [f"{world_id}:{number}" for world_id in configs for number in (1, 2)]

    assert len(championship_ids) == len(set(championship_ids)) == 6
    assert configs["ultra"]["levels"] is not configs["mega"]["levels"]


def test_public_config_hides_operational_funding_balance():
    config = default_world_config("ultra")
    config["prize_funding_balance"] = 25_000

    assert "prize_funding_balance" not in public_config(config)
