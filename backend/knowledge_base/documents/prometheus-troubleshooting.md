---
title: Prometheus Monitoring Troubleshooting Runbook
category: Prometheus
document_type: troubleshooting_runbook
source_urls:
  - https://prometheus.io/docs/prometheus/latest/querying/basics/
  - https://prometheus.io/docs/prometheus/latest/configuration/configuration/
  - https://prometheus.io/docs/prometheus/latest/querying/api/
---

# Prometheus Monitoring Troubleshooting Runbook

## Target is down or missing

Check target health and scrape errors in the Prometheus UI under Status > Targets. Confirm the target's service discovery result, labels, scrape interval, path, scheme, and port. From a network location with the same reachability as Prometheus, check whether the metrics endpoint responds.

Review Prometheus logs and configuration reload status. A target may be absent because discovery or relabeling removed it; a target may be down because of DNS, routing, TLS, authentication, or endpoint failures. Do not infer that an application is down solely because scraping failed.

## Metric is missing

Search for the metric in the expression browser and inspect the target's raw metrics endpoint. Check whether the application exports it, whether the target is currently scraped, whether relabeling drops it, and whether labels differ from the query. Newly added metrics may appear only after the relevant code path runs.

Avoid guessing metric names or label keys. Inspect actual series and use the exact labels shown.

## Query returns no data or an unexpected value

Start with a simple selector, then add filters and aggregation incrementally. Verify label matchers, time range, scrape interval, and whether the metric is a counter, gauge, or histogram.

Counters generally need a rate calculation over a meaningful range:

```promql
rate(http_requests_total[5m])
```

For histograms, confirm bucket series and use the correct aggregation before calculating quantiles. A query with no matching series is different from a series whose value is zero.

## Alert does not fire or resolve

Inspect the alert rule's expression in the UI, active series, evaluation state, labels, and `for` duration. Check rule loading and evaluation errors. Verify that alert labels and routing expectations match the alerting configuration. Account for scrape and evaluation delays before concluding that a rule is broken.

## High cardinality or storage pressure

Inspect series growth, label dimensions, retention settings, WAL and block health, and disk capacity. Labels should be bounded and should not contain request IDs, user IDs, or other unbounded values. Avoid deleting Prometheus data as a first response; preserve evidence and follow the project's backup and retention procedures.

## Safe investigation

Record Prometheus version, target URL, relevant sanitized configuration, query, time range, and scrape error. Configuration may contain credentials; redact them. Prefer testing a configuration change in a controlled environment and validate reload success.

## Sources

- https://prometheus.io/docs/prometheus/latest/querying/basics/
- https://prometheus.io/docs/prometheus/latest/configuration/configuration/
- https://prometheus.io/docs/prometheus/latest/querying/api/
