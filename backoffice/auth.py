"""Backoffice authentication and authorization."""

import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
from flask import (
    Blueprint, abort, redirect, render_template,
    request, session, url_for
)
from sqlalchemy import select

from .models import User


hasher = PasswordHasher()
dummy_hash = hasher.hash(secrets.token_hex(32))


def verify_password(password_hash, password):
    """Verify a password using Argon2id."""
    try:
        return hasher.verify(password_hash, password)
    except (VerificationError, InvalidHashError):
        return False


def csrf_token():
    """Return the session CSRF token."""
    return session.setdefault("csrf", secrets.token_hex(24))


def check_csrf(keys=("csrf",)):
    """Validate the submitted CSRF token."""
    submitted = request.form.get("csrf", "").encode()

    for key in keys:
        token = session.get(key)

        if token and secrets.compare_digest(token.encode(), submitted):
            return

    abort(400)


def current_user(db):
    """Return the authenticated active user."""
    user_id = session.get("user_id")

    if user_id is None:
        abort(401)

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        session.clear()
        abort(401)

    return user


def require_admin(db):
    """Allow only the administrator to manage users."""
    user = current_user(db)

    if user.role != "admin":
        abort(403)

    return user


def register_auth(app, sessions):
    """Register authentication routes."""
    bp = Blueprint("auth", __name__)

    @bp.route("/", methods=["GET", "POST"])
    @bp.route("/login", methods=["GET", "POST"])
    def login():
        """Authenticate a Backoffice user."""
        if request.method == "POST":
            check_csrf()

            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

            with sessions() as db:
                user = db.scalar(
                    select(User).where(User.username == username)
                )

                password_hash = user.password_hash if user else dummy_hash
                valid = verify_password(password_hash, password)

                if user and user.is_active and valid:
                    session.clear()
                    session["user_id"] = user.id

                    if user.role == "admin":
                        return redirect(
                            url_for("users.dashboard"), code=303
                        )

                    if user.role == "common":
                        return redirect(
                            url_for("employee.dashboard"), code=303
                        )

                    session.clear()
                    abort(403)

            return render_template(
                "login.html",
                csrf=csrf_token(),
                error="Invalid username or password.",
                error_ar="اسم المستخدم أو كلمة المرور غير صحيحة."
            ), 401

        return render_template("login.html", csrf=csrf_token())

    @bp.route("/logout", methods=["POST"])
    def logout():
        """Clear the authenticated session."""
        check_csrf(("csrf", "stock_csrf"))
        session.clear()

        return redirect(url_for("auth.login"), code=303)

    app.register_blueprint(bp)
