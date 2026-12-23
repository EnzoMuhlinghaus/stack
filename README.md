# stack

Opinionated skills and guardrail scripts for multi-agent coding with
[Claude Code](https://claude.com/claude-code), Antigravity,
[Orca](https://github.com/stablyai/orca), and
[pi](https://github.com/earendil-works/pi).

Prose is the weakest way to enforce rules on coding agents. Every repeated rule
in this repo moves down into a script, a test, or a CI check that fails loud
when an agent skips it.

## Quick start

```bash
git clone https://github.com/EnzoMuhlinghaus/stack ~/dev/stack
~/dev/stack/install.sh
```

`install.sh` symlinks every skill into `~/.agents/skills/` (read by Orca,
Codex, Antigravity, and the `skills` CLI) and links `~/.claude/skills/<name>`
to that entry for Claude Code. Re-running it is safe: it updates only its own
links, leaves real files and folders untouched, and removes links to deleted
skills.

Run the repo's self-check and unit test suite locally (the same command CI runs):

```bash
./scripts/check-stack
```

To keep a checkout up to date automatically, add a cron job:

```cron
*/15 * * * * git -C ~/dev/stack pull --ff-only -q && ~/dev/stack/install.sh >/dev/null
```

## Requirements

- **macOS or Linux** with `git` and `python3` (3.9+) for `install.sh`, the
  guardrail scripts, and `./scripts/check-stack`.
- **Authenticated [GitHub CLI](https://cli.github.com) (`gh`)** for PR and
  worktree-audit workflows (`file-pr`, `babysit-pr`, `takeover`, `gh-post`).
- **[Orca](https://github.com/stablyai/orca)** for multi-agent orchestration,
  managed worktrees, and live app verification (`zoz-mode`, `loop-review`,
  `create-verification-skill`).
- **Agent harnesses** for whichever roles you configure in `zoz-mode`
  (defaults use [Claude Code](https://claude.com/claude-code), Antigravity,
  and [pi](https://github.com/earendil-works/pi)).

## How `zoz-mode` (it's me!) works

Talking directly to an agent that spawns dozens of workers buries real human
decisions inside build logs, test output, and poll ticks. `zoz-mode` separates
calm human interaction from worker churn across three tiers:

1. **Main Session (low noise).** Where you sit. Approves epic batches, shows
   only open human items from `scripts/needs-you`, and routes your answers back
   to waiting orchestrators.
2. **Orchestrator (high noise, sub-worker of Main).** Spawned via
   `dispatch-worker --role orchestrator`. Runs the issue loop, reads full worker
   diffs, drives verification and PR checks, and offloads human-only asks upward
   with `needs-you add --notify` instead of nagging or stalling.
3. **Workers (isolated Orca worktrees).** Execute bounded task specs in their
   own worktrees (or read-only on the active worktree for review and copy) and
   report back with proof-ladder evidence.

For small, single-context tasks, stay in one session and skip the orchestrator
layer.

```mermaid
flowchart TD
    User["You"] <-->|"batch approval and open asks"| Main["Tier 1: Main Session (Claude Code or Antigravity)"]
    Main -->|"dispatch-worker --role orchestrator"| Orch["Tier 2: Orchestrator sub-worker (Claude Opus 5.5, medium)"]
    Orch -->|"needs-you add --notify"| Queue["scripts/needs-you (locked human-action queue)"]
    Queue -->|"needs-you list --open"| Main
    Main -->|"needs-you resolve --reply"| Orch
    Orch -->|"dispatch-worker --role worker"| Pi["Tier 3: Coding workers (pi, DeepSeek v4.1 Flash Fast)"]
    Orch -->|"dispatch-worker --role visual"| Vis["Tier 3: Visual workers (Claude Sonnet or Opus)"]
    Orch -->|"dispatch-worker --role reviewer / copywriter"| Rev["Tier 3: Read-only specialists (Gemini 4 Neon)"]
    Orch --> Gates["Guardrails: gh-post, pr-wait, worktree-audit, log.sh, verify-app"]
```

### Model routing

Default role routing lives in one place: `ROLE_DEFAULTS` in
[`skills/zoz-mode/scripts/dispatch-worker`](skills/zoz-mode/scripts/dispatch-worker)
(checked in sync with this table by `scripts/check-stack`). Passing `--role`
selects the default agent, model, and effort automatically, and enforces hard
exit-2 rules before calling `orca orchestration worker-start`:

| Role | Agent and model | Effort | Mechanical guardrail |
|---|---|---|---|
| Main Session | Claude Code or Antigravity (`gemini-4-neon`) | `high` | Stays low-noise via `playbooks/main-session.md` |
| Orchestrator | `claude` (`claude-opus-5-5`) | `medium` (`high` for complex epics) | `--role orchestrator` sets defaults and injects `orchestrator.md` |
| Coding worker | `pi` (`opencode-go/deepseek-v4.1-flash-fast`) | `low` / `high` (default) / `max` | `--role worker` sets defaults and injects `worker.md` |
| Visual worker | `claude` (`sonnet` screenshots, `opus` design) | `medium` (default) / `<= high` | `--role visual` sets defaults; exits `2` on `pi` or Claude effort above `high` (`xhigh`, `max`, `ultracode`) |
| Loop reviewer | `antigravity` (`gemini-4-neon`) | `high` | `--role reviewer` sets defaults and adds read-only fence |
| Copywriter (large passes) | `antigravity` (`gemini-4-neon`) | `medium` | `--role copywriter` sets defaults, adds read-only fence, and injects `unslop` (frontmatter stripped) |

`--as` picks a model by short name instead: `flash` (DeepSeek), `sonnet`,
`opus`, or `neon` (Gemini). The names live in `MODEL_ALIASES` in the same script.

Escalation when a worker stalls: let it self-verify with a check, raise effort
one notch, switch to `gemini-4-neon` (`high`, then `xhigh`), then step up to a
Claude model at `high` or below.

## Structural enforcement

Rules follow a four-level ladder (defined in [`skills/correct/SKILL.md`](skills/correct/SKILL.md)):

1. **Architecture:** one owner per piece of state, one supported path, delete old paths.
2. **Scripts, types, lint, and CI:** reject invalid states with a non-zero exit code.
3. **Behavioral tests:** prove every new check fails on a real past mistake.
4. **Prose:** judgement calls only.

All scripts use Python 3 stdlib or POSIX `sh` with zero third-party runtime
dependencies:

| Script | Prose rule replaced | Contract |
|---|---|---|
| [`skills/zoz-mode/scripts/dispatch-worker`](skills/zoz-mode/scripts/dispatch-worker) | Orca-only launches, role model routing, worker invariants, effort caps, no `pi` on UI, spec files outside repo, Orca-child worktrees | Owns `ROLE_DEFAULTS` per `--role`; injects `worker.md` / `orchestrator.md` / stripped `unslop` and UTC time-box clocks; exits `2` on `pi` for visual, Claude effort above `high`, spec files inside a git repo, or a parentless same-repo `--worktree` (`--parent` sets one) |
| [`skills/zoz-mode/scripts/needs-you`](skills/zoz-mode/scripts/needs-you) | Buried human asks in orchestrator logs and lost harness friction | File-locked JSON queue (`add`, `list`, `resolve`, `clear`) with `--notify` / `--reply` Orca mail (exits `1` if mail delivery fails) and non-blocking `--kind friction` logging |
| [`skills/leaving-pr-comments/scripts/gh-post`](skills/leaving-pr-comments/scripts/gh-post) | Attribution callout, secret checks, em-dash ban, PR merge gate | Exits `2` on `U+2014`, secret patterns, duplicate callouts, leading horizontal rules, or callouts in PR descriptions; prepends GitHub NOTE callout on comments/replies; `pr-merge` enforces the merge gate with no `--admin` bypass |
| [`skills/babysit-pr/scripts/pr-wait`](skills/babysit-pr/scripts/pr-wait) | Manual `gh` polling loops | Single-lock PR watcher backed by unit-tested [`pr_wait_policy.py`](skills/babysit-pr/scripts/pr_wait_policy.py); exits `0` ready, `1` action needed, `2` bad input |
| [`skills/zoz-mode/scripts/worktree-audit`](skills/zoz-mode/scripts/worktree-audit) | Manual dirty-worktree checks before closing | Read-only classifier (`main`, `safe`, `hold-wip`, `hold-open-pr`), ignoring git-ignored `.env*` files; `--require-safe` exits `1` unless every matched worktree is `safe` |
| [`skills/zoz-mode/scripts/log.sh`](skills/zoz-mode/scripts/log.sh) | Hand-formatted unattended decision logs | Append-only 6-column UTC TSV with single-line flattening and formula-injection escaping |
| [`scripts/check-stack`](scripts/check-stack) | Keeping skills, README tables, model defaults, links, and scripts in sync | Validates frontmatter, README skill/script/model-routing/explicit-command tables against code, relative links, em-dash ban, syntax, `install.sh`, and the unit test suite in CI |

## Common workflows

- **Run a multi-issue epic:** Say `zoz mode` and point at the epic. The Main
  Session reads every issue and comment (`playbooks/epic-kickoff.md`), gets your
  approval on the batch, spawns an Opus 5.5 Orchestrator (`playbooks/main-session.md`),
  and surfaces only open items in `needs-you`.
- **Hand off one task:** Say `/worker flash <task>` or "spin a worker on sonnet to
  do that". Only an explicit request for a worker triggers it.
- **Ship a single change hands-off:** Say `full send` (full proof, risk-gated
  cross-family review, PR, babysit, merge), `full send fast` (skip review and
  take green CI as proof for non-UI work), or `full stop` (do everything except
  merge).
- **Add live app verification to a repo:** Run `/create-verification-skill` once
  per repository to generate a committed `verify-<app>` skill wired to Orca's
  browser, `orca emulator`, or CLI, proven end-to-end before handoff. Keep it
  current with `/maintain-verification-skill`.
- **Eliminate repeat agent mistakes:** Run `correct` to mine git history,
  reviews, and recorded `--kind friction` items for mistakes that happened
  twice, enforce each at the highest level that works, and prove the new check
  catches the old bug. Run `reflect` after a hard session to route durable
  lessons into repo docs, `stack`, or a backlog.

## Skills

| Skill | Say | What it does |
|---|---|---|
| `zoz-mode` | "zoz mode" | Operating mode with Main Session / Orchestrator / Worker noise separation, delegation rules, settings, scripts, and playbooks. |
| `worker` | `/worker flash ...` / "spin a worker on sonnet" | Hands one task to one Orca worker on `flash`, `sonnet`, `opus`, or `neon` through `dispatch-worker`, then checks the result. |
| `full-send` | "full send" / "full send fast" / "full stop" | Runs a change end-to-end autonomously: proves it, runs risk-gated review, files it, babysits it, and merges it (fast skips review for non-UI; stop leaves PR merge-ready). |
| `loop-review` | "loop review" | Cross-family adversarial review loop with `git patch-id` rebase persistence and execution-proven mode (proof level 4+). |
| `file-pr` | "file a PR" | Files a problem-first PR through `gh-post`, with side-by-side Light/Dark screenshot tables and model attribution. |
| `takeover` | `/takeover` | Takes over or modernizes an existing PR, stale branch, or agent thread (`MODERNIZE` / `REWORK` / `CLOSE` + `git range-diff`) while preserving contributor credit. |
| `babysit-pr` | "babysit" | Watches a PR through CI and review bots with `pr-wait`, proves each fix, and replies through `gh-post`. |
| `prune-tests` | `/prune-tests` | Deletes or rewrites tests that guard no behavior, plus production code only they used. |
| `no-comments` | `/no-comments` | Strips narrative and workaround comments, and encodes constraint comments into types, tests, or lints before deleting them. |
| `unslop` | `/unslop` | Removes AI writing tells from copy, docs, and PR text; automatically injected into copywriter workers. |
| `create-verification-skill` | `/create-verification-skill` | Interviews a repo and generates a committed, end-to-end proven `verify-<app>` skill wired to Orca browser, emulator, or CLI. |
| `maintain-verification-skill` | `/maintain-verification-skill` | Audits a repo's `verify-<app>` skill against source and a serial live pass without editing product code. |
| `correct` | "correct" | Makes repeated agent mistakes in a repo impossible at the highest level that works, and proves each new check fails on a past mistake. |
| `reflect` | "reflect" | Mines a session for durable lessons and routes each to a repo doc, a skill, or the backlog after approval. |
| `leaving-pr-comments` | (automatic) | Formats comments posted on your behalf and routes them through `scripts/gh-post`. |

Skill dependencies:

- `zoz-mode` calls `correct`, `reflect`, `loop-review`, `file-pr`,
  `babysit-pr`, `no-comments`, `unslop`, `create-verification-skill`, and
  `maintain-verification-skill`.
- `worker` uses `zoz-mode/scripts/dispatch-worker`.
- `full-send` calls `loop-review`, `file-pr`, and `babysit-pr`.
- `takeover` calls `file-pr`, `babysit-pr`, and `leaving-pr-comments`.
- `file-pr` and `babysit-pr` call `leaving-pr-comments`.

No skill force-pushes. Only `full-send` (in `full send` and `full send fast`
modes) merges on its own; `zoz-mode` merges only within the target repo's merge
rules. Explicit-command skills (`takeover`, `prune-tests`, `no-comments`,
`unslop`, `create-verification-skill`, `maintain-verification-skill`) set
`disable-model-invocation: true` to keep idle context lean.

## Make it yours

Fork the repo and edit `ROLE_DEFAULTS` in
[`skills/zoz-mode/scripts/dispatch-worker`](skills/zoz-mode/scripts/dispatch-worker)
to change the default reviewer or models, then run `./scripts/check-stack` to
keep `README.md` and `skills/zoz-mode/SKILL.md` in sync.

Each target repository keeps its own overrides, such as a repo-specific
reviewer or review bots, in its `AGENTS.md`:

```markdown
Loop reviewer: --agent antigravity --model gemini-4-neon --effort high
Review bots: gating `my-gating-bot`, advisory `my-advisory-bot`
```

## License

[MIT](LICENSE). Parts of this repo are adapted from MIT-licensed work in
[cursor/plugins](https://github.com/cursor/plugins) (`pstack`),
[t3dotgg/tstack](https://github.com/t3dotgg/tstack), and
[caldoai/skills](https://github.com/caldoai/skills).
