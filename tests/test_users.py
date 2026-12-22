"""Test admin user management."""

import unittest
from unittest.mock import patch

from argon2 import PasswordHasher
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from backoffice.app import create_app
from backoffice.models import Base, Branch, Stock, User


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

        self.app = create_app(
            sessions=self.sessions,
            secret_key="test-only"
        )

        self.app.testing = True
        self.client = self.app.test_client()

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



    def create_employee(self):
        """Create a common user through the admin route."""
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
            return user.id

    def login_employee(self, client, password):
        """Authenticate an employee."""
        client.get("/login")

        with client.session_transaction() as session:
            csrf = session["csrf"]

        return client.post("/login", data={
            "username": "employee1",
            "password": password,
            "csrf": csrf
        })

    def seed_stock(self):
        """Prepare stock for both branches."""
        with self.sessions.begin() as db:
            db.add_all([
                Stock(branch_id=1, product_id=1, quantity=5),
                Stock(branch_id=2, product_id=1, quantity=2)
            ])

    def test_password_and_branch_change(self):
        """Verify password and branch modification."""
        user_id = self.create_employee()
        self.seed_stock()

        employee = self.app.test_client()

        response = self.login_employee(employee, "employee-test")
        self.assertEqual(response.status_code, 303)
        self.assertIn(
            b"Riyadh inventory",
            employee.get("/employee").data
        )

        response = self.client.post(
            f"/admin/users/{user_id}/edit",
            data={
                "username": "employee1",
                "password": "new-password",
                "branch_id": 2,
                "csrf": self.csrf
            }
        )

        self.assertEqual(response.status_code, 303)

        page = employee.get("/employee")
        self.assertEqual(page.status_code, 200)
        self.assertIn(b"Al Kharj inventory", page.data)

        with employee.session_transaction() as session:
            csrf = session["stock_csrf"]

        with patch(
            "backoffice.employee.get_product",
            return_value={"id": 1, "name": "Test product"}
        ):
            response = employee.post("/employee", data={
                "product": "1",
                "quantity": "1",
                "operation": "add",
                "branch_id": 1,
                "csrf": csrf
            })

        self.assertEqual(response.status_code, 303)

        with self.sessions() as db:
            self.assertEqual(db.get(Stock, (1, 1)).quantity, 5)
            self.assertEqual(db.get(Stock, (2, 1)).quantity, 3)

            user = db.get(User, user_id)
            self.assertTrue(user.password_hash.startswith("$argon2id$"))
            self.assertNotEqual(user.password_hash, "new-password")

        fresh_client = self.app.test_client()

        self.assertEqual(
            self.login_employee(
                fresh_client, "employee-test"
            ).status_code, 401
        )

        self.assertEqual(
            self.login_employee(
                fresh_client, "new-password"
            ).status_code, 303
        )

    def test_soft_delete_preserves_stock(self):
        """Disable an employee without deleting stock."""
        user_id = self.create_employee()
        self.seed_stock()

        employee = self.app.test_client()

        self.assertEqual(
            self.login_employee(
                employee, "employee-test"
            ).status_code, 303
        )

        response = self.client.post(
            f"/admin/users/{user_id}/disable",
            data={"csrf": self.csrf}
        )

        self.assertEqual(response.status_code, 303)

        with self.sessions() as db:
            user = db.get(User, user_id)

            self.assertIsNotNone(user)
            self.assertFalse(user.is_active)
            self.assertEqual(db.get(Stock, (1, 1)).quantity, 5)
            self.assertEqual(db.get(Stock, (2, 1)).quantity, 2)

        self.assertIn(
            employee.get("/employee").status_code,
            (401, 403)
        )

        self.assertEqual(
            self.login_employee(
                employee, "employee-test"
            ).status_code, 401
        )

    def test_admin_account_protected(self):
        """Prevent creating or modifying the admin account."""
        response = self.client.post("/admin/users/new", data={
            "username": "admin",
            "password": "other-password",
            "branch_id": 1,
            "csrf": self.csrf
        })

        self.assertEqual(response.status_code, 400)

        with self.sessions() as db:
            admin = db.scalar(
                select(User).where(User.username == "admin")
            )
            admin_id = admin.id

        for action in ("edit", "disable"):
            response = self.client.post(
                f"/admin/users/{admin_id}/{action}",
                data={"csrf": self.csrf}
            )

            self.assertEqual(response.status_code, 404)

        with self.sessions() as db:
            admin = db.get(User, admin_id)

            self.assertTrue(admin.is_active)
            self.assertEqual(admin.role, "admin")
            self.assertTrue(
                self.hasher.verify(admin.password_hash, "admin-test")
            )

    def test_invalid_csrf(self):
        """Reject requests with invalid CSRF tokens."""
        response = self.client.post("/admin/users/new", data={
            "username": "employee1",
            "password": "employee-test",
            "branch_id": 1,
            "csrf": "invalid-token"
        })

        self.assertEqual(response.status_code, 400)

        with self.sessions() as db:
            user = db.scalar(
                select(User).where(User.username == "employee1")
            )

            self.assertIsNone(user)


    def test_add_branch(self):
        """Create a branch and make it available to employees."""
        response = self.client.get("/admin")
        self.assertIn(b"Add Branch", response.data)

        response = self.client.post("/admin/branches/new", data={
            "name": "  Jeddah  ",
            "csrf": self.csrf
        }, follow_redirects=True)

        self.assertIn(b"Branch added successfully.", response.data)

        with self.sessions() as db:
            branch = db.scalar(
                select(Branch).where(Branch.name == "Jeddah")
            )
            self.assertIsNotNone(branch)
            branch_id = branch.id
            self.assertIsNone(db.scalar(
                select(Stock).where(Stock.branch_id == branch_id)
            ))

        self.assertIn(
            b"Jeddah", self.client.get("/admin/users/new").data
        )

        response = self.client.post("/admin/users/new", data={
            "username": "jeddah_employee",
            "password": "employee-test",
            "branch_id": branch_id,
            "csrf": self.csrf
        })
        self.assertEqual(response.status_code, 303)

        with self.sessions() as db:
            user = db.scalar(select(User).where(
                User.username == "jeddah_employee"
            ))
            self.assertEqual(user.branch_id, branch_id)

    def test_duplicate_branch(self):
        """Reject a duplicate branch name."""
        response = self.client.post("/admin/branches/new", data={
            "name": "Riyadh",
            "csrf": self.csrf
        }, follow_redirects=True)

        self.assertIn(b"Branch already exists.", response.data)

        with self.sessions() as db:
            branches = db.scalars(select(Branch)).all()
            self.assertEqual(len(branches), 2)

    def test_invalid_branch_name(self):
        """Reject empty and overlong branch names."""
        for name in ("", "   ", "x" * 81):
            response = self.client.post("/admin/branches/new", data={
                "name": name,
                "csrf": self.csrf
            }, follow_redirects=True)
            self.assertIn(b"Enter a valid branch name.", response.data)

        with self.sessions() as db:
            self.assertEqual(len(db.scalars(select(Branch)).all()), 2)

    def test_branch_invalid_csrf(self):
        """Reject branch creation without a valid CSRF token."""
        response = self.client.post("/admin/branches/new", data={
            "name": "Jeddah",
            "csrf": "invalid-token"
        })
        self.assertEqual(response.status_code, 400)

        with self.sessions() as db:
            self.assertEqual(len(db.scalars(select(Branch)).all()), 2)

    def test_branch_permissions(self):
        """Prevent employees and anonymous users from adding branches."""
        self.create_employee()
        employee = self.app.test_client()
        self.login_employee(employee, "employee-test")
        with employee.session_transaction() as session:
            session["csrf"] = "employee-csrf"

        csrf = "employee-csrf"

        response = employee.post("/admin/branches/new", data={
            "name": "Jeddah",
            "csrf": csrf
        })
        self.assertEqual(response.status_code, 403)

        response = self.app.test_client().post(
            "/admin/branches/new", data={"name": "Jeddah"}
        )
        self.assertEqual(response.status_code, 401)

        with self.sessions() as db:
            self.assertEqual(len(db.scalars(select(Branch)).all()), 2)

if __name__ == "__main__":
    unittest.main()
