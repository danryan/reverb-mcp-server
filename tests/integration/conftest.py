from __future__ import annotations

import logging
import os

import pytest

import reverb_mcp.server as server_module
from reverb_mcp import config
from reverb_mcp.client import ReverbClient
from reverb_mcp.tools import listings

_logger = logging.getLogger(__name__)


@pytest.fixture(scope="session", autouse=True)
def require_sandbox_token() -> None:
    """Never create fixtures unless the selected environment and API origin agree."""
    if os.environ.get("REVERB_ENV") != "sandbox" or config.BASE_URL != "https://sandbox.reverb.com/api":
        pytest.skip("Integration tests require an explicit sandbox environment and sandbox API URL.")
    if not os.environ.get("REVERB_API_TOKEN"):
        raise RuntimeError(
            "REVERB_API_TOKEN must be set to run integration tests. Set it in .env or export it before running pytest."
        )


@pytest.fixture
def mcp_client() -> object:
    """Patch module-level _client with a real ReverbClient for each test.

    Mutates server module state directly. Safe because integration tests run
    sequentially and the fixture teardown resets _client to None immediately
    after each test.
    """
    server_module._client = ReverbClient()
    yield server_module.mcp
    server_module._client = None


@pytest.fixture(scope="session")
def known_listing_id() -> str:
    """Create a draft listing at session start; delete it at session end."""
    client = ReverbClient()
    result = listings.create_listing(
        client,
        make="Test",
        model="Integration Fixture",
        condition_uuid="df268ad1-c462-4ba6-b6db-e007e23922ea",  # Excellent
        price_amount="999.00",
        price_currency="USD",
    )
    assert result["success"], f"Failed to create fixture listing: {result['error']}"
    listing_id = str(result["data"]["id"])
    yield listing_id
    # delete_draft returns ToolResult and never raises - check result instead of catching exceptions
    cleanup = listings.delete_draft(client, listing_id=int(listing_id))
    if not cleanup["success"]:
        _logger.warning("Failed to delete fixture listing %s during teardown: %s", listing_id, cleanup.get("error"))


@pytest.fixture
def order_id() -> str:
    """Skip test if TEST_ORDER_ID is not set in environment."""
    oid = os.environ.get("TEST_ORDER_ID")
    if not oid:
        pytest.skip("TEST_ORDER_ID not set - no sandbox order available")
    return oid


@pytest.fixture
def payout_id() -> str:
    """Skip test if TEST_PAYOUT_ID is not set in environment."""
    pid = os.environ.get("TEST_PAYOUT_ID")
    if not pid:
        pytest.skip("TEST_PAYOUT_ID not set - no sandbox payout available")
    return pid
