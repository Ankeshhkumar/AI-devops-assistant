---
title: Terraform Infrastructure as Code Troubleshooting Runbook
category: Terraform
document_type: troubleshooting_runbook
source_urls:
  - https://developer.hashicorp.com/terraform/cli
  - https://developer.hashicorp.com/terraform/language/state
---

# Terraform Infrastructure as Code Troubleshooting Runbook

## Plan or apply fails

Capture Terraform version, workspace, backend, command, provider versions, and the first meaningful error. Check whether initialization completed and whether the intended variables and credentials are available. Validate configuration and inspect the plan before applying.

```sh
terraform version
terraform workspace show
terraform validate
terraform plan
```

Do not share plan output without reviewing it: plans can contain sensitive values. Avoid applying a partial or stale plan without understanding its changes.

## State lock or concurrent run

A lock protects state from concurrent modifications. Identify the process or CI run that acquired it and whether it is still active. Wait for a valid operation to finish or use the team's recovery procedure. Force-unlock only after confirming the lock is stale and the exact state is safe to unlock; incorrect unlocks can allow concurrent state writes.

## Unexpected resource changes or drift

Inspect the plan's resource addresses, attributes, provider, workspace, and variables. Check for manual changes, provider upgrades, changed defaults, renamed resources, or a different account/region. Use refresh and import procedures appropriate to the Terraform version and team workflow. Do not apply a destructive replacement until its impact and backup/recovery path are understood.

## Backend or provider initialization errors

Check backend configuration, network and DNS, authentication, provider constraints, lock file, and registry access. Run initialization with the team's standard options. Do not casually reconfigure a backend; state migration must be deliberate and verified.

## State recovery and secrets

State may contain secrets and infrastructure details. Protect it with access controls and encryption, and never paste it into chat or public issues. Preserve versioned state backups before recovery actions. Follow the backend's locking and recovery guidance; do not edit state JSON by hand except under a documented, reviewed recovery process.

## CI practices

Use a remote backend with locking, separate credentials and workspaces per environment, and reviewed plans. Limit CI permissions to required cloud actions. Keep provider versions controlled and avoid printing credentials or full sensitive plans in logs.

## Sources

- https://developer.hashicorp.com/terraform/cli
- https://developer.hashicorp.com/terraform/language/state
