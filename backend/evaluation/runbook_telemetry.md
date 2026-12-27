---
title: Telemetry and Datastore Fault Runbooks
category: Telemetry and Datastores
document_type: runbook
source_urls:
  - https://prometheus.io/docs/prometheus/latest/querying/basics/
  - https://www.postgresql.org/docs/current/monitoring.html
  - https://redis.io/docs/latest/commands/info/
---
# Telemetry and Datastore Fault Runbooks
## Prometheus target down
Inspect Status/Targets, scrape error, target labels, discovery, relabeling, DNS, network, path and timeout. Target DOWN means scraping failed; it does not alone prove the app is unavailable.
## CPU and memory correlation
Compare rates and gauges over a shared time window and matching namespace/workload labels. Check for missing samples, scrape gaps, units and container restarts before drawing causal conclusions.
## PostgreSQL connection pressure
Inspect active sessions, pool wait time, connection limits, transaction age and server logs. Avoid raising max_connections without accounting for resource cost.
## Redis latency and evictions
Inspect INFO memory, maxmemory, eviction policy, slow operations, client pool and network path. Avoid KEYS * and avoid flushing shared databases as a probe.
## Causal confidence
Temporal overlap suggests correlation, not causation. Validate service dependencies and compare before/after timelines; state uncertainty when evidence is incomplete.
