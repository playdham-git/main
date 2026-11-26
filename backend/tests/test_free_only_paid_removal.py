# Playdham free-only round: paid features removed (404s), unlimited Free World retries, ₹ referral, IST schedule
import os
import sys
from datetime import datetime, timezone

import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
ADMIN = {"email": "adminplaydham@gmail.com", "password": "Herts@910022"}


@pytest.fixture(scope="module")
def token():
    r = requests.post(f"{BASE_URL}/api/auth/login", json=ADMIN, timeout=30)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code} {r.text[:200]}")
    return r.json()["token"]


@pytest.fixture(scope="module")
def auth(token):
    return {"Authorization": f"Bearer {token}"}


# Removed paid endpoints must 404
REMOVED = [
    ("get", "/api/contests"), ("get", "/api/contests/x"),
    ("get", "/api/orders/my"), ("post", "/api/orders/create"),
    ("get", "/api/payments/status/x"), ("post", "/api/payments/checkout"),
    ("get", "/api/admin/draw-studio/plans"), ("get", "/api/promotion/config"),
    ("get", "/api/promotion/status"), ("get", "/api/offers/active"),
    ("get", "/api/admin/bonus-grants"),
]


@pytest.mark.parametrize("method,path", REMOVED)
def test_removed_endpoints_404(method, path, auth):
    r = getattr(requests, method)(f"{BASE_URL}{path}", headers=auth, json={} if method == "post" else None, timeout=30)
    assert r.status_code == 404, f"{path} -> {r.status_code} {r.text[:200]}"


# Free World: unlimited attempts, no token retry
def test_world_state_unlimited(auth):
    r = requests.get(f"{BASE_URL}/api/world/state", headers=auth, timeout=60)
    assert r.status_code == 200, r.text[:300]
    data = r.json()
    levels = data.get("levels") or []
    assert levels, f"no levels in state: keys={list(data.keys())}"
    bad = []
    for lv in levels:
        if lv.get("token_retry_enabled") not in (False, None) or lv.get("unlimited_free_attempts") is not True:
            bad.append((lv.get("level") or lv.get("level_number"), lv.get("token_retry_enabled"), lv.get("unlimited_free_attempts")))
    assert not bad, f"levels w/o unlimited attempts: {bad[:5]}"


# Referral offer text is cash ₹10, no tokens
def test_referral_text(auth):
    r = requests.get(f"{BASE_URL}/api/referrals/me", headers=auth, timeout=30)
    assert r.status_code == 200, r.text[:300]
    offer = r.json().get("offer") or {}
    text = (offer.get("referral") or {}).get("text") or ""
    assert "You earn ₹10 in cash winnings when your friend signs up with your code" in text, text
    assert "token" not in text.lower()


# Cash out config reachable
def test_cashout_config(auth):
    r = requests.get(f"{BASE_URL}/api/cashout/config", headers=auth, timeout=30)
    assert r.status_code == 200, r.text[:300]


# IST midnight schedule
def test_ist_championship_window():
    sys.path.insert(0, "/app/backend")
    from services.world_championship_schedule import championship_window
    w = championship_window(datetime(2026, 9, 14, 18, 30, tzinfo=timezone.utc), 1)
    start = w["start_at"]
    if isinstance(start, str):
        start = datetime.fromisoformat(start.replace("Z", "+00:00"))
    assert start.astimezone(timezone.utc) == datetime(2026, 9, 14, 18, 30, tzinfo=timezone.utc), w
