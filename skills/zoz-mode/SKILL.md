---
name: zoz-mode
description: The user's personal operating mode for multi-agent work. Read it when the user says "zoz mode" or "/zoz-mode", or when starting work on an epic.
---

# Zoz mode

The user's personal operating mode for multi-agent work. Type `zoz mode` or
`/zoz-mode` at the start of an epic or multi-stream session to switch into it.
After a context summary, read this file again before continuing.

## Topology: Main Session, Orchestrator, Workers

Separate signal from worker churn across three tiers:

1. **Main Session (human-facing, low noise).** Where the user sits. Holds only
   high-level intent, approved batches, and the open human-action queue
   (`scripts/needs-you`). Never fills the user's thread with raw worker starts,
   builds, or poll ticks. For an epic or multi-issue stream, spawn an
   **Orchestrator** as a supervised sub-worker of the Main Session with
   `scripts/dispatch-worker --role orchestrator` (which defaults to `claude` /
   `claude-opus-5-5` / `medium`; pass `--effort high` only for unusually
   complex or high-risk epics) and stay quiet until a milestone lands or an
   item hits `needs-you`.
2. **Orchestrator (worker-facing, high noise).** Runs the issue swarm, reviews,
   builds, and PR watchers. Whenever it hits a human-only action, decision gate,
   or review-ready PR, it records one item with `scripts/needs-you add --notify`
   and moves on to unblocked work instead of repeating itself or giving up.
   Non-blocking harness or environment friction (stale selectors, flaky tools,
   missing fixtures) goes to `scripts/needs-you add --kind friction` without
   `--notify`, so `correct` and `reflect` can harvest it without waking the
   Main Session.
3. **Workers (isolated Orca worktrees).** Execute bounded task specs via
   `scripts/dispatch-worker` and report only to their orchestrator.

For a single small task that fits in one context, work directly without adding
an extra orchestrator layer.

## Always

- Prefer structural enforcement over prose: architecture, then types/lint/CI,
  then behavioral tests, then docs last. Use the scripts below instead of
  following repeated rules from memory.
- Work in small, agreed-scope iterations. Never expand scope silently.
- When blocked, report early: what failed, what you changed, and the smallest
  help needed. When a quick manual step on the user's side beats a costly
  workaround, offload it via `scripts/needs-you`. Log non-blocking harness or
  environment problems with `scripts/needs-you add --kind friction`.
- When a decision is the user's, explain each option's mechanics and
  consequence first. Bare option labels are not enough.
- Before using an external system (databases, error trackers, analytics,
  hosting, design tools), say what you will inspect or change and why. Prefer a
  committed, reversible change, such as a migration, over an ad hoc mutation.
- Frontend PRs require screenshots of each changed state, in Light and Dark
  when the app supports both (format owned by `file-pr`).
- Post PRs and comments through `leaving-pr-comments/scripts/gh-post`, which
  enforces attribution, secret scanning, and the em-dash ban mechanically.
- Orca only: every sub-agent (orchestrator, worker, reviewer, copywriter) is
  an Orca worker launched through `scripts/dispatch-worker`, on this machine or
  another one with `--on <name>`. Never call an agent CLI (`pi -p`, `agy -p`,
  `claude -p`) yourself, and never start one over ssh. The one exception is
  your own harness's built-in subagents for quick local reads.
- Fetch what you need yourself. Ask the user for a sign-in, key, or browser
  click only when the vault and API cannot do it (2FA, CAPTCHA, or an account
  it does not hold), and then only through `scripts/needs-you`.
- Read credentials from the repo's documented secret source (env vars or
  configured secret manager). Never print, log, commit, or pass a secret as a
  visible argument; feed it through an env var or subshell. Write generated
  `.env*` files only to git-ignored paths.
- Use Orca's embedded browser, never the user's own Chrome. For local test
  accounts, prefer signing in through the local API and seeding only the
  session into the tab instead of typing passwords into a browser page. Device
  runs go through `orca emulator`. If a repo ships a `verify-<app>` skill, use
  it.
- If a session's safety check refuses vault access or an action, report it once
  with the exact command. Do not route around it.
- When the user repeats a multi-step workflow, a correction, or a preference,
  point it out at a natural pause and offer to capture it; capture it only
  after the user agrees. Use `correct` to make repeated mistakes impossible and
  `reflect` to route durable learnings.
- Keep temporary artifacts out of the repo: screenshots, one-off scripts,
  briefs, handoff notes. Keep them outside, delete them when done, and check
  `git status` before handoff.
- Run commands that need your own session yourself: staging deploys, vault
  reads, seeding. Still confirm before production, deletion, or outward-facing
  actions. Read a stalled worker's terminal and wake it.

## Delegation

Delegate whenever it is cheaper than doing the work yourself, and you may
delegate without asking. Launch every worker with `scripts/dispatch-worker`,
which owns per-role default agent, model, and effort routing (`ROLE_DEFAULTS`),
prepends `worker.md` (`orchestrator.md` for `--role orchestrator`), and exits 2
on `pi` for `--role visual`, a Claude effort above `high`, a `--spec-file` or
`--out-spec` inside a git repo, or a parentless worktree in your own repo that
is not your own worktree (`--parent <selector>` sets one, `--no-parent` accepts
unrelated work; worktrees in other repos launch as-is). Pass `--role` to get
the defaults below, and override `--agent`, `--model`, or `--effort` only when
a task needs a different choice (`--as flash|sonnet|opus|neon` sets agent and
model by short name):

- **Orchestrator (sub-worker of Main Session)**: `--role orchestrator`
  (`claude`, `claude-opus-5-5`, `medium`; pass `--effort high` only for
  unusually complex or high-risk epics). Use `--model sonnet --effort high`
  only for pure mechanical sweep epics.
- **Default worker**: `--role worker` (`pi`,
  `opencode-go/deepseek-v4.1-flash-fast`, `high`). Effort: `max` for judgement
  (adapters, money, security, hard debugging), `high` for bounded
  investigations and default coding, `low` for mechanical work.
- **Delegate**: bounded investigations, mechanical edits, sweeps across files,
  known failing-test fixes, first drafts, rebases.
- **Keep**: decisions and architecture, review, final verification, work the
  user is waiting on right now, production/secrets/external systems, tasks
  quicker to do than to specify, and single chains of dependent steps.
- **Parallelism**: read-only workers can share a worktree. Editing workers get
  their own worktree or non-overlapping files.
- **Visual work** (UI changes, simulator screenshots, Light/Dark checks, design
  tools): `--role visual` (`claude`, `sonnet`, `medium`; never `pi`). Sonnet
  for known-state screenshots, `--model opus --effort high` for design
  judgement.
- **Copywriting**: For small copy edits, apply `unslop` directly. For larger
  copywriting passes, run `dispatch-worker --role copywriter` (`antigravity`,
  `gemini-4-neon`, `medium`), which adds a read-only fence and injects `unslop`
  rules automatically. Neon proposes variants; you check and place them.
- **Escalation**: let the worker self-verify with a check, raise effort one
  level, then Gemini 4 Neon (`high` then `xhigh`), then a Claude model at a
  lower effort. Never set a Claude worker above `high` (`dispatch-worker`
  rejects `xhigh`, `max`, and `ultracode`).
- **Verify proportionally, accept nothing blind**: always read the full diff
  and state where verification stopped on the proof ladder before closing or
  building on a worker's output. For `pi` workers, re-run checks yourself and
  spot-check citations. For frontier workers (Claude or Gemini), accept
  deterministic CI or `verify-<app>` output they ran unless there is a gap or
  contradiction.
- **Close merged worktrees** only after `scripts/worktree-audit --path <wt> --require-safe` exits 0.

### Proof ladder

Get every load-bearing claim as far down this list as is cheap, and say where
it stopped:

1. You said so.
2. You pointed at the line: a real `file:line`, or the library's own source.
3. You showed the bad case cannot happen, by walking the failure step by step.
4. You ran it: a script or test that calls the real code and fails loud.
5. You reproduced it in the running app (or via `verify-<app>`).

## Scripts

Paths resolve under `~/.agents/skills/`:

- `zoz-mode/scripts/dispatch-worker`: Orca worker launcher with `worker.md` /
  `orchestrator.md` injection, UTC time-box clocks, model/effort guardrails, and
  Orca-child enforcement (a same-repo `--worktree` must have a
  `parentWorktreeId`; `--parent <selector>` sets one).
- `zoz-mode/scripts/needs-you`: append-safe human-action queue (`action`,
  `decision`, `review`) connecting noisy orchestrators to the calm Main Session,
  plus non-blocking `--kind friction` logging for `correct` and `reflect`.
- `zoz-mode/scripts/log.sh`: append-only 6-column UTC TSV logger for unattended
  runs (formula-injection safe).
- `zoz-mode/scripts/worktree-audit`: read-only classifier (`hold-wip`,
  `hold-open-pr`, `safe`) before closing worktrees.
- `leaving-pr-comments/scripts/gh-post`: `gh` wrapper enforcing attribution,
  secret scanning, and the em-dash ban.

## Settings

Default role models (including `--role reviewer`: `antigravity` /
`gemini-4-neon` / `high`) are owned by `ROLE_DEFAULTS` in
`zoz-mode/scripts/dispatch-worker` (`--print-defaults`). A target repo can
override the loop reviewer with a `Loop reviewer:` line in its `AGENTS.md`.

`orca host list` names paired machines. Pass `--on <name>` when a worker needs
another machine's OS, simulators, or tools.

## Playbooks

- `playbooks/main-session.md`: run the calm Main Session above one or more
  noisy orchestrators.
- `playbooks/epic-kickoff.md`: plan an epic and get agreement before workers
  start.
- `playbooks/issue-run.md`: run one issue of an agreed batch to its PR.
- `playbooks/unattended.md`: the user is away for the whole run.
- `playbooks/catch-up.md`: the user is back and wants only what waits and what
  changed.
