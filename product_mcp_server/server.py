from mcp.server.fastmcp import FastMCP
from product_api import list_products, get_product_details

mcp = FastMCP(
    "HBntory",
    host="0.0.0.0",
    port=8002,
    stateless_http=True
    )

@mcp.tool()
def get_products():
    """Retrieve a list of all products."""
    return list_products()

@mcp.tool()
def get_product(product_id: int):
    """Retrieve product details by product ID."""
    return get_product_details(product_id)

if __name__ == "__main__":
    mcp.run(transport="streamable-http")