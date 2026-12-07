# Unattended run

Use this when the user is away for the whole run and will read nothing until
they are back.

## Keep one decision log

Keep one TSV file outside the repo, one row per decision:

```
ts	phase	decision	why	evidence	result
```

- `ts`: ISO8601 timestamp.
- `phase`: the issue or workstream.
- `decision`: what you chose or did, in one line.
- `why`: the reason in plain words.
- `evidence`: a pointer that proves it, such as a commit, PR number,
  `file:line`, or screenshot path. Never a paragraph.
- `result`: the outcome, such as `checks green`, `reverted`, `open`.

Append only. A wrong call gets a new row that supersedes it; never edit or
delete a row. Prefer evidence from a committed script over a hand-run one-off.

## Log decisions, not actions

Every command you ran is not a decision. The log answers "why does this look
like this", not "what did you type". Write a row when you pick between paths,
finish a unit with its verification, pivot or revert, hit a blocker, or start a
new run against an existing log. Keep cells single line and concrete.

## Never take the human's actions

The repo's rules and the user's own rules reserve some actions for a human:
merging when the policy says so, production changes, deletions, outward-facing
messages, force-pushes, sign-ins the vault cannot do (two-factor prompts,
CAPTCHAs, accounts it does not hold), and spending money. Leave them, log them,
and list them in the catch-up. Autonomy removes the waiting, not the permission.

## Finish with the catch-up

End the run with `playbooks/catch-up.md`, so the user opens one message that
says what waits on them, what happened, and what each open call needs.
