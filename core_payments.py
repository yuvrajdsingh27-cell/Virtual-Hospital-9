"""Instamojo online payments (optional).

Set INSTAMOJO_API_KEY and INSTAMOJO_AUTH_TOKEN in Secrets to switch it on. We use Instamojo Payment Requests
(API v1.1): the patient pays on Instamojo's own secure page, and the app confirms the payment by asking
Instamojo for the request's status (which needs the private key, so it can't be faked). With no keys, the
portal falls back to "pay at the clinic".

INSTAMOJO_MODE decides the environment: "test" (sandbox, fake money) or "live" (real money). Use test while
trying it out, then switch to live once Instamojo activates your account.
Get your API Key, Auth Token and (optional) Private Salt from Instamojo -> Developers -> API Credentials.
"""
from __future__ import annotations

import hashlib
import hmac
from typing import Any

import requests

import core_config as config

PROD_API = "https://www.instamojo.com/api/1.1"
SANDBOX_API = "https://test.instamojo.com/api/1.1"
TIMEOUT = 20


def configured() -> bool:
    return bool(config.get_secret("INSTAMOJO_API_KEY", "") and config.get_secret("INSTAMOJO_AUTH_TOKEN", ""))


def is_live() -> bool:
    return str(config.get_secret("INSTAMOJO_MODE", "test")).strip().lower() in ("live", "production", "prod")


def _base() -> str:
    return PROD_API if is_live() else SANDBOX_API


def _headers() -> dict[str, str]:
    return {
        "X-Api-Key": str(config.get_secret("INSTAMOJO_API_KEY", "")),
        "X-Auth-Token": str(config.get_secret("INSTAMOJO_AUTH_TOKEN", "")),
    }


def create_payment_link(amount_inr: float, description: str, name: str, email: str, contact: str,
                        callback_url: str, reference_id: str, notes: dict | None = None) -> dict[str, Any]:
    """Create an Instamojo Payment Request. Returns {'id', 'short_url'} on success, or {'error': msg}.
    Keeps the shape the rest of the app expects (id + short_url). reference_id/notes aren't used by v1.1."""
    if not configured():
        return {"error": "Instamojo is not set up."}
    data = {
        "purpose": (description or "Consultation")[:30],   # Instamojo caps purpose at 30 chars
        "amount": f"{max(float(amount_inr), 9):.2f}",       # Instamojo minimum is Rs 9
        "buyer_name": (name or "Patient")[:100],
        "email": (email or "")[:75],
        "phone": "".join(ch for ch in str(contact or "") if ch.isdigit())[:15],
        "send_email": "False",
        "send_sms": "False",
        "allow_repeated_payments": "False",
    }
    if callback_url:
        data["redirect_url"] = callback_url
    try:
        r = requests.post(f"{_base()}/payment-requests/", data=data, headers=_headers(), timeout=TIMEOUT)
        body = r.json()
        if not body.get("success"):
            msg = body.get("message")
            return {"error": str(msg) if msg else "Could not create the payment link."}
        pr = body["payment_request"]
        return {"id": pr["id"], "short_url": pr["longurl"]}
    except requests.RequestException:
        return {"error": "Couldn't reach Instamojo. Check the keys and internet, then try again."}
    except (KeyError, ValueError):
        return {"error": "Unexpected response from Instamojo."}


def link_status(link_id: str) -> dict[str, Any]:
    """Ask Instamojo for the current status of a payment request (authoritative)."""
    if not configured():
        return {"error": "Instamojo is not set up."}
    try:
        r = requests.get(f"{_base()}/payment-requests/{link_id}/", headers=_headers(), timeout=TIMEOUT)
        body = r.json()
        if not body.get("success"):
            return {"error": "Could not check the payment."}
        pr = body["payment_request"]
        paid_id, amount_paid = None, 0.0
        for p in pr.get("payments", []) or []:
            if str(p.get("status")) == "Credit":     # a successful payment
                paid_id = p.get("payment_id")
                amount_paid = float(p.get("amount", 0) or 0)
                break
        status = "paid" if paid_id else str(pr.get("status", "")).lower()
        return {"status": status, "amount_paid": amount_paid, "payment_id": paid_id or link_id}
    except requests.RequestException:
        return {"error": "Couldn't reach Instamojo to confirm the payment."}
    except ValueError:
        return {"error": "Unexpected response from Instamojo."}


def verify_webhook_signature(data: dict, mac: str) -> bool:
    """Verify an Instamojo webhook: HMAC-SHA1 of the posted fields (except 'mac'), values joined by '|'
    in case-insensitive key order, keyed by your Private Salt. Only needed if you add a webhook later."""
    salt = str(config.get_secret("INSTAMOJO_SALT", ""))
    if not salt:
        return False
    fields = {k: v for k, v in data.items() if k != "mac"}
    message = "|".join(str(fields[k]) for k in sorted(fields, key=lambda s: s.lower()))
    expected = hmac.new(salt.encode(), message.encode(), hashlib.sha1).hexdigest()
    return hmac.compare_digest(expected, (mac or "").lower())
