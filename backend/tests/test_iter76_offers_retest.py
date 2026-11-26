# Iter76: retest of iter75 fixes - offers endpoint restored, admin referral config, postal endpoint removed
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


# Public offers endpoint
def test_offers_active():
    r = requests.get(f"{BASE_URL}/api/offers/active", timeout=30)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    print(d)
    assert d.get("referral", {}).get("enabled") is True
    assert isinstance(d["referral"].get("referrer_reward_tokens"), (int, float))


# Admin offers config get
def test_admin_offers_config_get(auth):
    r = requests.get(f"{BASE_URL}/api/admin/offers/config", headers=auth, timeout=30)
    assert r.status_code == 200, r.text[:300]
    d = r.json()
    assert "settings" in d and "_id" not in d["settings"]
    print({k: v for k, v in d["settings"].items() if "referr" in k})


# Unauth admin config
def test_admin_offers_config_unauth():
    r = requests.get(f"{BASE_URL}/api/admin/offers/config", timeout=30)
    assert r.status_code in (401, 403)


# Admin change amount -> public reflects -> restore
def test_admin_offer_update_roundtrip(auth):
    cur = requests.get(f"{BASE_URL}/api/admin/offers/config", headers=auth, timeout=30).json()["settings"]
    original = cur.get("referral_reward_tokens")
    try:
        r = requests.put(f"{BASE_URL}/api/admin/offers/config", headers=auth,
                         json={**cur, "referral_reward_tokens": 15}, timeout=30)
        assert r.status_code == 200, r.text[:300]
        pub = requests.get(f"{BASE_URL}/api/offers/active", timeout=30).json()
        assert pub["referral"]["referrer_reward_tokens"] == 15
    finally:
        cur2 = requests.get(f"{BASE_URL}/api/admin/offers/config", headers=auth, timeout=30).json()["settings"]
        requests.put(f"{BASE_URL}/api/admin/offers/config", headers=auth,
                     json={**cur2, "referral_reward_tokens": original if original is not None else 10}, timeout=30)
    pub = requests.get(f"{BASE_URL}/api/offers/active", timeout=30).json()
    assert pub["referral"]["referrer_reward_tokens"] == (original if original is not None else 10)


# Postal entries removed
def test_postal_removed(auth):
    r = requests.get(f"{BASE_URL}/api/admin/postal-entries", headers=auth, timeout=30)
    assert r.status_code == 404


# Kept endpoints regression
@pytest.mark.parametrize("path", ["/api/", "/api/world/state", "/api/referrals/me", "/api/auth/me"])
def test_kept(path, auth):
    r = requests.get(f"{BASE_URL}{path}", headers=auth, timeout=60)
    assert r.status_code == 200, f"{path}->{r.status_code}"
