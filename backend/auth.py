import os
import logging
import secrets
from datetime import datetime, timedelta, timezone
from typing import Optional
import jwt
import httpx
from fastapi import Depends, HTTPException, Request, status
from passlib.context import CryptContext

logger = logging.getLogger(__name__)

JWT_ALGO = 'HS256'
JWT_EXP_DAYS = 30

_env = (os.environ.get('ENVIRONMENT') or os.environ.get('APP_ENV') or '').lower()
_stripe_mode = (os.environ.get('STRIPE_MODE') or '').lower()
_is_production = _env in ('prod', 'production', 'live') or _stripe_mode == 'live'
JWT_SECRET = os.environ.get('JWT_SECRET', '').strip()
if not JWT_SECRET:
    if _is_production:
        raise RuntimeError('JWT_SECRET must be configured in production')
    JWT_SECRET = secrets.token_urlsafe(48)
    logger.warning('JWT_SECRET is unset; using a transient development secret. Configure JWT_SECRET for persistent sessions.')

pwd_context = CryptContext(schemes=['bcrypt'], deprecated='auto')


def hash_password(pw: str) -> str:
    return pwd_context.hash(pw)


def verify_password(pw: str, hashed: str) -> bool:
    try:
        return pwd_context.verify(pw, hashed)
    except Exception:
        return False


def create_jwt(user_id: str) -> str:
    payload = {
        'sub': user_id,
        'iat': datetime.now(timezone.utc),
        'exp': datetime.now(timezone.utc) + timedelta(days=JWT_EXP_DAYS),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_jwt(token: str) -> Optional[str]:
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])
        return payload.get('sub')
    except Exception:
        return None


async def exchange_emergent_session(session_id: str) -> Optional[dict]:
    """Call Emergent Auth /session-data endpoint with X-Session-ID header."""
    url = 'https://demobackend.emergentagent.com/auth/v1/env/oauth/session-data'
    async with httpx.AsyncClient(timeout=15) as client:
        try:
            r = await client.get(url, headers={'X-Session-ID': session_id})
            if r.status_code == 200:
                return r.json()
            return None
        except Exception:
            return None


def _request_token(request: Request) -> Optional[str]:
    auth = request.headers.get('Authorization') or ''
    if auth.lower().startswith('bearer '):
        return auth.split(' ', 1)[1].strip() or None
    return request.cookies.get('__session') or None


async def user_from_token(token: Optional[str], db=None) -> Optional[dict]:
    """Verify a Clerk session token and return the app user (created on first sign-in)."""
    if not token or not os.environ.get('CLERK_SECRET_KEY'):
        return None
    from clerk_auth import verify_session_token
    from server import db_ref
    from routers.auth_routes import provision_clerk_user
    _db = db or db_ref()
    try:
        claims = verify_session_token(token)
    except HTTPException:
        return None
    clerk_id = claims['sub']
    user = await _db.users.find_one({'clerk_user_id': clerk_id}, {'_id': 0, 'password_hash': 0})
    return user or await provision_clerk_user(_db, clerk_id)


async def get_current_user(request: Request, db=None):
    """Resolve the signed-in Playdham user from the Clerk session token, or raise 401."""
    user = await user_from_token(_request_token(request), db)
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Not authenticated')
    return user


_STAFF_ROLES = ('admin', 'super_admin', 'operator', 'support')
# Accounts created before this instant are "legacy": never blocked unless
# PHONE_GATE_ENFORCE_LEGACY=true is set after the impact report is approved.
PHONE_GATE_NEW_USER_FROM = os.environ.get('PHONE_GATE_NEW_USER_FROM', '2026-10-16T00:00:00+00:00')


def _as_utc(value) -> Optional[datetime]:
    if isinstance(value, str):
        try:
            value = datetime.fromisoformat(value.replace('Z', '+00:00'))
        except ValueError:
            return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    return None


def email_is_verified(user: dict) -> bool:
    """Email is verified by an email code, or because the user signed in with Google for that address."""
    return (user.get('email_verified') is True or _as_utc(user.get('email_verified_at')) is not None
            or user.get('method') in ('google', 'clerk') or 'google' in (user.get('login_methods') or []))


def phone_is_verified(user: dict) -> bool:
    return user.get('phone_verified') is True or _as_utc(user.get('phone_verified_at')) is not None


def phone_gate_blocks(user: dict) -> bool:
    """True when this user must verify a mobile number before gameplay/payments."""
    if phone_is_verified(user) or user.get('role') in _STAFF_ROLES:
        return False
    # Accounts created under an email-only country rule never need a phone OTP.
    if user.get('phone_otp_required') is False:
        return False
    # Google accounts must always verify; legacy email accounts stay exempt unless enforced.
    if user.get('method') in ('google', 'clerk'):
        return True
    if (os.environ.get('PHONE_GATE_ENFORCE_LEGACY') or '').lower() == 'true':
        return True
    created = _as_utc(user.get('created_at'))
    cutoff = _as_utc(PHONE_GATE_NEW_USER_FROM)
    return bool(created and cutoff and created >= cutoff)


async def require_verified_user(request: Request, db=None):
    """get_current_user + mobile OTP verification (server-side enforcement)."""
    user = await get_current_user(request, db)
    if user.get('gameplay_quarantined'):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                'code': 'GAMEPLAY_RESTRICTED',
                'message': 'Gameplay is unavailable while this account is under review.',
            },
        )
    if phone_gate_blocks(user):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                'code': 'PHONE_VERIFICATION_REQUIRED',
                'message': 'Please verify your mobile number with an OTP to continue.',
            },
        )
    return user


async def require_admin(request: Request):
    user = await get_current_user(request)
    if user.get('role') not in ('admin', 'super_admin', 'operator', 'support'):
        raise HTTPException(status_code=403, detail='Admin only')
    return user


async def require_super_admin(request: Request):
    user = await require_admin(request)
    if user.get('role') != 'super_admin':
        raise HTTPException(status_code=403, detail='Super Admin only')
    return user
