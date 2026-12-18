from datetime import datetime, timezone

from edge.app.services import store


def test_iso_preserves_milliseconds():
    dt = datetime(
        2026, 12, 18, 11, 0, 0, 123456,
        tzinfo=timezone.utc,
    )

    assert store.iso(dt) == "2026-12-18T11:00:00.123Z"


def test_iso_preserves_zero_milliseconds():
    dt = datetime(
        2026, 12, 18, 11, 0, 0,
        tzinfo=timezone.utc,
    )

    assert store.iso(dt) == "2026-12-18T11:00:00.000Z"
