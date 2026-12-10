"""Seed missing rows only, without restoring stock or resetting passwords."""
import os
from argon2 import PasswordHasher
from sqlalchemy import select
from .database import connect
from .models import Base, Branch, Stock, User
from .product_api import get_product


def seed(db, product_id):
    for name, quantity in (("Riyadh", 5), ("Al Kharj", 2)):
        branch = db.scalar(select(Branch).where(Branch.name == name))
        if branch is None:
            branch = Branch(name=name)
            db.add(branch)
            db.flush()
        if db.get(Stock, (branch.id, product_id)) is None:
            db.add(Stock(branch_id=branch.id, product_id=product_id, quantity=quantity))
    if db.scalar(select(User.id).where(User.username == "admin")) is None:
        password = os.environ.get("ADMIN_PASSWORD")
        if not password:
            raise ValueError("Set ADMIN_PASSWORD before first initialization.")
        db.add(User(username="admin", role="admin", password_hash=PasswordHasher().hash(password)))


if __name__ == "__main__":
    product = get_product("HB-LAP-1001")
    sessions = connect()
    with sessions.begin() as db:
        Base.metadata.create_all(db.get_bind())
        seed(db, product["id"])
    print("Database initialized.")
