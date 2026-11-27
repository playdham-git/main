# Prize Worlds API regression: mini removed, mega/ultra/legends prize/level definitions
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
EXPECTED = {
    "mega": (30, 10_000, 0),
    "ultra": (10, 500, 500),
    "legends": (15, 1_000, 1_000),
}


@pytest.fixture(scope="module")
def admin_session():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json={"email": "adminplaydham@gmail.com", "password": "Herts@910022"})
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


# Public list returns only 3 worlds
def test_list_only_three_worlds():
    r = requests.get(f"{BASE_URL}/api/prize-worlds")
    assert r.status_code == 200
    worlds = r.json()["worlds"]
    assert [w["world_id"] for w in worlds] == ["mega", "ultra", "legends"]
    for w in worlds:
        lv, prize, inc = EXPECTED[w["world_id"]]
        assert w["normal_level_count"] == lv
        assert w["starting_champion_prize"] == prize
        assert w["champion_prize_increment"] == inc
        assert "Free" not in w["name"]


def test_mini_world_404():
    r = requests.get(f"{BASE_URL}/api/prize-worlds/mini")
    assert r.status_code == 404


@pytest.mark.parametrize("wid", list(EXPECTED))
def test_world_detail(wid):
    r = requests.get(f"{BASE_URL}/api/prize-worlds/{wid}")
    assert r.status_code == 200
    d = r.json()
    assert d["world_id"] == wid
    assert len(d["config"]["levels"]) == EXPECTED[wid][0]
    assert "prize_funding_balance" not in d["config"]


# Logged-in state: level 1 available, champion prize consistent with formula
@pytest.mark.parametrize("wid", list(EXPECTED))
def test_world_state_admin(admin_session, wid):
    r = admin_session.get(f"{BASE_URL}/api/prize-worlds/{wid}/state")
    assert r.status_code == 200, r.text
    d = r.json()
    lv, prize, inc = EXPECTED[wid]
    assert d["normal_level_count"] == lv
    assert len(d["levels"]) == lv
    assert d["starting_champion_prize"] == prize
    assert d["champion_prize_increment"] == inc
    n = d["progress"]["champion_stage"]
    assert d["champion"]["prize"] == prize + (n - 1) * inc
    print(wid, "stage", n, "current", d["progress"]["current_level"], "L1 available", d["levels"][0]["available"])


def test_mini_state_404(admin_session):
    r = admin_session.get(f"{BASE_URL}/api/prize-worlds/mini/state")
    assert r.status_code == 404
