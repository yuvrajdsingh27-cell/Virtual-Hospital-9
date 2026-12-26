"""Central configuration. Change branding, locale and integrations here.

The settings marked "Secrets" can be changed WITHOUT editing code:
  • Streamlit Community Cloud → your app → Settings → Secrets, or
  • a local .streamlit/secrets.toml file, or environment variables.
See .streamlit/secrets.toml.example for every option.
"""
from __future__ import annotations

import os
from pathlib import Path


def get_secret(name: str, default: str | None = None) -> str | None:
    """Read a value from st.secrets or the environment without crashing."""
    value = os.getenv(name)
    if value:
        return value
    try:
        import streamlit as st

        return st.secrets.get(name, default)  # type: ignore[no-any-return]
    except Exception:
        return default


def get_flag(name: str, default: bool) -> bool:
    value = get_secret(name, None)
    if value is None or str(value).strip() == "":
        return default
    return str(value).strip().lower() not in ("false", "0", "no", "off")


# ── Branding (Secrets: APP_NAME, APP_TAGLINE, SUPPORT_CONTACT) ──────────────
APP_NAME = str(get_secret("APP_NAME", "CareSphere") or "CareSphere").strip()
APP_TAGLINE = str(get_secret("APP_TAGLINE", "") or "Premium virtual care — consult, diagnose and heal from anywhere.")
SUPPORT_CONTACT = str(get_secret("SUPPORT_CONTACT", "") or "")   # e.g. "support@clinic.com · +91 98xxxxxxx"
# Legal details shown on the public policy pages (needed for payment-provider approval). Set these in Secrets.
CLINIC_LEGAL_NAME = str(get_secret("CLINIC_LEGAL_NAME", "") or "").strip()      # registered business name
CLINIC_ADDRESS = str(get_secret("CLINIC_ADDRESS", "") or "").strip()           # full business address
SUPPORT_EMAIL = str(get_secret("SUPPORT_EMAIL", "") or "").strip()             # support@yourclinic.com
SUPPORT_PHONE = str(get_secret("SUPPORT_PHONE", "") or "").strip()             # +91 ...
DEMO_VIDEO_URL = str(get_secret("DEMO_VIDEO_URL", "") or "").strip()           # a hosted reel to show on sign-in
APP_ICON = "🩺"
# Put your own logo next to app.py as client_logo.png / .jpg / .svg to replace the generated one.
LOGO_FILES = ("client_logo.svg", "client_logo.png", "client_logo.jpg", "client_logo.jpeg")

# ── Mode (Secrets: DEMO_MODE, ADMIN_EMAIL, ADMIN_PASSWORD, ADMIN_NAME) ──────
# DEMO_MODE = true  → sample doctors/patients + one-click demo logins (for presenting)
# DEMO_MODE = false → clean live portal; demo logins are disabled
DEMO_MODE = get_flag("DEMO_MODE", True)


def admin_credentials() -> tuple[str, str, str]:
    return (
        str(get_secret("ADMIN_EMAIL", "") or "").strip().lower(),
        str(get_secret("ADMIN_PASSWORD", "") or ""),
        str(get_secret("ADMIN_NAME", "") or "Administrator").strip(),
    )

# ── Locale ──────────────────────────────────────────────────────────────────
TIMEZONE = os.getenv("APP_TIMEZONE", "Asia/Kolkata")
CURRENCY = "₹"
CURRENCY_PDF = "Rs."          # core PDF fonts cannot render the rupee glyph
EMERGENCY_NUMBER = "112"      # India national emergency number
MENTAL_HEALTH_HELPLINE = "14416"  # Tele-MANAS (Govt. of India), 24x7

# ── One-time passwords (OTP): email & SMS ────────────────────────────────────
# Email OTP works once you set SMTP details in Secrets (e.g. a Gmail app password, or any SMTP provider).
SMTP_HOST = str(get_secret("SMTP_HOST", "") or "").strip()
SMTP_PORT = int(get_secret("SMTP_PORT", 587) or 587)
SMTP_USER = str(get_secret("SMTP_USER", "") or "").strip()
SMTP_PASSWORD = str(get_secret("SMTP_PASSWORD", "") or "").strip()
SMTP_FROM = str(get_secret("SMTP_FROM", "") or "").strip() or SMTP_USER
# SMS OTP needs a provider (MSG91 / Twilio / etc.). Set the key to switch it on; see core_otp.send_sms.
SMS_API_KEY = str(get_secret("SMS_API_KEY", "") or "").strip()
SMS_SENDER = str(get_secret("SMS_SENDER", "") or "").strip()
# Require email OTP verification when creating an account. Off by default so the demo stays one-click.
REQUIRE_OTP = str(get_secret("REQUIRE_OTP", "") or "").strip().lower() in ("1", "true", "yes", "on")

# ── Billing ─────────────────────────────────────────────────────────────────
PLATFORM_FEE = 49.0           # flat fee added to every booking
GST_RATE = 0.18               # GST applied to the platform fee
REFUND_WINDOW_HOURS = 2       # full refund if cancelled this many hours ahead

# ── Storage ─────────────────────────────────────────────────────────────────
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("TELEMED_DB_PATH", BASE_DIR / "data" / "telemed.db"))
MAX_UPLOAD_MB = 10
# Secrets: DATABASE_URL = permanent Postgres database (e.g. Neon). Empty = local SQLite file (demo only;
# on free Streamlit Cloud that file is wiped whenever the app restarts).
DATABASE_URL = str(get_secret("DATABASE_URL", "") or "").strip()
# Secrets: DATA_KEY = encryption key for health data (generate one in the admin "Data safety" page).
DATA_KEY = str(get_secret("DATA_KEY", "") or "").strip()
# Secrets: APP_BASE_URL = your public app link (e.g. https://clinic.onrender.com) so the payment provider can
# return the patient after paying. Optional; without it they tap a confirm button.
APP_BASE_URL = str(get_secret("APP_BASE_URL", "") or "").strip().rstrip("/")
# Secrets: ALLOW_LOCAL_DATABASE = true only when self-hosting with a persistent disk (e.g. Docker volume).
ALLOW_LOCAL_DATABASE = get_flag("ALLOW_LOCAL_DATABASE", False)

# ── Video ───────────────────────────────────────────────────────────────────
# Any Jitsi-compatible server works. For production use a self-hosted Jitsi
# or Jitsi-as-a-Service (8x8) domain instead of the public meet.jit.si.
VIDEO_BASE_URL = os.getenv("VIDEO_BASE_URL", "https://meet.jit.si")

# ── Security ────────────────────────────────────────────────────────────────
PBKDF2_ITERATIONS = 600_000      # OWASP-recommended work factor for PBKDF2-SHA256
MAX_FAILED_LOGINS = 5            # per account, then a temporary lock
LOCKOUT_MINUTES = 15
SESSION_MAX_FAILS = 5            # per browser session, across any emails
SESSION_FAIL_WINDOW_MIN = 10
IDLE_TIMEOUT_MINUTES = 30        # signed out after this long without any click
SESSION_MAX_HOURS = 12           # signed out this long after signing in, active or not
MAX_PASSWORD_LEN = 128

# ── Optional AI assistant (Anthropic Claude) ────────────────────────────────
DEFAULT_AI_MODEL = "claude-sonnet-5-5"

SPECIALTIES = [
    "General Physician", "Family Medicine", "Internal Medicine",
    "Cardiologist", "Dermatologist", "Pediatrician", "Psychiatrist", "Psychologist",
    "Gynecologist", "Obstetrician", "Orthopedic", "ENT Specialist", "Neurologist",
    "Endocrinologist", "Pulmonologist", "Gastroenterologist", "Nephrologist",
    "Urologist", "Ophthalmologist", "Dentist", "Oncologist", "Rheumatologist",
    "Hematologist", "General Surgeon", "Plastic Surgeon", "Diabetologist",
    "Physiotherapist", "Dietitian / Nutritionist", "Ayurveda", "Homeopathy",
    "Sexologist", "Allergist / Immunologist", "Neurosurgeon", "Cardiac Surgeon",
    "Infectious Disease", "Pain Management", "Sports Medicine", "Geriatrician",
]

SPECIALTY_ICONS = {
    "General Physician": "🩺", "Family Medicine": "👨‍⚕️", "Internal Medicine": "🫀",
    "Cardiologist": "❤️", "Dermatologist": "🧴", "Pediatrician": "🧸", "Psychiatrist": "🧠",
    "Psychologist": "💬", "Gynecologist": "🌸", "Obstetrician": "🤰", "Orthopedic": "🦴",
    "ENT Specialist": "👂", "Neurologist": "⚡", "Endocrinologist": "🧪", "Pulmonologist": "🫁",
    "Gastroenterologist": "🍽️", "Nephrologist": "🩸", "Urologist": "🚹", "Ophthalmologist": "👁️",
    "Dentist": "🦷", "Oncologist": "🎗️", "Rheumatologist": "🦿", "Hematologist": "🩸",
    "General Surgeon": "🔪", "Plastic Surgeon": "✨", "Diabetologist": "🍬", "Physiotherapist": "🤸",
    "Dietitian / Nutritionist": "🥗", "Ayurveda": "🌿", "Homeopathy": "💧", "Sexologist": "❤️‍🔥",
    "Allergist / Immunologist": "🤧", "Neurosurgeon": "🧠", "Cardiac Surgeon": "🫀",
    "Infectious Disease": "🦠", "Pain Management": "💊", "Sports Medicine": "🏃", "Geriatrician": "👵",
}

BLOOD_GROUPS = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "Unknown"]
GENDERS = ["Female", "Male", "Non-binary", "Prefer not to say"]
CONSULT_MODES = {"video": "Video call", "audio": "Audio call", "chat": "Chat"}
RECORD_CATEGORIES = ["Lab report", "Imaging", "Prescription", "Discharge summary", "Vaccination", "Insurance", "Other"]
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
