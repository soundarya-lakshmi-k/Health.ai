"""
Health Prediction Application - Backend
Flask + SQLite + Google Gemini AI
Pure Python — works on Python 3.14+ with no Rust/C extensions required.
"""

import os
import re
import sqlite3
import json
from datetime import date, datetime
from typing import Optional

import httpx
from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------

app = Flask(__name__, static_folder="static")
CORS(app)

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

DB_PATH = "patients.db"


def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS patients (
            id          INTEGER PRIMARY KEY AUTOINCREMENT,
            full_name   TEXT    NOT NULL,
            dob         TEXT    NOT NULL,
            email       TEXT    NOT NULL UNIQUE,
            glucose     REAL    NOT NULL,
            haemoglobin REAL    NOT NULL,
            cholesterol REAL    NOT NULL,
            remarks     TEXT,
            created_at  TEXT    DEFAULT (datetime('now')),
            updated_at  TEXT    DEFAULT (datetime('now'))
        )
    """)
    conn.commit()
    conn.close()


init_db()

# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

EMAIL_RE = re.compile(r"^[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}$")


def validate_patient(data: dict, require_all: bool = True) -> dict:
    errors = []

    name = data.get("full_name")
    if name is not None:
        name = str(name).strip()
        if not name:
            errors.append("full_name: cannot be empty")
    elif require_all:
        errors.append("full_name: required")

    dob = data.get("dob")
    if dob is not None:
        try:
            d = datetime.strptime(str(dob), "%Y-%m-%d").date()
            if d >= date.today():
                errors.append("dob: date of birth cannot be today or a future date")
        except ValueError:
            errors.append("dob: must be in YYYY-MM-DD format")
    elif require_all:
        errors.append("dob: required")

    email = data.get("email")
    if email is not None:
        email = str(email).strip().lower()
        if not EMAIL_RE.match(email):
            errors.append("email: invalid email address format")
    elif require_all:
        errors.append("email: required")

    clean_blood = {}
    for field in ["glucose", "haemoglobin", "cholesterol"]:
        val = data.get(field)
        if val is not None:
            try:
                val = float(val)
                if val <= 0:
                    errors.append(f"{field}: must be a positive number")
                else:
                    clean_blood[field] = val
            except (TypeError, ValueError):
                errors.append(f"{field}: must be a numeric value")
        elif require_all:
            errors.append(f"{field}: required")

    if errors:
        return None, errors

    result = {}
    if name is not None:
        result["full_name"] = name
    if dob is not None:
        result["dob"] = str(dob)
    if email is not None:
        result["email"] = email
    result.update(clean_blood)
    return result, []


# ---------------------------------------------------------------------------
# AI Health Prediction (Google Gemini)
# ---------------------------------------------------------------------------

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
GEMINI_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/"
    "gemini-1.5-flash:generateContent"
)


def get_health_prediction(full_name, dob, glucose, haemoglobin, cholesterol):
    if not GEMINI_API_KEY:
        return predict_locally(glucose, haemoglobin, cholesterol)

    birth = datetime.strptime(dob, "%Y-%m-%d").date()
    age = (date.today() - birth).days // 365

    prompt = f"""You are a clinical health risk assistant. Based on the following blood test results,
provide a brief (2-3 sentences) health risk assessment. Be factual and mention any values outside
normal ranges. Do NOT give specific medical advice or diagnoses. End with a recommendation to
consult a healthcare professional.

Patient: {full_name}, Age: {age}
- Fasting Glucose: {glucose} mg/dL  (Normal: 70-99 mg/dL)
- Haemoglobin: {haemoglobin} g/dL   (Normal: Men 13.5-17.5, Women 12.0-15.5 g/dL)
- Total Cholesterol: {cholesterol} mg/dL (Desirable: <200 mg/dL; Borderline: 200-239; High: >=240)

Provide a concise health risk summary (max 60 words)."""

    try:
        with httpx.Client(timeout=30) as client:
            resp = client.post(
                f"{GEMINI_URL}?key={GEMINI_API_KEY}",
                headers={"Content-Type": "application/json"},
                json={
                    "contents": [{"parts": [{"text": prompt}]}],
                    "generationConfig": {"maxOutputTokens": 150, "temperature": 0.4},
                },
            )
        if resp.status_code == 200:
            data = resp.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        return predict_locally(glucose, haemoglobin, cholesterol)
    except Exception:
        return predict_locally(glucose, haemoglobin, cholesterol)


def predict_locally(glucose, haemoglobin, cholesterol):
    issues = []
    if glucose > 125:
        issues.append("elevated glucose (possible diabetes risk)")
    elif glucose > 99:
        issues.append("borderline glucose (prediabetes range)")
    elif glucose < 70:
        issues.append("low glucose (hypoglycaemia risk)")
    if haemoglobin < 12:
        issues.append("low haemoglobin (possible anaemia)")
    elif haemoglobin > 17.5:
        issues.append("elevated haemoglobin")
    if cholesterol >= 240:
        issues.append("high cholesterol (cardiovascular risk)")
    elif cholesterol >= 200:
        issues.append("borderline-high cholesterol")

    if not issues:
        return ("All three markers are within normal ranges. "
                "Overall low metabolic risk detected. "
                "Please consult a healthcare professional for a comprehensive evaluation.")
    return (f"Identified concern(s): {'; '.join(issues)}. "
            "These values warrant clinical attention. "
            "Please consult a qualified healthcare professional for proper diagnosis and treatment.")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    return send_from_directory("static", "index.html")


@app.route("/api/patients", methods=["GET"])
def list_patients():
    search = request.args.get("search", "").strip()
    conn = get_db()
    if search:
        rows = conn.execute(
            "SELECT * FROM patients WHERE full_name LIKE ? OR email LIKE ? ORDER BY created_at DESC",
            (f"%{search}%", f"%{search}%"),
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM patients ORDER BY created_at DESC").fetchall()
    conn.close()
    return jsonify([dict(r) for r in rows])


@app.route("/api/patients/<int:patient_id>", methods=["GET"])
def get_patient(patient_id):
    conn = get_db()
    row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    conn.close()
    if not row:
        return jsonify({"detail": "Patient not found"}), 404
    return jsonify(dict(row))


@app.route("/api/patients", methods=["POST"])
def create_patient():
    body = request.get_json(silent=True) or {}
    data, errors = validate_patient(body, require_all=True)
    if errors:
        return jsonify({"detail": errors}), 422

    remarks = get_health_prediction(
        data["full_name"], data["dob"],
        data["glucose"], data["haemoglobin"], data["cholesterol"],
    )
    conn = get_db()
    try:
        cursor = conn.execute(
            """INSERT INTO patients (full_name, dob, email, glucose, haemoglobin, cholesterol, remarks)
               VALUES (?, ?, ?, ?, ?, ?, ?)""",
            (data["full_name"], data["dob"], data["email"],
             data["glucose"], data["haemoglobin"], data["cholesterol"], remarks),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (cursor.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201
    except sqlite3.IntegrityError:
        return jsonify({"detail": "Email already registered"}), 409
    finally:
        conn.close()


@app.route("/api/patients/<int:patient_id>", methods=["PUT"])
def update_patient(patient_id):
    body = request.get_json(silent=True) or {}
    data, errors = validate_patient(body, require_all=False)
    if errors:
        return jsonify({"detail": errors}), 422

    conn = get_db()
    existing = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
    if not existing:
        conn.close()
        return jsonify({"detail": "Patient not found"}), 404

    existing = dict(existing)
    updated = {
        "full_name":   data.get("full_name")   or existing["full_name"],
        "dob":         data.get("dob")         or existing["dob"],
        "email":       data.get("email")       or existing["email"],
        "glucose":     data.get("glucose")     if "glucose"     in data else existing["glucose"],
        "haemoglobin": data.get("haemoglobin") if "haemoglobin" in data else existing["haemoglobin"],
        "cholesterol": data.get("cholesterol") if "cholesterol" in data else existing["cholesterol"],
    }

    blood_changed = (
        updated["glucose"]     != existing["glucose"] or
        updated["haemoglobin"] != existing["haemoglobin"] or
        updated["cholesterol"] != existing["cholesterol"]
    )
    remarks = get_health_prediction(
        updated["full_name"], updated["dob"],
        updated["glucose"], updated["haemoglobin"], updated["cholesterol"],
    ) if blood_changed else existing["remarks"]

    try:
        conn.execute(
            """UPDATE patients SET full_name=?, dob=?, email=?, glucose=?,
               haemoglobin=?, cholesterol=?, remarks=?, updated_at=datetime('now')
               WHERE id=?""",
            (updated["full_name"], updated["dob"], updated["email"],
             updated["glucose"], updated["haemoglobin"], updated["cholesterol"],
             remarks, patient_id),
        )
        conn.commit()
        row = conn.execute("SELECT * FROM patients WHERE id = ?", (patient_id,)).fetchone()
        return jsonify(dict(row))
    except sqlite3.IntegrityError:
        return jsonify({"detail": "Email already in use"}), 409
    finally:
        conn.close()


@app.route("/api/patients/<int:patient_id>", methods=["DELETE"])
def delete_patient(patient_id):
    conn = get_db()
    result = conn.execute("DELETE FROM patients WHERE id = ?", (patient_id,))
    conn.commit()
    conn.close()
    if result.rowcount == 0:
        return jsonify({"detail": "Patient not found"}), 404
    return "", 204


if __name__ == "__main__":
    app.run(debug=True, port=8000)
