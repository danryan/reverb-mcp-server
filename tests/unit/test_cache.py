from __future__ import annotations

import time
from unittest.mock import MagicMock

from reverb_mcp.utils.cache import TTLCache


class TestTTLCache:
    """Tests for TTLCache."""

    def test_set_and_get_within_ttl(self) -> None:
        cache = TTLCache()
        cache.set("key1", {"data": "value"}, ttl_seconds=60)
        assert cache.get("key1") == {"data": "value"}

    def test_get_returns_none_for_missing_key(self) -> None:
        cache = TTLCache()
        assert cache.get("nonexistent") is None

    def test_get_returns_none_after_expiry(self) -> None:
        cache = TTLCache()
        cache.set("key1", "value", ttl_seconds=0)
        # TTL of 0 means already expired
        time.sleep(0.01)
        assert cache.get("key1") is None

    def test_invalidate_removes_entry(self) -> None:
        cache = TTLCache()
        cache.set("key1", "value", ttl_seconds=60)
        cache.invalidate("key1")
        assert cache.get("key1") is None

    def test_invalidate_nonexistent_key_no_error(self) -> None:
        cache = TTLCache()
        cache.invalidate("nonexistent")  # should not raise

    def test_overwrite_existing_key(self) -> None:
        cache = TTLCache()
        cache.set("key1", "old", ttl_seconds=60)
        cache.set("key1", "new", ttl_seconds=60)
        assert cache.get("key1") == "new"


class TestMakeKey:
    """Tests for _make_key helper."""

    def test_same_kwargs_produce_same_key(self) -> None:
        from reverb_mcp.utils.cache import _make_key

        key1 = _make_key("fn", (), {"query": "moog", "state": "sold"})
        key2 = _make_key("fn", (), {"query": "moog", "state": "sold"})
        assert key1 == key2

    def test_different_kwargs_produce_different_keys(self) -> None:
        from reverb_mcp.utils.cache import _make_key

        key1 = _make_key("fn", (), {"query": "moog"})
        key2 = _make_key("fn", (), {"query": "roland"})
        assert key1 != key2

    def test_key_includes_function_name(self) -> None:
        from reverb_mcp.utils.cache import _make_key

        key1 = _make_key("search_listings", (), {"query": "moog"})
        key2 = _make_key("find_my_listings", (), {"query": "moog"})
        assert key1 != key2

    def test_per_page_excluded_from_key(self) -> None:
        from reverb_mcp.utils.cache import _make_key

        key1 = _make_key("fn", (), {"query": "moog", "per_page": 10})
        key2 = _make_key("fn", (), {"query": "moog", "per_page": 50})
        assert key1 == key2

    def test_positional_args_ignored(self) -> None:
        from reverb_mcp.utils.cache import _make_key

        # args[0] is always the client — key should not change with different client instances
        key1 = _make_key("fn", (MagicMock(),), {"query": "moog"})
        key2 = _make_key("fn", (MagicMock(),), {"query": "moog"})
        assert key1 == key2


class TestMakeCached:
    """Tests for make_cached decorator factory."""

    def test_cache_miss_calls_function(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {"x": 1}, "error": None})
        decorated = make_cached(cache, ttl_seconds=60)(fn)
        result = decorated(query="moog")
        fn.assert_called_once_with(query="moog")
        assert result == {"success": True, "data": {"x": 1}, "error": None}

    def test_cache_hit_skips_function(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {}, "error": None})
        decorated = make_cached(cache, ttl_seconds=60)(fn)
        decorated(query="moog")
        decorated(query="moog")
        fn.assert_called_once()  # second call served from cache

    def test_different_kwargs_are_cached_separately(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {}, "error": None})
        decorated = make_cached(cache, ttl_seconds=60)(fn)
        decorated(query="moog")
        decorated(query="roland")
        assert fn.call_count == 2

    def test_per_page_does_not_bust_cache(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {}, "error": None})
        decorated = make_cached(cache, ttl_seconds=60)(fn)
        decorated(query="moog", per_page=10)
        decorated(query="moog", per_page=50)
        fn.assert_called_once()  # per_page excluded from key

    def test_force_refresh_bypasses_cache(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {}, "error": None})
        decorated = make_cached(cache, ttl_seconds=60)(fn)
        decorated(query="moog")
        decorated(query="moog", force_refresh=True)
        assert fn.call_count == 2

    def test_force_refresh_not_passed_to_wrapped_function(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {}, "error": None})
        decorated = make_cached(cache, ttl_seconds=60)(fn)
        decorated(query="moog", force_refresh=True)
        fn.assert_called_once_with(query="moog")  # force_refresh not forwarded

    def test_ttl_expiry_causes_fresh_call(self) -> None:
        from reverb_mcp.utils.cache import TTLCache, make_cached

        cache = TTLCache()
        fn = MagicMock(return_value={"success": True, "data": {}, "error": None})
        decorated = make_cached(cache, ttl_seconds=0)(fn)
        decorated(query="moog")
        time.sleep(0.01)
        decorated(query="moog")
        assert fn.call_count == 2
