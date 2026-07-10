"""
model.py
--------
Loads the trained model bundle (model.py is imported by app.py) and exposes
a single function `predict_obesity(input_dict)` that:
 1. Builds a feature row from raw form input
 2. Encodes categorical values using the saved LabelEncoders
 3. Scales numeric values using the saved StandardScaler
 4. Runs the RandomForest model
 5. Returns the predicted category, confidence, and full probability
    distribution across all classes.
"""

import os
import pickle
import numpy as np

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "models", "obesity_model.pkl")

_bundle = None


def _load_bundle():
    global _bundle
    if _bundle is None:
        with open(MODEL_PATH, "rb") as f:
            _bundle = pickle.load(f)
    return _bundle


def get_risk_level(category: str) -> str:
    """Map an obesity category to a simplified risk level."""
    mapping = {
        "Insufficient_Weight": "Medium",
        "Normal_Weight": "Low",
        "Overweight_Level_I": "Medium",
        "Overweight_Level_II": "Medium",
        "Obesity_Type_I": "High",
        "Obesity_Type_II": "High",
        "Obesity_Type_III": "High",
    }
    return mapping.get(category, "Medium")


def calculate_bmi(weight_kg: float, height_cm: float) -> float:
    h_m = height_cm / 100.0
    if h_m <= 0:
        return 0.0
    return round(weight_kg / (h_m ** 2), 2)


def predict_obesity(data: dict) -> dict:
    """
    data keys expected (raw, human friendly):
      age, gender, height, weight, family_history, favc, fcvc, ncp,
      caec, smoke, ch2o, scc, faf, tue, calc, mtrans,
      sleep_hours, daily_calories, fastfood_per_week
    """
    bundle = _load_bundle()
    model = bundle["model"]
    encoders = bundle["encoders"]
    target_encoder = bundle["target_encoder"]
    scaler = bundle["scaler"]
    feature_cols = bundle["feature_cols"]
    numeric_cols = bundle["numeric_cols"]
    categorical_cols = bundle["categorical_cols"]

    bmi = calculate_bmi(float(data["weight"]), float(data["height"]))

    raw_row = {
        "Age": float(data["age"]),
        "Height": float(data["height"]),
        "Weight": float(data["weight"]),
        "FCVC": float(data.get("fcvc", 2)),
        "NCP": float(data.get("ncp", 3)),
        "CH2O": float(data.get("ch2o", 2)),
        "FAF": float(data.get("faf", 1)),
        "TUE": float(data.get("tue", 1)),
        "SleepHours": float(data.get("sleep_hours", 7)),
        "DailyCalories": float(data.get("daily_calories", 2000)),
        "FastFoodPerWeek": float(data.get("fastfood_per_week", 1)),
        "BMI": bmi,
        "Gender": data.get("gender", "Male"),
        "family_history": data.get("family_history", "no"),
        "FAVC": data.get("favc", "no"),
        "CAEC": data.get("caec", "Sometimes"),
        "SMOKE": data.get("smoke", "no"),
        "SCC": data.get("scc", "no"),
        "CALC": data.get("calc", "no"),
        "MTRANS": data.get("mtrans", "Public_Transportation"),
    }

    # Encode categoricals safely (fallback to most frequent class if unseen)
    encoded = dict(raw_row)
    for col in categorical_cols:
        le = encoders[col]
        val = str(raw_row[col])
        if val not in le.classes_:
            val = le.classes_[0]
        encoded[col] = le.transform([val])[0]

    row = np.array([[encoded[c] for c in feature_cols]], dtype=float)

    # Scale numeric columns only (positions determined by feature_cols order)
    numeric_idx = [feature_cols.index(c) for c in numeric_cols]
    row[:, numeric_idx] = scaler.transform(row[:, numeric_idx])

    probs = model.predict_proba(row)[0]
    pred_idx = int(np.argmax(probs))
    category = target_encoder.inverse_transform([pred_idx])[0]
    confidence = float(round(probs[pred_idx] * 100, 2))

    prob_distribution = {
        target_encoder.inverse_transform([i])[0]: float(round(p * 100, 2))
        for i, p in enumerate(probs)
    }

    return {
        "bmi": bmi,
        "category": category,
        "confidence": confidence,
        "risk_level": get_risk_level(category),
        "probabilities": prob_distribution,
    }


def get_recommendations(category: str, bmi: float) -> dict:
    """Return diet / exercise / water / general recommendations for a category."""
    base_water = "2.5 - 3 liters/day"
    recs = {
        "Insufficient_Weight": {
            "summary": "Your BMI indicates you are underweight. Focus on healthy weight gain.",
            "diet": [
                "Increase calorie intake with nutrient-dense foods (nuts, avocado, whole grains).",
                "Add an extra 300-500 healthy calories/day.",
                "Include protein with every meal (eggs, dairy, legumes, lean meat).",
                "Eat frequent smaller meals if appetite is low."
            ],
            "exercise": [
                "Strength training 3x/week to build lean muscle mass.",
                "Avoid excessive cardio which can burn needed calories.",
                "Include rest days for muscle recovery."
            ],
            "water": base_water,
        },
        "Normal_Weight": {
            "summary": "Great job! Your BMI is within the healthy range.",
            "diet": [
                "Maintain a balanced diet with all food groups.",
                "Keep portion sizes moderate.",
                "Limit processed/fast food to occasional treats.",
                "Stay consistent with meal timing."
            ],
            "exercise": [
                "150 minutes of moderate aerobic activity per week.",
                "Strength training 2x/week to maintain muscle mass.",
                "Stay active throughout the day (walking, stretching)."
            ],
            "water": base_water,
        },
        "Overweight_Level_I": {
            "summary": "You are mildly overweight. Small consistent changes can help.",
            "diet": [
                "Create a modest calorie deficit (~300-500 kcal/day).",
                "Reduce sugary drinks and fast food consumption.",
                "Increase vegetables and fiber intake.",
                "Practice mindful/portion-controlled eating."
            ],
            "exercise": [
                "30 minutes of brisk walking or cardio, 5x/week.",
                "Add 2 days of strength training.",
                "Reduce sedentary screen time."
            ],
            "water": "3 liters/day",
        },
        "Overweight_Level_II": {
            "summary": "You are overweight. A structured plan is recommended.",
            "diet": [
                "Aim for a calorie deficit of 500-750 kcal/day under guidance.",
                "Cut down fried and fast food to once a week or less.",
                "Prioritize whole foods: vegetables, lean protein, whole grains.",
                "Track daily calorie intake."
            ],
            "exercise": [
                "150-250 minutes/week of moderate cardio (cycling, swimming, brisk walking).",
                "Strength training 3x/week.",
                "Consider consulting a fitness professional."
            ],
            "water": "3 - 3.5 liters/day",
        },
        "Obesity_Type_I": {
            "summary": "This indicates Class I Obesity. Please consider professional medical guidance.",
            "diet": [
                "Consult a dietitian for a personalized structured meal plan.",
                "Significantly reduce fast food, fried food, and sugary beverages.",
                "Focus on high-fiber, high-protein, low-glycemic foods.",
                "Monitor daily caloric intake closely."
            ],
            "exercise": [
                "Start with low-impact activities: walking, swimming, cycling.",
                "Gradually build to 200+ minutes/week under supervision.",
                "Combine with resistance training as tolerated."
            ],
            "water": "3.5 liters/day",
        },
        "Obesity_Type_II": {
            "summary": "This indicates Class II Obesity. Medical consultation is strongly advised.",
            "diet": [
                "Work with a healthcare provider / dietitian for a supervised plan.",
                "Eliminate sugary drinks and highly processed food.",
                "Structured meal planning with calorie tracking.",
                "Consider behavioral/nutrition counseling."
            ],
            "exercise": [
                "Begin with low-impact, supervised physical activity.",
                "Increase activity gradually to avoid injury.",
                "Combine with medical weight-management program if advised."
            ],
            "water": "3.5 - 4 liters/day",
        },
        "Obesity_Type_III": {
            "summary": "This indicates Class III (Severe) Obesity. Please seek medical attention promptly.",
            "diet": [
                "Immediate consultation with a physician/bariatric specialist recommended.",
                "Medically supervised nutrition plan is essential.",
                "Avoid unsupervised extreme diets."
            ],
            "exercise": [
                "Physical activity should be introduced gradually and medically supervised.",
                "Low-impact movement (seated exercises, short walks) as a starting point."
            ],
            "water": "As advised by physician (typically 3.5 - 4 liters/day)",
        },
    }
    return recs.get(category, recs["Normal_Weight"])
