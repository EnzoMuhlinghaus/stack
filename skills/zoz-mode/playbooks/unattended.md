# Unattended run

Use this when the user is away for the whole run and will read nothing until
they are back.

## Keep one decision log

Log every decision outside the repo using `scripts/log.sh`, which enforces the
6-column UTC TSV format, single-line cells, and spreadsheet formula escaping:

```bash
~/.agents/skills/zoz-mode/scripts/log.sh <log.tsv> \
  "<phase>" "<decision>" "<why>" "<evidence>" "<result>"
```

Columns: `ts`, `phase`, `decision`, `why`, `evidence`, `result`. Append only. A
wrong call gets a new row that supersedes it; never edit or delete a row. Prefer
evidence from a committed script or `verify-<app>` over a hand-run one-off.

## Log decisions, not actions

Every command you ran is not a decision. The log answers "why does this look
like this", not "what did you type". Write a row when you pick between paths,
finish a unit with its verification, pivot or revert, hit a blocker, or start a
new run against an existing log.

## Never take the human's actions

The repo's rules and the user's own rules reserve some actions for a human:
merging when the policy says so, production changes, deletions, outward-facing
messages, force-pushes, sign-ins the vault cannot do (two-factor prompts,
CAPTCHAs, accounts it does not hold), and spending money. Leave them, log a row
with `scripts/log.sh`, and record them in `scripts/needs-you add` so the
catch-up surfaces every waiting item automatically. Autonomy removes the
waiting, not the permission.

## Finish with the catch-up

End the run with `playbooks/catch-up.md`, reading `scripts/needs-you list
--open` first so the user opens one message showing what waits on them, what
happened, and what each open call needs.
