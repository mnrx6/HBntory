"""Stock mutations and restricted read queries for the employee UI and MCP."""
from sqlalchemy import select
from .models import Branch, Stock, User


def employee(db, user_id, lock=False):
    query = select(User).where(User.id == user_id)
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    user = db.scalar(query)
    if not user or not user.is_active or user.role != "common" or user.branch_id is None:
        raise PermissionError("An active branch employee is required.")
    return user


def change_stock(db, user_id, product_id, amount, operation):
    if type(amount) is not int or not 0 < amount <= 2147483647:
        raise ValueError("Enter a positive whole number.")
    if operation not in ("add", "remove"):
        raise ValueError("Unknown operation.")
    user = employee(db, user_id, lock=True)
    # This lock also serializes the first insert for a new branch/product pair.
    db.scalar(select(Branch).where(Branch.id == user.branch_id).with_for_update())
    row = db.get(Stock, (user.branch_id, product_id), with_for_update=True)
    current = row.quantity if row else 0
    if operation == "add":
        remaining = current + amount
    else:
        remaining = current - amount
    if remaining < 0:
        raise ValueError("Insufficient stock.")
    if remaining > 2147483647:
        raise ValueError("Quantity exceeds storage capacity.")
    if row is None:
        db.add(Stock(branch_id=user.branch_id, product_id=product_id, quantity=remaining))
    else:
        row.quantity = remaining
    return remaining


def list_branches(db):
    return [dict(r) for r in db.execute(select(Branch.id, Branch.name).order_by(Branch.id)).mappings()]


def get_stock_by_branch(db, branch_id):
    if db.get(Branch, branch_id) is None:
        raise LookupError("Unknown branch.")
    query = select(Stock.product_id, Stock.quantity).where(
        Stock.branch_id == branch_id, Stock.quantity > 0).order_by(Stock.product_id)
    return [dict(r) for r in db.execute(query).mappings()]


def get_stock_by_product(db, product_id):
    query = select(Branch.id, Branch.name, Stock.quantity).join(Stock).where(
        Stock.product_id == product_id, Stock.quantity > 0).order_by(Branch.id)
    return [dict(r) for r in db.execute(query).mappings()]


def get_quantity(db, branch_id, product_id):
    row = db.get(Stock, (branch_id, product_id))
    return row.quantity if row else 0
