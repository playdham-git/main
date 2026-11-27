"""Pro games catalog + free practice (separate from official Prize World scores)."""
import secrets
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from deps import get_db
from services import pro_games

router = APIRouter(prefix="/api/pro-games", tags=["pro-games"])


@router.get("/catalog")
async def pro_catalog():
    return pro_games.catalog()


class PracticeStart(BaseModel):
    game_id: str
    config: dict = Field(default_factory=dict)


class PracticeCheck(BaseModel):
    token: str = Field(..., min_length=10, max_length=80)
    taps: list[int] = Field(default_factory=list)
    duration_ms: int = Field(0, ge=0)


@router.post("/practice")
async def practice_start(payload: PracticeStart, request: Request):
    if payload.game_id not in pro_games.GAMES:
        raise HTTPException(404, "Unknown Pro game")
    try:
        cfg, public, secret = pro_games.generate(payload.game_id, payload.config)  # fresh random seed, never an official one
    except ValueError as exc:
        raise HTTPException(422, str(exc)) from exc
    token = f"PP-{secrets.token_hex(16)}"
    await get_db().pro_practice_sessions.insert_one({
        "token": token, "game_id": payload.game_id, "config": cfg, "public": public, "secret": secret,
        "created_at": datetime.now(timezone.utc),
    })
    return {"token": token, "puzzle": public, "config": cfg}


@router.post("/practice/check")
async def practice_check(payload: PracticeCheck):
    db = get_db()
    row = await db.pro_practice_sessions.find_one_and_update(
        {"token": payload.token, "used_at": {"$exists": False}}, {"$set": {"used_at": datetime.now(timezone.utc)}})
    if not row:
        raise HTTPException(404, "Practice session not found")
    ok, penalty, detail = pro_games.validate(row["game_id"], row["config"], row["public"], row["secret"], payload.taps)
    return {"solved": ok, "penalty_ms": penalty, "detail": detail, "score_ms": payload.duration_ms + penalty, "practice": True}
