"""Admin user management."""

from flask import (
    Blueprint, abort, flash, redirect,
    render_template, request, url_for
)
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from .auth import check_csrf, csrf_token, hasher, require_admin
from .models import Branch, User


def get_employee(db, user_id):
    """Return a common user."""
    user = db.get(User, user_id)

    if user is None or user.role != "common":
        abort(404)

    return user


def save_employee(db, user=None):
    """Create or update a common user."""
    username = request.form.get("username", "").strip()
    password = request.form.get("password", "")
    branch_id = request.form.get("branch_id", type=int)

    if not username or len(username) > 80:
        raise ValueError("Invalid username.")

    if username.lower() == "admin":
        raise ValueError("This username is reserved.")

    if branch_id is None or db.get(Branch, branch_id) is None:
        raise ValueError("Select a valid branch.")

    existing = db.scalar(
        select(User).where(User.username == username)
    )

    if existing and (user is None or existing.id != user.id):
        raise ValueError("Username already exists.")

    if user is None:
        if not password:
            raise ValueError("Password is required.")

        user = User(
            username=username,
            password_hash=hasher.hash(password),
            role="common",
            branch_id=branch_id,
            is_active=True
        )
        db.add(user)
    else:
        user.username = username
        user.branch_id = branch_id

        if password:
            user.password_hash = hasher.hash(password)

    db.flush()


def register_users(app, sessions):
    """Register admin user-management routes."""
    bp = Blueprint("users", __name__)

    @bp.route("/admin")
    def dashboard():
        """Display users."""
        with sessions() as db:
            require_admin(db)
            users = db.scalars(select(User).order_by(User.id)).all()

            return render_template(
                "admin.html",
                users=users,
                csrf=csrf_token()
            )

    @bp.route(
        "/admin/users/new",
        defaults={"user_id": None},
        methods=["GET", "POST"]
    )
    @bp.route("/admin/users/<int:user_id>/edit", methods=["GET", "POST"])
    def user_form(user_id):
        """Create or edit an employee."""
        try:
            with sessions.begin() as db:
                require_admin(db)
                user = get_employee(db, user_id) if user_id is not None else None
                error = None

                if request.method == "POST":
                    check_csrf()

                    try:
                        save_employee(db, user)
                    except ValueError as exc:
                        error = str(exc)
                    else:
                        flash("Employee saved successfully.")
                        return redirect(
                            url_for("users.dashboard"), code=303
                        )

                branches = db.scalars(
                    select(Branch).order_by(Branch.id)
                ).all()

                return render_template(
                    "user_form.html",
                    user=user,
                    branches=branches,
                    error=error,
                    csrf=csrf_token(),
                    back_url=url_for("users.dashboard")
                ), 400 if error else 200

        except IntegrityError:
            abort(409)

    @bp.route("/admin/users/<int:user_id>/disable", methods=["POST"])
    def disable_user(user_id):
        """Soft-delete a common user."""
        with sessions.begin() as db:
            require_admin(db)
            check_csrf()

            user = get_employee(db, user_id)
            user.is_active = False

        flash("Employee disabled successfully.")
        return redirect(url_for("users.dashboard"), code=303)

    @bp.route("/admin/branches/new", methods=["POST"])
    def add_branch():
        """Create a branch for employee assignments."""
        try:
            with sessions.begin() as db:
                require_admin(db)
                check_csrf()
                name = request.form.get("name", "").strip()

                if not name or len(name) > 80:
                    flash("Enter a valid branch name.")
                    return redirect(url_for("users.dashboard"), code=303)

                db.add(Branch(name=name))

        except IntegrityError:
            flash("Branch already exists.")
        else:
            flash("Branch added successfully.")

        return redirect(url_for("users.dashboard"), code=303)

    app.register_blueprint(bp)
