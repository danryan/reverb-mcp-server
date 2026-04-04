from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import MagicMock

import pytest
from dotenv import load_dotenv

load_dotenv()

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    """Load a JSON fixture file by name."""
    with (FIXTURES_DIR / name).open() as f:
        return json.load(f)  # type: ignore[no-any-return]


@pytest.fixture
def mock_client() -> MagicMock:
    """Shared mock HTTP client for all tool tests."""
    return MagicMock()


@pytest.fixture
def listing_response() -> dict[str, Any]:
    """Load tests/fixtures/listing.json."""
    return _load_fixture("listing.json")


@pytest.fixture
def order_response() -> dict[str, Any]:
    """Load tests/fixtures/order.json."""
    return _load_fixture("order.json")


@pytest.fixture
def sold_listings_response() -> dict[str, Any]:
    """Load tests/fixtures/sold_listings.json."""
    return _load_fixture("sold_listings.json")


@pytest.fixture
def search_listings_response() -> dict[str, Any]:
    """Load tests/fixtures/search_listings.json."""
    return _load_fixture("search_listings.json")


@pytest.fixture
def price_guide_response() -> dict[str, Any]:
    """Load tests/fixtures/price_guide.json."""
    return _load_fixture("price_guide.json")


@pytest.fixture
def categories_response() -> dict[str, Any]:
    """Load tests/fixtures/categories.json."""
    return _load_fixture("categories.json")


@pytest.fixture
def conditions_response() -> dict[str, Any]:
    """Load tests/fixtures/conditions.json."""
    return _load_fixture("conditions.json")


@pytest.fixture
def currencies_response() -> dict[str, Any]:
    """Load tests/fixtures/currencies.json."""
    return _load_fixture("currencies.json")


@pytest.fixture
def shipping_regions_response() -> dict[str, Any]:
    """Load tests/fixtures/shipping_regions.json."""
    return _load_fixture("shipping_regions.json")


@pytest.fixture
def my_listings_response() -> dict[str, Any]:
    """Load tests/fixtures/my_listings.json."""
    return _load_fixture("my_listings.json")
