"""Test authentication and authorization."""

import unittest

from argon2 import PasswordHasher
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backoffice.app import create_app
from backoffice.models import Base, Branch, User


class TestAuth(unittest.TestCase):
    """Test login, logout and user permissions."""

    def setUp(self):
        """Prepare a temporary database."""
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(self.engine)

        hasher = PasswordHasher()

        with self.sessions.begin() as db:
            branch = Branch(name="Riyadh")
            db.add(branch)
            db.flush()

            db.add_all([
                User(
                    username="admin",
                    password_hash=hasher.hash("admin-test"),
                    role="admin"
                ),
                User(
                    username="employee",
                    password_hash=hasher.hash("employee-test"),
                    role="common",
                    branch_id=branch.id
                ),
                User(
                    username="disabled",
                    password_hash=hasher.hash("disabled-test"),
                    role="common",
                    branch_id=branch.id,
                    is_active=False
                )
            ])

        app = create_app(
            sessions=self.sessions,
            secret_key="test-only"
        )

        app.testing = True
        self.client = app.test_client()

    def tearDown(self):
        """Close the test database."""
        self.engine.dispose()

    def login(self, username, password):
        """Send a login request."""
        self.client.get("/login")

        with self.client.session_transaction() as session:
            csrf = session["csrf"]

        return self.client.post("/login", data={
            "username": username,
            "password": password,
            "csrf": csrf
        })

    def test_admin_login(self):
        """Allow the admin to access user management."""
        response = self.login("admin", "admin-test")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            self.client.get("/admin").status_code, 200
        )

    def test_invalid_password(self):
        """Reject an incorrect password."""
        response = self.login("admin", "wrong-password")
        self.assertEqual(response.status_code, 401)

    def test_disabled_user(self):
        """Reject login from a disabled account."""
        response = self.login("disabled", "disabled-test")
        self.assertEqual(response.status_code, 401)

    def test_anonymous_access(self):
        """Prevent access without authentication."""
        self.assertEqual(
            self.client.get("/admin").status_code, 401
        )
        self.assertEqual(
            self.client.get("/employee").status_code, 401
        )

    def test_common_permissions(self):
        """Prevent employees from managing users."""
        response = self.login("employee", "employee-test")

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            self.client.get("/admin").status_code, 403
        )
        self.assertEqual(
            self.client.get("/admin/users/new").status_code, 403
        )


    def test_common_post_permissions(self):
        """Reject direct admin operations from employees."""
        self.login("employee", "employee-test")

        for url in (
            "/admin/users/new",
            "/admin/users/1/edit",
            "/admin/users/1/disable"
        ):
            response = self.client.post(url)
            self.assertEqual(response.status_code, 403)

    def test_admin_stock_access(self):
        """Prevent the admin from managing stock."""
        self.login("admin", "admin-test")

        self.assertEqual(
            self.client.get("/employee").status_code, 403
        )

        response = self.client.post("/employee", data={
            "product": "1",
            "quantity": "1",
            "operation": "add"
        })
        self.assertEqual(response.status_code, 403)

    def test_disabled_session(self):
        """Reject an existing session after account disabling."""
        self.login("employee", "employee-test")

        with self.sessions.begin() as db:
            user = db.scalar(
                select(User).where(User.username == "employee")
            )
            user.is_active = False

        response = self.client.get("/employee")
        self.assertIn(response.status_code, (401, 403))

    def test_logout(self):
        """Clear the session after logout."""
        self.login("admin", "admin-test")
        self.client.get("/admin")

        with self.client.session_transaction() as session:
            csrf = session["csrf"]

        response = self.client.post("/logout", data={
            "csrf": csrf
        })

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            self.client.get("/admin").status_code, 401
        )

    def test_employee_logout(self):
        """Allow the employee to sign out."""
        response = self.login("employee", "employee-test")
        self.assertEqual(response.status_code, 303)

        response = self.client.get("/employee")
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Sign out", response.data)

        with self.client.session_transaction() as session:
            csrf = session["stock_csrf"]

        response = self.client.post("/logout", data={
            "csrf": "invalid-token"
        })

        self.assertEqual(response.status_code, 400)

        response = self.client.post("/logout", data={
            "csrf": csrf
        })

        self.assertEqual(response.status_code, 303)
        self.assertEqual(
            self.client.get("/employee").status_code, 401
        )
if __name__ == "__main__":
    unittest.main()
