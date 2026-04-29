"""User personalisation — extracts and stores preferences from conversation."""

from __future__ import annotations

from typing import Dict, Optional

from nayan.db.models import UserPreference, get_session
from nayan.observability.logging import get_logger

log = get_logger(__name__)


def set_preference(key: str, value: str) -> None:
    """Store or update a user preference."""
    db = get_session()
    try:
        pref = db.query(UserPreference).filter(UserPreference.key == key).first()
        if pref:
            pref.value = value
        else:
            pref = UserPreference(key=key, value=value)
            db.add(pref)
        db.commit()
        log.debug("preference_set", key=key)
    except Exception as exc:
        db.rollback()
        log.error("preference_set_failed", key=key, error=str(exc))
    finally:
        db.close()


def get_preference(key: str) -> Optional[str]:
    """Retrieve a user preference by key."""
    db = get_session()
    try:
        pref = db.query(UserPreference).filter(UserPreference.key == key).first()
        return pref.value if pref else None
    finally:
        db.close()


def get_all_preferences() -> Dict[str, str]:
    """Return all stored preferences as a dict."""
    db = get_session()
    try:
        prefs = db.query(UserPreference).all()
        return {p.key: p.value for p in prefs}
    finally:
        db.close()
