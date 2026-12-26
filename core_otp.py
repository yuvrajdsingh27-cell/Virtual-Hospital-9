"""One-time passwords for registration, first login and password reset.

Email OTP works once SMTP details are set in Secrets. SMS OTP needs a provider (MSG91/Twilio) — a hook is
provided. When neither channel is configured (e.g. the demo), the code is returned so the screen can show it.
Codes are never stored in the database; the UI keeps a hash in the session with a short expiry.
"""
from __future__ import annotations

import hashlib
import secrets
import smtplib
import time
from email.message import EmailMessage

import core_config as config

TTL_SECONDS = 300          # a code is valid for 5 minutes
MAX_ATTEMPTS = 5


def email_enabled() -> bool:
    return bool(config.SMTP_HOST and config.SMTP_USER and config.SMTP_PASSWORD)


def sms_enabled() -> bool:
    return bool(config.SMS_API_KEY)


def any_channel() -> bool:
    return email_enabled() or sms_enabled()


def generate_code() -> str:
    return f"{secrets.randbelow(900000) + 100000}"


def hash_code(code: str) -> str:
    return hashlib.sha256(f"{config.APP_NAME}:{code}".encode()).hexdigest()


def new_challenge(email: str, phone: str | None, purpose: str = "verify") -> dict:
    """Create and send a code. Returns a challenge dict to keep in the session.
    In demo (no channels) the code is included so the UI can display it."""
    code = generate_code()
    sent_via = []
    if email and email_enabled():
        if send_email(email, code, purpose):
            sent_via.append("email")
    if phone and sms_enabled():
        if send_sms(phone, code):
            sent_via.append("SMS")
    demo = not sent_via  # nothing really sent → show on screen (demo / not yet configured)
    return {"hash": hash_code(code), "expires": time.time() + TTL_SECONDS, "attempts": 0,
            "sent_via": sent_via, "demo_code": code if demo else None, "purpose": purpose}


def check(challenge: dict, code: str) -> tuple[bool, str]:
    if not challenge:
        return False, "Please request a code first."
    if time.time() > challenge.get("expires", 0):
        return False, "That code has expired — request a new one."
    if challenge.get("attempts", 0) >= MAX_ATTEMPTS:
        return False, "Too many attempts — request a new code."
    challenge["attempts"] = challenge.get("attempts", 0) + 1
    if secrets.compare_digest(hash_code((code or "").strip()), challenge.get("hash", "")):
        return True, "Verified."
    return False, "Incorrect code. Please try again."


def send_email(to_email: str, code: str, purpose: str) -> bool:
    msg = EmailMessage()
    msg["Subject"] = f"Your {config.APP_NAME} verification code"
    msg["From"] = config.SMTP_FROM or config.SMTP_USER
    msg["To"] = to_email
    msg.set_content(
        f"Your {config.APP_NAME} {purpose} code is: {code}\n\n"
        f"It expires in {TTL_SECONDS // 60} minutes. If you didn't request this, you can ignore this email."
    )
    try:
        with smtplib.SMTP(config.SMTP_HOST, config.SMTP_PORT, timeout=15) as server:
            server.starttls()
            server.login(config.SMTP_USER, config.SMTP_PASSWORD)
            server.send_message(msg)
        return True
    except Exception:
        return False


def send_sms(phone: str, code: str) -> bool:
    """Hook for an SMS provider. Plug in MSG91 / Twilio using config.SMS_API_KEY and return True on success.
    Left unimplemented on purpose — real SMS needs a paid provider account and an approved sender ID."""
    return False
