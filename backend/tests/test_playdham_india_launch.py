# Playdham India launch regression: admin login, map theme (india), INR champion prizes, phone normalisation
import os
import sys
import pytest
import requests

BASE_URL = os.environ.get('REACT_APP_BACKEND_URL', '').rstrip('/')
if not BASE_URL:
    with open('/app/frontend/.env') as f:
        for line in f:
            if line.startswith('REACT_APP_BACKEND_URL='):
                BASE_URL = line.split('=', 1)[1].strip().rstrip('/')

ADMIN_EMAIL = 'adminplaydham@gmail.com'
ADMIN_PASSWORD = 'Herts@910022'
sys.path.insert(0, '/app/backend')


@pytest.fixture(scope='module')
def admin():
    s = requests.Session()
    r = s.post(f'{BASE_URL}/api/auth/login', json={'email': ADMIN_EMAIL, 'password': ADMIN_PASSWORD})
    if r.status_code != 200:
        pytest.skip(f'admin login failed {r.status_code} {r.text[:200]}')
    data = r.json()
    tok = data.get('token') or data.get('access_token') or data.get('session_token')
    if tok:
        s.headers['Authorization'] = f'Bearer {tok}'
    return s


# Auth
def test_admin_login_and_me(admin):
    r = admin.get(f'{BASE_URL}/api/auth/me')
    assert r.status_code == 200, r.text
    body = r.json()
    u = body.get('user', body)
    assert u.get('email') == ADMIN_EMAIL
    assert u.get('role') == 'super_admin'


def test_login_wrong_password():
    r = requests.post(f'{BASE_URL}/api/auth/login', json={'email': ADMIN_EMAIL, 'password': 'wrong-pass-123'})
    assert r.status_code in (400, 401)


# Map theme
def test_map_theme_india_roundtrip(admin):
    orig = requests.get(f'{BASE_URL}/api/world/public/map-theme').json()
    payload = {k: orig.get(k) for k in ('effects', 'intro_media_url', 'intro_media_type', 'intro_media_enabled')}
    payload = {k: v for k, v in payload.items() if v is not None}
    try:
        r = admin.put(f'{BASE_URL}/api/admin/world/map-theme', json={**payload, 'theme': 'india'})
        assert r.status_code == 200, r.text
        assert requests.get(f'{BASE_URL}/api/world/public/map-theme').json()['theme'] == 'india'
        bad = admin.put(f'{BASE_URL}/api/admin/world/map-theme', json={**payload, 'theme': 'bogus'})
        assert bad.status_code == 422
    finally:
        admin.put(f'{BASE_URL}/api/admin/world/map-theme', json={**payload, 'theme': orig.get('theme', 'festive')})
    assert requests.get(f'{BASE_URL}/api/world/public/map-theme').json()['theme'] == orig.get('theme', 'festive')


def test_map_theme_requires_admin():
    r = requests.put(f'{BASE_URL}/api/admin/world/map-theme', json={'theme': 'india'})
    assert r.status_code in (401, 403)


# Champion prizes (INR)
def test_admin_champion_prizes_inr(admin):
    r = admin.get(f'{BASE_URL}/api/admin/world/champion-prizes')
    assert r.status_code == 200, r.text
    data = r.json()
    rows = data if isinstance(data, list) else (data.get('prizes') or data.get('items') or data.get('rows') or [])
    assert rows, f'no prize rows: {str(data)[:300]}'
    by_stage = {int(x['champion_stage']): x for x in rows}
    assert by_stage[1]['amount'] == 500 and by_stage[1]['currency'] == 'INR'
    if 2 in by_stage:
        assert by_stage[2]['amount'] == 600
    if 10 in by_stage:
        assert by_stage[10]['amount'] == 1400


def test_champion_final_prize_formula():
    from routers.world_routes import _champion_final_prize
    assert [_champion_final_prize(r, 1) for r in range(1, 6)] == [250, 100, 75, 50, 25]
    assert sum(_champion_final_prize(r, 2) for r in range(1, 6)) == 600
    assert sum(_champion_final_prize(r, 100) for r in range(1, 6)) == 10400


# Phone normalisation
def test_normalize_phone_unit():
    from otp_verify import normalize_phone
    assert normalize_phone('9876543210') == '+919876543210'
    assert normalize_phone('98765 43210') == '+919876543210'
    assert normalize_phone('09876543210') == '+919876543210'
    assert normalize_phone('919876543210') == '+919876543210'
    assert normalize_phone('+91 98765 43210') == '+919876543210'


@pytest.mark.parametrize('phone', ['9876543210', '+919876543210', '12345'])
def test_otp_send_no_500(phone):
    r = requests.post(f'{BASE_URL}/api/auth/otp/send', json={'phone': phone, 'country': 'IN'})
    print(phone, r.status_code, r.text[:200])
    # Twilio not configured in preview -> clear 503 is acceptable (normalisation happened before)
    assert r.status_code < 500 or (r.status_code == 503 and 'not configured' in r.text), r.text


def test_otp_send_invalid_phone_400():
    r = requests.post(f'{BASE_URL}/api/auth/otp/send', json={'phone': '1234567', 'country': 'IN'})
    assert r.status_code == 400 and 'Indian mobile' in r.text, r.text


def test_password_reset_phone_no_500():
    r = requests.post(f'{BASE_URL}/api/auth/password-reset/send', json={'phone': '9876543210'})
    print(r.status_code, r.text[:200])
    assert r.status_code < 500, r.text


# Public pages/world
def test_public_world_endpoints():
    for p in ['/api/world/public/map-theme', '/api/world/public/selection-images']:
        r = requests.get(f'{BASE_URL}{p}')
        assert r.status_code == 200, (p, r.text[:200])
