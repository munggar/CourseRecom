from datetime import datetime, timezone
from zoneinfo import ZoneInfo


UTC = timezone.utc
WIB = ZoneInfo('Asia/Jakarta')


def utc_now(tz: timezone | ZoneInfo = UTC) -> datetime:
    if tz is UTC:
        return datetime.now(UTC)
    return datetime.now(UTC).astimezone(tz)


def utc_now_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def utc_isoformat(value: datetime | None) -> str | None:
    """Serialize stored naive-UTC or aware timestamps as explicit UTC ISO 8601."""
    if value is None:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    else:
        value = value.astimezone(UTC)
    return value.isoformat()
