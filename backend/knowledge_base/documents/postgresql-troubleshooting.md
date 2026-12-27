---
title: PostgreSQL Troubleshooting Runbook
category: PostgreSQL
document_type: troubleshooting_runbook
source_urls:
  - https://www.postgresql.org/docs/current/monitoring.html
  - https://www.postgresql.org/docs/current/runtime-config-connection.html
---

# PostgreSQL Troubleshooting Runbook

## Connection failures

Capture the application error, timestamp, database host and port, database name, and client identity without exposing credentials. Check server availability, DNS, network path, TLS requirements, authentication configuration, and whether the client is using the intended environment.

On the server, inspect service logs and current connection usage. Check `max_connections`, connection pool settings, and whether idle or abandoned clients are consuming slots. Do not raise connection limits blindly: each connection has resource cost.

## Slow query or elevated latency

Identify the exact query, parameters where safe, time range, and affected workload. Inspect active sessions and wait events, then use query plans on representative data. `EXPLAIN ANALYZE` executes the query, so use it carefully, especially for statements with side effects.

Check for lock waits, missing or ineffective indexes, stale statistics, excessive rows scanned, and connection pool queueing. Query cancellation may be appropriate for a confirmed runaway statement, but first identify its owner and impact.

## Lock contention

Inspect blocked and blocking sessions, transaction age, and the application request associated with each session. Long transactions can hold locks and delay cleanup. Coordinate cancellation or termination with the service owner because terminating a backend rolls back its transaction.

## Disk usage and capacity

Check free space for data, WAL, logs, and temporary files. Review database size and growth trends. A full filesystem can affect availability and recovery. Do not manually delete files from PostgreSQL data or WAL directories.

## Replication or recovery concerns

Check replication status, lag, WAL receiver/sender state, and server logs. Confirm whether the node is primary, standby, or recovering before considering any failover. Follow the established backup, recovery, and failover runbook; do not promote a replica based on a single stale metric.

## Safe handling

Database logs and query text can contain personal or secret data. Redact before sharing. Preserve backups and evidence before maintenance. Use least-privilege accounts, TLS where configured, and a tested restore process.

## Sources

- https://www.postgresql.org/docs/current/monitoring.html
- https://www.postgresql.org/docs/current/runtime-config-connection.html
