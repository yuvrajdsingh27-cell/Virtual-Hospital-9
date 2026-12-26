"""Patient engagement: a health meter, rotating wellness quotes, simple diet guidance,
and high-risk monitoring for doctors and the owner. All guidance is general, not medical advice.
"""
from __future__ import annotations

from datetime import date

import core_clinical as clinical
import core_db as db
import core_users as users

# Original, generic wellness lines (no third-party quotes).
QUOTES = [
    "Small steps today build strong health tomorrow.",
    "Your body hears everything your routine says — keep it kind.",
    "A short walk is never a wasted one.",
    "Rest is productive. Sleep is medicine.",
    "Drink water before you reach for anything else.",
    "Consistency beats intensity, every single day.",
    "The best time to care for your health was yesterday; the next best is now.",
    "Breathe slowly. Your calm is a skill you can practise.",
    "Progress, not perfection — one healthy choice at a time.",
    "A balanced plate is a quiet act of self-respect.",
    "Move a little more, sit a little less.",
    "Checking your numbers is caring for your future.",
]


def quote_of_the_day() -> str:
    return QUOTES[date.today().toordinal() % len(QUOTES)]


def _bmi(profile: dict) -> float | None:
    h, w = profile.get("height_cm"), profile.get("weight_kg")
    if h and w and float(h) > 0:
        return round(float(w) / ((float(h) / 100) ** 2), 1)
    return None


def health_meter(patient_id: int) -> dict:
    """A 0–100 wellness score from the latest readings. Honest and simple — it reflects recent vitals only."""
    v = clinical.latest_vitals(patient_id) or {}
    profile = users.patient_profile(patient_id) or {}
    score, factors, tips = 100, [], []

    sys_, dia = v.get("systolic"), v.get("diastolic")
    if sys_ and dia:
        label, _ = clinical.bp_category(sys_, dia)
        if "crisis" in label.lower():
            score -= 45; tips.append("Your blood pressure reading is very high — please contact a doctor now.")
        elif "Stage 2" in label:
            score -= 30; tips.append("Blood pressure is high — reduce salt and speak to your doctor.")
        elif "Stage 1" in label:
            score -= 18; tips.append("Blood pressure is a little high — watch salt and stay active.")
        elif "Elevated" in label:
            score -= 8; tips.append("Blood pressure is slightly raised — keep moving daily.")
        factors.append(("Blood pressure", label))

    glu = v.get("glucose")
    if glu:
        if glu >= 126:
            score -= 25; tips.append("Fasting sugar is in the diabetic range — please get it reviewed.")
        elif glu >= 100:
            score -= 12; tips.append("Fasting sugar is slightly high — cut back on refined carbs and sugar.")
        factors.append(("Fasting sugar", f"{int(glu)} mg/dL"))

    spo2 = v.get("spo2")
    if spo2:
        if spo2 < 94:
            score -= 25; tips.append("Oxygen level is low — seek medical advice.")
        factors.append(("Oxygen (SpO₂)", f"{int(spo2)}%"))

    bmi = _bmi(profile)
    if bmi:
        if bmi >= 30:
            score -= 15; tips.append("BMI is in the obese range — small, steady changes help most.")
        elif bmi >= 25:
            score -= 8; tips.append("BMI is a little high — aim for 30 active minutes a day.")
        elif bmi < 18.5:
            score -= 8; tips.append("BMI is low — make sure you're eating enough nourishing food.")
        factors.append(("BMI", f"{bmi}"))

    score = max(5, min(100, score))
    label = ("Excellent" if score >= 85 else "Good" if score >= 70 else "Fair" if score >= 50 else "Needs attention")
    tone = ("green" if score >= 85 else "teal" if score >= 70 else "amber" if score >= 50 else "rose")
    if not factors:
        tips = ["Log your blood pressure, sugar and weight to see your health meter."]
    elif not tips:
        tips = ["Your recent readings look healthy — keep up the good habits!"]
    return {"score": score, "label": label, "tone": tone, "factors": factors, "tips": tips[:3], "bmi": bmi}


def diet_plan(patient_id: int) -> dict:
    """Simple, personalised eating guidance based on the latest readings. General guidance only."""
    v = clinical.latest_vitals(patient_id) or {}
    profile = users.patient_profile(patient_id) or {}
    tips, focus = [], []
    sys_, dia, glu = v.get("systolic"), v.get("diastolic"), v.get("glucose")
    bmi = _bmi(profile)

    if sys_ and dia and (sys_ >= 130 or dia >= 80):
        focus.append("Lower blood pressure")
        tips += ["Keep salt under 5 g a day — avoid pickles, papad and packaged snacks.",
                 "Eat more fruit, vegetables and wholegrains (the DASH style of eating).",
                 "Limit deep-fried and processed foods."]
    if glu and glu >= 100:
        focus.append("Steady blood sugar")
        tips += ["Choose wholegrains (brown rice, millets, oats) over white rice and maida.",
                 "Avoid sugary drinks and sweets; add protein and fibre to each meal.",
                 "Don't skip meals — eat at regular times."]
    if bmi and bmi >= 25:
        focus.append("Healthy weight")
        tips += ["Fill half your plate with vegetables; keep portions modest.",
                 "Swap sugary snacks for fruit, nuts or roasted chana."]
    if not tips:
        tips = ["Eat a colourful, balanced plate — vegetables, wholegrains, dal/protein and a little healthy fat.",
                "Stay hydrated and keep added sugar and salt low.",
                "Enjoy home-cooked meals and limit ultra-processed food."]
    general = ["Drink 8–10 glasses of water a day.", "Aim for 30 minutes of activity most days.",
               "Sleep 7–8 hours for better recovery."]
    return {"focus": focus or ["Balanced everyday eating"], "tips": tips[:6], "general": general}


def high_risk_patients(doctor_id: int | None = None, limit: int = 25) -> list[dict]:
    """Patients whose most recent vitals look concerning — for monitoring by doctors and the owner.
    If doctor_id is given, only that doctor's patients (those they've had an appointment with)."""
    scope = ""
    params: list = []
    if doctor_id is not None:
        scope = "AND v.patient_id IN (SELECT DISTINCT patient_id FROM appointments WHERE doctor_id=?)"
        params.append(doctor_id)
    rows = db.query(
        f"""
        SELECT v.patient_id, u.full_name, v.systolic, v.diastolic, v.glucose, v.spo2, v.recorded_at
        FROM vitals v
        JOIN users u ON u.id = v.patient_id
        WHERE v.id IN (SELECT MAX(id) FROM vitals GROUP BY patient_id) {scope}
        ORDER BY v.recorded_at DESC
        """,
        params,
    )
    flagged = []
    for r in rows:
        reasons = []
        if r.get("systolic") and r.get("diastolic"):
            if r["systolic"] >= 140 or r["diastolic"] >= 90:
                reasons.append("High BP")
        if r.get("glucose") and r["glucose"] >= 126:
            reasons.append("High sugar")
        if r.get("spo2") and r["spo2"] < 94:
            reasons.append("Low oxygen")
        if reasons:
            flagged.append({**r, "reasons": reasons})
    return flagged[:limit]
