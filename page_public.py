"""Public pages shown before sign-in: About & Pricing, Privacy, Terms, Refund, Contact.

These are reachable without an account (e.g. ?page=privacy) so a payment provider such as Instamojo can review
the business before approving live payments. Content is generic and safe; the owner fills real legal details
through Secrets (CLINIC_LEGAL_NAME, CLINIC_ADDRESS, SUPPORT_EMAIL, SUPPORT_PHONE).
"""
from __future__ import annotations

from datetime import date

import streamlit as st

import core_config as config

PAGES = {"about": "About & Pricing", "privacy": "Privacy Policy", "terms": "Terms of Service",
         "refund": "Refund & Cancellation", "contact": "Contact Us"}


def _biz_name() -> str:
    return config.CLINIC_LEGAL_NAME or config.APP_NAME


def _email() -> str:
    return config.SUPPORT_EMAIL or "support@yourclinic.com"


def _phone() -> str:
    return config.SUPPORT_PHONE or "+91 98xxx xxxxx"


def _address() -> str:
    return config.CLINIC_ADDRESS or "Your clinic's registered address, City, State, PIN, India"


def _chrome(title: str) -> None:
    st.markdown(f"## {config.APP_NAME}")
    st.caption(config.APP_TAGLINE)
    cols = st.columns(len(PAGES) + 1)
    cols[0].markdown("[← Sign in](?page=home)")
    for col, (slug, label) in zip(cols[1:], PAGES.items()):
        col.markdown(f"[{label}](?page={slug})")
    st.divider()
    st.markdown(f"### {title}")


def _about() -> None:
    st.markdown(f"""
{_biz_name()} is an online telemedicine platform that connects patients with verified, registered doctors for
secure video, audio and chat consultations. Patients can book appointments, receive digital prescriptions,
store health records and track their vitals. Doctors manage their schedule, consult patients and issue
signed e-prescriptions.

**What we offer**
- Video, audio and chat consultations with verified doctors across {len(config.SPECIALTIES)}+ specialties
- Digital prescriptions and downloadable GST invoices
- Secure, encrypted health records and chat
- Appointment booking, reminders and follow-ups
""")
    st.markdown("### Pricing")
    st.markdown(f"""
- **Consultation fee:** set by each doctor (typically {config.CURRENCY}300–{config.CURRENCY}1,500 per
  consultation, shown clearly before you confirm).
- **Platform fee:** a flat {config.CURRENCY}{config.PLATFORM_FEE:.0f} per booking.
- **Taxes:** {config.GST_RATE*100:.0f}% GST is applied to the platform fee, as required by law.
- You always see the **full breakdown** — doctor fee, platform fee and GST — on the payment screen before paying.
  Payments are processed securely by Instamojo.
""")


def _privacy() -> None:
    st.caption(f"Last updated: {date.today():%d %B %Y}")
    st.markdown(f"""
{_biz_name()} ("we", "us") respects your privacy and handles your personal and health data in line with
India's Digital Personal Data Protection Act, 2023 and applicable medical confidentiality rules.

**Information we collect**
- Account details: name, email, mobile number, gender, date of birth and city.
- Health information you or your doctor add: symptoms, consultation notes, prescriptions, vitals and uploaded reports.
- Payment information is handled by our payment partner (Instamojo); we do **not** store your card or bank details.

**How we use it**
- To provide consultations, maintain your medical records and process payments.
- To send you appointment and health-related notifications.
- To keep the service secure and meet legal and regulatory obligations.

**How we protect it**
- Sensitive data (notes, prescriptions, chat, reports) is **encrypted** using AES-256 inside our systems.
- Access is restricted by role; every clinical action is recorded in a tamper-evident audit log.
- Optional two-factor authentication protects your account.

**Your rights**
- You may access, correct or request deletion of your data, and withdraw consent, by contacting us.
- We retain medical records only as long as required for care and by law.

**Sharing**
- We share data only with the treating doctor, with service providers who help us run the platform (such as
  our payment and hosting partners) under confidentiality obligations, or when required by law.
- We never sell your data.

For any privacy request, contact us at **{_email()}**.
""")


def _terms() -> None:
    st.caption(f"Last updated: {date.today():%d %B %Y}")
    st.markdown(f"""
By creating an account or using {_biz_name()}, you agree to these terms.

1. **Teleconsultation.** Consultations follow India's Telemedicine Practice Guidelines, 2020. Teleconsultation
   is suitable for many but not all conditions; a doctor may ask you to visit in person.
2. **Not for emergencies.** This platform is **not** for medical emergencies. In an emergency call 112 or go to
   the nearest hospital.
3. **Your account.** You must provide accurate information, keep your password confidential, and hold only one
   account per person. You are responsible for activity under your account.
4. **Doctors.** Doctors are independent, registered practitioners verified before going live. They are
   responsible for the clinical advice they give.
5. **Payments.** Fees are shown before you pay and are processed by Instamojo. See our Refund & Cancellation policy.
6. **Acceptable use.** Do not misuse the platform, attempt to breach security, or upload unlawful content.
7. **Liability.** The platform is provided on a best-effort basis. We are not liable for clinical decisions made
   by independent doctors.
8. **Changes.** We may update these terms; continued use means you accept the changes.

Questions? Contact **{_email()}**.
""")


def _refund() -> None:
    st.caption(f"Last updated: {date.today():%d %B %Y}")
    st.markdown(f"""
We want every consultation to be worthwhile. This policy explains cancellations and refunds.

- **Cancel before the consultation:** cancel at least 2 hours before the scheduled time for a **full refund** of
  the consultation fee.
- **Doctor unavailable / no-show by doctor:** you receive a **full refund** or a free reschedule.
- **Technical failure** that prevents the consultation: **full refund** or free reschedule.
- **After a completed consultation:** fees are generally non-refundable, as the service has been delivered.
- **Platform fee and GST:** refunded whenever the consultation fee is refunded.

**How refunds are made**
- Approved refunds are returned to your original payment method via Instamojo, normally within **5–7 business days**.
- To request a refund, contact **{_email()}** with your booking details.
""")


def _contact() -> None:
    st.markdown(f"""
We'd love to hear from you.

- **Business name:** {_biz_name()}
- **Email:** {_email()}
- **Phone:** {_phone()}
- **Address:** {_address()}
- **Hours:** Monday–Saturday, 9:00 AM – 8:00 PM IST
""")
    if config.SUPPORT_CONTACT:
        st.caption(config.SUPPORT_CONTACT)
    if not config.CLINIC_LEGAL_NAME:
        st.info("Owner note: set CLINIC_LEGAL_NAME, CLINIC_ADDRESS, SUPPORT_EMAIL and SUPPORT_PHONE in Secrets so "
                "these show your real business details. Payment providers need them to approve live payments.", icon="ℹ️")


_RENDERERS = {"about": _about, "privacy": _privacy, "terms": _terms, "refund": _refund, "contact": _contact}


def render(slug: str) -> None:
    _chrome(PAGES.get(slug, "About"))
    _RENDERERS.get(slug, _about)()
    st.divider()
    st.caption(f"© {date.today():%Y} {_biz_name()}. All rights reserved.")
