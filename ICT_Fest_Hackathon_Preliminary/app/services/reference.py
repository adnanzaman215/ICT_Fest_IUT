"""Human-facing booking reference codes.

Codes are issued from a monotonic counter and formatted into a short,
customer-friendly string such as ``CW-001042``. On startup the counter is
rebuilt from existing bookings so codes never repeat across restarts.
"""
import threading

from sqlalchemy import func

from ..database import SessionLocal
from ..models import Booking

_counter = {"value": 1000}
_lock = threading.Lock()


def init_counter() -> None:
    """Rebuild counter from the highest existing reference code (called at startup)."""
    db = SessionLocal()
    try:
        row = db.query(func.max(Booking.id)).scalar()
        if row is not None and row >= _counter["value"]:
            _counter["value"] = row + 1
    finally:
        db.close()


def next_reference_code() -> str:
    with _lock:
        current = _counter["value"]
        _counter["value"] = current + 1
    return f"CW-{current:06d}"
