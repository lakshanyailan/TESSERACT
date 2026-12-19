
import re
from functools import wraps
from urllib.parse import urlparse

from flask import (
    Blueprint,
    flash,
    g,
    redirect,
    render_template,
    request,
    session,
    url_for
)

from werkzeug.security import (
    check_password_hash,
    generate_password_hash
)

from . import db

bp = Blueprint("auth", __name__)

USERNAME_RE = re.compile(r"^[A-Za-z0-9_]{3,20}$")
EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


def init_app(app):
    app.register_blueprint(bp)


# Check whether the redirect destination is safe
def safe_next(target, default="/"):
    if not target:
        return default

    parsed = urlparse(target)

    if (
        not parsed.netloc
        and target.startswith("/")
        and not target.startswith("//")
        and "\\" not in target
    ):
        return target

    return default


# Load the currently logged-in user
@bp.before_app_request
def load_user():
    uid = session.get("user_id")
    g.user = db.get_user(uid) if uid else None


# Restrict pages to logged-in users
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in first.", "error")

            next_page = (
                request.full_path.rstrip("?")
                if request.method == "GET"
                else "/"
            )

            return redirect(
                url_for("auth.login", next=next_page)
            )

        return view(*args, **kwargs)

    return wrapped


# ---------------- SIGNUP ----------------

@bp.route("/signup", methods=["GET", "POST"])
def signup():

    if g.user:
        return redirect(url_for("auth.profile"))

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm = request.form.get("confirm", "")

        error = None

        if not USERNAME_RE.fullmatch(username):
            error = (
                "Username must be 3 to 20 characters "
                "and contain only letters, numbers or underscores."
            )

        elif not EMAIL_RE.fullmatch(email):
            error = "Enter a valid email address."

        elif len(password) < 8:
            error = "Password must contain at least 8 characters."

        elif password != confirm:
            error = "Passwords do not match."

        elif db.username_or_email_taken(username, email):
            error = "Username or email already exists."

        if error:
            flash(error, "error")
            return render_template("signup.html")

        try:
            password_hash = generate_password_hash(password)

            user_id = db.create_user(
                username,
                email,
                password_hash
            )

            session.clear()
            session["user_id"] = user_id

            flash("Welcome to Ideanet!", "success")

            return redirect(url_for("auth.profile"))

        except Exception:
            flash(
                "Unable to create your account. Please try again.",
                "error"
            )

    return render_template("signup.html")


# ---------------- LOGIN ----------------

@bp.route("/login", methods=["GET", "POST"])
def login():

    if g.user:
        return redirect(url_for("auth.profile"))

    if request.method == "POST":

        identifier = request.form.get("identifier", "").strip()
        password = request.form.get("password", "")

        user = db.find_user(identifier) if identifier else None

        if (
            user
            and check_password_hash(
                user["password_hash"],
                password
            )
        ):

            session.clear()
            session["user_id"] = user["id"]

            next_page = safe_next(
                request.args.get("next"),
                url_for("auth.profile")
            )

            return redirect(next_page)

        flash("Incorrect username or password.", "error")

    return render_template("login.html")


# ---------------- LOGOUT ----------------

@bp.route("/logout", methods=["POST"])
@login_required
def logout():

    session.clear()

    flash("You have logged out successfully.", "success")

    return redirect(url_for("auth.login"))


# ---------------- PROFILE ----------------

@bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():

    if request.method == "POST":

        action = request.form.get("action")

        # Update bio
        if action == "update_profile":

            bio = request.form.get("bio", "").strip()[:300]

            db.set_bio(g.user["id"], bio)

            flash("Profile updated successfully!", "success")

        # Change password
        elif action == "change_password":

            current_password = request.form.get(
                "current_password", ""
            )

            new_password = request.form.get(
                "new_password", ""
            )

            confirm_password = request.form.get(
                "confirm_password", ""
            )

            if not check_password_hash(
                g.user["password_hash"],
                current_password
            ):

                flash("Current password is incorrect.", "error")

            elif len(new_password) < 8:

                flash(
                    "New password must contain at least 8 characters.",
                    "error"
                )

            elif new_password != confirm_password:

                flash("Passwords do not match.", "error")

            else:

                password_hash = generate_password_hash(
                    new_password
                )

                db.set_password(
                    g.user["id"],
                    password_hash
                )

                session.clear()

                flash(
                    "Password changed successfully. Please log in again.",
                    "success"
                )

                return redirect(url_for("auth.login"))

        else:
            flash("Invalid profile action.", "error")

        return redirect(url_for("auth.profile"))

    # Get user's published projects
    projects = db.ideas_by_user(g.user["id"])

    # Refresh user details
    user = db.get_user(g.user["id"])

    return render_template(
        "profile.html",
        user=user,
        projects=projects
    )
