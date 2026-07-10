"""Live per-room booking statistics.

Confirmed-booking counts and revenue are tracked incrementally so the stats
endpoint can serve them without re-aggregating the whole booking table.
On startup the counters are rebuilt from the database so they survive restarts.
"""
import threading

from sqlalchemy.orm import Session

from ..models import Booking

_stats: dict[int, dict] = {}
_lock = threading.Lock()


def init_from_db(db: Session) -> None:
    """Rebuild in-memory counters from the bookings table (called at startup)."""
    rows = (
        db.query(Booking.room_id, Booking.price_cents)
        .filter(Booking.status == "confirmed")
        .all()
    )
    with _lock:
        _stats.clear()
        for room_id, price_cents in rows:
            current = _stats.get(room_id, {"count": 0, "revenue": 0})
            _stats[room_id] = {
                "count": current["count"] + 1,
                "revenue": current["revenue"] + price_cents,
            }


def record_create(room_id: int, price_cents: int) -> None:
    with _lock:
        current = _stats.get(room_id, {"count": 0, "revenue": 0})
        _stats[room_id] = {
            "count": current["count"] + 1,
            "revenue": current["revenue"] + price_cents,
        }


def record_cancel(room_id: int, price_cents: int) -> None:
    with _lock:
        current = _stats.get(room_id, {"count": 0, "revenue": 0})
        _stats[room_id] = {
            "count": max(0, current["count"] - 1),
            "revenue": max(0, current["revenue"] - price_cents),
        }


def get(room_id: int) -> dict:
    with _lock:
        return _stats.get(room_id, {"count": 0, "revenue": 0})
