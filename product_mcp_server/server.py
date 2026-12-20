from mcp.server.fastmcp import FastMCP
from product_api import list_products, get_product_details, search_products
import stock_tools
from sqlalchemy.exc import SQLAlchemyError
from pydantic import BaseModel

mcp = FastMCP(
    "HBntory",
    host="0.0.0.0",
    port=8002,
    stateless_http=True
    )

class ShoppingItem(BaseModel):
    product_id: int
    quantity: int

@mcp.tool()
def get_products():
    """Retrieve a list of all products."""
    return list_products()

@mcp.tool()
def get_product(product_id: int):
    """Retrieve product details by product ID."""
    return get_product_details(product_id)

@mcp.tool()
def list_branches():
    """Retrieve all available branches and their IDs."""
    try:
        return stock_tools.list_branches()

    except SQLAlchemyError:
        return {"error": "Inventory database is unavailable"}

@mcp.tool()
def get_stock_by_id(product_id: int):
    """Retrieve available stock of a product across all branches."""
    try:
        return stock_tools.get_stock_by_id(product_id)

    except SQLAlchemyError:
        return {"error": "Inventory database is unavailable"}


@mcp.tool()
def get_stock_by_branch(branch_id: int):
    """Retrieve products and quantities available in a specific branch."""
    try:
        return stock_tools.get_stock_by_branch(branch_id)

    except SQLAlchemyError:
        return {"error": "Inventory database is unavailable"}


@mcp.tool()
def check_shopping_list(items: list[ShoppingItem]):
    """Check whether a shopping list can be fulfilled
    and recommend branches based on stock quantities."""
    try:
        return stock_tools.check_shopping_list(
            [item.model_dump() for item in items]
        )
    except SQLAlchemyError:
        return {"error": "Inventory database is unavailable"}


@mcp.tool()
def find_products(query: str):
    """Search products by full or partial name and return matching product IDs, names, categories, and prices."""
    return search_products(query)


if __name__ == "__main__":
    mcp.run(transport="streamable-http")