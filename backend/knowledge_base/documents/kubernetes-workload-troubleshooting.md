---
title: Kubernetes Workload Troubleshooting Runbook
category: Kubernetes
document_type: troubleshooting_runbook
source_urls:
  - https://kubernetes.io/docs/tasks/debug/debug-application/
  - https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
---

# Kubernetes Workload Troubleshooting Runbook

## Establish scope and capture evidence

Identify the cluster context, namespace, workload, and time window before making changes. Start with read-only commands:

```sh
kubectl config current-context
kubectl get deploy,rs,pod -n <namespace> -o wide
kubectl get events -n <namespace> --sort-by=.metadata.creationTimestamp
kubectl describe deployment <name> -n <namespace>
```

Check desired, updated, ready, and available replicas; pod placement; image and tag; rollout conditions; and recent warning events. Verify you are using the intended context before any write operation.

## Deployment rollout is stuck

Inspect rollout status, deployment conditions, ReplicaSets, and events:

```sh
kubectl rollout status deployment/<name> -n <namespace>
kubectl rollout history deployment/<name> -n <namespace>
kubectl get rs,pod -n <namespace> -l <selector>
kubectl describe deployment <name> -n <namespace>
```

Common evidence includes image pull failures, unsatisfied scheduling constraints, failed readiness probes, quota limits, unavailable dependencies, or a bad application startup. Compare the active ReplicaSet with the previous revision. Do not roll back until the target revision and operational impact are understood.

## Service has no working endpoints

Inspect selector labels and pod readiness:

```sh
kubectl get service <service> -n <namespace> -o yaml
kubectl get endpointslice -n <namespace> -l kubernetes.io/service-name=<service>
kubectl get pods -n <namespace> --show-labels
```

Confirm the Service selector matches the intended pods, the target port maps to the container's listening port, and pods are Ready. A Service can exist while having zero usable endpoints. Test DNS and connectivity from an appropriate in-cluster client when permitted.

## Readiness or liveness probe failures

Use `kubectl describe pod` and events to see probe failures. Confirm path, port, scheme, command, timeout, period, failure threshold, and startup time. Readiness failure removes a pod from service endpoints; liveness failure can cause restarts. A probe should measure the condition it is intended to detect, and should not fail just because a nonessential dependency is briefly unavailable.

## Scheduling, resources, and evictions

Inspect pod events and node allocatable resources:

```sh
kubectl describe pod <pod> -n <namespace>
kubectl describe node <node>
kubectl top pod -n <namespace>
kubectl top node
```

Check CPU/memory requests and limits, node selectors, affinity, taints and tolerations, PVC binding, quotas, and priority. Pending pods are often blocked by scheduling constraints; evicted pods may indicate node pressure. Metrics may be unavailable if Metrics Server is not installed.

## ConfigMaps, Secrets, and configuration

Check whether referenced objects exist in the same namespace and whether keys match the workload references. Inspect object names and key names without displaying secret values. Environment variables from ConfigMaps or Secrets are generally read at container start; mounted projected data updates on a different schedule. Follow application-specific reload behavior before restarting pods.

## Persistent volume claim is pending

Inspect PVC events and the storage class:

```sh
kubectl describe pvc <claim> -n <namespace>
kubectl get storageclass
kubectl get pv
```

Check provisioner availability, requested capacity, access modes, topology, and storage-class name. Do not delete a PVC or PV to force recovery; this can cause data loss or break a binding.

## Safe response

Save relevant YAML, pod descriptions, logs, and events with timestamps. Redact Secret values and sensitive environment data. Prefer a narrowly scoped, reviewed change and verify rollout status, readiness, and application behavior afterward.

## Sources

- https://kubernetes.io/docs/tasks/debug/debug-application/
- https://kubernetes.io/docs/concepts/workloads/controllers/deployment/
