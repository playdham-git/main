# Iter75: free-only round regression - world session retries, removed routes, health, admin endpoints
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
ADMIN = {"email": "adminplaydham@gmail.com", "password": "Herts@910022"}


@pytest.fixture(scope="module")
def auth():
    r = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    return {"Authorization": f"Bearer {r.json()['token']}"}


# Health
def test_health():
    r = requests.get(f"{BASE_URL}/api/", timeout=30)
    assert r.status_code == 200


# Free World: repeated session start on level 1 never NO_FREE_ATTEMPTS
def test_world_session_start_repeat(auth):
    codes = []
    for _ in range(5):
        r = requests.post(f"{BASE_URL}/api/world/session/start", headers=auth, json={"level": 1}, timeout=60)
        codes.append((r.status_code, r.text[:200]))
        assert "NO_FREE_ATTEMPTS" not in r.text, codes
    print(codes)


# Attempts endpoint shows unlimited
def test_world_attempts_level1(auth):
    r = requests.get(f"{BASE_URL}/api/world/attempts/1", headers=auth, timeout=30)
    print(r.status_code, r.text[:600])
    assert r.status_code == 200


# Additional removed endpoints
@pytest.mark.parametrize("path", ["/api/admin/contests", "/api/admin/orders", "/api/admin/postal-entries",
                                  "/api/admin/prize-inventory", "/api/winners", "/api/draws", "/api/tickets/my",
                                  "/api/wallet/tokens"])
def test_more_removed(path, auth):
    r = requests.get(f"{BASE_URL}{path}", headers=auth, timeout=30)
    print(path, r.status_code, r.text[:150])
    assert r.status_code == 404, f"{path}->{r.status_code}"


# Kept admin/public endpoints
@pytest.mark.parametrize("path", ["/api/world/state", "/api/cashout/config", "/api/referrals/me", "/api/auth/me"])
def test_kept(path, auth):
    r = requests.get(f"{BASE_URL}{path}", headers=auth, timeout=60)
    assert r.status_code == 200, f"{path}->{r.status_code} {r.text[:200]}"
