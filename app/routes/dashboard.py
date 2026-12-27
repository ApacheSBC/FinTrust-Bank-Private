"""Authenticated balance, transfer and account-scoped history."""
from functools import wraps
from flask import Blueprint, flash, redirect, render_template, request, session, url_for
from app.models.store import get_balance, get_history, transfer, parse_amount, format_pounds

dashboard_bp = Blueprint("dashboard", __name__)


def login_required(f):
    @wraps(f)
    def wrapped(*args, **kwargs):
        if not session.get("username"):
            return redirect(url_for("auth.login"))
        return f(*args, **kwargs)
    return wrapped


@dashboard_bp.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    username = session["username"]
    balance = get_balance(username)
    if balance is None:
        session.clear()
        return redirect(url_for("auth.login"))
    if request.method == "POST":
        to_user = (request.form.get("to_user") or "").strip()
        try:
            pence = parse_amount(request.form.get("amount", ""))
        except ValueError as exc:
            flash(str(exc), "error")
        else:
            if not to_user or len(to_user) > 64:
                flash("Choose a valid recipient.", "error")
            else:
                ok, message = transfer(username, to_user, pence)
                flash(message, "success" if ok else "error")
        return redirect(url_for("dashboard.dashboard"), code=303)
    return render_template("dashboard.html", username=username,
                           balance=format_pounds(balance), history=get_history(username),
                           format_pounds=format_pounds)
