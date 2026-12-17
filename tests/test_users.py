"""Test admin user management."""

import unittest

from argon2 import PasswordHasher
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backoffice.app import create_app
from backoffice.models import Base, Branch, User


class TestUsers(unittest.TestCase):
    """Test employee management operations."""

    def setUp(self):
        """Prepare a temporary database and admin session."""
        self.engine = create_engine("sqlite://")
        Base.metadata.create_all(self.engine)
        self.sessions = sessionmaker(self.engine)
        self.hasher = PasswordHasher()

        with self.sessions.begin() as db:
            db.add(Branch(name="Riyadh"))
            db.add(Branch(name="Al Kharj"))

            db.add(User(
                username="admin",
                role="admin",
                password_hash=self.hasher.hash("admin-test")
            ))

        app = create_app(
            sessions=self.sessions,
            secret_key="test-only"
        )

        app.testing = True
        self.client = app.test_client()

        self.client.get("/login")

        with self.client.session_transaction() as session:
            csrf = session["csrf"]

        self.client.post("/login", data={
            "username": "admin",
            "password": "admin-test",
            "csrf": csrf
        })

        self.client.get("/admin")

        with self.client.session_transaction() as session:
            self.csrf = session["csrf"]

    def tearDown(self):
        """Close the test database."""
        self.engine.dispose()

    def test_employee_management(self):
        """Create, edit and disable an employee."""
        response = self.client.post("/admin/users/new", data={
            "username": "employee1",
            "password": "employee-test",
            "branch_id": 1,
            "csrf": self.csrf
        })

        self.assertEqual(response.status_code, 303)

        with self.sessions() as db:
            user = db.scalar(
                select(User).where(User.username == "employee1")
            )

            self.assertIsNotNone(user)
            self.assertEqual(user.role, "common")
            self.assertEqual(user.branch_id, 1)
            self.assertTrue(user.is_active)
            user_id = user.id

        response = self.client.post(
            f"/admin/users/{user_id}/edit",
            data={
                "username": "employee2",
                "password": "new-password",
                "branch_id": 2,
                "csrf": self.csrf
            }
        )

        self.assertEqual(response.status_code, 303)

        with self.sessions() as db:
            user = db.get(User, user_id)

            self.assertEqual(user.username, "employee2")
            self.assertEqual(user.branch_id, 2)
            self.assertTrue(
                self.hasher.verify(user.password_hash, "new-password")
            )

        response = self.client.post(
            f"/admin/users/{user_id}/disable",
            data={"csrf": self.csrf}
        )

        self.assertEqual(response.status_code, 303)

        with self.sessions() as db:
            user = db.get(User, user_id)
            self.assertFalse(user.is_active)

    def test_invalid_branch(self):
        """Reject an employee without a valid branch."""
        response = self.client.post("/admin/users/new", data={
            "username": "employee3",
            "password": "employee-test",
            "branch_id": 999,
            "csrf": self.csrf
        })

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
