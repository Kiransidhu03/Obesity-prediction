"""
models_db.py
------------
SQLAlchemy ORM models: User, Prediction, ActivityLog.
(Named models_db.py to avoid clashing with model.py, the ML helper module.)
"""
import json
from datetime import datetime
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

from extensions import db


class User(db.Model, UserMixin):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="user")  # user | admin
    is_active_flag = db.Column("is_active", db.Boolean, nullable=False, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    predictions = db.relationship("Prediction", backref="user", lazy=True,
                                   cascade="all, delete-orphan")

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    @property
    def is_admin(self):
        return self.role == "admin"

    # Flask-Login uses is_active property; map to our column
    @property
    def is_active(self):
        return self.is_active_flag


class Prediction(db.Model):
    __tablename__ = "predictions"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)

    age = db.Column(db.Integer, nullable=False)
    gender = db.Column(db.String(10), nullable=False)
    height = db.Column(db.Float, nullable=False)
    weight = db.Column(db.Float, nullable=False)
    bmi = db.Column(db.Float, nullable=False)

    family_history = db.Column(db.String(5))
    favc = db.Column(db.String(5))
    fcvc = db.Column(db.Integer)
    ncp = db.Column(db.Integer)
    caec = db.Column(db.String(20))
    smoke = db.Column(db.String(5))
    ch2o = db.Column(db.Float)
    scc = db.Column(db.String(5))
    faf = db.Column(db.Integer)
    tue = db.Column(db.Integer)
    calc = db.Column(db.String(20))
    mtrans = db.Column(db.String(30))
    sleep_hours = db.Column(db.Float)
    daily_calories = db.Column(db.Integer)
    fastfood_per_week = db.Column(db.Integer)

    predicted_category = db.Column(db.String(40), nullable=False)
    risk_level = db.Column(db.String(10), nullable=False)
    confidence = db.Column(db.Float, nullable=False)
    probabilities = db.Column(db.Text)  # JSON string

    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def probabilities_dict(self):
        try:
            return json.loads(self.probabilities or "{}")
        except Exception:
            return {}


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    action = db.Column(db.String(255), nullable=False)
    ip_address = db.Column(db.String(60))
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    user = db.relationship("User", backref="logs", lazy=True)
