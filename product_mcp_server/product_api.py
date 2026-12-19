import os
import httpx
from dotenv import load_dotenv

load_dotenv()

PRODUCT_API_URL = os.getenv(
    "PRODUCT_API_URL", "http://localhost:5001"
)


def list_products():
    try:
        response = httpx.get(
            f"{PRODUCT_API_URL}/api/v1/products",
            params={"limit": 100},
            timeout=5.0
        )
        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as e:
        return {
            "error": "Failed to retrieve products",
            "status_code": e.response.status_code
        }

    except httpx.RequestError:
        return {"error": "Unable to connect to Product API"}


def get_product_details(product_id):
    try:
        response = httpx.get(
            f"{PRODUCT_API_URL}/api/v1/products/{product_id}",
            timeout=5.0
        )
        response.raise_for_status()
        return response.json()

    except httpx.HTTPStatusError as e:
        if e.response.status_code == 404:
            return {"error": "Product not found"}

        return {
            "error": "Failed to retrieve product details",
            "status_code": e.response.status_code
        }

    except httpx.RequestError:
        return {"error": "Unable to connect to Product API"}

    