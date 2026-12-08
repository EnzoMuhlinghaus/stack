---
name: maintain-verification-skill
description: Keep a repo's committed verify-<app> skill honest by auditing feature maps against source and running a serial live pass without touching product code.
disable-model-invocation: true
---

# Maintain Verification Skill

Verification skills rot when routes, selectors, env vars, or commands change.
Audit and repair the repo's `verify-<app>` skill without touching product code
or masking real bugs.

## Hard rules

- **Never edit product code** during a maintenance pass.
- **Never weaken assertions** to hide a product regression. Separate every
  finding into:
  1. **Doc/map drift:** route, command, selector, or file path changed
     intentionally. Fix the verification skill.
  2. **Harness gap:** `Doctor`, `Launch`, or `Cleanup` broke due to tooling or
     env changes. Fix the verification skill.
  3. **Product bug:** the app itself is broken. Leave the assertion intact and
     report the bug with reproduction evidence.

## 1. Read-only source check

Check `verify-<app>/SKILL.md` and every file in `verify-<app>/features/` against
current source code (fan out read-only Orca workers via
`zoz-mode/scripts/dispatch-worker --role reviewer` if there are many features):

- Do referenced commands, scripts, ports, and env vars still exist?
- Do cited source paths, routes, and selectors still match the app?
- Did major new user flows land that are missing from `features/`?

## 2. Serial live pass

Run the real verification loop serially (never in parallel against shared app
state):

1. Run `Launch` and `Doctor`.
2. Drive each documented flow in `features/` against the live app.
3. Run `Cleanup` and verify evidence survives and `git status` is clean.

## 3. Repair and re-verify

Update only `verify-<app>/` for doc drift and harness gaps, then re-run the
repaired steps live to prove the fix. Report every finding grouped by
`Doc drift`, `Harness gap`, and `Product bug`.
