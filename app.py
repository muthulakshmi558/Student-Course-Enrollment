from flask import Flask, render_template, redirect, url_for, request, flash, session
from flask_sqlalchemy import SQLAlchemy
from flask_login import (
    LoginManager, UserMixin, login_user,
    login_required, logout_user, current_user
)
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime

app = Flask(__name__)
app.config["SECRET_KEY"] = "supersecretkey"
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///enrollment.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"

# ---------------- MODELS ----------------
class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    enrollments = db.relationship("Enrollment", backref="student", lazy=True)

class Course(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)

class Enrollment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False)
    course_id = db.Column(db.Integer, db.ForeignKey("course.id"), nullable=False)
    enrolled_at = db.Column(db.DateTime, default=datetime.utcnow)
    course = db.relationship("Course")

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# ---------------- ROUTES ----------------
@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))

# -------- Register --------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email").strip()
        password = request.form.get("password")
        if User.query.filter_by(email=email).first():
            flash("Email already registered.", "danger")
            return redirect(url_for("register"))
        user = User(email=email, password_hash=generate_password_hash(password, method="pbkdf2:sha256"))
        db.session.add(user)
        db.session.commit()
        flash("Registered successfully. Please login.", "success")
        return redirect(url_for("login"))
    return render_template("register.html")

# -------- Login --------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email").strip()
        password = request.form.get("password")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user)
            flash("Logged in successfully.", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid credentials.", "danger")
    return render_template("login.html")

# -------- Dashboard --------
@app.route("/dashboard")
@login_required
def dashboard():
    enrollments = Enrollment.query.filter_by(user_id=current_user.id).all()
    return render_template("dashboard.html", enrollments=enrollments)

# -------- View Courses --------
@app.route("/courses")
@login_required
def courses():
    courses = Course.query.all()
    return render_template("courses.html", courses=courses)

# -------- Enroll in Course --------
@app.route("/enroll/<int:cid>")
@login_required
def enroll(cid):
    course = Course.query.get_or_404(cid)
    already = Enrollment.query.filter_by(user_id=current_user.id, course_id=cid).first()
    if already:
        flash(f"Already enrolled in {course.name}.", "warning")
    else:
        enrollment = Enrollment(user_id=current_user.id, course_id=cid)
        db.session.add(enrollment)
        db.session.commit()
        flash(f"Successfully enrolled in {course.name}!", "success")
    return redirect(url_for("dashboard"))

# -------- Logout --------
@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.", "info")
    return redirect(url_for("login"))

# ---------------- INIT ----------------
with app.app_context():
    db.create_all()
    # Sample courses if none exist
    if not Course.query.first():
        db.session.add_all([
            Course(name="Python Basics"),
            Course(name="Web Development"),
            Course(name="Data Science"),
            Course(name="Machine Learning")
        ])
        db.session.commit()

if __name__ == "__main__":
    app.run(debug=True)
