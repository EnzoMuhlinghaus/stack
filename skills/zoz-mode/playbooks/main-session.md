# Main Session

Keep the user's thread calm and high-signal by separating the **Main Session**
from noisy **Orchestrators**.

## When to split

- **Split into Main + Orchestrator(s)** for epics, multi-issue batches, parallel
  workstreams, or long babysitting loops. One Main Session can supervise
  multiple Orchestrators at once.
- **Stay in one session** for quick interactive fixes or single-context tasks
  where spinning up an orchestrator costs more than it saves.

## Spawning an orchestrator

After the user agrees to a batch (from `playbooks/epic-kickoff.md`), write a
focused workstream spec outside the repo and launch a dedicated Orchestrator as
a supervised sub-worker of the Main Session. Create its worktree as a child of
yours (`orca worktree create --name epic-42 --parent-worktree active --json`),
and pass `--parent <selector>` to `dispatch-worker` if a worktree is parentless:

```bash
~/.agents/skills/zoz-mode/scripts/dispatch-worker \
  --role orchestrator \
  --spec-file /tmp/epic-42-spec.md \
  --worktree current \
  --task-title "Orchestrator: epic #42"
```

`--role orchestrator` defaults to `claude` / `claude-opus-5-5` / `medium`; pass
`--effort high` only for unusually complex or high-risk epics.

Include your own Orca session ID (`orca status --json` -> `caller.orcaSessionId`)
in the spec so the orchestrator passes `--main <id> --notify` to
`scripts/needs-you add`.

## Staying low-noise

- Do not mirror worker starts, test logs, or `pr-wait` ticks into the Main
  Session. The orchestrator absorbs all of that churn.
- When an orchestrator sends a `needs-you` item, surface it cleanly without
  restating background noise.
- Check the full open queue anytime with:

```bash
~/.agents/skills/zoz-mode/scripts/needs-you list --open
```

## Draining the queue when the user returns

1. Run `needs-you list --open` and lead with what needs the user, riskiest
   first (using `playbooks/catch-up.md` format: the call, your pick, evidence,
   risk).
2. As the user knocks out each item, resolve it and route the answer back to
   the waiting orchestrator:

```bash
~/.agents/skills/zoz-mode/scripts/needs-you resolve <id> \
  --answer "<user decision or action taken>" --reply
```

3. Once open items are cleared (`all clear`), launch the next orchestrator or
   epic without carrying the previous stream's noise into context.
