# Prize World GC settings / launch / schedule / analytics / player session regression (iteration 81)
# Non-destructive: only reads state, plus calls that are expected to be rejected; sessions started on Ultra L1 are left as "playing".
import os
import pytest
import requests

BASE_URL = ""
if not BASE_URL:
    BASE_URL = open("/app/frontend/.env").read().split("REACT_APP_BACKEND_URL=")[1].split()[0].rstrip("/")


def _login(email, password):
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": email, "password": password})
    if r.status_code != 200:
        pytest.skip(f"login failed for {email}")
    s.headers["Authorization"] = "Bearer " + r.json()["token"]
    return s


@pytest.fixture(scope="module")
def admin():
    return _login("adminplaydham@gmail.com", "Herts@910022")


@pytest.fixture(scope="module")
def player():
    return _login("pwtester@playdham.com", "Tester@12345")


@pytest.fixture(scope="module")
def worlds(admin):
    r = admin.get(f"{BASE_URL}/api/admin/prize-worlds/settings")
    assert r.status_code == 200
    return {w["world_id"]: w for w in r.json()["worlds"]}


# Admin settings listing
def test_settings_has_three_prize_worlds_with_launch(worlds):
    assert set(worlds) == {"mega", "ultra", "legends"}
    for w in worlds.values():
        assert "launch" in w and "state" in w["launch"]
        assert "_id" not in w


def test_ultra_is_live_and_legends_scheduled(worlds):
    assert worlds["ultra"]["launch"]["state"] == "live"
    assert worlds["legends"]["launch"]["state"] in ("scheduled", "live")


# Launch / reschedule guards
def test_relaunch_already_launched_world_409(admin):
    r = admin.post(f"{BASE_URL}/api/admin/prize-worlds/settings/ultra/launch", json={"start_at": "2027-01-01T00:00:00+05:30"})
    assert r.status_code == 409


def test_reschedule_started_championship_409(admin):
    r = admin.post(f"{BASE_URL}/api/admin/prize-worlds/settings/ultra/reschedule", json={"start_at": "2027-01-01T00:00:00+05:30"})
    assert r.status_code == 409


def test_reschedule_into_past_422(admin, worlds):
    if worlds["legends"]["launch"]["state"] != "scheduled":
        pytest.skip("legends not scheduled")
    r = admin.post(f"{BASE_URL}/api/admin/prize-worlds/settings/legends/reschedule", json={"start_at": "2020-01-01T00:00:00+05:30"})
    assert r.status_code == 422


# Funding should be committed when an official championship is created
def test_scheduled_launch_deducts_prize_funding(worlds):
    legends = worlds["legends"]
    if legends["launch"]["state"] != "scheduled":
        pytest.skip("legends not scheduled")
    # Tester set funding to 50000 in the UI, then scheduled. C1 commitment = champion prize 1000 + level prizes 0.
    assert legends["prize_funding_balance"] == 49000, (
        f"funding balance not decremented: {legends['prize_funding_balance']} (launch_world $set overwrites the $inc)")


# Player state: IST midnight unlocks, scheduled world locked
def test_ultra_state_level2_time_locked_until_ist_midnight(player):
    r = player.get(f"{BASE_URL}/api/prize-worlds/ultra/state")
    assert r.status_code == 200
    levels = r.json()["levels"]
    assert levels[0]["available"] is True
    assert levels[1]["lock_reason"] == "time"
    assert levels[1]["opens_at"].startswith(levels[1]["opens_at"][:10]) and "T18:30:00" in levels[1]["opens_at"]


def test_legends_scheduled_levels_all_time_locked(player, worlds):
    if worlds["legends"]["launch"]["state"] != "scheduled":
        pytest.skip("legends not scheduled")
    r = player.get(f"{BASE_URL}/api/prize-worlds/legends/state")
    assert r.status_code == 200
    assert all(l["lock_reason"] == "time" and not l["available"] for l in r.json()["levels"])


def test_legends_session_start_before_launch_rejected(player, worlds):
    if worlds["legends"]["launch"]["state"] != "scheduled":
        pytest.skip("legends not scheduled")
    r = player.post(f"{BASE_URL}/api/prize-worlds/legends/session/start", json={"championship_number": 1, "level": 1})
    assert r.status_code in (409, 423)


# Frontend sends numeric level -> must be accepted (was 422 before fix)
def test_session_start_accepts_numeric_level(player):
    r = player.post(f"{BASE_URL}/api/prize-worlds/ultra/session/start", json={"championship_number": 1, "level": 1})
    assert r.status_code == 200, r.text
    data = r.json()
    assert data["level"] == "L1" and data["game_id"] == "pro_number_sequence"


def test_session_start_locked_level2_rejected(player):
    r = player.post(f"{BASE_URL}/api/prize-worlds/ultra/session/start", json={"championship_number": 1, "level": "L2"})
    assert r.status_code in (409, 423)


# Attempt summary should report the best verified time once a pass exists
def test_attempt_summary_best_time(player):
    r = player.get(f"{BASE_URL}/api/prize-worlds/ultra/attempts/1")
    assert r.status_code == 200
    assert r.json()["best_verified_time_ms"] is not None, "best_verified_time_ms is hard-coded to None"


# Analytics
def test_ultra_analytics(admin):
    r = admin.get(f"{BASE_URL}/api/admin/prize-worlds/ultra/analytics", params={"championship_number": 1})
    assert r.status_code == 200
    d = r.json()
    assert d["championship_number"] == 1
    assert d["totals"]["passes"] >= 1 and d["totals"]["attempts"] >= d["totals"]["passes"]
    assert any(u["email"] == "pwtester@playdham.com" for u in d["users"])
    assert d["levels"][0]["level_key"] == "L1"


def test_analytics_requires_admin(player):
    r = player.get(f"{BASE_URL}/api/admin/prize-worlds/ultra/analytics")
    assert r.status_code in (401, 403)
