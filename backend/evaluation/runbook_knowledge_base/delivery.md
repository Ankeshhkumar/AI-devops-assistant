---
title: Delivery Pipeline Fault Runbooks
category: Delivery
document_type: runbook
source_urls:
  - https://docs.github.com/actions/monitoring-and-troubleshooting-workflows
  - https://argo-cd.readthedocs.io/en/stable/user-guide/
---
# Delivery Pipeline Fault Runbooks
## GitHub Actions failed
Find the earliest failed step and compare event, ref, commit SHA, runner, runtime and environment. Check workflow filters and permissions. Secrets are commonly unavailable to fork pull requests by design.
## Argo CD OutOfSync or Degraded
Check Application conditions, target revision, rendered manifests, sync error, health status and destination namespace. Distinguish a failed render/apply from health degradation after a successful sync.
## Safe deployment correlation
Correlate the deployment commit and image digest with rollout and alert timestamps. Never deploy or roll back solely from a model suggestion; inspect the exact diff and target environment.
