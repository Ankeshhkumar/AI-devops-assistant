from datetime import datetime, timedelta, timezone


def correlate_alerts(alerts, window_minutes=10):
    """Group alerts in a bounded time window without claiming causality."""
    normalized = []
    for alert in alerts:
        timestamp = alert.get("timestamp")
        if isinstance(timestamp, str):
            timestamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        elif isinstance(timestamp, (int, float)):
            timestamp = datetime.fromtimestamp(timestamp, tz=timezone.utc)
        if timestamp is None:
            continue
        normalized.append({**alert, "_timestamp": timestamp})
    normalized.sort(key=lambda item: item["_timestamp"])
    groups = []
    for alert in normalized:
        if not groups or alert["_timestamp"] - groups[-1][0]["_timestamp"] > timedelta(minutes=window_minutes):
            groups.append([alert])
        else:
            groups[-1].append(alert)
    result = []
    for group in groups:
        services = sorted({item.get("service", "unknown") for item in group})
        result.append({
            "window_start": group[0]["_timestamp"].isoformat(),
            "window_end": group[-1]["_timestamp"].isoformat(),
            "services": services,
            "alerts": [
                {key: value for key, value in item.items() if key != "_timestamp"}
                for item in group
            ],
            "related_symptoms": len(services) > 1,
            "causal_claim": None,
            "interpretation": (
                "Temporally related alerts; validate dependency and evidence before assigning cause."
                if len(services) > 1
                else "Alerts share a time window but involve one service."
            ),
        })
    return result
