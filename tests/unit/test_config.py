from __future__ import annotations

from importlib.util import find_spec
from runpy import run_path
from typing import Any
from unittest.mock import patch

import pytest


def _load_config(env: dict[str, str]) -> dict[str, Any]:
    """Execute the settings file in a private namespace without reading the user's .env."""
    spec = find_spec("reverb_mcp.config")
    assert spec is not None
    assert spec.origin is not None
    with patch("dotenv.load_dotenv"), patch.dict("os.environ", env, clear=True):
        return run_path(spec.origin)


class TestConfig:
    """Tests for reverb_mcp.config module."""

    def test_loads_token_from_env(self) -> None:
        env = {"REVERB_API_TOKEN": "test-token-123"}
        settings = _load_config(env)
        assert settings["REVERB_API_TOKEN"] == "test-token-123"

    def test_missing_token_raises_key_error(self) -> None:
        with pytest.raises(KeyError):
            _load_config({})

    def test_sandbox_env_sets_sandbox_url(self) -> None:
        env = {"REVERB_API_TOKEN": "tok", "REVERB_ENV": "sandbox"}
        settings = _load_config(env)
        assert settings["BASE_URL"] == "https://sandbox.reverb.com/api"

    def test_production_env_default(self) -> None:
        env = {"REVERB_API_TOKEN": "tok"}
        settings = _load_config(env)
        assert settings["REVERB_ENV"] == "production"
        assert settings["BASE_URL"] == "https://api.reverb.com/api"

    def test_default_values(self) -> None:
        env = {"REVERB_API_TOKEN": "tok"}
        settings = _load_config(env)
        assert settings["LOG_LEVEL"] == "info"

    def test_custom_log_level(self) -> None:
        env = {
            "REVERB_API_TOKEN": "tok",
            "LOG_LEVEL": "debug",
        }
        settings = _load_config(env)
        assert settings["LOG_LEVEL"] == "debug"

    def test_search_cache_defaults(self) -> None:
        env = {"REVERB_API_TOKEN": "tok"}
        settings = _load_config(env)
        assert settings["SEARCH_CACHE_TTL_MINUTES"] == 15
        assert settings["MY_LISTINGS_CACHE_TTL_MINUTES"] == 2
        assert settings["SEARCH_MAX_RESULTS"] == 100

    def test_search_cache_custom_values(self) -> None:
        env = {
            "REVERB_API_TOKEN": "tok",
            "SEARCH_CACHE_TTL_MINUTES": "30",
            "MY_LISTINGS_CACHE_TTL_MINUTES": "5",
            "SEARCH_MAX_RESULTS": "200",
        }
        settings = _load_config(env)
        assert settings["SEARCH_CACHE_TTL_MINUTES"] == 30
        assert settings["MY_LISTINGS_CACHE_TTL_MINUTES"] == 5
        assert settings["SEARCH_MAX_RESULTS"] == 200
