# 🏥 AI Obesity Prediction System

A full-stack, production-style web application that predicts obesity risk category from
lifestyle and physiological data using a Random Forest machine learning model. Built with
**Flask**, **SQLite** (MySQL-ready), **Bootstrap 5**, **Chart.js**, and **scikit-learn**.

---

## Live Demo:
https://sidhukiran.pythonanywhere.com/


## ✨ Features

- **Authentication**: registration, login/logout, hashed passwords (Werkzeug), separate admin login
- **Dashboard**: live stats, recent predictions, BMI/category charts
- **Prediction Form**: 15+ health & lifestyle inputs, live client-side BMI preview
- **AI Prediction**: Random Forest classifier (compared against a Decision Tree baseline),
  outputs category, confidence %, full probability distribution, and risk level
- **Results Page**: BMI, category, risk level, diet/exercise/water recommendations, downloadable PDF report
- **History**: search, filter by date/risk, delete, export to Excel and PDF
- **Admin Panel**: manage users (enable/disable/delete), platform-wide analytics, activity logs
- **Charts (Chart.js)**: category distribution, BMI stats, gender comparison, age distribution, monthly trend
- **REST API**: `POST /api/predict` for programmatic predictions
- **Security**: CSRF protection, WTForms input validation, parameterized ORM queries (SQL-injection safe),
  Jinja2 auto-escaping (XSS safe), secure session cookies
- **UI**: responsive Bootstrap 5 layout, dark/light mode, Font Awesome icons, loading spinner, animated cards

---

## 📁 Project Structure

```
obesity_project/
│── app.py                  # Main Flask application (routes, auth, admin, API)
│── extensions.py           # Shared Flask extension instances (db, login_manager, csrf)
│── models_db.py            # SQLAlchemy models: User, Prediction, ActivityLog
│── forms.py                # WTForms (registration, login, prediction) with validation
│── model.py                # ML inference helper: loads pickle, predicts, recommendations
│── train_model.py          # Full ML training pipeline (preprocess -> train -> evaluate -> save)
│── schema.sql              # Raw SQL schema (SQLite/MySQL compatible)
│── requirements.txt
│── README.md
│
│── static/
│   ├── css/style.css        # Custom medical-themed styling, dark/light mode
│   └── js/main.js           # Theme toggle, live BMI calc, loading states
│
│── templates/
│   ├── base.html, index.html, login.html, register.html, admin_login.html
│   ├── dashboard.html, predict.html, result.html, history.html
│   ├── admin.html, admin_users.html, admin_reports.html
│   └── errors/404.html, errors/500.html
│
│── models/
│   ├── obesity_model.pkl    # Trained model + encoders + scaler (pickle bundle)
│   └── metrics.json         # Saved evaluation metrics
│
│── dataset/
│   ├── generate_dataset.py  # Synthetic dataset generator
│   └── obesity_dataset.csv  # 5,000-row training dataset
```

---

## 🚀 Installation

### 1. Clone / unzip the project and enter the folder
```bash
cd obesity_project
```

### 2. Create a virtual environment (recommended)
```bash
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```

### 4. (Optional) Regenerate the dataset and retrain the model
The repo already ships with a trained model (`models/obesity_model.pkl`), so this step is
optional unless you want to regenerate everything from scratch:
```bash
cd dataset && python generate_dataset.py && cd ..
python train_model.py
```
This prints Accuracy / Precision / Recall / F1-score / Confusion Matrix and saves the model.

### 5. Run the application
```bash
python app.py
```
The app starts at **http://localhost:5000** and automatically creates the SQLite database
(`obesity_system.db`) and a default admin account on first run:

```
Admin username: admin
Admin password: Admin@123
```
⚠️ **Change this password immediately in production** (e.g., seed a new admin then delete this one
from the database, or add a "change password" flow).

---

## 🗄️ Using MySQL instead of SQLite

1. Install the MySQL driver: `pip install pymysql`
2. Set an environment variable before running:
   ```bash
   export DATABASE_URL="mysql+pymysql://user:password@localhost/obesity_db"
   ```
3. Create the database first: `CREATE DATABASE obesity_db;`
4. Run `python app.py` — tables are auto-created via SQLAlchemy on startup.
   (`schema.sql` is also provided if you prefer to create tables manually via the MySQL CLI.)

---

## 🧠 Machine Learning Pipeline (`train_model.py`)

1. **Load** `dataset/obesity_dataset.csv` (5,000 synthetic but realistically-correlated records)
2. **Handle missing values** — median for numeric columns, mode for categorical columns
3. **Encode categorical variables** — `LabelEncoder` per categorical column + target encoder
4. **Scale numeric features** — `StandardScaler`
5. **Train/test split** — 80/20, stratified by class
6. **Train models** — `DecisionTreeClassifier` (baseline) and `RandomForestClassifier` (production model, 300 trees)
7. **Evaluate** — Accuracy, weighted Precision/Recall/F1, full Confusion Matrix, feature importance
8. **Persist** — model + encoders + scaler bundled together via `pickle` → `models/obesity_model.pkl`

Obesity categories (7 classes): `Insufficient_Weight`, `Normal_Weight`, `Overweight_Level_I`,
`Overweight_Level_II`, `Obesity_Type_I`, `Obesity_Type_II`, `Obesity_Type_III`.

> The bundled dataset is **synthetically generated** (see `dataset/generate_dataset.py`) so the
> project is fully self-contained and runnable offline. For production use, replace it with a
> real, ethically-sourced clinical dataset (e.g., the public UCI "Estimation of Obesity Levels"
> dataset) and retrain.

---

## 🔌 REST API

**POST** `/api/predict`

Headers: `X-API-KEY: uid:<user_id>` (demo scheme) or an authenticated session cookie.

```json
{
  "age": 28, "gender": "Male", "height": 175, "weight": 92,
  "family_history": "yes", "favc": "yes", "fcvc": 2, "ncp": 3,
  "caec": "Sometimes", "smoke": "no", "ch2o": 2.0, "scc": "no",
  "faf": 1, "tue": 3, "calc": "Sometimes", "mtrans": "Automobile",
  "sleep_hours": 6.5, "daily_calories": 2800, "fastfood_per_week": 4,
  "save": true
}
```

Response:
```json
{
  "bmi": 30.04,
  "category": "Obesity_Type_I",
  "confidence": 91.33,
  "risk_level": "High",
  "probabilities": { "...": "..." },
  "prediction_id": 17
}
```

---

## 🔐 Security Notes

- Passwords hashed with Werkzeug's `generate_password_hash` (PBKDF2)
- CSRF protection enabled globally via `Flask-WTF`'s `CSRFProtect`
- All database access goes through SQLAlchemy ORM (parameterized — SQL-injection safe)
- Jinja2 auto-escapes all template output (XSS safe)
- Session cookies: `HttpOnly`, `SameSite=Lax`, 8-hour lifetime (`SESSION_COOKIE_SECURE=True` recommended behind HTTPS)
- Server-side validation via WTForms on every form (`NumberRange`, `Email`, `Length`, `Regexp`, etc.)
- Change `app.config["SECRET_KEY"]` (via the `SECRET_KEY` env var) before deploying

---

## 📊 Charts

Rendered client-side with **Chart.js**, fed by JSON endpoints:
- `/api/charts/category-distribution` — doughnut chart of predicted categories
- `/api/charts/bmi-stats` — BMI bucket bar chart
- `/api/charts/gender-comparison` — pie chart (admin)
- `/api/charts/age-distribution` — bar chart (admin)
- `/api/charts/monthly-trend` — line chart of predictions over time (admin)

---

## 🩺 Disclaimer

This system is built for **educational and demonstration purposes**. Predictions are generated
by a statistical model trained on synthetic data and **must not** be used as a substitute for
professional medical diagnosis, advice, or treatment.

---

## 📄 License

Provided as-is for learning and portfolio purposes. Feel free to adapt and extend.
