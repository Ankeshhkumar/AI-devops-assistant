from datetime import datetime, timedelta, timezone

from evaluation.correlation import correlate_alerts


def test_correlates_related_services_without_claiming_causality():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    alerts = [
        {"service": "api", "signal": "http_5xx", "timestamp": start + timedelta(minutes=4)},
        {"service": "postgresql", "signal": "pool_wait", "timestamp": start},
        {"service": "redis", "signal": "evictions", "timestamp": start + timedelta(minutes=30)},
    ]

    groups = correlate_alerts(alerts, window_minutes=10)

    assert len(groups) == 2
    assert groups[0]["services"] == ["api", "postgresql"]
    assert groups[0]["related_symptoms"] is True
    assert groups[0]["causal_claim"] is None
    assert groups[1]["services"] == ["redis"]


def test_ignores_alerts_without_timestamp():
    groups = correlate_alerts([{"service": "api", "signal": "error"}])
    assert groups == []
