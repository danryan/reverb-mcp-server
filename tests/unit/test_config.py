from __future__ import annotations

import sys
from unittest.mock import patch

import pytest


class TestConfig:
    """Tests for reverb_mcp.config module."""

    def test_loads_token_from_env(self) -> None:
        env = {"REVERB_API_TOKEN": "test-token-123"}
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.REVERB_API_TOKEN == "test-token-123"

    def test_missing_token_raises_key_error(self) -> None:
        sys.modules.pop("reverb_mcp.config", None)
        with patch("dotenv.load_dotenv"), patch.dict("os.environ", {}, clear=True):
            from importlib import import_module

            with pytest.raises(KeyError):
                import_module("reverb_mcp.config")

    def test_sandbox_env_sets_sandbox_url(self) -> None:
        env = {"REVERB_API_TOKEN": "tok", "REVERB_ENV": "sandbox"}
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.BASE_URL == "https://sandbox.reverb.com/api"

    def test_production_env_default(self) -> None:
        env = {"REVERB_API_TOKEN": "tok"}
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.REVERB_ENV == "production"
            assert config_mod.BASE_URL == "https://api.reverb.com/api"

    def test_default_values(self) -> None:
        env = {"REVERB_API_TOKEN": "tok"}
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.RATE_LIMIT_RPS == 2
            assert config_mod.CACHE_TTL_HOURS == 24
            assert config_mod.LOG_LEVEL == "info"

    def test_custom_values(self) -> None:
        env = {
            "REVERB_API_TOKEN": "tok",
            "RATE_LIMIT_RPS": "5",
            "CACHE_TTL_HOURS": "48",
            "LOG_LEVEL": "debug",
        }
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.RATE_LIMIT_RPS == 5
            assert config_mod.CACHE_TTL_HOURS == 48
            assert config_mod.LOG_LEVEL == "debug"

    def test_search_cache_defaults(self) -> None:
        env = {"REVERB_API_TOKEN": "tok"}
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.SEARCH_CACHE_TTL_MINUTES == 15
            assert config_mod.MY_LISTINGS_CACHE_TTL_MINUTES == 2
            assert config_mod.SEARCH_MAX_RESULTS == 100

    def test_search_cache_custom_values(self) -> None:
        env = {
            "REVERB_API_TOKEN": "tok",
            "SEARCH_CACHE_TTL_MINUTES": "30",
            "MY_LISTINGS_CACHE_TTL_MINUTES": "5",
            "SEARCH_MAX_RESULTS": "200",
        }
        with patch.dict("os.environ", env, clear=True):
            from importlib import reload

            import reverb_mcp.config as config_mod

            reload(config_mod)
            assert config_mod.SEARCH_CACHE_TTL_MINUTES == 30
            assert config_mod.MY_LISTINGS_CACHE_TTL_MINUTES == 5
            assert config_mod.SEARCH_MAX_RESULTS == 200
