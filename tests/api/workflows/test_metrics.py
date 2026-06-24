from datetime import UTC, datetime, timedelta

import pytest

from filmdrop.api.exceptions import ValidationError
from filmdrop.api.routers.workflows.metrics import cloudwatch_metric_period


def test_cloudwatch_metric_period() -> None:
    """Test cloudwatch_metric_period function for all age ranges and validation."""
    now = datetime.now(UTC)

    # Test cases: (age_hours, test_bin_size, expected_result)
    test_cases = [
        # Less than 3 hours (1 second precision)
        (1, timedelta(seconds=45), timedelta(seconds=45)),
        (2, timedelta(seconds=1), timedelta(seconds=1)),
        # Between 3 hours and 15 days (60 second precision)
        (24, timedelta(minutes=5), timedelta(seconds=300)),  # 1 day
        (168, timedelta(seconds=150), timedelta(seconds=120)),  # 7 days
        (120, timedelta(seconds=45), timedelta(seconds=60)),  # 5 days
        # Between 15 and 63 days (300 second precision)
        (480, timedelta(minutes=15), timedelta(seconds=900)),  # 20 days
        (960, timedelta(seconds=450), timedelta(seconds=300)),  # 40 days
        (720, timedelta(seconds=150), timedelta(seconds=300)),  # 30 days
        # Greater than 63 days (3600 second precision)
        (2160, timedelta(hours=2), timedelta(seconds=7200)),  # 90 days
        (4320, timedelta(seconds=5400), timedelta(seconds=3600)),  # 180 days
        (2880, timedelta(seconds=1800), timedelta(seconds=3600)),  # 120 days
    ]

    for age_hours, bin_size, expected in test_cases:
        start_time = now - timedelta(hours=age_hours)
        result = cloudwatch_metric_period(start_time, bin_size)
        assert result == expected, (
            f'Age {age_hours}h, bin {bin_size}: expected {expected}, got {result}'
        )

    start_time = now - timedelta(hours=4)  # 4 hours old (60s multiplier required)
    invalid_bin_size = timedelta(seconds=175)  # Not a multiple of 60

    result = cloudwatch_metric_period(start_time, invalid_bin_size, check=False)
    assert result == timedelta(seconds=120)

    with pytest.raises(
        ValidationError,
        match='must have a duration that is a multiple of 60 seconds',
    ):
        cloudwatch_metric_period(start_time, invalid_bin_size, check=True)

    # Test that exact multiples pass validation
    valid_bin_size = timedelta(seconds=120)  # Multiple of 60
    result = cloudwatch_metric_period(start_time, valid_bin_size, check=True)
    assert result == timedelta(seconds=120)  # Should not raise
