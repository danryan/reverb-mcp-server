from __future__ import annotations

import json
import logging
from typing import TYPE_CHECKING

from mcp.types import Resource

from reverb_mcp.tools.reference import (
    get_categories,
    get_listing_conditions,
    get_shipping_regions,
)

if TYPE_CHECKING:
    from reverb_mcp.client import ReverbClient

logger = logging.getLogger(__name__)

_RESOURCES: list[Resource] = [
    Resource(
        uri="reverb://shop/profile",  # type: ignore[arg-type]  # pydantic AnyUrl accepts str at runtime
        name="Shop Profile",
        description="Current seller shop profile from Reverb.",
        mimeType="application/json",
    ),
    Resource(
        uri="reverb://reference/conditions",  # type: ignore[arg-type]  # pydantic AnyUrl accepts str at runtime
        name="Listing Conditions",
        description="All Reverb listing condition tiers with UUIDs.",
        mimeType="application/json",
    ),
    Resource(
        uri="reverb://reference/categories",  # type: ignore[arg-type]  # pydantic AnyUrl accepts str at runtime
        name="Categories",
        description="Flat list of all Reverb listing categories with UUIDs.",
        mimeType="application/json",
    ),
    Resource(
        uri="reverb://reference/shipping-regions",  # type: ignore[arg-type]  # pydantic AnyUrl accepts str at runtime
        name="Shipping Regions",
        description="All Reverb shipping regions.",
        mimeType="application/json",
    ),
]

_RESOURCE_HANDLERS: dict[str, str] = {
    "reverb://shop/profile": "shop_profile",
    "reverb://reference/conditions": "conditions",
    "reverb://reference/categories": "categories",
    "reverb://reference/shipping-regions": "shipping_regions",
}


def list_all_resources() -> list[Resource]:
    """Return all available MCP resources."""
    return _RESOURCES


def read_resource(uri: str, client: ReverbClient) -> str:
    """Read a resource by URI. Returns JSON string."""
    handler = _RESOURCE_HANDLERS.get(uri)
    if handler is None:
        msg = f"Unknown resource URI: {uri}"
        raise ValueError(msg)

    match handler:
        case "shop_profile":
            data = client.get("/shop")
        case "conditions":
            result = get_listing_conditions(client)
            data = result["data"]
        case "categories":
            result = get_categories(client)
            data = result["data"]
        case "shipping_regions":
            result = get_shipping_regions(client)
            data = result["data"]
        case _:
            msg = f"Unknown resource handler: {handler}"
            raise ValueError(msg)

    return json.dumps(data)
