"""Twilio service wrapper for calls and SMS."""

from __future__ import annotations

from typing import Optional

from nayan.observability.logging import get_logger

log = get_logger(__name__)

_client = None
_phone: Optional[str] = None


def init_twilio(account_sid: str, auth_token: str, phone_number: str) -> None:
    """Initialise the Twilio client once."""
    global _client, _phone
    try:
        from twilio.rest import Client

        _client = Client(account_sid, auth_token)
        _phone = phone_number
        log.info("twilio_initialised", phone=phone_number)
    except Exception as exc:
        log.error("twilio_init_failed", error=str(exc))


def get_client():
    return _client


def place_call(to: str, message: str) -> str:
    """Place a phone call.  Returns status string."""
    if not _client or not _phone:
        return "Error: Twilio is not configured."
    try:
        from xml.sax.saxutils import escape as xml_escape
        safe_message = xml_escape(message)
        twiml = f"<Response><Say>{safe_message}</Say></Response>"
        call = _client.calls.create(twiml=twiml, to=to, from_=_phone)
        log.info("call_placed", to=to, sid=call.sid)
        return f"Call initiated to {to}. SID: {call.sid}"
    except Exception as exc:
        log.error("call_failed", to=to, error=str(exc))
        return f"Failed to place call to {to}: {exc}"


def send_sms(to: str, body: str) -> str:
    """Send an SMS.  Returns status string."""
    if not _client or not _phone:
        return "Error: Twilio is not configured."
    try:
        sms = _client.messages.create(body=body, from_=_phone, to=to)
        log.info("sms_sent", to=to, sid=sms.sid)
        return f"Message sent to {to}. SID: {sms.sid}"
    except Exception as exc:
        log.error("sms_failed", to=to, error=str(exc))
        return f"Failed to send message to {to}: {exc}"
