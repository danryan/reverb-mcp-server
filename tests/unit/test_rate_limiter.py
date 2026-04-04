from __future__ import annotations

from unittest.mock import MagicMock, patch

from reverb_mcp.utils.rate_limiter import retry_with_backoff


class TestRetryWithBackoff:
    """Tests for retry_with_backoff."""

    def test_no_retry_on_success(self) -> None:
        response = MagicMock()
        response.status_code = 200
        request_fn = MagicMock(return_value=response)

        with patch("reverb_mcp.utils.rate_limiter.time.sleep") as mock_sleep:
            result = retry_with_backoff(request_fn)

        assert result is response
        mock_sleep.assert_not_called()
        request_fn.assert_called_once()

    def test_single_429_then_success(self) -> None:
        resp_429 = MagicMock()
        resp_429.status_code = 429
        resp_200 = MagicMock()
        resp_200.status_code = 200
        request_fn = MagicMock(side_effect=[resp_429, resp_200])

        with patch("reverb_mcp.utils.rate_limiter.time.sleep") as mock_sleep:
            result = retry_with_backoff(request_fn)

        assert result is resp_200
        assert mock_sleep.call_count == 1
        # First backoff should be around 1s + jitter (0 to 0.5)
        sleep_time = mock_sleep.call_args[0][0]
        assert 1.0 <= sleep_time <= 1.5

    def test_max_retries_exhausted(self) -> None:
        resp_429 = MagicMock()
        resp_429.status_code = 429
        request_fn = MagicMock(return_value=resp_429)

        with patch("reverb_mcp.utils.rate_limiter.time.sleep") as mock_sleep:
            result = retry_with_backoff(request_fn, max_retries=5)

        assert result is resp_429
        assert mock_sleep.call_count == 5
        # request_fn called: 1 initial + 5 retries = 6 total
        assert request_fn.call_count == 6

    def test_non_429_error_not_retried(self) -> None:
        response = MagicMock()
        response.status_code = 500
        request_fn = MagicMock(return_value=response)

        with patch("reverb_mcp.utils.rate_limiter.time.sleep") as mock_sleep:
            result = retry_with_backoff(request_fn)

        assert result is response
        mock_sleep.assert_not_called()
        request_fn.assert_called_once()

    def test_backoff_increases_exponentially(self) -> None:
        resp_429 = MagicMock()
        resp_429.status_code = 429
        request_fn = MagicMock(return_value=resp_429)

        with (
            patch("reverb_mcp.utils.rate_limiter.time.sleep") as mock_sleep,
            patch("reverb_mcp.utils.rate_limiter.random.uniform", return_value=0.0),
        ):
            retry_with_backoff(request_fn, max_retries=4)

        sleep_times = [call[0][0] for call in mock_sleep.call_args_list]
        # With jitter=0: 1, 2, 4, 8
        assert sleep_times == [1.0, 2.0, 4.0, 8.0]

    def test_backoff_capped_at_60s(self) -> None:
        resp_429 = MagicMock()
        resp_429.status_code = 429
        resp_200 = MagicMock()
        resp_200.status_code = 200
        # After enough retries the backoff would exceed 60s
        request_fn = MagicMock(side_effect=[resp_429] * 8 + [resp_200])

        with (
            patch("reverb_mcp.utils.rate_limiter.time.sleep") as mock_sleep,
            patch("reverb_mcp.utils.rate_limiter.random.uniform", return_value=0.0),
        ):
            retry_with_backoff(request_fn, max_retries=10)

        sleep_times = [call[0][0] for call in mock_sleep.call_args_list]
        assert all(t <= 60.0 for t in sleep_times)
