from datetime import datetime, timedelta, timezone

import pytest

from app.services.reservation import ReservationCancellationDeadlineError, validate_cancellation_deadline


@pytest.mark.parametrize("difference,allowed", [
    (timedelta(hours=1), True),
    (timedelta(hours=1, microseconds=1), True),
    (timedelta(hours=1) - timedelta(microseconds=1), False),
    (timedelta(0), False),
    (-timedelta(hours=1), False),
])
def test_cancellation_deadline_exact_boundary(difference, allowed):
    now = datetime(2030, 1, 2, 12, tzinfo=timezone.utc)
    if allowed:
        validate_cancellation_deadline(now + difference, now)
    else:
        with pytest.raises(ReservationCancellationDeadlineError):
            validate_cancellation_deadline(now + difference, now)


def test_deadline_compares_instants_with_different_offsets():
    now = datetime.fromisoformat("2030-01-02T09:00:00-03:00")
    start = datetime.fromisoformat("2030-01-02T14:00:00+01:00")
    validate_cancellation_deadline(start, now)
