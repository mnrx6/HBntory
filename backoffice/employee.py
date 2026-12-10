"""Register with the team's authenticated Flask app using register_employee."""
import secrets
from flask import Blueprint, abort, flash, redirect, render_template, request, session, url_for
from . import stock
from .product_api import CatalogUnavailable, get_product


def register_employee(app, sessions):
    bp = Blueprint("employee", __name__, template_folder="templates")

    @bp.route("/employee", methods=["GET", "POST"])
    def dashboard():
        user_id = session.get("user_id")
        if user_id is None:
            abort(401)
        token = session.setdefault("stock_csrf", secrets.token_hex(24))
        lookup = None
        try:
            with sessions.begin() as db:
                user = stock.employee(db, user_id)
                branch = user.branch
                if request.method == "POST":
                    if not secrets.compare_digest(request.form.get("csrf", ""), token):
                        abort(400)
                    product = get_product(request.form.get("product", ""))
                    raw = request.form.get("quantity", "")
                    if not raw.isascii() or not raw.isdecimal() or len(raw) > 10:
                        raise ValueError("Enter a positive whole number.")
                    remaining = stock.change_stock(
                        db, user_id, product["id"], int(raw), request.form.get("operation")
                    )
                    flash(f"Updated {product['name']}. Available: {remaining}")
                    return redirect(url_for("employee.dashboard"), code=303)
                if request.args.get("product"):
                    product = get_product(request.args["product"])
                    lookup = product
                    lookup["quantity"] = stock.get_quantity(db, branch.id, product["id"])
                items = stock.get_stock_by_branch(db, branch.id)
                return render_template("employee.html", branch=branch.name, items=items,
                                       lookup=lookup, csrf=token)
        except PermissionError:
            abort(403)
        except (LookupError, ValueError) as exc:
            flash(str(exc))
            return redirect(url_for("employee.dashboard"), code=303)
        except CatalogUnavailable as exc:
            return str(exc), 503

    app.register_blueprint(bp)
