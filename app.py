"""
app.py
------
AI Obesity Prediction System - Flask backend.

Features implemented in this file:
 - User registration / login / logout (Flask-Login, hashed passwords)
 - Admin login (role based, same users table with role='admin')
 - Dashboard with stats
 - Prediction form -> ML model -> results page
 - Prediction history (search, filter by date, delete, export PDF/Excel)
 - Admin panel (manage users, view reports, analytics)
 - Chart data JSON endpoints (consumed by Chart.js on the frontend)
 - REST API endpoint for programmatic predictions (JSON in/out)
 - CSRF protection, input validation, secure sessions
"""
import io
import os
import json
from datetime import datetime, timedelta
from functools import wraps

from flask import (
    Flask, render_template, redirect, url_for, flash, request,
    jsonify, send_file, abort, session
)
from flask_login import (
    login_user, logout_user, login_required, current_user
)
from sqlalchemy import func

from extensions import db, login_manager, csrf
from models_db import User, Prediction, ActivityLog
from forms import RegisterForm, LoginForm, AdminLoginForm, PredictForm
from model import predict_obesity, get_recommendations, calculate_bmi

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# App factory / configuration
# ---------------------------------------------------------------------------
app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "change-this-secret-key-in-production")
app.config["SQLALCHEMY_DATABASE_URI"] = os.environ.get(
    "DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'obesity_system.db')}"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Secure session / cookie settings
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(hours=8)
# In production behind HTTPS, also set: app.config["SESSION_COOKIE_SECURE"] = True

db.init_app(app)
login_manager.init_app(app)
login_manager.login_view = "login"
login_manager.login_message = "Please log in to access this page."
csrf.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def log_activity(action, user_id=None):
    try:
        entry = ActivityLog(
            user_id=user_id or (current_user.id if current_user.is_authenticated else None),
            action=action,
            ip_address=request.remote_addr,
        )
        db.session.add(entry)
        db.session.commit()
    except Exception:
        db.session.rollback()


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin:
            flash("Admin access required.", "danger")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def category_label(cat):
    return (cat or "").replace("_", " ")


app.jinja_env.filters["nice"] = category_label


RISK_BADGE = {"Low": "success", "Medium": "warning", "High": "danger"}
app.jinja_env.globals["risk_badge"] = lambda r: RISK_BADGE.get(r, "secondary")


# ---------------------------------------------------------------------------
# Public routes
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = RegisterForm()
    if form.validate_on_submit():
        existing = User.query.filter(
            (User.email == form.email.data.lower()) | (User.username == form.username.data)
        ).first()
        if existing:
            flash("An account with that email or username already exists.", "danger")
            return render_template("register.html", form=form)

        user = User(
            full_name=form.full_name.data.strip(),
            email=form.email.data.lower().strip(),
            username=form.username.data.strip(),
            role="user",
        )
        user.set_password(form.password.data)
        db.session.add(user)
        db.session.commit()
        log_activity(f"New user registered: {user.username}", user_id=user.id)
        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("login"))
    return render_template("register.html", form=form)


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    form = LoginForm()
    if form.validate_on_submit():
        identifier = form.username.data.strip().lower()
        user = User.query.filter(
            (func.lower(User.username) == identifier) | (func.lower(User.email) == identifier)
        ).first()
        if user and user.check_password(form.password.data) and user.is_active:
            login_user(user)
            session.permanent = True
            log_activity(f"User logged in: {user.username}")
            flash(f"Welcome back, {user.full_name}!", "success")
            next_page = request.args.get("next")
            return redirect(next_page or url_for("dashboard"))
        flash("Invalid credentials or inactive account.", "danger")
    return render_template("login.html", form=form)


@app.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated and current_user.is_admin:
        return redirect(url_for("admin_dashboard"))
    form = AdminLoginForm()
    if form.validate_on_submit():
        identifier = form.username.data.strip().lower()
        user = User.query.filter(
            (func.lower(User.username) == identifier) | (func.lower(User.email) == identifier)
        ).first()
        if user and user.is_admin and user.check_password(form.password.data):
            login_user(user)
            session.permanent = True
            log_activity(f"Admin logged in: {user.username}")
            return redirect(url_for("admin_dashboard"))
        flash("Invalid admin credentials.", "danger")
    return render_template("admin_login.html", form=form)


@app.route("/logout")
@login_required
def logout():
    log_activity(f"User logged out: {current_user.username}")
    logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Dashboard
# ---------------------------------------------------------------------------
@app.route("/dashboard")
@login_required
def dashboard():
    total_users = User.query.filter_by(role="user").count()
    total_predictions = Prediction.query.filter_by(user_id=current_user.id).count()
    recent = (Prediction.query.filter_by(user_id=current_user.id)
              .order_by(Prediction.created_at.desc()).limit(5).all())

    avg_bmi_row = db.session.query(func.avg(Prediction.bmi)).filter_by(user_id=current_user.id).scalar()
    avg_bmi = round(avg_bmi_row, 1) if avg_bmi_row else 0

    high_risk_count = Prediction.query.filter_by(user_id=current_user.id, risk_level="High").count()

    return render_template(
        "dashboard.html",
        total_users=total_users,
        total_predictions=total_predictions,
        recent=recent,
        avg_bmi=avg_bmi,
        high_risk_count=high_risk_count,
    )


# ---------------------------------------------------------------------------
# Prediction
# ---------------------------------------------------------------------------
@app.route("/predict", methods=["GET", "POST"])
@login_required
def predict():
    form = PredictForm()
    live_bmi = None
    if request.method == "POST" and form.validate_on_submit():
        data = {
            "age": form.age.data,
            "gender": form.gender.data,
            "height": form.height.data,
            "weight": form.weight.data,
            "family_history": form.family_history.data,
            "favc": form.favc.data,
            "fcvc": int(form.fcvc.data),
            "ncp": int(form.ncp.data),
            "caec": form.caec.data,
            "smoke": form.smoke.data,
            "ch2o": form.ch2o.data,
            "scc": form.scc.data,
            "faf": int(form.faf.data),
            "tue": int(form.tue.data),
            "calc": form.calc.data,
            "mtrans": form.mtrans.data,
            "sleep_hours": form.sleep_hours.data,
            "daily_calories": form.daily_calories.data,
            "fastfood_per_week": form.fastfood_per_week.data,
        }
        try:
            result = predict_obesity(data)
        except Exception as e:
            flash(f"Prediction failed: {e}", "danger")
            return render_template("predict.html", form=form)

        pred = Prediction(
            user_id=current_user.id,
            age=data["age"], gender=data["gender"], height=data["height"], weight=data["weight"],
            bmi=result["bmi"],
            family_history=data["family_history"], favc=data["favc"], fcvc=data["fcvc"],
            ncp=data["ncp"], caec=data["caec"], smoke=data["smoke"], ch2o=data["ch2o"],
            scc=data["scc"], faf=data["faf"], tue=data["tue"], calc=data["calc"],
            mtrans=data["mtrans"], sleep_hours=data["sleep_hours"],
            daily_calories=data["daily_calories"], fastfood_per_week=data["fastfood_per_week"],
            predicted_category=result["category"], risk_level=result["risk_level"],
            confidence=result["confidence"], probabilities=json.dumps(result["probabilities"]),
        )
        db.session.add(pred)
        db.session.commit()
        log_activity(f"Prediction created (#{pred.id}) category={result['category']}")
        return redirect(url_for("result", prediction_id=pred.id))

    if form.height.data and form.weight.data:
        live_bmi = calculate_bmi(form.weight.data, form.height.data)
    return render_template("predict.html", form=form, live_bmi=live_bmi)


@app.route("/result/<int:prediction_id>")
@login_required
def result(prediction_id):
    pred = db.session.get(Prediction, prediction_id)
    if not pred or (pred.user_id != current_user.id and not current_user.is_admin):
        abort(404)
    recs = get_recommendations(pred.predicted_category, pred.bmi)
    return render_template("result.html", pred=pred, recs=recs,
                            probabilities=pred.probabilities_dict())


# ---------------------------------------------------------------------------
# History
# ---------------------------------------------------------------------------
@app.route("/history")
@login_required
def history():
    query = Prediction.query.filter_by(user_id=current_user.id)

    search = request.args.get("search", "").strip()
    date_from = request.args.get("date_from", "")
    date_to = request.args.get("date_to", "")
    risk = request.args.get("risk", "")

    if search:
        query = query.filter(Prediction.predicted_category.ilike(f"%{search}%"))
    if risk:
        query = query.filter(Prediction.risk_level == risk)
    if date_from:
        try:
            df = datetime.strptime(date_from, "%Y-%m-%d")
            query = query.filter(Prediction.created_at >= df)
        except ValueError:
            pass
    if date_to:
        try:
            dt_ = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
            query = query.filter(Prediction.created_at < dt_)
        except ValueError:
            pass

    records = query.order_by(Prediction.created_at.desc()).all()
    return render_template("history.html", records=records, search=search,
                            date_from=date_from, date_to=date_to, risk=risk)


@app.route("/history/delete/<int:prediction_id>", methods=["POST"])
@login_required
def delete_history(prediction_id):
    pred = db.session.get(Prediction, prediction_id)
    if not pred or pred.user_id != current_user.id:
        abort(404)
    db.session.delete(pred)
    db.session.commit()
    log_activity(f"Deleted prediction #{prediction_id}")
    flash("Prediction record deleted.", "info")
    return redirect(url_for("history"))


@app.route("/history/export/excel")
@login_required
def export_excel():
    import pandas as pd
    records = (Prediction.query.filter_by(user_id=current_user.id)
               .order_by(Prediction.created_at.desc()).all())
    rows = [{
        "Date": p.created_at.strftime("%Y-%m-%d %H:%M"),
        "Age": p.age, "Gender": p.gender, "Height(cm)": p.height, "Weight(kg)": p.weight,
        "BMI": p.bmi, "Predicted Category": category_label(p.predicted_category),
        "Risk Level": p.risk_level, "Confidence(%)": p.confidence,
    } for p in records]
    df = pd.DataFrame(rows)
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Prediction History")
    buf.seek(0)
    log_activity("Exported history to Excel")
    return send_file(buf, as_attachment=True, download_name="prediction_history.xlsx",
                      mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


@app.route("/history/export/pdf")
@login_required
def export_pdf():
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    records = (Prediction.query.filter_by(user_id=current_user.id)
               .order_by(Prediction.created_at.desc()).all())

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [Paragraph(f"Prediction History Report - {current_user.full_name}", styles["Title"]),
                Spacer(1, 0.5 * cm)]

    data = [["Date", "Age", "Gender", "BMI", "Category", "Risk", "Confidence"]]
    for p in records:
        data.append([
            p.created_at.strftime("%Y-%m-%d"), p.age, p.gender, p.bmi,
            category_label(p.predicted_category), p.risk_level, f"{p.confidence}%"
        ])

    table = Table(data, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0d6efd")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.whitesmoke, colors.white]),
    ]))
    elements.append(table)
    doc.build(elements)
    buf.seek(0)
    log_activity("Exported history to PDF")
    return send_file(buf, as_attachment=True, download_name="prediction_history.pdf",
                      mimetype="application/pdf")


@app.route("/result/<int:prediction_id>/download")
@login_required
def download_result_pdf(prediction_id):
    from reportlab.lib.pagesizes import A4
    from reportlab.lib import colors
    from reportlab.lib.units import cm
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    from reportlab.lib.styles import getSampleStyleSheet

    pred = db.session.get(Prediction, prediction_id)
    if not pred or (pred.user_id != current_user.id and not current_user.is_admin):
        abort(404)
    recs = get_recommendations(pred.predicted_category, pred.bmi)

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = [
        Paragraph("AI Obesity Prediction Report", styles["Title"]),
        Spacer(1, 0.3 * cm),
        Paragraph(f"Generated for: {current_user.full_name} on {datetime.utcnow().strftime('%Y-%m-%d')}",
                   styles["Normal"]),
        Spacer(1, 0.5 * cm),
    ]

    info = [
        ["BMI", pred.bmi], ["Predicted Category", category_label(pred.predicted_category)],
        ["Risk Level", pred.risk_level], ["Confidence", f"{pred.confidence}%"],
        ["Age", pred.age], ["Gender", pred.gender],
        ["Height (cm)", pred.height], ["Weight (kg)", pred.weight],
    ]
    t = Table(info, colWidths=[6 * cm, 8 * cm])
    t.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#e9f2ff")),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
    ]))
    elements += [t, Spacer(1, 0.5 * cm)]

    elements.append(Paragraph("Diet Recommendations", styles["Heading3"]))
    for d in recs["diet"]:
        elements.append(Paragraph(f"- {d}", styles["Normal"]))
    elements.append(Spacer(1, 0.3 * cm))

    elements.append(Paragraph("Exercise Recommendations", styles["Heading3"]))
    for e in recs["exercise"]:
        elements.append(Paragraph(f"- {e}", styles["Normal"]))
    elements.append(Spacer(1, 0.3 * cm))

    elements.append(Paragraph("Water Intake Recommendation", styles["Heading3"]))
    elements.append(Paragraph(recs["water"], styles["Normal"]))

    doc.build(elements)
    buf.seek(0)
    log_activity(f"Downloaded PDF report for prediction #{prediction_id}")
    return send_file(buf, as_attachment=True, download_name=f"obesity_report_{prediction_id}.pdf",
                      mimetype="application/pdf")


# ---------------------------------------------------------------------------
# Admin panel
# ---------------------------------------------------------------------------
@app.route("/admin")
@login_required
@admin_required
def admin_dashboard():
    total_users = User.query.filter_by(role="user").count()
    total_predictions = Prediction.query.count()
    high_risk = Prediction.query.filter_by(risk_level="High").count()
    recent_logs = ActivityLog.query.order_by(ActivityLog.created_at.desc()).limit(10).all()
    return render_template("admin.html", total_users=total_users,
                            total_predictions=total_predictions, high_risk=high_risk,
                            recent_logs=recent_logs)


@app.route("/admin/users")
@login_required
@admin_required
def admin_users():
    users = User.query.filter_by(role="user").order_by(User.created_at.desc()).all()
    return render_template("admin_users.html", users=users)


@app.route("/admin/users/delete/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_delete_user(user_id):
    user = db.session.get(User, user_id)
    if not user or user.is_admin:
        abort(404)
    db.session.delete(user)
    db.session.commit()
    log_activity(f"Admin deleted user #{user_id}")
    flash("User deleted.", "info")
    return redirect(url_for("admin_users"))


@app.route("/admin/users/toggle/<int:user_id>", methods=["POST"])
@login_required
@admin_required
def admin_toggle_user(user_id):
    user = db.session.get(User, user_id)
    if not user or user.is_admin:
        abort(404)
    user.is_active_flag = not user.is_active_flag
    db.session.commit()
    flash(f"User {'activated' if user.is_active_flag else 'deactivated'}.", "info")
    return redirect(url_for("admin_users"))


@app.route("/admin/reports")
@login_required
@admin_required
def admin_reports():
    predictions = Prediction.query.order_by(Prediction.created_at.desc()).limit(200).all()
    return render_template("admin_reports.html", predictions=predictions)


# ---------------------------------------------------------------------------
# Chart data endpoints (JSON, consumed by Chart.js)
# ---------------------------------------------------------------------------
@app.route("/api/charts/category-distribution")
@login_required
def chart_category_distribution():
    q = db.session.query(Prediction.predicted_category, func.count(Prediction.id))
    if not current_user.is_admin:
        q = q.filter(Prediction.user_id == current_user.id)
    data = q.group_by(Prediction.predicted_category).all()
    return jsonify({"labels": [category_label(d[0]) for d in data], "values": [d[1] for d in data]})


@app.route("/api/charts/gender-comparison")
@login_required
def chart_gender_comparison():
    q = db.session.query(Prediction.gender, func.count(Prediction.id))
    if not current_user.is_admin:
        q = q.filter(Prediction.user_id == current_user.id)
    data = q.group_by(Prediction.gender).all()
    return jsonify({"labels": [d[0] for d in data], "values": [d[1] for d in data]})


@app.route("/api/charts/age-distribution")
@login_required
def chart_age_distribution():
    q = Prediction.query if current_user.is_admin else Prediction.query.filter_by(user_id=current_user.id)
    ages = [p.age for p in q.all()]
    bins = {"0-18": 0, "19-30": 0, "31-45": 0, "46-60": 0, "60+": 0}
    for a in ages:
        if a <= 18:
            bins["0-18"] += 1
        elif a <= 30:
            bins["19-30"] += 1
        elif a <= 45:
            bins["31-45"] += 1
        elif a <= 60:
            bins["46-60"] += 1
        else:
            bins["60+"] += 1
    return jsonify({"labels": list(bins.keys()), "values": list(bins.values())})


@app.route("/api/charts/monthly-trend")
@login_required
def chart_monthly_trend():
    q = Prediction.query if current_user.is_admin else Prediction.query.filter_by(user_id=current_user.id)
    records = q.all()
    counts = {}
    for p in records:
        key = p.created_at.strftime("%Y-%m")
        counts[key] = counts.get(key, 0) + 1
    labels = sorted(counts.keys())
    return jsonify({"labels": labels, "values": [counts[l] for l in labels]})


@app.route("/api/charts/bmi-stats")
@login_required
def chart_bmi_stats():
    q = Prediction.query if current_user.is_admin else Prediction.query.filter_by(user_id=current_user.id)
    bmis = [p.bmi for p in q.all()]
    buckets = {"Underweight (<18.5)": 0, "Normal (18.5-25)": 0, "Overweight (25-30)": 0, "Obese (30+)": 0}
    for b in bmis:
        if b < 18.5:
            buckets["Underweight (<18.5)"] += 1
        elif b < 25:
            buckets["Normal (18.5-25)"] += 1
        elif b < 30:
            buckets["Overweight (25-30)"] += 1
        else:
            buckets["Obese (30+)"] += 1
    return jsonify({"labels": list(buckets.keys()), "values": list(buckets.values())})


# ---------------------------------------------------------------------------
# REST API for external / programmatic predictions
# ---------------------------------------------------------------------------
@app.route("/api/predict", methods=["POST"])
@csrf.exempt
def api_predict():
    """
    REST API endpoint. Requires an API key header for simplicity:
        X-API-KEY: <user's API key>  (demo: any logged-in session also works)
    Body: JSON with the same fields as the prediction form.
    """
    api_key = request.headers.get("X-API-KEY")
    user = None
    if api_key:
        # Demo-simple: API key = "uid:<user_id>" issued out of band.
        # In production, store per-user API keys in the DB.
        if api_key.startswith("uid:"):
            try:
                user = db.session.get(User, int(api_key.split(":")[1]))
            except (ValueError, IndexError):
                user = None
    elif current_user.is_authenticated:
        user = current_user

    if not user:
        return jsonify({"error": "Unauthorized. Provide a valid X-API-KEY header or login."}), 401

    payload = request.get_json(silent=True) or {}
    required = ["age", "gender", "height", "weight"]
    missing = [f for f in required if f not in payload]
    if missing:
        return jsonify({"error": f"Missing required fields: {missing}"}), 400

    try:
        result = predict_obesity(payload)
    except Exception as e:
        return jsonify({"error": str(e)}), 400

    save = payload.get("save", True)
    if save:
        pred = Prediction(
            user_id=user.id, age=payload["age"], gender=payload["gender"],
            height=payload["height"], weight=payload["weight"], bmi=result["bmi"],
            family_history=payload.get("family_history", "no"), favc=payload.get("favc", "no"),
            fcvc=payload.get("fcvc", 2), ncp=payload.get("ncp", 3), caec=payload.get("caec", "Sometimes"),
            smoke=payload.get("smoke", "no"), ch2o=payload.get("ch2o", 2), scc=payload.get("scc", "no"),
            faf=payload.get("faf", 1), tue=payload.get("tue", 1), calc=payload.get("calc", "no"),
            mtrans=payload.get("mtrans", "Public_Transportation"),
            sleep_hours=payload.get("sleep_hours", 7), daily_calories=payload.get("daily_calories", 2000),
            fastfood_per_week=payload.get("fastfood_per_week", 1),
            predicted_category=result["category"], risk_level=result["risk_level"],
            confidence=result["confidence"], probabilities=json.dumps(result["probabilities"]),
        )
        db.session.add(pred)
        db.session.commit()
        result["prediction_id"] = pred.id

    return jsonify(result), 200


# ---------------------------------------------------------------------------
# Misc / error handlers
# ---------------------------------------------------------------------------
@app.route("/toggle-theme", methods=["POST"])
def toggle_theme():
    session["theme"] = "dark" if session.get("theme") != "dark" else "light"
    return jsonify({"theme": session["theme"]})


@app.context_processor
def inject_theme():
    return {"theme": session.get("theme", "light")}


@app.errorhandler(404)
def not_found(e):
    return render_template("errors/404.html"), 404


@app.errorhandler(500)
def server_error(e):
    return render_template("errors/500.html"), 500


# ---------------------------------------------------------------------------
# Database bootstrap (create tables + seed default admin)
# ---------------------------------------------------------------------------
def bootstrap_db():
    db.create_all()
    if not User.query.filter_by(role="admin").first():
        admin = User(
            full_name="System Administrator",
            email="admin@obesityai.local",
            username="admin",
            role="admin",
        )
        admin.set_password("Admin@123")
        db.session.add(admin)
        db.session.commit()
        print("Default admin created -> username: admin / password: Admin@123 (please change it)")


with app.app_context():
    bootstrap_db()


if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0", port=5000)
