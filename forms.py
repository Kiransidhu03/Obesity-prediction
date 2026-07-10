"""
forms.py
--------
Flask-WTF forms: provide server-side input validation (and CSRF protection,
enabled globally via CSRFProtect in app.py) for all user-submitted data.
"""
from flask_wtf import FlaskForm
from wtforms import (
    StringField, PasswordField, IntegerField, FloatField,
    SelectField, SubmitField
)
from wtforms.validators import (
    DataRequired, Email, Length, EqualTo, NumberRange, Regexp
)


class RegisterForm(FlaskForm):
    full_name = StringField("Full Name", validators=[DataRequired(), Length(2, 120)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=150)])
    username = StringField("Username", validators=[
        DataRequired(), Length(3, 80),
        Regexp(r"^[A-Za-z0-9_]+$", message="Username may only contain letters, numbers, underscore.")
    ])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[DataRequired(), EqualTo("password", message="Passwords must match.")]
    )
    submit = SubmitField("Create Account")


class LoginForm(FlaskForm):
    username = StringField("Username or Email", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")


class AdminLoginForm(FlaskForm):
    username = StringField("Admin Username", validators=[DataRequired()])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Admin Login")


class PredictForm(FlaskForm):
    age = IntegerField("Age", validators=[DataRequired(), NumberRange(min=2, max=120)])
    gender = SelectField("Gender", choices=[("Male", "Male"), ("Female", "Female")],
                          validators=[DataRequired()])
    height = FloatField("Height (cm)", validators=[DataRequired(), NumberRange(min=50, max=250)])
    weight = FloatField("Weight (kg)", validators=[DataRequired(), NumberRange(min=10, max=400)])

    family_history = SelectField("Family History of Obesity",
                                  choices=[("yes", "Yes"), ("no", "No")], validators=[DataRequired()])
    favc = SelectField("Frequent High-Calorie Food Consumption",
                        choices=[("yes", "Yes"), ("no", "No")], validators=[DataRequired()])
    fcvc = SelectField("Vegetable Consumption Frequency", choices=[("1", "Low"), ("2", "Medium"), ("3", "High")],
                        validators=[DataRequired()])
    ncp = SelectField("Number of Main Meals / Day", choices=[(str(i), str(i)) for i in range(1, 6)],
                       validators=[DataRequired()])
    caec = SelectField("Snacking Between Meals",
                        choices=[("no", "No"), ("Sometimes", "Sometimes"),
                                 ("Frequently", "Frequently"), ("Always", "Always")],
                        validators=[DataRequired()])
    smoke = SelectField("Smoking Status", choices=[("no", "Non-smoker"), ("yes", "Smoker")],
                         validators=[DataRequired()])
    ch2o = FloatField("Daily Water Intake (liters)", validators=[DataRequired(), NumberRange(min=0, max=10)])
    scc = SelectField("Monitor Calorie Intake", choices=[("yes", "Yes"), ("no", "No")],
                       validators=[DataRequired()])
    faf = SelectField("Physical Activity Level (days/week)",
                       choices=[("0", "None"), ("1", "1-2 days"), ("2", "3-4 days"), ("3", "5+ days")],
                       validators=[DataRequired()])
    tue = SelectField("Daily Screen Time (hours)",
                       choices=[("0", "0-1"), ("1", "1-2"), ("2", "2-3"), ("3", "3-4"), ("4", "4+")],
                       validators=[DataRequired()])
    calc = SelectField("Alcohol Consumption",
                        choices=[("no", "Never"), ("Sometimes", "Sometimes"),
                                 ("Frequently", "Frequently"), ("Always", "Always")],
                        validators=[DataRequired()])
    mtrans = SelectField("Primary Transportation Mode",
                          choices=[("Public_Transportation", "Public Transportation"),
                                   ("Automobile", "Automobile"), ("Walking", "Walking"),
                                   ("Motorbike", "Motorbike"), ("Bike", "Bike")],
                          validators=[DataRequired()])
    sleep_hours = FloatField("Sleep Duration (hours/night)", validators=[DataRequired(), NumberRange(min=0, max=24)])
    daily_calories = IntegerField("Daily Calorie Intake (kcal)",
                                   validators=[DataRequired(), NumberRange(min=500, max=8000)])
    fastfood_per_week = IntegerField("Fast Food Meals / Week",
                                      validators=[DataRequired(), NumberRange(min=0, max=21)])
    submit = SubmitField("Predict Obesity Level")
