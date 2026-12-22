from collections import defaultdict, deque
from threading import Lock
from time import monotonic

from fastapi import HTTPException, Request, status

from app.config import settings


_attempts: dict[str, deque[float]] = defaultdict(deque)
_blocked_until: dict[str, float] = {}
_lock = Lock()


def _keys(request: Request, identity: str) -> tuple[str, str]:
    ip = request.client.host if request.client else 'unknown'
    normalized = identity.strip().casefold()[:120] or 'unknown'
    # Use the matched route template, never the caller-supplied URL or NIM.
    # An Admin reset should not consume a student's login attempts on a shared IP.
    route = getattr(request, 'scope', {}).get('route')
    operation = getattr(route, 'path', 'login')
    return f'{operation}:ip:{ip}', f'{operation}:identity:{ip}:{normalized}'


def check_login_attempt(request: Request, identity: str) -> None:
    now = monotonic()
    with _lock:
        keys = _keys(request, identity)
        retry_after = max((_blocked_until.get(key, 0) - now for key in keys), default=0)
        if retry_after > 0:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail='Terlalu banyak percobaan. Silakan coba lagi setelah masa tunggu.',
                headers={'Retry-After': str(max(1, int(retry_after)))},
            )


def record_login_failure(request: Request, identity: str) -> None:
    _record_attempt(request, identity)


def record_sensitive_operation(request: Request, identity: str) -> None:
    """Apply the configured cooldown to authenticated operations on this route."""
    _record_attempt(request, identity)


def _record_attempt(request: Request, identity: str) -> None:
    now = monotonic()
    with _lock:
        keys = _keys(request, identity)
        limit = settings.login_rate_limit_attempts
        window = settings.login_rate_limit_window_seconds
        cooldown = settings.login_rate_limit_cooldown_seconds
        for key in keys:
            attempts = _attempts[key]
            while attempts and now - attempts[0] >= window:
                attempts.popleft()
            attempts.append(now)
            if len(attempts) >= limit:
                _blocked_until[key] = now + cooldown
        if len(_attempts) > 20_000:
            expired = [
                key for key, attempts in _attempts.items()
                if not attempts or now - attempts[-1] >= window
            ]
            for key in expired:
                _attempts.pop(key, None)
                _blocked_until.pop(key, None)


def clear_login_failures(request: Request, identity: str) -> None:
    with _lock:
        identity_key = _keys(request, identity)[1]
        _attempts.pop(identity_key, None)
        _blocked_until.pop(identity_key, None)


def reset_login_rate_limit_state() -> None:
    """Test helper; production callers must not expose this operation."""
    with _lock:
        _attempts.clear()
        _blocked_until.clear()
