# Issue run

Run one issue from the agreed batch to its PR. Delegation rules live in
`zoz-mode`; this file is the order of operations.

## Delegate

Write the spec outside the repo: target, change, constraints, ownership,
observable acceptance, a stop condition, and a time box. Start one Orca worker
through `scripts/dispatch-worker` (which injects `worker.md` and enforces the
role and effort limits). Read its `worker_done` before building on its work.

## Verify the worker yourself

Always read the full diff before building on a worker's output. For `pi`
workers, do not trust the report: run the checks yourself and spot-check every
citation. For frontier workers (Claude or Gemini), accept deterministic CI or
`verify-<app>` output they ran unless there is a gap or contradiction. If the
repo has a `verify-<app>` skill and user-visible behavior is not yet proven,
run it. A worker that says tests pass without output has proven nothing. If the
diff grew past the issue, or the spec was wrong, cut it back before review. Log
any `FRICTION:` lines the worker reported with `scripts/needs-you add --kind
friction`.

## Loop review

Run `loop-review` when the change touches money, security, or state, or when the
kickoff said so. Fix the findings you agree with, decline the rest with a
reason, and stop when the reviewer approves the current diff.

## File and babysit

File the PR with `file-pr` (using `leaving-pr-comments/scripts/gh-post` so
em-dash and secret checks run mechanically), following the repo's own rules
first. Babysit it with `babysit-pr` until required checks are green and each
finding is fixed or declined with a reason.

## Merge or offload

Merge only inside the repo's merge rules: its own policy, branch protection, and
the grant this issue has. A design or visible UI change waits for the user.
When merging is not yours, stop with the PR ready and record one review item in
`scripts/needs-you add --kind review ... --notify` so the Main Session surfaces
it cleanly while you move on to unblocked issues.

Once the PR merges, run `scripts/worktree-audit --path <worktree> --require-safe`
and close the worker's worktree only when it exits 0. Report the PR link, the
worker's model (and usage if exposed), and what you verified yourself.
