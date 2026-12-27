---
title: Docker Troubleshooting Runbook
category: Docker
document_type: troubleshooting_runbook
source_urls:
  - https://docs.docker.com/engine/daemon/troubleshoot/
  - https://docs.docker.com/build/building/best-practices/
---

# Docker Troubleshooting Runbook

## First response: capture state

Start with read-only inspection. Record the command, time, image tag, and container ID so findings can be compared with the deployment or CI logs.

```sh
docker ps -a
docker image ls
docker inspect <container>
docker logs --timestamps --tail 200 <container>
docker events --since 30m
```

Use `docker inspect` to check the configured image, command, environment, mounts, network, restart policy, health status, and exit code. Avoid printing secrets from environment variables into tickets or chat.

## Container exits or restarts

Check `docker ps -a`, `docker inspect`, and `docker logs`. An exit code alone does not establish the root cause. Compare the container command and entrypoint with the image configuration; check application logs, required environment variables, mounted files, permissions, and dependency reachability.

For Compose, collect service state and logs:

```sh
docker compose ps
docker compose logs --timestamps --tail 200 <service>
docker compose config
```

The rendered Compose configuration can contain secrets. Review it locally and redact values before sharing.

## Image build fails or image is unexpectedly large

Inspect the failing build step and build context. Check `.dockerignore`, the selected Dockerfile, dependency lock files, and whether build-only tools or caches are copied into runtime layers. Prefer a small trusted base image, pinned dependencies where practical, multi-stage builds for compiled assets, and a non-root runtime user.

```sh
docker build --progress=plain -t <image>:<tag> .
docker image inspect <image>:<tag>
docker history <image>:<tag>
```

Do not remove required runtime libraries just to reduce image size. Rebuild and run the application's checks after changing layers.

## Port or connectivity problems

Confirm the process listens on the expected interface and port inside the container, then verify port publishing and network membership:

```sh
docker port <container>
docker inspect -f '{{json .NetworkSettings.Networks}}' <container>
docker network ls
docker network inspect <network>
```

Inside a container, `localhost` refers to that same container. In Compose, services on the same network normally reach one another by service name and container port; host-published ports are for access from outside that network. Check DNS, listening address, firewall rules, and target service health before changing network settings.

## Disk, volumes, and permissions

Check host and Docker disk usage before pruning:

```sh
docker system df
docker volume ls
docker inspect <container>
```

A container's writable layer is ephemeral. Persistent data belongs in a volume or bind mount. Confirm mount source, destination, ownership, and write permissions. Do not run broad prune commands or delete volumes as a first response: they can remove data and build artifacts needed for recovery.

## Health check reports unhealthy

Inspect the image health-check definition and recent container logs. Verify the probe command exists in the image, targets the correct local endpoint, uses a realistic timeout and start period, and exits nonzero on failure. A healthy container process does not prove its dependencies or user-facing path work.

## Docker daemon or runtime unavailable

Check whether the daemon is running and inspect daemon logs using the host's service manager. On Linux, `journalctl -u docker` may help; on Docker Desktop, inspect its diagnostics and resource settings. Validate disk space, daemon configuration, socket access, and recent changes. Do not change socket permissions to world-writable as a workaround.

## Safe handling and escalation

Collect container inspect output, relevant logs, image digest, host/runtime version, and a concise reproduction. Redact credentials, tokens, customer data, and private registry details. Prefer reversible, scoped actions; preserve volumes and evidence before restarting or removing containers.

## Sources

- https://docs.docker.com/engine/daemon/troubleshoot/
- https://docs.docker.com/build/building/best-practices/
