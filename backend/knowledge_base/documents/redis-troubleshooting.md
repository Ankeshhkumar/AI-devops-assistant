---
title: Redis Troubleshooting Runbook
category: Redis
document_type: troubleshooting_runbook
source_urls:
  - https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/
  - https://redis.io/docs/latest/commands/info/
---

# Redis Troubleshooting Runbook

## Connection errors

Capture the application error and timestamp. Check Redis process health, DNS, network policy, service endpoints, port, TLS expectations, and authentication configuration. Verify connectivity from the same network context as the client when possible.

Do not expose passwords or run commands that print credentials into logs. Confirm that the application points to the intended Redis instance and database.

## High latency

Inspect Redis latency information and server load, then compare application-side pool wait time and request volume. Large commands, expensive key scans, slow persistence or storage, network delay, and overloaded clients can contribute.

Use bounded diagnostics. Avoid running unrestricted `KEYS *` on production data; prefer cursor-based `SCAN` with a narrow match and count. Inspect slow logs according to the deployment's security policy.

## Memory pressure and evictions

Check `INFO memory`, configured maxmemory and eviction policy, key growth, and persistence overhead. An eviction means Redis removed keys under configured memory policy; it may be expected for a cache but harmful when Redis is used for durable state. Confirm data role and recovery expectations before changing limits or deleting keys.

## Cache misses or stale data

Check key construction, TTL, serialization, selected database, and whether all application replicas use the same endpoint. A cache miss can be normal. Stale values may indicate missing invalidation, inconsistent key versions, or an unexpected TTL. Do not flush a shared database as a debugging shortcut.

## Replication or persistence issues

Inspect replication role and link state, replication lag, RDB/AOF configuration, persistence errors, and disk health. Confirm backups and restore procedures. Do not delete persistence files or promote replicas without following the service's failover runbook.

## Safe response

Record Redis version, role, sanitized configuration, relevant metrics, and client error samples. Avoid sharing keys or values that could contain sensitive information. Apply scoped changes and verify application behavior afterward.

## Sources

- https://redis.io/docs/latest/operate/oss_and_stack/management/optimization/latency/
- https://redis.io/docs/latest/commands/info/
