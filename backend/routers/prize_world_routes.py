"""Independent Prize World API backed by one shared championship engine."""
from __future__ import annotations

import secrets
from copy import deepcopy
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field
from pymongo.errors import DuplicateKeyError

from auth import get_current_user, require_admin, require_verified_user
from deps import get_db
from services import pro_games
from services.gameplay_integrity import assess_gameplay_integrity
from services.gameplay_telemetry import client_gameplay_evidence
from services.prize_worlds import (
    WORLD_DEFINITIONS,
    apply_championship_override,
    champion_prize_for,
    championship_schedule,
    default_world_config,
    normalize_world_config,
    public_config,
    rank_prizes,
)

public_router = APIRouter(prefix="/api/prize-worlds", tags=["prize-worlds"])
router = APIRouter(prefix="/api/prize-worlds", tags=["prize-worlds-player"])
admin_router = APIRouter(prefix="/api/admin/prize-worlds", tags=["prize-worlds-admin"])


def _world_id(value: str) -> str:
    value = str(value or "").lower()
    if value not in WORLD_DEFINITIONS:
        raise HTTPException(404, "Prize World not found")
    return value


def _aware(value: datetime) -> datetime:
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value.astimezone(timezone.utc)


async def get_config(db, world_id: str) -> dict:
    stored = await db.prize_world_settings.find_one({"world_id": world_id}, {"_id": 0})
    return stored or default_world_config(world_id)


async def ensure_preview_championship(db, world_id: str) -> dict:
    config = await get_config(db, world_id)
    preview_mode = bool(config.get("preview_mode", True))
    if not preview_mode and not config.get("enabled"):
        return None
    championship = await _current_championship(db, world_id)
    if championship and championship.get("status") == "active":
        if not config.get("enabled"):
            await db.prize_world_settings.update_one(
                {"world_id": world_id}, {"$set": {"enabled": True}}, upsert=True
            )
        return championship
    now = datetime.now(timezone.utc)
    if not await db.prize_world_championships.find_one(
        {"world_id": world_id, "championship_number": 1}
    ):
        config["enabled"] = True
        config["preview_mode"] = True
        championship = await _create_championship(
            db, world_id, config, now, 1, now, preview_mode=True
        )
        await db.prize_world_settings.update_one(
            {"world_id": world_id},
            {"$set": {**{key: value for key, value in config.items()
                         if key not in {"created_at", "created_by"}},
                      "enabled": True, "preview_mode": True, "updated_at": now}},
            upsert=True,
        )
        return championship
    return championship


async def ensure_prize_world_indexes():
    db = get_db()
    await db.prize_world_settings.create_index([("world_id", 1)], unique=True)
    await db.prize_world_championships.create_index(
        [("world_id", 1), ("championship_number", 1)], unique=True
    )
    await db.prize_world_sessions.create_index([("session_id", 1)], unique=True)
    await db.prize_world_scores.create_index(
        [("world_id", 1), ("championship_number", 1), ("level_key", 1), ("user_id", 1)],
        unique=True,
    )
    await db.prize_world_scores.create_index(
        [("world_id", 1), ("championship_number", 1), ("level_key", 1), ("duration_ms", 1)]
    )
    await db.prize_world_participations.create_index(
        [("world_id", 1), ("championship_number", 1), ("user_id", 1)], unique=True
    )
    await db.prize_world_monthly_results.create_index(
        [("world_id", 1), ("month", 1)], unique=True
    )


@public_router.get("")
async def list_prize_worlds():
    db = get_db()
    now = datetime.now(timezone.utc)
    worlds = []
    for world_id in WORLD_DEFINITIONS:
        active = await ensure_preview_championship(db, world_id)
        config = await get_config(db, world_id)
        active = {key: value for key, value in active.items() if key not in {"config_snapshot", "_id"}} if active else None
        worlds.append({
            "world_id": world_id,
            "name": config["name"],
            "enabled": bool(config.get("enabled")),
            "status": "live" if config.get("enabled") else "coming_soon",
            "entry_free": True,
            "normal_level_count": config["normal_level_count"],
            "starting_champion_prize": config["starting_champion_prize"],
            "champion_prize_increment": config["champion_prize_increment"],
            "championship": active,
            "server_time": now.isoformat(),
        })
    return {"worlds": worlds}


@public_router.get("/{world_id}")
async def prize_world(world_id: str):
    world_id = _world_id(world_id)
    db = get_db()
    championship = await ensure_preview_championship(db, world_id)
    config = await get_config(db, world_id)
    if not config.get("enabled"):
        return {
            "world_id": world_id,
            "name": config["name"],
            "enabled": False,
            "status": "coming_soon",
            "entry_free": True,
        }
    if championship:
        championship = deepcopy(championship)
        championship["config_snapshot"] = public_config(championship.get("config_snapshot") or {})
    return {
        "world_id": world_id,
        "name": config["name"],
        "enabled": True,
        "status": "live" if championship else "awaiting_championship",
        "entry_free": True,
        "config": public_config(config),
        "championship": championship,
    }


@router.get("/{world_id}/state")
async def world_state(world_id: str, request: Request):
    world_id = _world_id(world_id)
    db = get_db()
    await ensure_preview_championship(db, world_id)
    config = await get_config(db, world_id)
    if not config.get("enabled"):
        raise HTTPException(423, "This Prize World is coming soon")
    try:
        user = await get_current_user(request)
    except HTTPException as exc:
        if exc.status_code != 401:
            raise
        user = None
    championship = await _current_championship(db, world_id)
    if not championship:
        raise HTTPException(409, "No championship has been generated")
    participation = await db.prize_world_participations.find_one(
        {"world_id": world_id, "championship_number": championship["championship_number"],
         "user_id": (user or {}).get("user_id", "")},
        {"_id": 0},
    ) if user else None
    passed = list(dict.fromkeys(participation.get("passed_levels", []) if participation else []))
    completed = [int(key[1:]) for key in passed if key.startswith("L")]
    first_missing = next(
        (number for number in range(1, int(config["normal_level_count"]) + 1) if number not in completed),
        int(config["normal_level_count"]),
    )
    levels = []
    now = datetime.now(timezone.utc)
    for row in championship["schedule"]["levels"]:
        number = int(row["level"])
        opens = _aware(row["opens_at"])
        closes = _aware(row["closes_at"])
        previous_passed = number == 1 or number - 1 in completed
        levels.append({
            "level": number,
            **championship["config_snapshot"]["levels"][number - 1],
            "opens_at": row["opens_at"].isoformat(),
            "closes_at": row["closes_at"].isoformat(),
            "available": bool(opens <= now < closes and previous_passed),
            "completed": number in completed,
            "replayable": bool(number in completed and opens <= now < closes),
            "lock_reason": "time" if now < opens else "progress" if not previous_passed else None,
            "seconds_until_unlock": max(0, int((opens - now).total_seconds())),
        })
    champion_window = championship["schedule"]["champion"]
    ready = len(completed) == int(config["normal_level_count"])
    champion_open = _aware(champion_window["opens_at"])
    champion_close = _aware(champion_window["closes_at"])
    return {
        "world_id": world_id,
        "normal_level_count": int(config["normal_level_count"]),
        "starting_champion_prize": int(config["starting_champion_prize"]),
        "champion_prize_increment": int(config["champion_prize_increment"]),
        "server_now": now.isoformat(),
        "progress": {
            "champion_stage": championship["championship_number"],
            "current_level": first_missing,
            "highest_unlocked_level": max(1, first_missing),
            "completed_levels": completed,
            "champion_ready": ready,
            "season_complete": "champion" in passed,
        },
        "levels": levels,
        "champion": {
            **championship["config_snapshot"]["champion"],
            "unlocked": ready and champion_open <= now < champion_close,
            "completed": "champion" in passed,
            "champion_opens_at": champion_open.isoformat(),
            "champion_closes_at": champion_close.isoformat(),
            "prize": championship["champion_prize"],
            "result_status": "passed" if "champion" in passed else "pending",
        },
        "championship_history": [],
        "avatar_id": (user or {}).get("free_world_avatar_id"),
    }


@router.get("/{world_id}/level/{level}")
async def world_level(world_id: str, level: int, request: Request):
    state = await world_state(world_id, request)
    if not 1 <= level <= len(state["levels"]):
        raise HTTPException(404, "Prize World level not found")
    row = state["levels"][level - 1]
    if not row["available"] and not row["replayable"]:
        raise HTTPException(409, "This level is not currently available")
    return {
        "level": {
            **row,
            "time_limit_seconds": int(row.get("time_limit_seconds") or 60),
            "attempts": {
                "free_attempts_available": 1,
                "total_attempts_available": 1,
                "unlimited_free_attempts": True,
                "next_free_attempt_at": None,
            },
        }
    }


@router.get("/{world_id}/attempts/{level}")
async def world_attempts(world_id: str, level: int, request: Request):
    level_data = await world_level(world_id, level, request)
    best = None
    try:
        user = await get_current_user(request)
        champ = await _current_championship(get_db(), _world_id(world_id))
        row = await get_db().prize_world_scores.find_one(
            {"world_id": _world_id(world_id), "championship_number": champ["championship_number"],
             "level_key": f"L{level}", "user_id": user["user_id"]}, {"_id": 0, "duration_ms": 1})
        best = row.get("duration_ms") if row else None
    except HTTPException:
        pass
    return {
        "level": level,
        "attempts": level_data["level"]["attempts"],
        "best_verified_time_ms": best,
    }


async def _current_championship(db, world_id: str):
    row = await db.prize_world_championships.find_one(
        {"world_id": world_id, "status": "active"}, {"_id": 0}
    )
    return row or await db.prize_world_championships.find_one(
        {"world_id": world_id}, {"_id": 0}, sort=[("championship_number", -1)]
    )


class StartInput(BaseModel):
    championship_number: int = Field(..., ge=1, le=1000)
    level: int | str


class SubmitInput(BaseModel):
    session_id: str = Field(..., min_length=8, max_length=100)
    solved: bool
    duration_ms: int = Field(..., ge=0, le=7 * 24 * 60 * 60 * 1000)
    taps: list[int] = Field(default_factory=list)
    telemetry: dict = Field(default_factory=dict)


@router.post("/{world_id}/session/start")
async def start_session(world_id: str, payload: StartInput, request: Request):
    world_id = _world_id(world_id)
    user = await require_verified_user(request)
    from services.country_policy import require_country_permission

    db = get_db()
    await require_country_permission(db, user, "allow_free_world_prizes")
    await ensure_preview_championship(db, world_id)
    config = await get_config(db, world_id)
    if not config.get("enabled"):
        raise HTTPException(423, "This Prize World is coming soon")
    championship = await db.prize_world_championships.find_one(
        {"world_id": world_id, "championship_number": payload.championship_number, "status": "active"},
        {"_id": 0},
    )
    if not championship:
        raise HTTPException(409, "No active championship is available")
    level_key = str(payload.level)
    now = datetime.now(timezone.utc)
    snapshot = championship["config_snapshot"]
    try:
        level_number = None if level_key == "champion" else int(level_key.removeprefix("L"))
    except (TypeError, ValueError) as exc:
        raise HTTPException(422, "Invalid level") from exc
    if level_key == "champion":
        window = championship["schedule"]["champion"]
        row = snapshot["champion"]
    else:
        if level_number is None or not 1 <= level_number <= int(snapshot["normal_level_count"]):
            raise HTTPException(422, "Invalid level")
        level_key = f"L{level_number}"
        window = championship["schedule"]["levels"][level_number - 1]
        row = snapshot["levels"][level_number - 1]
    if not _aware(window["opens_at"]) <= now < _aware(window["closes_at"]):
        raise HTTPException(409, "This level is not currently open")
    if level_number and level_number > 1:
        previous = await db.prize_world_participations.find_one(
            {"world_id": world_id, "championship_number": payload.championship_number,
             "user_id": user["user_id"], "passed_levels": f"L{level_number - 1}"}
        )
        if not previous:
            raise HTTPException(403, f"Pass Level {level_number - 1} first")
    if level_key == "champion":
        progress = await db.prize_world_participations.find_one(
            {"world_id": world_id, "championship_number": payload.championship_number, "user_id": user["user_id"]}
        ) or {}
        if len(progress.get("passed_levels", [])) < int(snapshot["normal_level_count"]):
            raise HTTPException(403, "Complete all normal levels before the Champion Level")

    session_id = f"PW-{world_id.upper()}-{secrets.token_hex(16).upper()}"
    game_config = dict(row.get("game_config") or {})
    expected_taps = None
    pro_secret = None
    if row["game_id"] in pro_games.GAMES:
        # Different-but-equal: same admin parameters, fresh server seed per session; the solution never leaves the server.
        pro_cfg, puzzle, pro_secret = pro_games.generate(row["game_id"], game_config)
        game_config = {**pro_cfg, "puzzle": puzzle}
    elif row["game_id"] == "number_sequence":
        target = int(game_config.get("target_number", 20))
        expected_taps = list(range(1, target + 1))
        game_config["count"] = target
    session = {
        "session_id": session_id, "world_id": world_id,
        "championship_number": payload.championship_number, "level_key": level_key,
        "user_id": user["user_id"], "game_id": row["game_id"], "game_config": game_config,
        "config_snapshot": deepcopy(row), "expected_taps": expected_taps, "pro_secret": pro_secret,
        "started_at": None, "status": "created", "created_at": now,
    }
    await db.prize_world_sessions.insert_one(dict(session))
    await db.prize_world_participations.update_one(
        {"world_id": world_id, "championship_number": payload.championship_number, "user_id": user["user_id"]},
        {"$setOnInsert": {"world_id": world_id, "championship_number": payload.championship_number,
                          "user_id": user["user_id"], "passed_levels": [], "entered_at": now},
         "$set": {"updated_at": now}},
        upsert=True,
    )
    return {"session_id": session_id, "world_id": world_id, "championship_number": payload.championship_number,
            "level": level_key, "game_id": row["game_id"], "game_config": game_config, "started_at": None}


class BeginInput(BaseModel):
    session_id: str


@router.post("/{world_id}/session/begin")
async def begin_session(world_id: str, payload: BeginInput, request: Request):
    world_id = _world_id(world_id)
    user = await require_verified_user(request)
    now = datetime.now(timezone.utc)
    result = await get_db().prize_world_sessions.update_one(
        {"world_id": world_id, "session_id": payload.session_id, "user_id": user["user_id"], "status": "created"},
        {"$set": {"started_at": now, "status": "playing"}},
    )
    if result.modified_count != 1:
        raise HTTPException(409, "This session cannot begin")
    return {"session_id": payload.session_id, "started_at": now.isoformat()}


@router.post("/{world_id}/session/submit")
async def submit_session(world_id: str, payload: SubmitInput, request: Request):
    world_id = _world_id(world_id)
    user = await require_verified_user(request)
    db = get_db()
    session = await db.prize_world_sessions.find_one(
        {"session_id": payload.session_id, "world_id": world_id, "user_id": user["user_id"]}
    )
    if not session:
        raise HTTPException(404, "Prize World session not found")
    if session.get("status") != "playing":
        raise HTTPException(409, "This session has already ended")
    now = datetime.now(timezone.utc)
    started = session.get("started_at")
    if started is None:
        raise HTTPException(409, "Begin the Prize World session before submitting")
    if started.tzinfo is None:
        started = started.replace(tzinfo=timezone.utc)
    server_elapsed_ms = max(0, int((now - started).total_seconds() * 1000))
    expected = session.get("expected_taps")
    exact_valid = expected is None or payload.taps == expected
    pro_penalty, pro_detail = 0, None
    if session.get("pro_secret"):
        cfg = session["game_config"]
        exact_valid, pro_penalty, pro_detail = pro_games.validate(session["game_id"], cfg, cfg["puzzle"], session["pro_secret"], payload.taps)
        limit = cfg.get("time_limit_s")
        if limit and server_elapsed_ms > int(limit) * 1000 + 1500:
            exact_valid = False
    plausible = payload.duration_ms <= server_elapsed_ms + 1500 and server_elapsed_ms >= 100
    passed = bool(payload.solved and exact_valid and plausible)
    prior = await db.prize_world_scores.find(
        {"world_id": world_id, "user_id": user["user_id"], "level_key": session["level_key"]},
        {"_id": 0, "duration_ms": 1},
    ).sort("submitted_at", -1).limit(20).to_list(20)
    integrity = assess_gameplay_integrity(
        game_type=session["game_id"], target_ms=max(server_elapsed_ms, 60_000),
        duration_ms=server_elapsed_ms, claimed_duration_ms=payload.duration_ms,
        solved=passed, prior_results=prior, telemetry=client_gameplay_evidence(request, payload.telemetry),
        required_actions=len(expected) if expected else max(1, len(payload.taps)) if session.get("pro_secret") else 1,
    )
    if integrity["status"] != "clear":
        passed = False
    update = await db.prize_world_sessions.update_one(
        {"session_id": payload.session_id, "status": "playing"},
        {"$set": {"status": "submitted", "submitted_at": now, "duration_ms": server_elapsed_ms,
                  "passed": passed, "integrity": integrity, "pro_detail": pro_detail, "penalty_ms": pro_penalty}},
    )
    if update.modified_count != 1:
        raise HTTPException(409, "Session state changed; result was not saved")
    if not passed:
        return {"passed": False, "duration_ms": server_elapsed_ms, "verified": False, "integrity_status": integrity["status"], "detail": pro_detail}
    server_elapsed_ms += pro_penalty  # ranked time includes mistake / extra-move penalties

    score_key = {"world_id": world_id, "championship_number": session["championship_number"],
                 "level_key": session["level_key"], "user_id": user["user_id"]}
    score = {**score_key, "session_id": payload.session_id, "game_id": session["game_id"],
             "duration_ms": server_elapsed_ms, "integrity": integrity, "submitted_at": now,
             "user_name": user.get("name") or user.get("email") or "Player"}
    try:
        await db.prize_world_scores.update_one(
            {**score_key, "$or": [{"duration_ms": {"$gt": server_elapsed_ms}}, {"duration_ms": {"$exists": False}}]},
            {"$set": score}, upsert=True,
        )
    except DuplicateKeyError:
        await db.prize_world_scores.update_one(
            {**score_key, "duration_ms": {"$gt": server_elapsed_ms}}, {"$set": score}
        )
    await db.prize_world_participations.update_one(
        {"world_id": world_id, "championship_number": session["championship_number"], "user_id": user["user_id"]},
        {"$addToSet": {"passed_levels": session["level_key"]}, "$set": {"updated_at": now}},
    )
    return {"passed": True, "duration_ms": server_elapsed_ms, "verified": True, "integrity_status": integrity["status"]}


@public_router.get("/{world_id}/leaderboard")
async def leaderboard(world_id: str, championship_number: int, level: str = "champion", limit: int = 100):
    world_id = _world_id(world_id)
    db = get_db()
    rows = await db.prize_world_scores.find(
        {"world_id": world_id, "championship_number": championship_number, "level_key": str(level)},
        {"_id": 0},
    ).sort([("duration_ms", 1), ("submitted_at", 1), ("user_id", 1)]).limit(max(1, min(limit, 1000))).to_list(max(1, min(limit, 1000)))
    return {"world_id": world_id, "championship_number": championship_number, "level": level,
            "leaderboard": [{**row, "rank": rank} for rank, row in enumerate(rows, 1)]}


@public_router.get("/{world_id}/monthly-leaderboard")
async def monthly_leaderboard(world_id: str, month: str):
    world_id = _world_id(world_id)
    db = get_db()
    config = await get_config(db, world_id)
    monthly = config.get("monthly_leaderboard") or {}
    if not monthly.get("enabled"):
        raise HTTPException(404, "Monthly leaderboard is disabled for this world")
    try:
        start = datetime.fromisoformat(f"{month}-01T00:00:00+00:00")
    except ValueError as exc:
        raise HTTPException(422, "month must use YYYY-MM format") from exc
    end = (start.replace(year=start.year + 1, month=1) if start.month == 12
           else start.replace(month=start.month + 1))
    rows = await db.prize_world_scores.aggregate([
        {"$match": {"world_id": world_id, "submitted_at": {"$gte": start, "$lt": end}}},
        {"$group": {"_id": "$user_id", "user_name": {"$first": "$user_name"},
                    "completed_levels": {"$sum": 1}, "best_duration_ms": {"$min": "$duration_ms"},
                    "latest_at": {"$max": "$submitted_at"}}},
        {"$sort": {"completed_levels": -1, "best_duration_ms": 1, "_id": 1}},
        {"$limit": min(1000, int(monthly.get("winner_count") or 100))},
        {"$project": {"_id": 0, "user_id": "$_id", "user_name": 1, "completed_levels": 1,
                      "best_duration_ms": 1, "latest_at": 1}},
    ]).to_list(None)
    return {"world_id": world_id, "month": month, "prize_pool": monthly.get("prize_pool", 0),
            "leaderboard": [{**row, "rank": rank} for rank, row in enumerate(rows, 1)]}


@admin_router.get("/settings")
async def list_settings(request: Request):
    await require_admin(request)
    db = get_db()
    worlds = []
    for world_id in WORLD_DEFINITIONS:
        config = await get_config(db, world_id)
        config.pop("_id", None)
        worlds.append({**config, "launch": await _launch_status(db, world_id)})
    return {"worlds": worlds}


async def _launch_status(db, world_id: str) -> dict:
    now = datetime.now(timezone.utc)
    official = await db.prize_world_championships.find_one(
        {"world_id": world_id, "preview_mode": {"$ne": True}, "championship_number": {"$gt": 0}},
        {"_id": 0, "config_snapshot": 0}, sort=[("championship_number", -1)])
    row = official or await db.prize_world_championships.find_one(
        {"world_id": world_id, "championship_number": {"$gt": 0}}, {"_id": 0, "config_snapshot": 0},
        sort=[("championship_number", -1)])
    if not row:
        return {"state": "not_launched"}
    start = _aware(row["start_at"])
    state = "preview" if row.get("preview_mode") else "scheduled" if start > now else "live" if row["status"] == "active" else "finished"
    sched = row["schedule"]
    return {"state": state, "championship_number": row["championship_number"], "start_at": start.isoformat(),
            "preview_mode": bool(row.get("preview_mode")), "status": row["status"],
            "levels": [{"level": r["level"], "opens_at": _aware(r["opens_at"]).isoformat()} for r in sched["levels"]],
            "champion_opens_at": _aware(sched["champion"]["opens_at"]).isoformat(),
            "champion_closes_at": _aware(sched["champion"]["closes_at"]).isoformat()}


@admin_router.put("/settings/{world_id}")
async def update_settings(world_id: str, payload: dict, request: Request):
    admin = await require_admin(request)
    world_id = _world_id(world_id)
    db = get_db()
    existing = await get_config(db, world_id)
    payload = {k: v for k, v in payload.items() if k not in {"launch", "_id", "updated_at", "created_at", "launch_at", "enabled_at"}}
    now = datetime.now(timezone.utc)
    started = {r["championship_number"] for r in await db.prize_world_championships.find(
        {"world_id": world_id, "championship_number": {"$gt": 0}, "start_at": {"$lte": now}},
        {"_id": 0, "championship_number": 1}).to_list(1000)}
    before = existing.get("championship_overrides") or {}
    for key, value in (payload.get("championship_overrides") or {}).items():
        if str(key).isdigit() and int(key) in started and value != before.get(str(key)):
            raise HTTPException(422, f"Championship {key} has already started; its games are locked")
    try:
        normalized = normalize_world_config(world_id, payload, existing)
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    now = datetime.now(timezone.utc)
    normalized.update({"updated_at": now, "updated_by": admin.get("user_id")})
    await db.prize_world_settings.update_one(
        {"world_id": world_id},
        {"$set": normalized, "$setOnInsert": {"created_at": now, "created_by": admin.get("user_id")}},
        upsert=True,
    )
    pending = await db.prize_world_championships.find(
        {"world_id": world_id, "status": "active", "start_at": {"$gt": now}}, {"_id": 0}).to_list(10)
    for champ in pending:  # upcoming championships pick up edits; running ones stay frozen
        snap = apply_championship_override(normalized, champ["championship_number"])
        snap.update({"champion_prize": champ["champion_prize"], "preview_mode": champ.get("preview_mode", False)})
        await db.prize_world_championships.update_one(
            {"world_id": world_id, "championship_number": champ["championship_number"]},
            {"$set": {"config_snapshot": snap, "schedule": championship_schedule(_aware(champ["start_at"]), snap)}})
    return normalized


class LaunchInput(BaseModel):
    start_at: datetime
    expansion_milestone_confirmed: bool = False
    preview_mode: bool = False


@admin_router.post("/settings/{world_id}/launch")
async def launch_world(world_id: str, payload: LaunchInput, request: Request):
    admin = await require_admin(request)
    world_id = _world_id(world_id)
    db = get_db()
    if await db.prize_world_championships.find_one(
            {"world_id": world_id, "preview_mode": {"$ne": True}, "championship_number": {"$gt": 0}}):
        raise HTTPException(409, "This world is already launched. Use Reschedule to move the start date.")
    config = await get_config(db, world_id)
    config.pop("_id", None)
    now = datetime.now(timezone.utc)
    commitment = champion_prize_for(config, 1) + sum(sum(r.get("rank_prizes") or []) for r in config.get("levels") or [])
    if not payload.preview_mode and int(config.get("prize_funding_balance") or 0) < commitment:
        raise HTTPException(409, f"Insufficient prize funding: ₹{commitment:,} needed for Championship 1")
    await _supersede_previews(db, world_id, now)
    created = await _create_championship(
        db, world_id, config, payload.start_at, 1, now, preview_mode=payload.preview_mode
    )
    await db.prize_world_settings.update_one(
        {"world_id": world_id},
        {"$set": {**{k: v for k, v in config.items()
                     if k not in {"created_at", "created_by", "prize_funding_balance", "active_championship_number"}},
                  "enabled": True, "enabled_at": now, "enabled_by": admin.get("user_id"),
                  "preview_mode": payload.preview_mode, "auto_approve_next": True,
                  "launch_at": _aware(payload.start_at), "updated_at": now}},
        upsert=True,
    )
    created.pop("config_snapshot", None)
    return {"launched": True, "world_id": world_id, "championship": created,
            "launch": await _launch_status(db, world_id)}


async def _supersede_previews(db, world_id: str, now: datetime):
    """Archive preview championships (soft) so official Championship 1 can take number 1."""
    previews = await db.prize_world_championships.find(
        {"world_id": world_id, "preview_mode": True, "championship_number": {"$gt": 0}},
        {"_id": 0, "championship_number": 1}).to_list(1000)
    for index, row in enumerate(previews):
        archived = -(int(now.timestamp()) * 1000 + index)
        match = {"world_id": world_id, "championship_number": row["championship_number"]}
        for name in ("prize_world_sessions", "prize_world_scores", "prize_world_participations", "prize_world_results"):
            await getattr(db, name).update_many(match, {"$set": {"championship_number": archived, "archived_preview": True}})
        await db.prize_world_championships.update_one(match, {"$set": {
            "championship_number": archived, "status": "superseded", "superseded_at": now,
            "original_championship_number": row["championship_number"]}})


class RescheduleInput(BaseModel):
    start_at: datetime


@admin_router.post("/settings/{world_id}/reschedule")
async def reschedule_world(world_id: str, payload: RescheduleInput, request: Request):
    await require_admin(request)
    world_id = _world_id(world_id)
    db = get_db()
    now = datetime.now(timezone.utc)
    champ = await db.prize_world_championships.find_one(
        {"world_id": world_id, "status": "active", "championship_number": {"$gt": 0}}, {"_id": 0})
    if not champ:
        raise HTTPException(404, "No championship to reschedule")
    if _aware(champ["start_at"]) <= now:
        raise HTTPException(409, "This championship has already started; its dates are locked")
    start = _aware(payload.start_at)
    if start <= now:
        raise HTTPException(422, "New start must be in the future")
    await db.prize_world_championships.update_one(
        {"world_id": world_id, "championship_number": champ["championship_number"]},
        {"$set": {"start_at": start, "schedule": championship_schedule(start, champ["config_snapshot"])}})
    await db.prize_world_settings.update_one({"world_id": world_id}, {"$set": {"launch_at": start}})
    return {"rescheduled": True, "launch": await _launch_status(db, world_id)}


@admin_router.get("/{world_id}/analytics")
async def world_analytics(world_id: str, request: Request, championship_number: int | None = None):
    await require_admin(request)
    world_id = _world_id(world_id)
    db = get_db()
    numbers = sorted({r["championship_number"] for r in await db.prize_world_championships.find(
        {"world_id": world_id, "championship_number": {"$gt": 0}}, {"_id": 0, "championship_number": 1}).to_list(1000)})
    if championship_number is None:
        championship_number = numbers[-1] if numbers else 1
    sessions = await db.prize_world_sessions.find(
        {"world_id": world_id, "championship_number": championship_number},
        {"_id": 0, "session_id": 1, "user_id": 1, "level_key": 1, "game_id": 1, "status": 1, "passed": 1,
         "duration_ms": 1, "penalty_ms": 1, "integrity": 1, "created_at": 1, "submitted_at": 1},
    ).sort("created_at", -1).to_list(50_000)
    users = {u["user_id"]: u for u in await db.users.find(
        {"user_id": {"$in": list({s["user_id"] for s in sessions})}},
        {"_id": 0, "user_id": 1, "name": 1, "email": 1, "phone": 1}).to_list(None)}
    levels, players = {}, {}
    for s in sessions:
        flagged = (s.get("integrity") or {}).get("status") not in (None, "clear")
        lv = levels.setdefault(s["level_key"], {"level_key": s["level_key"], "attempts": 0, "players": set(),
                                                "passes": 0, "times": [], "flagged": 0, "abandoned": 0})
        lv["attempts"] += 1
        lv["players"].add(s["user_id"])
        lv["flagged"] += flagged
        lv["abandoned"] += s.get("status") != "submitted"
        if s.get("passed"):
            lv["passes"] += 1
            lv["times"].append(int(s.get("duration_ms") or 0) + int(s.get("penalty_ms") or 0))
        u = users.get(s["user_id"], {})
        p = players.setdefault(s["user_id"], {"user_id": s["user_id"], "name": u.get("name") or "Player",
                                              "email": u.get("email") or "", "attempts": 0, "passed": set(),
                                              "flagged": 0, "per_level": {}, "last_attempt_at": None})
        p["attempts"] += 1
        p["flagged"] += flagged
        pl = p["per_level"].setdefault(s["level_key"], {"attempts": 0, "passed": False, "best_ms": None})
        pl["attempts"] += 1
        if s.get("passed"):
            p["passed"].add(s["level_key"])
            pl["passed"] = True
            t = int(s.get("duration_ms") or 0) + int(s.get("penalty_ms") or 0)
            pl["best_ms"] = t if pl["best_ms"] is None else min(pl["best_ms"], t)
        ts = s.get("submitted_at") or s.get("created_at")
        if ts and (p["last_attempt_at"] is None or _aware(ts) > p["last_attempt_at"]):
            p["last_attempt_at"] = _aware(ts)

    def order(key):
        return 10_000 if key == "champion" else int(key[1:])
    level_rows = [{"level_key": k, "attempts": v["attempts"], "players": len(v["players"]), "passes": v["passes"],
                   "pass_rate": round(100 * v["passes"] / v["attempts"], 1) if v["attempts"] else 0,
                   "best_ms": min(v["times"]) if v["times"] else None,
                   "avg_ms": int(sum(v["times"]) / len(v["times"])) if v["times"] else None,
                   "flagged": v["flagged"], "abandoned": v["abandoned"]}
                  for k, v in sorted(levels.items(), key=lambda kv: order(kv[0]))]
    player_rows = sorted(({**p, "passed": sorted(p["passed"], key=order), "passed_count": len(p["passed"]),
                           "last_attempt_at": p["last_attempt_at"].isoformat() if p["last_attempt_at"] else None}
                          for p in players.values()), key=lambda r: (-r["passed_count"], -r["attempts"]))
    attempts = [{**{k: s.get(k) for k in ("session_id", "user_id", "level_key", "game_id", "status", "passed",
                                            "duration_ms", "penalty_ms")},
                 "name": users.get(s["user_id"], {}).get("name") or "Player",
                 "integrity_status": (s.get("integrity") or {}).get("status"),
                 "created_at": _aware(s["created_at"]).isoformat() if s.get("created_at") else None}
                for s in sessions[:500]]
    return {"world_id": world_id, "championship_number": championship_number, "championships": numbers,
            "totals": {"attempts": len(sessions), "players": len(players),
                       "passes": sum(1 for s in sessions if s.get("passed")),
                       "flagged": sum(r["flagged"] for r in level_rows)},
            "levels": level_rows, "users": player_rows, "attempts": attempts}


class LaunchAllInput(BaseModel):
    start_at: datetime
    preview_mode: bool = True


@admin_router.post("/launch-all")
async def launch_all_worlds(payload: LaunchAllInput, request: Request):
    admin = await require_admin(request)
    db = get_db()
    results = []
    now = datetime.now(timezone.utc)
    for world_id in WORLD_DEFINITIONS:
        config = await get_config(db, world_id)
        championship = await _create_championship(
            db, world_id, config, payload.start_at, 1, now, preview_mode=payload.preview_mode
        )
        await db.prize_world_settings.update_one(
            {"world_id": world_id},
            {"$set": {"enabled": True, "enabled_at": now, "enabled_by": admin.get("user_id"),
                      "preview_mode": payload.preview_mode, "updated_at": now}},
            upsert=True,
        )
        results.append({"world_id": world_id, "championship": championship})
    return {"launched": results, "preview_mode": payload.preview_mode}


class ResetInput(BaseModel):
    confirmation: str


@admin_router.post("/settings/{world_id}/reset")
async def reset_world(world_id: str, payload: ResetInput, request: Request):
    admin = await require_admin(request)
    world_id = _world_id(world_id)
    if payload.confirmation != f"RESET {WORLD_DEFINITIONS[world_id]['name'].upper()}":
        raise HTTPException(422, "Reset confirmation did not match")
    db = get_db()
    collection_names = (
        "prize_world_championships",
        "prize_world_sessions",
        "prize_world_scores",
        "prize_world_participations",
        "prize_world_results",
        "prize_world_monthly_results",
    )
    deleted = {}
    for collection_name in collection_names:
        result = await getattr(db, collection_name).delete_many({"world_id": world_id})
        deleted[collection_name] = result.deleted_count
    settings = default_world_config(world_id)
    settings.update({"enabled": False, "preview_mode": False,
                     "reset_at": datetime.now(timezone.utc), "reset_by": admin.get("user_id")})
    await db.prize_world_settings.replace_one({"world_id": world_id}, settings, upsert=True)
    return {"world_id": world_id, "reset": True, "deleted": deleted, "settings": settings}


async def _create_championship(db, world_id: str, config: dict, start_at: datetime, number: int,
                               now: datetime, preview_mode: bool = False):
    prize = champion_prize_for(config, number)
    commitment = prize + sum(
        sum(row.get("rank_prizes") or []) for row in config.get("levels") or []
    )
    if not preview_mode and int(config.get("prize_funding_balance") or 0) < commitment:
        raise HTTPException(409, "Insufficient prize funding for this championship")
    snapshot = apply_championship_override(config, number)
    snapshot["champion_prize"] = prize
    snapshot["preview_mode"] = preview_mode
    start_at = start_at.replace(tzinfo=timezone.utc) if start_at.tzinfo is None else start_at.astimezone(timezone.utc)
    document = {
        "world_id": world_id, "championship_id": f"{world_id}:{number}",
        "championship_number": number, "status": "active", "start_at": start_at,
        "schedule": championship_schedule(start_at, snapshot), "config_snapshot": snapshot,
        "champion_prize": prize, "preview_mode": preview_mode,
        "created_at": now, "created_by": "system",
    }
    try:
        await db.prize_world_championships.insert_one(document)
    except DuplicateKeyError:
        return await db.prize_world_championships.find_one(
            {"world_id": world_id, "championship_number": number}, {"_id": 0}
        )
    patch = {"$set": {"active_championship_number": number}}
    if not preview_mode:
        patch["$inc"] = {"prize_funding_balance": -commitment}
    await db.prize_world_settings.update_one({"world_id": world_id}, patch)
    return {k: v for k, v in document.items() if k != "_id"}


async def tick_prize_worlds(db, now: datetime | None = None) -> dict:
    now = now or datetime.now(timezone.utc)
    completed = 0
    created = 0
    for world_id in WORLD_DEFINITIONS:
        config = await get_config(db, world_id)
        if not config.get("enabled"):
            continue
        await _finalize_due_monthly_results(db, world_id, config, now)
        active = await db.prize_world_championships.find_one(
            {"world_id": world_id, "status": "active"}
        )
        if not active or now < _aware(active["schedule"]["champion"]["closes_at"]):
            continue
        claim = await db.prize_world_championships.update_one(
            {"world_id": world_id, "championship_number": active["championship_number"], "status": "active"},
            {"$set": {"status": "finalized", "finalized_at": now}},
        )
        if claim.modified_count:
            await _finalize_results(db, active, now)
            completed += 1
        current_number = int(active["championship_number"])
        if not config.get("auto_approve_next") or current_number >= int(config["maximum_championships"]):
            continue
        existing = await db.prize_world_championships.find_one(
            {"world_id": world_id, "championship_number": current_number + 1}
        )
        if existing:
            continue
        try:
            await _create_championship(
                db, world_id, config, _aware(active["schedule"]["champion"]["closes_at"]), current_number + 1, now,
                preview_mode=bool(active.get("preview_mode")),
            )
            created += 1
        except HTTPException as exc:
            if exc.status_code != 409:
                raise
    return {"completed": completed, "created": created}


async def _finalize_results(db, championship: dict, now: datetime):
    world_id = championship["world_id"]
    snapshot = championship["config_snapshot"]
    number = int(championship["championship_number"])
    for level_key, row in [
        *((f"L{item['level']}", item) for item in snapshot["levels"]),
        ("champion", snapshot["champion"]),
    ]:
        winner_count = int(row.get("winner_count") or 0)
        if not winner_count:
            continue
        rows = await db.prize_world_scores.find(
            {"world_id": world_id, "championship_number": number, "level_key": level_key},
            {"_id": 0},
        ).sort([("duration_ms", 1), ("submitted_at", 1), ("user_id", 1)]).limit(winner_count).to_list(winner_count)
        if level_key == "champion":
            prizes = rank_prizes(int(championship["champion_prize"]), snapshot["champion_rank_prizes"])
        else:
            prizes = row.get("rank_prizes") or []
        winners = [{**row, "rank": rank, "prize": float(prizes[rank - 1]) if rank <= len(prizes) else 0}
                   for rank, row in enumerate(rows, 1)]
        await db.prize_world_results.update_one(
            {"world_id": world_id, "championship_number": number, "level_key": level_key},
            {"$set": {"world_id": world_id, "championship_number": number, "level_key": level_key,
                      "winners": winners, "finalized_at": now, "config_snapshot": deepcopy(row)}},
            upsert=True,
        )


async def _finalize_due_monthly_results(db, world_id: str, config: dict, now: datetime):
    monthly = config.get("monthly_leaderboard") or {}
    if not monthly.get("enabled"):
        return
    previous = now.replace(day=1) - timedelta(days=1)
    month = previous.strftime("%Y-%m")
    key = {"world_id": world_id, "month": month}
    if await db.prize_world_monthly_results.find_one(key, {"_id": 1}):
        return
    start = previous.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    end = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    winner_count = int(monthly.get("winner_count") or 0)
    if winner_count < 1:
        return
    rows = await db.prize_world_scores.aggregate([
        {"$match": {"world_id": world_id, "submitted_at": {"$gte": start, "$lt": end}}},
        {"$group": {"_id": "$user_id", "user_name": {"$first": "$user_name"},
                    "completed_levels": {"$sum": 1}, "best_duration_ms": {"$min": "$duration_ms"},
                    "latest_at": {"$max": "$submitted_at"}}},
        {"$sort": {"completed_levels": -1, "best_duration_ms": 1, "_id": 1}},
        {"$limit": winner_count},
        {"$project": {"_id": 0, "user_id": "$_id", "user_name": 1, "completed_levels": 1,
                      "best_duration_ms": 1, "latest_at": 1}},
    ]).to_list(winner_count)
    prizes = monthly.get("rank_prizes") or rank_prizes(int(monthly.get("prize_pool") or 0), [1 / winner_count] * winner_count)
    winners = [{**row, "rank": rank, "prize": float(prizes[rank - 1]) if rank <= len(prizes) else 0}
               for rank, row in enumerate(rows, 1)]
    await db.prize_world_monthly_results.update_one(
        key,
        {"$set": {**key, "config_snapshot": deepcopy(monthly),
                  "winners": winners, "finalized_at": end}},
        upsert=True,
    )
