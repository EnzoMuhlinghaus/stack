---
name: takeover
description: Take over or modernize an existing PR, stale branch, or agent thread while judging whether it still belongs and preserving contributor credit. Use when asked to take over or modernize/rebase a PR.
disable-model-invocation: true
---

# Takeover

Finish an inherited PR, stale branch, or agent thread by modernizing the idea,
not just rebasing commits. A clean rebase does not prove the work still belongs
in the product, and a prior handoff is context, never proof.

## Guardrails

- Fetch latest `origin` for the target branch and its actual base branch before
  judging or editing anything.
- Treat existing worktree changes as user-owned; use a disposable worktree when
  the active checkout is dirty or busy.
- Never force-push or overwrite the original PR/branch without permission.
  Create a new branch (e.g. `<branch>-modernized`) and open a replacement PR
  unless the user explicitly requested an in-place continuation.
- Preserve Git authorship and co-author trailers (including in squash merge
  commits, using verified identities, never guessed emails). Credit original
  contributors and link the original PR; model attribution does not replace
  contributor credit.
- Do not merge or close the original PR unless explicitly authorized.

## 1. Establish intent and check base drift

Read the PR/branch/thread, commits, review findings, comments, and full diff.
State the smallest coherent goal before judging the implementation.

Compare against commits and PRs merged to the base branch since divergence:

- Was the same problem already solved or superseded?
- Did APIs, types, schemas, or ownership boundaries change?
- Would landing this restore removed behavior or create two ways to do one
  thing?

## 2. Choose a disposition before pushing

- **MODERNIZE:** Goal still fits and implementation shape is sound. Rebase,
  resolve conflicts, finish remaining work, verify, and open a replacement PR.
- **REWORK:** Goal still fits, but rebasing would preserve the wrong design.
  Explain the smallest rewrite and stop unless the user asked for rework.
- **CLOSE:** Superseded, obsolete, or not worth its cost. Cite concrete
  evidence and stop; ask before closing the original PR.

Age alone is not evidence, and sunk effort is not a reason to keep a PR alive.

## 3. Rebase, finish, and verify

For `MODERNIZE` (or authorized `REWORK`):

1. Import the original commits onto a fresh branch in a disposable worktree and
   rebase onto the latest base branch.
2. Compare pre- and post-rebase commits with `git range-diff` to confirm no
   intended behavior vanished and no landed behavior regressed.
3. Add your fixes as separate commits. Simplify where possible without dropping
   intended behavior; do not defend broken inherited code.
4. Independently verify the real behavior (focused checks, reproduction, or repo
   `verify-<app>`). Green mocked tests do not prove user-facing behavior.
5. Open or update the PR with `file-pr` (`gh-post`), then watch with
   `babysit-pr`. Post any needed comments through `leaving-pr-comments`
   (`gh-post`). Ask before closing the original PR.

## Report

Lead with `MODERNIZE`, `REWORK`, or `CLOSE` (or takeover status for a local
thread) and why. Then summarize base drift, what changed, how credit was
preserved, checks and live verification run, and the remaining decision or PR
link.
