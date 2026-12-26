"""Sign-in / registration landing page."""
from __future__ import annotations

from datetime import date

import streamlit as st

import core_auth as auth
import core_config as config
import core_db as db
import core_otp as otp
import core_ui as ui
from core_security import password_strength
from core_seed import DEMO_ACCOUNTS, active_admins, ensure_admin

FEATURES = [
    ("videocam", "HD video consultations", "Meet verified doctors from home in under 15 minutes."),
    ("prescriptions", "Instant e-prescriptions", "Download a clean PDF prescription right after your call."),
    ("monitor_heart", "Vitals & records in one place", "Track BP, sugar and SpO₂ trends and share reports securely."),
    ("health_and_safety", "Smart symptom triage", "Know how urgent it is and which specialist to see."),
]


def _hero() -> None:
    feats = "".join(
        f'<div class="cs-feat"><div class="ic">{ui.icon(ic, 21)}</div><div><b>{ui.esc(t)}</b><div>{ui.esc(d)}</div></div></div>'
        for ic, t, d in FEATURES
    )
    ui.html_block(
        f"""
<div class="cs-auth-hero">
  <div style="display:flex;align-items:center;gap:10px;">
    <div style="width:42px;height:42px;border-radius:13px;background:linear-gradient(135deg,#14B8A6,#6366F1);
                display:flex;align-items:center;justify-content:center;">{ui.icon("cardiology", 24, "#fff")}</div>
    <div style="font-weight:800;font-size:1.25rem;">{ui.esc(config.APP_NAME)}</div>
  </div>
  <h1>Healthcare that comes<br/>to you.</h1>
  <p class="lead">{ui.esc(config.APP_TAGLINE)}</p>
  {feats}
  <div class="cs-trust">
    <div><div class="v">{len(config.SPECIALTIES)}+</div><div class="l">Specialties</div></div>
    <div><div class="v">24×7</div><div class="l">Access to records</div></div>
    <div><div class="v">256-bit</div><div class="l">AES-encrypted records</div></div>
  </div>
</div>"""
    )
    if config.DEMO_VIDEO_URL:
        st.markdown("###### See it in action")
        st.video(config.DEMO_VIDEO_URL)


def _trust_badges() -> None:
    badges = [
        ("verified_user", "Verified doctors"),
        ("lock", "Two-factor login"),
        ("enhanced_encryption", "Encrypted chat, audio & video"),
        ("receipt_long", "GST invoices"),
    ]
    chips = "".join(
        f'<span style="display:inline-flex;align-items:center;gap:5px;background:#F1F5F9;color:#0F172A;'
        f'border:1px solid #E2E8F0;border-radius:999px;padding:5px 11px;font-size:.8rem;font-weight:600;'
        f'margin:3px 5px 3px 0;">{ui.icon(ic, 15, "#0F766E")}{ui.esc(t)}</span>'
        for ic, t in badges
    )
    ui.html_block(f'<div style="margin:6px 0 2px;">{chips}</div>')


def _policy_footer() -> None:
    links = " · ".join(f"[{label}](?page={slug})" for slug, label in
                       (("about", "About & Pricing"), ("privacy", "Privacy"), ("terms", "Terms"),
                        ("refund", "Refunds"), ("contact", "Contact")))
    st.caption(links)


def _two_step_form() -> None:
    st.markdown("#### Two-step verification")
    st.caption("Open your authenticator app and enter the current 6-digit code. "
               "Lost your phone? Enter one of your backup codes instead.")
    with st.form("twofa_form", border=False):
        code = st.text_input("6-digit code (or a backup code)", placeholder="123456", max_chars=20)
        c1, c2 = st.columns([2, 1])
        go = c1.form_submit_button("Verify & sign in", type="primary", width="stretch", icon=":material/verified:")
        back = c2.form_submit_button("Cancel", width="stretch")
    if back:
        auth.cancel_2fa()
        st.rerun()
    if go:
        status, msg = auth.complete_2fa(code)
        if status == "ok":
            st.toast(msg, icon="👋")
            st.rerun()
        st.error(msg)


def _forgot_password() -> None:
    with st.expander("Forgot password?"):
        if not otp.any_channel() and not config.DEMO_MODE:
            st.caption("Resetting by code needs email to be set up on this portal. Please contact the clinic to "
                       "have your password reset.")
            return
        fe = st.text_input("Your account email", key="fp_email", placeholder="you@example.com")
        if st.button("Send reset code", key="fp_send", icon=":material/mail:"):
            addr = (fe or "").strip().lower()
            if not addr:
                st.error("Enter your email.")
            else:
                exists = db.query_one("SELECT id FROM users WHERE email=? AND is_active=1", (addr,))
                if exists:
                    ch = otp.new_challenge(addr, None, "password reset")
                    st.session_state["_fp_ch"] = ch
                    st.session_state["_fp_email"] = addr
                    if ch["demo_code"]:
                        st.info(f"Demo code (shown because email isn't configured): **{ch['demo_code']}**")
                    else:
                        st.success(f"If an account exists, a code was sent via {', '.join(ch['sent_via'])}.")
                else:
                    st.success("If an account exists for that email, a reset code has been sent.")
        if st.session_state.get("_fp_ch"):
            code = st.text_input("Reset code", key="fp_code", max_chars=6)
            np1 = st.text_input("New password", type="password", key="fp_pw")
            np2 = st.text_input("Confirm new password", type="password", key="fp_pw2")
            if np1:
                _strength_bar(np1)
            if st.button("Reset password", key="fp_reset", type="primary", icon=":material/lock_reset:"):
                ok, m = otp.check(st.session_state.get("_fp_ch"), code)
                if not ok:
                    st.error(m)
                elif np1 != np2:
                    st.error("Passwords don't match.")
                else:
                    rok, rmsg = auth.reset_password(st.session_state.get("_fp_email", ""), np1)
                    if rok:
                        st.success(rmsg)
                        for k in ("_fp_ch", "_fp_email"):
                            st.session_state.pop(k, None)
                    else:
                        st.error(rmsg)


def _sign_in() -> None:
    if auth.pending_2fa():
        _two_step_form()
        return
    with st.form("login_form", border=False):
        email = st.text_input("Email", placeholder="you@example.com")
        password = st.text_input("Password", type="password", placeholder="••••••••")
        submitted = st.form_submit_button("Sign in", type="primary", width="stretch", icon=":material/login:")
    if submitted:
        status, msg = auth.login(email, password)
        if status == "ok":
            st.toast(msg, icon="👋")
            st.rerun()
        elif status == "2fa":
            st.rerun()
        else:
            st.error(msg)

    _forgot_password()

    if not config.DEMO_MODE:
        if db.setup_complete():
            st.caption("New here? Open **Create account**. Doctors can register too; an administrator verifies "
                       "each doctor's licence before their profile goes live.")
        return
    st.markdown("<div class='cs-note' style='margin:14px 0 6px 0;'>Explore instantly with a demo account</div>",
                unsafe_allow_html=True)
    cols = st.columns(3)
    icons = {"Patient": ":material/person:", "Doctor": ":material/stethoscope:", "Admin": ":material/admin_panel_settings:"}
    for col, (label, email, pw) in zip(cols, DEMO_ACCOUNTS):
        if col.button(label, key=f"demo_{label}", width="stretch", icon=icons[label]):
            status, msg = auth.login(email, pw)
            if status in ("ok", "2fa"):
                st.rerun()
            else:
                st.error(msg)
    with st.expander("Demo credentials"):
        for label, email, pw in DEMO_ACCOUNTS:
            st.markdown(f"**{label}** · `{email}` · `{pw}`")


def _strength_bar(pw: str) -> None:
    score, label = password_strength(pw)
    colors = ["#DC2626", "#EA580C", "#D97706", "#16A34A", "#15803D"]
    pct = int((score + 1) / 5 * 100)
    st.markdown(
        f"<div style='height:6px;background:#E2E8F0;border-radius:4px;overflow:hidden;margin:2px 0 2px'>"
        f"<div style='height:100%;width:{pct}%;background:{colors[score]};transition:width .25s'></div></div>"
        f"<div style='font-size:.8rem;color:{colors[score]};margin-bottom:6px'>Password strength: {label}</div>",
        unsafe_allow_html=True,
    )


def _register() -> None:
    if config.REQUIRE_OTP and st.session_state.get("_reg_ch"):
        st.info("Almost there — enter the verification code to finish creating your account.")
        code = st.text_input("Verification code", key="reg_otp", max_chars=6, placeholder="123456")
        c1, c2 = st.columns([2, 1])
        if c1.button("Verify & create account", type="primary", key="reg_otp_go", icon=":material/verified:",
                     width="stretch"):
            ok, m = otp.check(st.session_state.get("_reg_ch"), code)
            if ok:
                _do_register(st.session_state.get("_reg_payload", {}), verified=True)
                for k in ("_reg_ch", "_reg_payload"):
                    st.session_state.pop(k, None)
            else:
                st.error(m)
        if c2.button("Cancel", key="reg_otp_cancel", width="stretch"):
            for k in ("_reg_ch", "_reg_payload"):
                st.session_state.pop(k, None)
            st.rerun()
        return
    role_label = st.segmented_control("I am a", ["Patient", "Doctor"], default="Patient", key="reg_role",
                                      width="stretch")
    role = "doctor" if role_label == "Doctor" else "patient"
    # Not wrapped in st.form, so the password-strength bar updates live as you type.
    c1, c2 = st.columns(2)
    full_name = c1.text_input("Full name *", key="reg_name",
                              placeholder="Dr. Jane Doe" if role == "doctor" else "Jane Doe")
    email = c2.text_input("Email address *", key="reg_email", placeholder="you@example.com")
    c3, c4 = st.columns(2)
    phone = c3.text_input("Mobile *", key="reg_phone", placeholder="+91 98xxxxxxxx")
    city = c4.text_input("City *", key="reg_city")
    c5, c6 = st.columns(2)
    gender = c5.selectbox("Gender *", config.GENDERS, index=None, key="reg_gender")
    dob = c6.date_input("Date of birth *", value=None, min_value=date(1900, 1, 1), max_value=date.today(),
                        key="reg_dob", format="DD/MM/YYYY")

    doctor = None
    if role == "doctor":
        st.markdown("**Professional details**")
        d1, d2 = st.columns(2)
        specialty = d1.selectbox("Specialty *", config.SPECIALTIES, index=None, key="reg_spec")
        license_no = d2.text_input("Medical registration no. *", key="reg_lic", placeholder="e.g. MCI-12345")
        d3, d4, d5 = st.columns(3)
        qualification = d3.text_input("Qualification *", key="reg_qual", placeholder="MBBS, MD")
        experience = d4.number_input("Experience (yrs) *", 0, 60, 3, key="reg_exp")
        fee = d5.number_input(f"Fee ({config.CURRENCY}) *", 100, 10000, 500, step=50, key="reg_fee")
        d6, d7 = st.columns(2)
        languages = d6.text_input("Languages *", "English, Hindi", key="reg_lang")
        hospital = d7.text_input("Clinic / hospital *", key="reg_hosp")
        doctor = dict(specialty=specialty, license_no=(license_no or "").strip(), qualification=qualification,
                      experience_years=experience, fee=fee, languages=languages, hospital=hospital)

    p1, p2 = st.columns(2)
    password = p1.text_input("Create password *", type="password", key="reg_pw")
    confirm = p2.text_input("Confirm password *", type="password", key="reg_pw2")
    if password:
        _strength_bar(password)
    else:
        st.caption("Use 8+ characters with upper & lower case letters, a number and a symbol.")
    agree = st.checkbox(
        "I agree to the Terms of Service and the Privacy Policy, and consent to teleconsultation as per the "
        "Telemedicine Practice Guidelines 2020.",
        key="reg_agree",
    )
    st.caption("All fields marked * are required.")
    submitted = st.button("Create account", type="primary", width="stretch", icon=":material/person_add:")

    if submitted:
        missing = []
        if len((full_name or "").strip()) < 3:
            missing.append("full name")
        if not (email or "").strip():
            missing.append("email")
        if not (phone or "").strip():
            missing.append("mobile number")
        if not (city or "").strip():
            missing.append("city")
        if not gender:
            missing.append("gender")
        if not dob:
            missing.append("date of birth")
        if role == "doctor":
            if not doctor["specialty"]:
                missing.append("specialty")
            if not doctor["license_no"]:
                missing.append("medical registration no.")
            if not (doctor["qualification"] or "").strip():
                missing.append("qualification")
        if missing:
            st.error("Please fill in: " + ", ".join(missing) + ".")
        elif password != confirm:
            st.error("Passwords don't match.")
        elif not agree:
            st.error("Please accept the terms to continue.")
        else:
            payload = dict(role=role, full_name=full_name, email=email, password=password, phone=phone,
                           gender=gender, dob=dob.isoformat() if dob else None, city=city, doctor=doctor)
            if config.REQUIRE_OTP:
                ch = otp.new_challenge(email.strip().lower(), phone, "sign-up")
                st.session_state["_reg_ch"] = ch
                st.session_state["_reg_payload"] = payload
                if ch["demo_code"]:
                    st.info(f"Verification code (email not configured, shown for setup): **{ch['demo_code']}**")
                else:
                    st.success(f"We've emailed a verification code. Enter it below to finish.")
                st.rerun()
            else:
                _do_register(payload)


def _do_register(payload: dict, verified: bool = False) -> None:
    ok, msg = auth.register(**payload)
    if ok:
        if verified:
            db.execute("UPDATE users SET email_verified=1 WHERE email=?", (payload["email"].strip().lower(),))
        st.success(msg + (" Doctor profiles go live after admin verification." if payload["role"] == "doctor" else ""))
        st.balloons()
    else:
        st.error(msg)


def render() -> None:
    left, right = st.columns([1.1, 1], gap="large", vertical_alignment="top")
    with left:
        _hero()
    with right:
        st.markdown(f"## Welcome to {config.APP_NAME}")
        st.caption("Sign in to book consultations, manage your health records and more.")
        if st.session_state.pop("_timed_out", False):
            st.info(f"You were signed out after {config.IDLE_TIMEOUT_MINUTES} minutes without activity. "
                    "Please sign in again.", icon=":material/lock_clock:")
        if config.DEMO_MODE:
            st.caption("🧪 This is a demo version. Please don't enter real personal or health details.")
        is_open = db.setup_complete()
        if not is_open:
            st.info("**Opening soon.** We're finishing the set-up of this portal. Registration will open shortly.",
                    icon=":material/construction:")
        with ui.card("auth"):
            if is_open:
                t1, t2 = st.tabs(["Sign in", "Create account"])
                with t1:
                    _sign_in()
                with t2:
                    _register()
            else:
                _sign_in()
                st.caption("Administrator: sign in and open **Data safety** to finish the set-up.")
        if not config.DEMO_MODE and active_admins() == 0:
            status = ensure_admin()
            if status not in ("created", "reactivated"):
                hint = {
                    "missing": "Add ADMIN_EMAIL and ADMIN_PASSWORD in the app's Secrets, then reboot the app.",
                    "weak": "ADMIN_PASSWORD in Secrets is too weak: use 8+ characters with upper and lower case, "
                            "a number and a symbol.",
                    "invalid": "ADMIN_EMAIL in Secrets is not a valid email address.",
                }.get(status, "Check ADMIN_EMAIL and ADMIN_PASSWORD in the app's Secrets.")
                st.warning(f"**No administrator account yet.** {hint}", icon=":material/admin_panel_settings:")
        _trust_badges()
        if config.SUPPORT_CONTACT:
            st.caption(f"Need help? {config.SUPPORT_CONTACT}")
        _policy_footer()
        ui.medical_disclaimer()
