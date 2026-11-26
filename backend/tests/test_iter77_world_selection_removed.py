# Iteration 77: World selection removal + offers/referral regression
import os
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL').rstrip('/')
ADMIN = {"email": "adminplaydham@gmail.com", "password": "Herts@910022"}


@pytest.fixture(scope="module")
def admin():
    s = requests.Session()
    r = s.post(f"{BASE_URL}/api/auth/login", json=ADMIN, timeout=20)
    if r.status_code != 200:
        pytest.skip(f"login failed {r.status_code}")
    tok = r.json().get("token") or r.json().get("access_token")
    if tok:
        s.headers["Authorization"] = f"Bearer {tok}"
    return s


def test_root_ok():
    assert requests.get(f"{BASE_URL}/api/", timeout=15).status_code == 200


def test_public_selection_images_gone():
    assert requests.get(f"{BASE_URL}/api/world/public/selection-images", timeout=15).status_code == 404


def test_admin_selection_images_put_gone(admin):
    r = admin.put(f"{BASE_URL}/api/admin/world/selection-images", json={}, timeout=15)
    assert r.status_code in (404, 405), r.status_code


def test_upload_selection_image_gone(admin):
    r = admin.post(f"{BASE_URL}/api/uploads/world-selection-image", files={"file": ("a.png", b"x", "image/png")}, timeout=15)
    assert r.status_code in (404, 405), r.status_code


def test_offers_active():
    r = requests.get(f"{BASE_URL}/api/offers/active", timeout=15)
    assert r.status_code == 200
    d = r.json()
    print(d)
    assert d["signup"]["enabled"] is False
    txt = str(d.get("referral", {})).lower()
    assert "₹" in str(d.get("referral")) and "token" not in txt
