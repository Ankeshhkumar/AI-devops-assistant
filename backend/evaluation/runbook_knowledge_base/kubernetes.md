---
title: Kubernetes Fault Runbooks
category: Kubernetes
document_type: runbook
source_urls:
  - https://kubernetes.io/docs/tasks/debug/debug-application/
---
# Kubernetes Fault Runbooks
## Pending scheduling
Inspect pod events, resource requests, node allocatable capacity, taints, tolerations, affinity and PVC binding. A Pending pod is not proof of resource shortage; use scheduler events to identify the blocker.
## CrashLoopBackOff
Collect current and previous container logs, exit code, termination reason, events, probes, command, environment references and recent rollout changes. Identify the first failure before recommending a restart.
## ImagePullBackOff
Check exact image registry, repository, tag or digest, registry reachability, imagePullSecrets and service account references. Redact registry credentials from evidence.
## Deployment unavailable replicas
Compare desired, updated, ready and available replicas; inspect ReplicaSets, pod events and rollout history. Correlate new ReplicaSet failures with the rollout timestamp.
## Service has no endpoints
Compare Service selectors to pod labels and check pod readiness, EndpointSlices and targetPort. Test service DNS from a permitted in-cluster client.
## Probe failures
Readiness removes pods from service endpoints; liveness can restart containers. Confirm probe path, port, timing and startup behavior; don't weaken a probe without identifying why it fails.
## PVC pending
Inspect PVC events, StorageClass, provisioner, access mode and topology. Never delete a claim as a diagnostic shortcut.
