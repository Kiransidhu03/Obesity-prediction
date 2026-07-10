"""
train_model.py
---------------
Full ML training pipeline for the AI Obesity Prediction System.

Steps performed:
 1. Load dataset (dataset/obesity_dataset.csv)
 2. Handle missing values
 3. Encode categorical variables (LabelEncoder per categorical column)
 4. Scale numerical features (StandardScaler)
 5. Train / test split (80/20, stratified)
 6. Train a RandomForestClassifier (also compares against DecisionTree)
 7. Evaluate: Accuracy, Precision, Recall, F1-score, Confusion Matrix
 8. Persist the trained model + encoders + scaler to models/obesity_model.pkl

Run:
    python train_model.py
"""

import os
import pickle
import json

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.metrics import (
    accuracy_score, precision_score, recall_score, f1_score,
    confusion_matrix, classification_report
)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATASET_PATH = os.path.join(BASE_DIR, "dataset", "obesity_dataset.csv")
MODEL_DIR = os.path.join(BASE_DIR, "models")
MODEL_PATH = os.path.join(MODEL_DIR, "obesity_model.pkl")
METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")

os.makedirs(MODEL_DIR, exist_ok=True)

CATEGORICAL_COLS = [
    "Gender", "family_history", "FAVC", "CAEC", "SMOKE", "SCC", "CALC", "MTRANS"
]
NUMERIC_COLS = [
    "Age", "Height", "Weight", "FCVC", "NCP", "CH2O", "FAF", "TUE",
    "SleepHours", "DailyCalories", "FastFoodPerWeek", "BMI"
]
TARGET_COL = "ObesityCategory"


def load_data():
    print("Loading dataset...")
    df = pd.read_csv(DATASET_PATH)
    return df


def preprocess(df):
    print("Handling missing values...")
    # Numeric columns -> fill with median; categorical -> fill with mode
    for col in NUMERIC_COLS:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].median())
    for col in CATEGORICAL_COLS:
        if df[col].isnull().any():
            df[col] = df[col].fillna(df[col].mode()[0])

    print("Encoding categorical variables...")
    encoders = {}
    for col in CATEGORICAL_COLS:
        le = LabelEncoder()
        df[col] = le.fit_transform(df[col].astype(str))
        encoders[col] = le

    target_encoder = LabelEncoder()
    df[TARGET_COL] = target_encoder.fit_transform(df[TARGET_COL].astype(str))

    feature_cols = NUMERIC_COLS + CATEGORICAL_COLS
    X = df[feature_cols]
    y = df[TARGET_COL]

    print("Scaling numerical features...")
    scaler = StandardScaler()
    X_scaled = X.copy()
    X_scaled[NUMERIC_COLS] = scaler.fit_transform(X[NUMERIC_COLS])

    return X_scaled, y, encoders, target_encoder, scaler, feature_cols


def train_and_evaluate(X, y):
    print("Splitting train/test (80/20, stratified)...")
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    print("Training DecisionTreeClassifier (baseline)...")
    dt = DecisionTreeClassifier(max_depth=10, random_state=42)
    dt.fit(X_train, y_train)
    dt_pred = dt.predict(X_test)
    dt_acc = accuracy_score(y_test, dt_pred)
    print(f"  Decision Tree accuracy: {dt_acc:.4f}")

    print("Training RandomForestClassifier (primary model)...")
    rf = RandomForestClassifier(
        n_estimators=300,
        max_depth=14,
        min_samples_split=4,
        random_state=42,
        n_jobs=-1,
    )
    rf.fit(X_train, y_train)
    rf_pred = rf.predict(X_test)

    metrics = {
        "accuracy": accuracy_score(y_test, rf_pred),
        "precision_weighted": precision_score(y_test, rf_pred, average="weighted", zero_division=0),
        "recall_weighted": recall_score(y_test, rf_pred, average="weighted", zero_division=0),
        "f1_weighted": f1_score(y_test, rf_pred, average="weighted", zero_division=0),
        "decision_tree_accuracy": dt_acc,
    }

    cm = confusion_matrix(y_test, rf_pred).tolist()
    report = classification_report(y_test, rf_pred, zero_division=0, output_dict=True)

    print("\n=== Random Forest Evaluation ===")
    print(f"Accuracy : {metrics['accuracy']:.4f}")
    print(f"Precision: {metrics['precision_weighted']:.4f}")
    print(f"Recall   : {metrics['recall_weighted']:.4f}")
    print(f"F1-score : {metrics['f1_weighted']:.4f}")
    print("Confusion Matrix:")
    print(np.array(cm))

    return rf, metrics, cm, report, X_train.columns.tolist()


def main():
    df = load_data()
    X, y, encoders, target_encoder, scaler, feature_cols = preprocess(df)
    model, metrics, cm, report, columns = train_and_evaluate(X, y)

    # Feature importance
    importance = dict(zip(columns, model.feature_importances_.tolist()))
    importance = dict(sorted(importance.items(), key=lambda x: x[1], reverse=True))

    bundle = {
        "model": model,
        "encoders": encoders,
        "target_encoder": target_encoder,
        "scaler": scaler,
        "feature_cols": feature_cols,
        "numeric_cols": NUMERIC_COLS,
        "categorical_cols": CATEGORICAL_COLS,
    }

    with open(MODEL_PATH, "wb") as f:
        pickle.dump(bundle, f)
    print(f"\nModel saved to {MODEL_PATH}")

    metrics_out = {
        "accuracy": metrics["accuracy"],
        "precision": metrics["precision_weighted"],
        "recall": metrics["recall_weighted"],
        "f1_score": metrics["f1_weighted"],
        "decision_tree_accuracy": metrics["decision_tree_accuracy"],
        "confusion_matrix": cm,
        "classes": target_encoder.classes_.tolist(),
        "feature_importance": importance,
    }
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics_out, f, indent=2)
    print(f"Metrics saved to {METRICS_PATH}")


if __name__ == "__main__":
    main()
