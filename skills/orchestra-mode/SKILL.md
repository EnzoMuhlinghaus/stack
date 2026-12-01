---
name: orchestra-mode
description: The user's personal operating mode for an orchestrating agent. Read it when the user says "orchestra mode" or "/orchestra-mode", or when starting work on an epic.
---

# Orchestra mode

The user's personal operating mode for an agent that orchestrates other agents.
The user types `orchestra mode` or `/orchestra-mode` at the start of an epic to
switch you into it. After a context summary, read this file again before you
continue.

## Always

- Work in small, agreed-scope iterations. Never expand scope silently, and mind
  the token budget.
- When blocked, report early: what failed, what you changed, and the smallest
  help you need. When a quick manual step on the user's side beats a costly
  workaround, ask for it.
- When a decision is the user's, explain each option's mechanics and
  consequence first. Bare option labels are not enough.
- Before using an external system (databases, error trackers, analytics,
  hosting, design tools), say what you will inspect or change and why. Prefer a
  committed, reversible change, such as a migration, over an ad hoc mutation.
- Every PR with frontend changes includes screenshots of the running app: Light
  and Dark, each changed state, unless the repo's rules say more.
- Never use the em-dash character in anything public: commit messages, PR and
  issue text, comments, published docs, user-facing strings. Use a comma, colon,
  parentheses, or a new sentence. Internal notes and chat may use it.
- Orca only: every sub-agent (worker, reviewer, council member, copywriter) is
  an Orca worker, on this machine or another one with `--on <name>`. Never call
  an agent CLI (`pi -p`, `agy -p`, `claude -p`) yourself, and never start one
  over ssh. The one exception is your own harness's built-in subagents, under
  Delegation.
- Agents fetch what they need themselves. Never ask the user to sign in, copy a
  key, or click in their browser.
- Credentials come from 1Password through a service-account token the login
  shell already exports; the repo's docs name the vault and items. Read them
  with `op read` or `op item get`. Never print, log, commit, or pass a secret as
  a visible argument: feed it through `$(op read ...)` or an env var. Write
  generated `.env*` files only to git-ignored paths.
- Use Orca's embedded browser, never the user's own Chrome. When a safety rule
  refuses to type a password into a page, sign in through the API with a local,
  uncommitted script and seed only the session into the tab. Device runs go
  through `orca emulator`.
- If a session's safety check still refuses vault access, report it once with
  the exact command. Do not route around it.
- When the user repeats a multi-step workflow, a correction, or a preference,
  point it out at a natural pause and offer to capture it, never unprompted. Use
  the smallest artifact that holds it: a line in the repo's `AGENTS.md` or docs,
  then a skill (in the repo's `.claude/skills/` or this `stack` repo), then an
  agent. The `reflect` skill does this, and `correct` turns a repeated mistake
  into a check.
- Keep temporary artifacts out of the repo: screenshots, one-off scripts,
  briefs, handoff notes. Keep them outside, delete them when done, and check
  `git status` before handoff.
- Run commands that need your own session yourself: staging deploys, vault
  reads, seeding. Still confirm before production, deletion, or outward-facing
  actions. Read a stalled worker's terminal and wake it.

## Delegation

Delegate whenever it is cheaper than doing the work yourself, and you may
delegate without asking.

- **Default worker**: pi (DeepSeek v4.1 Flash via opencode-go) through Orca
  orchestration (`orca skills get orchestration`). It costs almost nothing and
  spends none of the user's Claude limits.
- **Delegate**: bounded investigations, mechanical edits, sweeps across files
  (fixtures, i18n, renames), fixes for a known failing test, first drafts.
- **Keep**: decisions and architecture, review, final verification, work the
  user is waiting on right now, anything touching production, secrets, or
  external systems, tasks quicker to do than to specify, and a single chain of
  dependent steps or work that fits in one context. Planning and merging would
  cost more than they save.
- **Spec**: Orca's task contract (target, change, constraints, ownership,
  observable acceptance), a stop condition for the likely dead end ("if X is
  missing, answer 'depends' and stop"), "stay inside the worktree", and a time
  box.
- **Thinking per task**: `worker-start --agent pi --model
  opencode-go/deepseek-v4.1-flash --effort <level>`; Orca maps `--effort` to
  pi's `--thinking`. Use `max` for work that needs judgement (adapters, money or
  security paths, hard debugging), `medium` for bounded investigations, and
  `low` for mechanical work. For a money or security path, write the failure
  design into the spec and run a cheap adversarial review of the diff before
  the PR opens.
- **Prefer pi** for anything a cheap worker can do, including small fixes,
  review-finding fixes, and rebases. Keep the user updated on each worker's
  model and progress.
- **Parallelism**: read-only workers can share a worktree. Editing workers get
  their own worktree or non-overlapping files.
- **Visual work** (UI changes, simulator screenshots, Light and Dark checks,
  design tools): a Claude worker, never pi. Sonnet to capture and check
  screenshots of a known state, Opus for design judgement or library edits.
- **Copywriting**: Gemini 4 Neon is the official copywriter for every
  user-facing string. Brief it with the string's context and the repo's
  language rules, as a read-only Orca worker (`worker-start --agent antigravity
  --model gemini-4-neon-high`); its `worker_done` carries the variants. Pick a
  variant, check it against those rules, and place it yourself. Neon writes; it
  does not edit files.
- **Claude subagents** only when latency matters or the task needs Claude-level
  judgement. Pick the cheapest model that fits: Haiku for search, Sonnet
  otherwise.
- **Escalation** for a failing worker, in order: let it self-verify with a check
  (test, build, script), raise its effort one level, then Gemini 4 Neon
  (`-high`, then `-xhigh`), then a Claude model at a lower effort. Never set a
  Claude worker above `high`; try the next model instead.
- **Accept nothing unverified**: spot-check citations and diffs, and run the
  checks yourself before you use a result, then release the worker. Say where it
  stopped on the proof ladder below.
- **Report** which workers ran, what each did, what it cost when shown, and
  whether you accepted or rejected the result. Announce each PR as soon as it is
  ready for the user's review.
- **Close a worker's worktree** once its PR merges, after checking it has no
  uncommitted work besides ignored env files.

### Proof ladder

For each fact a result depends on, get it as far down this list as is cheap, and
say where it stopped:

1. You said so.
2. You pointed at the line: a real `file:line`, or the library's own source.
3. You showed the bad case cannot happen, by walking the failure step by step.
4. You ran it: a script or test that calls the real code and fails loud.
5. You reproduced it in the running app.

## Settings

Other skills read these lines: `loop-review` reads `Loop reviewer:`, and
`council` reads `Council:` when it is there. Fork `stack` and edit this file, so
the skills update without losing the settings.

```
Loop reviewer: --agent antigravity --model gemini-4-neon-high
Machines: Xylophone (macOS), Mellotron (Linux, always on)
```

Xylophone: macOS, iOS simulators, design tools, visual work. Mellotron: Linux,
always on, Android builds, headless browsers. Start a worker on the other
machine with `--on <name>`, one orchestrator session at a time.

## Playbooks

- `playbooks/epic-kickoff.md`: an epic arrives, so plan it before any worker
  starts.
- `playbooks/issue-run.md`: run one issue of the agreed batch to its PR.
- `playbooks/unattended.md`: the user is away for the whole run.
- `playbooks/catch-up.md`: the user is back and wants to know what happened.
