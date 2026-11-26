"""
Production-panel and player-notification endpoints.

- /api/production/upcoming-draws   – staff view of contests ending soon / drawn
- /api/production/draw/{id}        – alias for admin draw, accepts operator role
- /api/users/notifications         – player: list own notifications
- /api/users/notifications/mark-read – player: mark all read
"""
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timedelta, timezone

from auth import get_current_user

notif_router = APIRouter(prefix='/api/users/notifications', tags=['notifications'])
_SUPPORT_REPLY_TITLE = 'Playdham Customer Support replied to your ticket'


def _public_notification(notification):
    data = notification.get('data') if isinstance(notification.get('data'), dict) else {}
    body = (
        notification.get('body')
        or notification.get('message')
        or notification.get('content')
        or notification.get('description')
        or data.get('body')
        or data.get('message')
        or notification.get('title')
        or 'Open this notification for details.'
    )
    result = {**notification, 'body': str(body)}
    if (notification.get('kind') or notification.get('type')) == 'support_reply':
        result['title'] = _SUPPORT_REPLY_TITLE
    return result


@notif_router.get('')
async def my_notifications(request: Request, only_unread: bool = False):
    user = await get_current_user(request)
    from deps import get_db
    db = get_db()
    q = {'user_id': user['user_id']}
    if only_unread:
        q['read'] = False
    docs = await db.notifications.find(q, {'_id': 0}).sort('created_at', -1).limit(50).to_list(50)
    unread = await db.notifications.count_documents({'user_id': user['user_id'], 'read': False})
    return {'notifications': [_public_notification(doc) for doc in docs], 'unread': unread}


@notif_router.post('/mark-read')
async def mark_read(request: Request):
    user = await get_current_user(request)
    from deps import get_db
    db = get_db()
    r = await db.notifications.update_many(
        {'user_id': user['user_id'], 'read': False},
        {'$set': {'read': True}},
    )
    return {'ok': True, 'updated': r.modified_count}


@notif_router.post('/{notification_id}/read')
async def mark_one_read(notification_id: str, request: Request):
    """Mark a single notification as read (used by the in-world popup)."""
    user = await get_current_user(request)
    from deps import get_db
    db = get_db()
    r = await db.notifications.update_one(
        {'user_id': user['user_id'], 'notification_id': notification_id},
        {'$set': {'read': True}},
    )
    return {'ok': True, 'updated': r.modified_count}


@notif_router.post('/{notification_id}/unread')
async def mark_one_unread(notification_id: str, request: Request):
    """Restore unread state for a notification previously read by the user."""
    user = await get_current_user(request)
    from deps import get_db
    db = get_db()
    r = await db.notifications.update_one(
        {'user_id': user['user_id'], 'notification_id': notification_id},
        {'$set': {'read': False}},
    )
    return {'ok': True, 'updated': r.modified_count}
