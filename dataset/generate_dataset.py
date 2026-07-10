"""
generate_dataset.py
--------------------
Generates a realistic SYNTHETIC obesity dataset for training the ML model.
Based loosely on the structure of the public "Obesity Levels" dataset
(UCI / Kaggle: Estimation of Obesity Levels Based On Eating Habits and
Physical Condition) but produced synthetically here so the project is
fully self-contained and does not require an external download.

Run:
    python generate_dataset.py

Output:
    obesity_dataset.csv  (5000 rows)
"""

import numpy as np
import pandas as pd

np.random.seed(42)

N = 5000

genders = np.random.choice(["Male", "Female"], size=N)
ages = np.random.randint(14, 65, size=N)

# Height in cm, correlated loosely with gender
heights = np.where(
    genders == "Male",
    np.random.normal(172, 7, N),
    np.random.normal(160, 7, N),
)
heights = np.clip(heights, 140, 210)

family_history = np.random.choice(["yes", "no"], size=N, p=[0.55, 0.45])
favc = np.random.choice(["yes", "no"], size=N, p=[0.6, 0.4])  # high caloric food
fcvc = np.random.randint(1, 4, size=N)  # vegetable consumption freq (1-3)
ncp = np.random.randint(1, 5, size=N)  # number of main meals
caec = np.random.choice(["no", "Sometimes", "Frequently", "Always"], size=N,
                         p=[0.1, 0.55, 0.25, 0.10])  # food between meals
smoke = np.random.choice(["yes", "no"], size=N, p=[0.08, 0.92])
ch2o = np.round(np.random.uniform(0.5, 4.0, size=N), 1)  # water intake liters/day
scc = np.random.choice(["yes", "no"], size=N, p=[0.2, 0.8])  # calorie monitoring
faf = np.random.randint(0, 4, size=N)  # physical activity freq (0-3)
tue = np.random.randint(0, 5, size=N)  # screen time hours (0-4)
calc = np.random.choice(["no", "Sometimes", "Frequently", "Always"], size=N,
                         p=[0.35, 0.45, 0.15, 0.05])  # alcohol
mtrans = np.random.choice(
    ["Public_Transportation", "Automobile", "Walking", "Motorbike", "Bike"],
    size=N, p=[0.45, 0.35, 0.12, 0.05, 0.03]
)
sleep_hours = np.round(np.clip(np.random.normal(7, 1.3, N), 3, 12), 1)
daily_calories = np.random.randint(1200, 4200, size=N)
fastfood_per_week = np.random.randint(0, 8, size=N)

# --- Weight is generated from a latent "obesity propensity" score so that
# the resulting label correlates sensibly with the input features ---
propensity = (
    0.9 * (favc == "yes")
    + 0.8 * (family_history == "yes")
    - 0.5 * fcvc
    - 0.6 * faf
    + 0.35 * tue
    + 0.4 * (caec == "Frequently")
    + 0.6 * (caec == "Always")
    + 0.5 * (calc == "Frequently")
    + 0.7 * (calc == "Always")
    + 0.3 * (mtrans == "Automobile")
    - 0.3 * (mtrans == "Walking")
    - 0.3 * (mtrans == "Bike")
    + 0.0009 * (daily_calories - 2000)
    + 0.25 * fastfood_per_week
    - 0.3 * (sleep_hours - 7)
    + np.random.normal(0, 1.0, N)
)

# base BMI around 22, shifted by propensity
bmi_base = 22 + propensity * 3.1
bmi = np.clip(bmi_base + np.random.normal(0, 2.0, N), 14, 55)

heights_m = heights / 100.0
weights = np.round(bmi * (heights_m ** 2), 1)

df = pd.DataFrame({
    "Age": ages,
    "Gender": genders,
    "Height": np.round(heights, 1),
    "Weight": weights,
    "family_history": family_history,
    "FAVC": favc,
    "FCVC": fcvc,
    "NCP": ncp,
    "CAEC": caec,
    "SMOKE": smoke,
    "CH2O": ch2o,
    "SCC": scc,
    "FAF": faf,
    "TUE": tue,
    "CALC": calc,
    "MTRANS": mtrans,
    "SleepHours": sleep_hours,
    "DailyCalories": daily_calories,
    "FastFoodPerWeek": fastfood_per_week,
})

df["BMI"] = np.round(df["Weight"] / ((df["Height"] / 100) ** 2), 2)


def bmi_to_label(b):
    if b < 18.5:
        return "Insufficient_Weight"
    elif b < 25:
        return "Normal_Weight"
    elif b < 27.5:
        return "Overweight_Level_I"
    elif b < 30:
        return "Overweight_Level_II"
    elif b < 35:
        return "Obesity_Type_I"
    elif b < 40:
        return "Obesity_Type_II"
    else:
        return "Obesity_Type_III"


df["ObesityCategory"] = df["BMI"].apply(bmi_to_label)

df.to_csv("obesity_dataset.csv", index=False)
print(f"Generated {len(df)} rows -> obesity_dataset.csv")
print(df["ObesityCategory"].value_counts())
