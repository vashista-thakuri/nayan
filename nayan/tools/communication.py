"""Communication tools — calls, SMS, contacts via Twilio.

Contacts are loaded from the database with a seed fallback.
"""

from __future__ import annotations

from langchain_core.tools import tool

from nayan.db.models import Contact, get_session
from nayan.observability.logging import get_logger
from nayan.services.twilio_service import place_call, send_sms

log = get_logger(__name__)


# ------------------------------------------------------------------
# Seed contacts on first use
# ------------------------------------------------------------------
_seeded = False

# Default contacts are seeded empty — add contacts via the add_contact tool or DB directly.
# Never hardcode real phone numbers in source code.
_DEFAULT_CONTACTS: list[dict] = []


def _ensure_contacts() -> None:
    """Seed default contacts if the table is empty."""
    global _seeded
    if _seeded:
        return
    _seeded = True
    db = get_session()
    try:
        if db.query(Contact).count() == 0:
            for c in _DEFAULT_CONTACTS:
                db.add(Contact(**c))
            db.commit()
            log.info("contacts_seeded", count=len(_DEFAULT_CONTACTS))
    except Exception:
        db.rollback()
    finally:
        db.close()


def _resolve_phone(name_or_phone: str) -> str | None:
    """Resolve a contact name to a phone number."""
    if name_or_phone.startswith("+"):
        return name_or_phone
    _ensure_contacts()
    db = get_session()
    try:
        contact = db.query(Contact).filter(Contact.name.ilike(name_or_phone)).first()
        return contact.phone if contact else None
    finally:
        db.close()


@tool
def call_phone_number(phone_number: str, message: str = "Hello, this is a call from Nayan AI assistant.") -> str:
    """Place a phone call via Twilio.

    Args:
        phone_number: Destination in E.164 format (e.g., +919876543210).
        message: Text-to-speech message to deliver during the call.
    """
    return place_call(phone_number, message)


@tool
def call_contact(name: str, message: str = "Hello, this is a call from Nayan AI assistant.") -> str:
    """Call a contact by name (looked up from the contact directory).

    Args:
        name: Contact's name (case-insensitive).
        message: Message spoken during the call.
    """
    phone = _resolve_phone(name)
    if not phone:
        _ensure_contacts()
        db = get_session()
        try:
            contacts = db.query(Contact).all()
            names = ", ".join(c.name for c in contacts)
        finally:
            db.close()
        return f"Contact '{name}' not found. Available: {names}"
    return place_call(phone, message)


@tool
def send_message(contact: str, message: str) -> str:
    """Send an SMS to a contact or phone number via Twilio.

    Args:
        contact: Contact name or phone number in E.164 format.
        message: Body of the SMS.
    """
    phone = _resolve_phone(contact)
    if not phone:
        return f"Contact '{contact}' not found. Use E.164 format (+919876543210) or a known contact name."
    return send_sms(phone, message)


@tool
def list_contacts() -> str:
    """List all contacts in the directory."""
    _ensure_contacts()
    db = get_session()
    try:
        contacts = db.query(Contact).order_by(Contact.name).all()
        if not contacts:
            return "No contacts available."
        lines = [f"- {c.name}: {c.phone}" + (f" ({c.relationship})" if c.relationship else "") for c in contacts]
        return "📇 Contacts:\n" + "\n".join(lines)
    finally:
        db.close()


TOOLS = [call_phone_number, call_contact, send_message, list_contacts]
