---
name: create-verification-skill
description: Interview a target repo and generate a committed verify-<app> skill wired to Orca browser, emulator, or CLI, then prove it end-to-end before handoff.
disable-model-invocation: true
---

# Create Verification Skill

Generate a committed, repo-local `verify-<app>` skill so future agents can boot,
drive, and verify the real running app from a cold start instead of guessing
commands or relying on mocked unit tests.

## 1. Interview the codebase (not the user)

Read the repo first and answer five questions from real files:

- **Surface:** Web app, mobile app, desktop app, API, or CLI?
- **Run:** Exact command to build/start it, port discovery (`orca ports --json`
  or explicit port), health check, and required `.env*` or secret-manager keys.
- **Drive:** How an agent interacts with it as a real user:
  - Web: Orca's embedded browser (`orca-cli` `references/browser.md`:
    `orca tab create`, `orca snapshot`, `orca click`, `orca fill`).
  - Mobile: `orca emulator`.
  - API/CLI: exact binary or `curl` invocations.
- **Observe:** How to capture proof (screenshots saved outside the repo, in
  Light and Dark when the app has both, DOM snapshots, console/network errors,
  exit codes, stdout).
- **Isolate:** How to keep runs hermetic (seeded local DB, isolated port, temp
  dir) and tear down cleanly without deleting captured evidence.

Ask the user only what the codebase genuinely cannot answer (e.g., an external
test account or missing local service).

## 2. Generate the repo-local skill

Write `<repo>/.agents/skills/verify-<app>/SKILL.md` (or the repo's skill folder)
with five concrete sections and zero placeholders:

1. **Launch:** Exact commands to start dependencies and the app, plus how to
   confirm readiness.
2. **Doctor:** Fast preflight checks (ports, env vars, DB migrations, auth
   session, required tools) that fail loud with the fix.
3. **Drive:** Exact driver commands (Orca browser, `orca emulator`, or CLI) and
   stable selectors or routes.
4. **Evidence:** Where artifacts (screenshots, logs) go outside the repo, and
   what passes vs. fails.
5. **Cleanup:** Exact teardown steps that stop servers and temp fixtures while
   preserving captured evidence.

Add a `features/` folder alongside `SKILL.md` documenting the top 3-5 core user
flows (one short file per flow: preconditions, exact steps, expected observable
state, and where the implementation lives).

## 3. Anti-draft self-proof gate

Do not hand off a draft. Before finishing, run the generated skill cold:

1. Run **Launch**.
2. Run **Doctor** and confirm it passes.
3. **Drive** at least one real feature from `features/` end-to-end.
4. Capture **Evidence** (screenshot or observed output).
5. Run **Cleanup**, then confirm the captured evidence still exists on disk and
   `git status` has no temporary artifacts inside the repo.

Fix any failure in the skill and re-run until the full loop passes cleanly.
Report the generated files, the feature verified, and the observed evidence.
