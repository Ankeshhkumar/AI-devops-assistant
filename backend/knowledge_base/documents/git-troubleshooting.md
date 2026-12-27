---
title: Git Troubleshooting Runbook
category: Git
document_type: troubleshooting_runbook
source_urls:
  - https://git-scm.com/docs
  - https://docs.github.com/repositories
---

# Git Troubleshooting Runbook

## Establish repository and branch state

Before changing history, capture the current directory, branch, remotes, and working tree:

```sh
git status --short --branch
git branch --show-current
git remote -v
git log --oneline --decorate -10
```

Confirm the remote and branch point to the intended repository. Do not paste credential-bearing remote URLs into shared logs.

## Merge conflict

Use `git status` to identify conflicted files. Open each conflict and understand both sides before editing. Remove conflict markers, validate the result, then stage only the resolved files. Complete the merge or rebase with the appropriate continuation command. If uncertain, preserve a copy or use the documented abort command to return to the pre-operation state.

## Push rejected or branch diverged

Fetch first and inspect the relationship between local and remote branches:

```sh
git fetch --prune
git log --oneline --left-right --graph HEAD...@{upstream}
```

A non-fast-forward rejection means the remote has commits absent locally. Integrate them through the team's merge or rebase policy. Avoid force pushing shared branches. If rewriting a personal branch is necessary, use lease protection and verify the exact target.

## Detached HEAD or lost commit

A detached HEAD means commits can be made but are not attached to a named branch. Create a branch at the current commit if the work should be retained. Use `git reflog` to locate recent local HEAD movements; reflog entries are local and can expire. Do not run cleanup commands before recovering valuable work.

## Accidentally staged or committed a file

Use `git diff --cached` to review staged content. Unstage a file without discarding edits using `git restore --staged <path>`. If a secret was committed, removing it in a later commit does not erase exposure: revoke or rotate it, then follow the repository's history cleanup procedure.

## Authentication and remote errors

Check the remote URL, credential helper, SSH key selection, host trust, and account permissions. Use the provider's supported authentication flow. Never include access tokens in URLs, shell history, issue comments, or diagnostics.

## Safe habits

Review `git diff` before committing and `git diff --check` for whitespace issues. Keep commits focused. Confirm the branch before pushing. Treat reset, clean, rebase, and force-push operations as potentially destructive and inspect their effects first.

## Sources

- https://git-scm.com/docs
- https://docs.github.com/repositories
