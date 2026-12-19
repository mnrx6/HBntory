"""Run using python -m pytest. The employee tests use the real Flask blueprint."""
import re
import pytest
from flask import Flask
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.exc import IntegrityError
from argon2 import PasswordHasher
from backoffice import employee, stock
from backoffice.models import Base, Branch, Stock, User
from backoffice.init_db import seed
from backoffice.product_api import CatalogUnavailable


@pytest.fixture
def sessions(tmp_path, monkeypatch):
    engine = create_engine("sqlite:///" + str(tmp_path / "db"))
    Base.metadata.create_all(engine)
    sessions = sessionmaker(engine)
    monkeypatch.setenv("ADMIN_PASSWORD", "fixture-only")
    with sessions.begin() as db:
        seed(db, 1)
        for name, branch in (("r", 1), ("k", 2)):
            db.add(User(username=name, role="common", branch_id=branch, password_hash="unused"))
    return sessions


@pytest.fixture
def client(sessions, monkeypatch):
    app = Flask(__name__)
    app.config.update(TESTING=True, SECRET_KEY="isolated-test")
    employee.register_employee(app, sessions)

    def product(key):
        if key == "unknown":
            raise LookupError("Unknown product.")
        if key == "offline":
            raise CatalogUnavailable("Catalog offline")
        assert key in ("1", "HB-LAP-1001")
        return {"id": 1, "name": "Laptop"}

    monkeypatch.setattr(employee, "get_product", product)
    return app.test_client()


def login(client, user_id=2):
    with client.session_transaction() as session:
        session["user_id"] = user_id


def post(client, amount, operation, product="1", **extra):
    page = client.get("/employee")
    token = re.search(rb'name="csrf" value="([^"]+)"', page.data)[1].decode()
    return client.post("/employee", data=dict(csrf=token, quantity=amount,
                       operation=operation, product=product, **extra), follow_redirects=True)


def test_flow(client, sessions):
    login(client)
    assert b"Riyadh" in client.get("/employee").data
    assert b"Available: 8" in post(client, "3", "add", "HB-LAP-1001").data
    assert b"Available: 0" in post(client, "8", "remove", branch_id="2").data
    assert b"No stock available" in client.get("/employee").data
    result = client.get("/employee?product=1").data
    assert b"Available in Riyadh" in result
    assert b"<td>0</td>" in result
    with sessions() as db:
        assert stock.get_quantity(db, 2, 1) == 2


@pytest.mark.parametrize("qty,action", [("6", "remove"), ("0", "add"), ("-1", "remove"),
                                       ("1.5", "add"), ("abc", "add"), ("1", "erase")])
def test_invalid(client, sessions, qty, action):
    login(client)
    post(client, qty, action)
    with sessions() as db:
        assert stock.get_quantity(db, 1, 1) == 5


def test_access(client, sessions):
    assert client.get("/employee").status_code == 401
    login(client, 1)
    assert client.get("/employee").status_code == 403
    login(client)
    assert client.post("/employee", data={"csrf": "invalid"}).status_code == 400
    with sessions.begin() as db:
        db.get(User, 2).is_active = False
    assert client.get("/employee").status_code == 403


def test_catalog_errors(client, sessions):
    login(client)
    assert b"Unknown product" in post(client, "1", "add", "unknown").data
    assert post(client, "1", "add", "offline").status_code == 503
    with sessions() as db:
        assert stock.get_quantity(db, 1, 1) == 5


def test_seed_queries_and_constraints(sessions):
    with sessions.begin() as db:
        stock.change_stock(db, 2, 1, 1, "remove")
        seed(db, 1)
        assert stock.get_stock_by_branch(db, 1) == [{"product_id": 1, "quantity": 4}]
        assert [r["quantity"] for r in stock.get_stock_by_product(db, 1)] == [4, 2]
        assert len(stock.list_branches(db)) == 2
        assert PasswordHasher().verify(db.get(User, 1).password_hash, "fixture-only")
        with pytest.raises(LookupError):
            stock.get_stock_by_branch(db, 999)
    with pytest.raises(IntegrityError), sessions.begin() as db:
        db.get(Stock, (1, 1)).quantity = -1


def test_employee_reads_current_branch_before_writing(sessions):
    from sqlalchemy import update

    with sessions.begin() as db:
        user = stock.employee(db, 2)
        db.execute(update(User).where(User.id == user.id).values(branch_id=2),
                   execution_options={"synchronize_session": False})
        stock.change_stock(db, user.id, 1, 1, "remove")
        assert stock.get_quantity(db, 1, 1) == 5
        assert stock.get_quantity(db, 2, 1) == 1
