import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, URL, text

load_dotenv()

DATABASE_URL = URL.create(
    drivername="mysql+pymysql",
    username=os.getenv("MYSQL_USER"),
    password=os.getenv("MYSQL_PASSWORD"),
    host=os.getenv("MYSQL_HOST"),
    port=int(os.getenv("MYSQL_PORT", "3307")),
    database=os.getenv("MYSQL_DATABASE")
)

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True
)

def list_branches():
    with engine.connect() as connection:
        result = connection.execute(
            text("SELECT id, name FROM branches")
        )

        return [dict(row) for row in result.mappings()]


def get_stock_by_id(product_id: int):
    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT branches.id, branches.name, stock.quantity
                FROM stock
                JOIN branches ON stock.branch_id = branches.id
                WHERE stock.product_id = :product_id
                AND stock.quantity > 0
            """),
            {"product_id": product_id}
        )

        return [dict(row) for row in result.mappings()]


def get_stock_by_branch(branch_id: int):
    with engine.connect() as connection:

        branch = connection.execute(
            text("SELECT id FROM branches WHERE id = :branch_id"),
            {"branch_id": branch_id}
        ).scalar_one_or_none()

        if branch is None:
            return {"error": "Branch not found"}

        result = connection.execute(
            text("""
                SELECT product_id, quantity
                FROM stock
                WHERE branch_id = :branch_id
                AND quantity > 0
            """),
            {"branch_id": branch_id}
        )

        return [dict(row) for row in result.mappings()]


def check_shopping_list(items: list[dict[str, int]]):
    if not items:
        return {"error": "Shopping list is empty"}

    requested = {}

    for item in items:
        product_id = item.get("product_id")
        quantity = item.get("quantity")

        if type(product_id) is not int or product_id <= 0:
            return {"error": "Invalid product ID"}

        if type(quantity) is not int or quantity <= 0:
            return {"error": "Invalid quantity"}

        requested[product_id] = requested.get(product_id, 0) + quantity

    with engine.connect() as connection:
        result = connection.execute(
            text("""
                SELECT branches.id AS branch_id,
                       branches.name AS branch_name,
                       stock.product_id,
                       stock.quantity
                FROM stock
                JOIN branches ON stock.branch_id = branches.id
                WHERE stock.quantity > 0
                ORDER BY branches.id
            """)
        )

        branches = {}

        for row in result.mappings():
            branch_id = row["branch_id"]

            if branch_id not in branches:
                branches[branch_id] = {
                    "name": row["branch_name"],
                    "stock": {}
                }

            branches[branch_id]["stock"][row["product_id"]] = row["quantity"]

    selected_branches = branches

    for branch_id, branch in branches.items():
        if all(
            branch["stock"].get(product_id, 0) >= quantity
            for product_id, quantity in requested.items()
        ):
            selected_branches = {branch_id: branch}
            break

    allocation = []
    shortages = []

    for product_id, quantity in requested.items():
        remaining = quantity

        for branch_id, branch in selected_branches.items():
            available = branch["stock"].get(product_id, 0)
            take = min(available, remaining)

            if take > 0:
                allocation.append({
                    "branch_id": branch_id,
                    "branch_name": branch["name"],
                    "product_id": product_id,
                    "quantity": take
                })

                remaining -= take

            if remaining == 0:
                break

        if remaining > 0:
            shortages.append({
                "product_id": product_id,
                "missing_quantity": remaining
            })

    return {
        "fulfilled": len(shortages) == 0,
        "allocation": allocation,
        "shortages": shortages
    }