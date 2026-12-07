# Issue run

Run one issue from the agreed batch to its PR. Delegation comes from the
`orchestra-mode` skill; this file is the order of operations.

## Delegate

Write the spec: target, change, constraints, ownership, observable acceptance, a
stop condition, "stay inside the worktree", and a time box. Start one Orca
worker with the worker and effort the kickoff chose. Read its `worker_done`
before you build on its work.

## Verify the worker yourself

Do not trust the report. Read the full diff, run the checks yourself, and
spot-check every citation. A worker that says tests pass without output has
proven nothing. If the diff grew past the issue, or the spec was wrong, cut it
back before review.

## Loop review

Run `loop-review` when the change touches money, security, or state, or when the
kickoff said so. Fix the findings you agree with, decline the rest with a
reason, and stop when the reviewer approves the current diff.

## File and babysit

File the PR with `file-pr`, following the repo's own rules first. Babysit it with
`babysit-pr` until required checks are green and each finding is fixed or
declined with a reason. Do not post comments the task does not need.

## Merge

Merge only inside the repo's merge rules: its own policy, branch protection, and
the grant this issue has. A design or visible UI change waits for the user. When
merging is not yours, stop with the PR ready and say who must merge it.

Then close the worker's worktree once its PR merges, after checking it has no
uncommitted work besides ignored env files. Report the PR link, the worker's
model, and what you verified yourself.
