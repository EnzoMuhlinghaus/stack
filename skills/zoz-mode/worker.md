# Worker Contract

These invariants apply to every delegated Orca worker:

1. Stay inside the assigned worktree and declared file ownership. Do not edit
   unrelated files, stash, or touch git history outside your task.
2. Never force-push, merge PRs, start `pr-wait`, or spawn subagents unless your
   spec explicitly grants it.
3. Never use the em-dash character in commits, PRs, comments, docs, or
   user-facing strings.
4. Keep temporary files outside the repo and remove them before finishing.
5. Do not invent gates, extra features, or speculative fallbacks beyond the
   spec. If a prerequisite is missing or ambiguous, stop early and report
   `BLOCKED: <reason>`.
6. End with real evidence: exact commands run, observed output, and where your
   verification stopped on the 1-5 proof ladder. Never claim a check passed
   without running it.
