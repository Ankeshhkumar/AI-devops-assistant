---
title: GitHub Actions CI Troubleshooting Runbook
category: GitHub Actions
document_type: troubleshooting_runbook
source_urls:
  - https://docs.github.com/actions/monitoring-and-troubleshooting-workflows
  - https://docs.github.com/actions/using-workflows/workflow-syntax-for-github-actions
---

# GitHub Actions CI Troubleshooting Runbook

## Find the first failing step

Open the failed workflow run and identify the job and earliest failing step. Capture the workflow file path, event type, ref, commit SHA, runner type, and relevant log lines. Later failures may be consequences of the first error.

Check whether the run was triggered by push, pull request, schedule, or manual dispatch. Branch and event context can change permissions, available secrets, and checkout behavior.

## Workflow was not triggered

Inspect the workflow's `on` filters for branch, path, tag, and event mismatches. Check whether the workflow file is under `.github/workflows/` and whether YAML syntax is valid. A workflow skipped by a path or branch filter may be expected.

## Checkout or dependency installation fails

Check the requested ref, repository permissions, submodules, Git LFS requirements, package registry access, and network availability. Confirm that the runtime version exists on the selected runner and that the lock file agrees with the package manager command. Prefer locked dependency installation for repeatable builds.

## Tests pass locally but fail in CI

Compare OS, runtime, dependency versions, environment variables, locale, timezone, filesystem case sensitivity, and available services. Inspect test order and parallelism for shared-state or timing problems. Reproduce using the same version matrix and service configuration where possible.

## Artifact or cache problems

Distinguish cache from artifact: caches accelerate repeatable dependency setup; artifacts transfer outputs from a run. Check key composition, restore keys, path existence, retention settings, and whether the producer and consumer jobs have the required dependency relationship. Do not assume a cache contains current build output.

## Secrets or permissions are missing

Secrets may be unavailable to workflows from forks or restricted environments. Check repository, organization, and environment configuration without printing secret values. Review the workflow's `permissions` block and the token scope required by each action. Grant only the permissions needed by the job.

Never echo tokens, dump all environment variables, or put credentials in command arguments or artifacts. If a value may have been exposed, revoke or rotate it.

## Runner or deployment step fails

Check runner availability, disk space, service health, network reachability, and deployment target. For self-hosted runners, review host health and isolation. Before deployment, confirm the target environment and commit; use protected environments and required reviewers for sensitive targets.

## Reliable workflow practices

Pin third-party actions to a reviewed full commit SHA where feasible. Set explicit job permissions, timeouts, concurrency behavior, and runtime versions. Use least privilege and avoid executing untrusted pull-request code with privileged credentials. Keep logs useful while redacting secrets.

## Sources

- https://docs.github.com/actions/monitoring-and-troubleshooting-workflows
- https://docs.github.com/actions/using-workflows/workflow-syntax-for-github-actions
