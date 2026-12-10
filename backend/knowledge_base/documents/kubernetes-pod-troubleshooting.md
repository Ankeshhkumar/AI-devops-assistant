---
title: Kubernetes Pod Troubleshooting
category: Kubernetes
source: Official Kubernetes Documentation
source_urls:
  - https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/
  - https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/
document_type: troubleshooting_runbook
version: general
verified_date: 2026-12-10
---

# Kubernetes Pod Troubleshooting

## 1. Initial Investigation

When a Kubernetes Pod is unhealthy, first inspect its current state and recent events.

Commands:

kubectl get pods -A
kubectl describe pod <pod-name> -n <namespace>
kubectl get events -n <namespace> --sort-by=.metadata.creationTimestamp

Check:
- Pod status
- Container state
- Restart count
- Readiness status
- Recent warning events
- Scheduler and kubelet messages

## 2. Pod Stuck in Pending

Meaning:
The Pod has not been successfully scheduled onto a node.

Possible causes:
- Insufficient CPU or memory resources.
- Scheduling constraints.
- HostPort limitations.

Investigation:

kubectl describe pod <pod-name> -n <namespace>
kubectl get nodes
kubectl describe node <node-name>

Look for scheduler messages explaining why the Pod cannot be scheduled.

Possible corrective actions:
- Review CPU and memory requests.
- Check available node resources.
- Review scheduling constraints.
- Add capacity or adjust workload resources when appropriate.

## 3. ImagePullBackOff

Meaning:
Kubernetes is unable to pull the requested container image.

Investigate:

kubectl describe pod <pod-name> -n <namespace>

Check:
- Is the image name correct?
- Does the image tag exist?
- Is the image available in the registry?
- Does the cluster have the required registry credentials?
- Can the image be pulled manually?

Do not assume the image itself is unavailable until the registry and authentication details are checked.

## 4. CrashLoopBackOff

Meaning:
The container repeatedly exits and Kubernetes is attempting to restart it.

Investigate:

kubectl describe pod <pod-name> -n <namespace>
kubectl logs <pod-name> -n <namespace>
kubectl logs <pod-name> -n <namespace> --previous

Check:
- Previous container termination reason.
- Exit code.
- Application error messages.
- Container configuration.
- Recent restart history.

The previous container logs can provide useful information about why the last instance terminated.

## 5. Useful Container Investigation Commands

Current logs:

kubectl logs <pod-name> -n <namespace>

Previous container logs:

kubectl logs <pod-name> -n <namespace> --previous

Specific container logs:

kubectl logs <pod-name> -c <container-name> -n <namespace>

Container details:

kubectl describe pod <pod-name> -n <namespace>

## 6. Important Troubleshooting Principle

Do not restart or delete an unhealthy Pod immediately.

First collect:
- Pod description.
- Current and previous logs.
- Recent events.
- Container termination details.
- Node and resource information.

Use the collected evidence to identify the probable cause before taking corrective action.

## Sources

1. https://kubernetes.io/docs/tasks/debug/debug-application/debug-pods/
2. https://kubernetes.io/docs/tasks/debug/debug-application/debug-running-pod/
