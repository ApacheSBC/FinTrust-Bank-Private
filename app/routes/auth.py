"""Session-based demo login and POST-only logout."""
from flask import Blueprint, current_app, redirect, render_template, request, session, url_for
from app.models.store import verify_user

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if session.get("username"):
            return redirect(url_for("dashboard.dashboard"))
        return render_template("login.html")
    username = (request.form.get("username") or "").strip()
    password = request.form.get("password") or ""
    if not username or not password or len(username) > 64 or len(password) > 1024:
        return render_template("login.html", error="Invalid username or password."), 400
    if not verify_user(username, password):
        current_app.logger.info("event=login_failed")
        return render_template("login.html", error="Invalid username or password."), 401
    session.clear()
    session["username"] = username
    session.permanent = True
    current_app.logger.info("event=login_succeeded")
    return redirect(url_for("dashboard.dashboard"), code=303)


@auth_bp.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("public.index"), code=303)
