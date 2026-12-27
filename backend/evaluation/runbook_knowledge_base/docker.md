---
title: Docker Fault Runbooks
category: Docker
document_type: runbook
source_urls:
  - https://docs.docker.com/engine/daemon/troubleshoot/
  - https://docs.docker.com/build/building/best-practices/
---
# Docker Fault Runbooks
## Container exits
Capture docker ps -a, inspect, logs with timestamps, image digest and exit code. Check entrypoint, runtime dependencies, configuration and mounted files. Redact environment secrets.
## Build failure or oversized image
Read the first failing build step; inspect build context, .dockerignore, layer history and dependency lock. Use multi-stage builds where appropriate and retain runtime libraries.
## Network failure
Check container network membership, published ports, service DNS and listening interface. localhost refers to the current container, not a peer container.
## Disk and volumes
Inspect docker system df, mounts, volume ownership and host free space. Do not prune volumes before checking whether they hold persistent data.
