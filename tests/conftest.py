from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from dotenv import load_dotenv

load_dotenv()

FIXTURES_DIR = Path(__file__).parent / "fixtures"


def _load_fixture(name: str) -> dict[str, Any]:
    """Load a JSON fixture file by name."""
    with (FIXTURES_DIR / name).open() as f:
        return json.load(f)  # type: ignore[no-any-return]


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
