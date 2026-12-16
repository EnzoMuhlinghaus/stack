---
name: full-send
description: Trigger when the user says 'full send', 'full send fast', or 'full stop'. Runs a change end-to-end autonomously through proof, review, PR, CI, and (unless 'full stop') merge.
---

# Full Send

The user is not watching this thread and wants you to carry the work end-to-end
autonomously. Your updates go unread until long after you stop. Do not assume
this grant unless the user explicitly says `full send`, `full send fast`, or
`full stop`.

## Modes

| Trigger | Loop review | Proof | Merge |
|---|---|---|---|
| **full send** (default) | Risk-gated (`loop-review` for money, security, auth, permissions, state/concurrency, or when asked; otherwise self-review diff once) | Full Proof below | Merges once merge gate passes |
| **full send fast** | Skip (self-review diff once) | Green CI is enough for logic, config, and docs; UI/runtime changes still need full Proof; watch with `pr-wait --until green` unless repo `AGENTS.md` requires a gating bot | Merges once merge gate passes |
| **full stop** | Risk-gated (same as `full send`) | Full Proof below | **Never merges.** Disable auto-merge and remove from merge queue before pushing; stop open and merge-ready |

None of these modes grant a force-push. To update a branch, follow `babysit-pr`:
rebase onto a new branch and open a replacement PR.

## Testing permission

Any of the three triggers grants permission for the test methods Proof needs,
overriding ask-first or leave-it-to-the-user rules (browser automation,
simulators, running the app, screenshots, visual checks). Rules naming specific
commands or fixtures still apply. This grant does not cover production changes,
data deletion, or bypassing a harness approval prompt.

## Steps

1. **Finish the change.** Complete the goal with the smallest change that
   works. If on the default branch, create a branch first. When an edit is
   bounded and large enough to repay writing the spec, delegate it to a cheap
   worker (`zoz-mode/scripts/dispatch-worker`), and send visual checks you do
   not run yourself to Claude workers; do small edits directly. Keep
   decisions, review, and final verification yourself.
2. **Prove it.** Get proof matching the selected mode (see Proof).
3. **Get feedback.** In `full send` and `full stop`, run `loop-review` when the
   diff touches money, security, auth, permissions, or state/concurrency, or
   when the user asked for it; otherwise self-review the diff once before
   filing (review bots and CI still cover the PR). Skipped in `full send fast`.
4. **File the PR** with `file-pr` (using `gh-post`). Rebase onto the latest
   default branch first. Put how you proved the change in the PR description.
5. **Babysit the PR** with `babysit-pr` (`pr-wait`). Fix real findings and CI
   failures, proving each fix before pushing.
6. **Merge or stop.**
   - In `full send` / `full send fast`: merge once the merge gate passes.
   - In `full stop`: verify the live PR is open, not a draft, and not queued for
     auto-merge, then hand off ready-to-merge.
7. **Report** in your final message: the mode used, PR link, merge commit (or
   final head and open/unmerged confirmation for `full stop`), your proof,
   review outcome, and decisions made.

Stay active from step 1 to step 7 using `pr-wait` so events wake you rather than
stopping while checks are pending.

## Proof

Proof is evidence you observed yourself in this session:

- Reproduce the original failure, apply the fix, then watch it pass.
- Run the repo's CI checks (typecheck, lint, tests).
- Add one focused test that fails without the fix when the behavior has none.
- For UI and runtime behavior, run the app and inspect the change (use the
  repo's `verify-<app>` skill when present). Follow `file-pr` for screenshots.

Never mark a check verified without observing it. If you cannot prove a change,
ask the user.

## Merge gate

All of these must hold on the latest commit:

- Proof covers every change in the diff.
- Required checks are green.
- Review bots finished and every finding is fixed or dismissed with a reason.
- No human review still requests changes.
- Branch is up to date with base and mergeable.

Merge through `~/.agents/skills/leaving-pr-comments/scripts/gh-post pr-merge`
with the repo's configured `--method` (`squash`, `merge`, or `rebase`), which
verifies the merge gate mechanically and provides no `--admin` bypass. If
auto-merge or a merge queue is used, wait until GitHub reports merged.

## Asking the user

Ask only when you cannot continue alone: unprovable change, unfixable merge
gate, action outside the grant (production, data deletion, closing a PR,
force-push, external system mutation), ambiguous goal, or superseded PR. Include
full context (PR link, blocker, options with mechanics and consequences,
recommendation first):

- **Orchestrator under `zoz-mode`:** offload the call with
  `~/.agents/skills/zoz-mode/scripts/needs-you add --notify` so the Main
  Session surfaces it without worker noise.
- **Attended session:** use the harness question tool.
- **Unattended standalone session:** do not block on a question tool; take the
  safe path by leaving the PR open and unmerged, and lead your final message
  with the question.
