# Iteration 78: Clerk (Emergent-managed) auth switch - live public URL checks
import os, re, json, uuid, subprocess, urllib.request
import pytest
import requests
from dotenv import dotenv_values

BASE_URL = dotenv_values('/app/frontend/.env')['REACT_APP_BACKEND_URL'].rstrip('/')
BENV = dotenv_values('/app/backend/.env')
SK = BENV['CLERK_SECRET_KEY']
PLAYER = 'player1+clerk_test@example.com'


def clerk_token(email):
    out = subprocess.run(['python3', '/app/backend/tests/clerk_token.py', email], capture_output=True, text=True, timeout=60)
    assert out.returncode == 0, out.stderr[-400:]
    return out.stdout.strip()


def clerk_bapi(path, method='GET'):
    req = urllib.request.Request('https://api.clerk.com/v1' + path, method=method,
                                 headers={'Authorization': 'Bearer ' + SK, 'User-Agent': 'emergent-test'})
    return json.load(urllib.request.urlopen(req))


@pytest.fixture(scope='module')
def player_headers():
    return {'Authorization': f'Bearer {clerk_token(PLAYER)}'}


# Clerk config
def test_clerk_config_enabled():
    r = requests.get(f'{BASE_URL}/api/clerk/config', timeout=20)
    assert r.status_code == 200
    d = r.json()
    assert d['enabled'] is True
    assert d['publishable_key'].startswith('pk_')


# /auth/me
def test_auth_me_no_token_401():
    r = requests.get(f'{BASE_URL}/api/auth/me', timeout=20)
    assert r.status_code == 401


def test_auth_me_bad_token_401():
    r = requests.get(f'{BASE_URL}/api/auth/me', headers={'Authorization': 'Bearer abc.def.ghi'}, timeout=20)
    assert r.status_code == 401


def test_auth_me_with_clerk_token(player_headers):
    r = requests.get(f'{BASE_URL}/api/auth/me', headers=player_headers, timeout=30)
    assert r.status_code == 200, r.text
    d = r.json()
    u = d.get('user', d)
    print(json.dumps({k: u.get(k) for k in ('email', 'method', 'role', 'email_verified', 'phone_verification_required', 'public_id')}))
    assert u['email'] == PLAYER
    assert u['method'] == 'clerk'
    assert u['role'] == 'user'
    assert u['email_verified'] is True
    assert u['phone_verification_required'] is True
    assert re.match(r'^PL\d+$', u.get('public_id') or '')
    assert 'password_hash' not in u and '_id' not in u


# Auto-provision brand new user
def test_new_user_auto_provisioned():
    email = f'test_iter78_{uuid.uuid4().hex[:8]}+clerk_test@example.com'
    tok = clerk_token(email)
    try:
        r = requests.get(f'{BASE_URL}/api/auth/me', headers={'Authorization': f'Bearer {tok}'}, timeout=30)
        assert r.status_code == 200, r.text
        u = r.json().get('user', r.json())
        assert u['email'] == email
        assert re.match(r'^PL\d+$', u.get('public_id') or ''), u.get('public_id')
        assert u['role'] == 'user'
        # second call returns same user (idempotent)
        r2 = requests.get(f'{BASE_URL}/api/auth/me', headers={'Authorization': f'Bearer {tok}'}, timeout=30)
        assert r2.json().get('user', r2.json())['public_id'] == u['public_id']
        with open('/tmp/iter78_new_user.json', 'w') as f:
            json.dump({'email': email, 'user_id': u.get('user_id'), 'public_id': u['public_id']}, f)
    finally:
        try:
            found = clerk_bapi(f'/users?email_address={urllib.parse.quote(email)}')
            for cu in found:
                clerk_bapi(f"/users/{cu['id']}", method='DELETE')
        except Exception as e:
            print('clerk cleanup failed', e)


# Retired legacy endpoints
@pytest.mark.parametrize('path', ['/api/auth/login', '/api/auth/register', '/api/auth/session',
                                  '/api/auth/bootstrap-admin', '/api/auth/password-reset/send',
                                  '/api/auth/otp/login-verify'])
def test_retired_endpoints(path):
    r = requests.post(f'{BASE_URL}{path}', json={'email': 'x@example.com', 'password': 'x'}, timeout=20)
    assert r.status_code in (404, 405), f'{path} -> {r.status_code} {r.text[:200]}'


# Protected endpoints
def test_wallet_me(player_headers):
    r = requests.get(f'{BASE_URL}/api/wallet/me', headers=player_headers, timeout=30)
    assert r.status_code == 200, r.text
    print(r.text[:300])


def test_winnings_wallet(player_headers):
    r = requests.get(f'{BASE_URL}/api/winnings/wallet', headers=player_headers, timeout=30)
    assert r.status_code == 200, r.text


def test_notifications(player_headers):
    r = requests.get(f'{BASE_URL}/api/users/notifications', headers=player_headers, timeout=30)
    assert r.status_code == 200, r.text


def test_wallet_me_no_token_401():
    r = requests.get(f'{BASE_URL}/api/wallet/me', timeout=20)
    assert r.status_code == 401


@pytest.mark.parametrize('path', ['/api/admin/dashboard/user-stats', '/api/admin/leaderboards/contests'])
def test_admin_forbidden_for_player(player_headers, path):
    r = requests.get(f'{BASE_URL}{path}', headers=player_headers, timeout=30)
    assert r.status_code == 403, f'{path} -> {r.status_code} {r.text[:200]}'


# Phone gate
def test_gameplay_phone_gate(player_headers):
    r = requests.post(f'{BASE_URL}/api/world/contest/enter', headers=player_headers, json={}, timeout=30)
    assert r.status_code == 403, r.text
    assert r.json()['detail']['code'] == 'PHONE_VERIFICATION_REQUIRED'


def test_game_session_start_phone_gate(player_headers):
    r = requests.post(f'{BASE_URL}/api/games/session/start', headers=player_headers, json={'ticket_id': 'x'}, timeout=30)
    assert r.status_code == 403, r.text
    assert r.json()['detail']['code'] == 'PHONE_VERIFICATION_REQUIRED'


def test_otp_send_503(player_headers):
    r = requests.post(f'{BASE_URL}/api/auth/otp/send', headers=player_headers,
                      json={'phone': '+919999900001', 'country': 'IN'}, timeout=30)
    print(r.status_code, r.text[:300])
    assert r.status_code == 503
    assert 'Mobile verification is not available yet' in r.text
