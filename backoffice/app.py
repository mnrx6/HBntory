"""HBntory Backoffice application."""

import os

from flask import Flask

from .auth import register_auth
from .database import connect
from .employee import register_employee
from .users import register_users


def create_app(sessions=None, secret_key=None):
    """Create and configure the Backoffice application."""
    app = Flask(__name__)

    app.config["SECRET_KEY"] = secret_key or os.environ["SECRET_KEY"]
    app.config["SESSION_COOKIE_HTTPONLY"] = True
    app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
    app.config["EMPLOYEE_LOGOUT_ENDPOINT"] = "auth.logout"

    if sessions is None:
        sessions = connect()

    register_auth(app, sessions)
    register_users(app, sessions)
    register_employee(app, sessions)

    return app
