"""Resolve a catalog ID or SKU. Never store supplier metadata locally."""
import os
import re
import requests


class CatalogUnavailable(RuntimeError):
    pass


def get_product(identifier):
    identifier = str(identifier).strip()
    if not re.fullmatch(r"[A-Za-z0-9_-]{1,80}", identifier):
        raise ValueError("Enter a valid product ID or SKU.")
    base = os.getenv("PRODUCT_API_URL", "http://127.0.0.1:5001").rstrip("/")
    try:
        response = requests.get(f"{base}/api/v1/products/{identifier}", timeout=(2, 4))
        if response.status_code == 404:
            raise LookupError("Unknown product.")
        response.raise_for_status()
        product = response.json()
        if not isinstance(product, dict) or type(product.get("id")) is not int or not product.get("name"):
            raise CatalogUnavailable("Unexpected catalog response.")
        return product
    except (requests.RequestException, ValueError) as exc:
        raise CatalogUnavailable("Product catalog is unavailable.") from exc
