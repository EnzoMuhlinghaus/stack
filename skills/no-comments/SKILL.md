---
name: no-comments
description: Strip narrative and workaround comments, and convert constraint comments ("do not remove") into types, tests, or lints before deleting them.
argument-hint: "[optional path or diff base]"
disable-model-invocation: true
---

# No Comments

Comments are prose pretending to be enforcement. Strip comments that narrate
what code already says, and encode real constraints in structure before deleting
the comment.

## 1. Classify every comment in scope

Inspect the target path (or the current branch diff when no path is given) and
put each comment into one of four buckets:

1. **Narrates the code** (restates what the next lines do, section banners,
   commented-out code, stale TODOs): delete it. If the code is unclear without
   it, rename the identifier or extract a small function instead.
2. **Explains a workaround in our own code** (defensive guard, hack for a bug we
   own, lint suppression like `eslint-disable` / `noqa` / `type: ignore`):
   flag it. Fix the root cause if in scope, or list it for `correct`.
3. **Claims an invariant ("do not remove", "must stay before X", "keep in sync
   with Y")**: prose will not protect it. Encode the constraint at the highest
   level that works:
   - Architecture or type system so the invalid state cannot compile.
   - A focused behavioral test that fails loud if the invariant breaks.
   - A lint or CI check whose error names what to do instead.
   Once enforced, delete the comment.
4. **Legitimate external constraint** (non-obvious upstream library bug with a
   link/issue, regex/protocol invariant, license header, public API doc
   required by tooling): keep it short and factual.

## 2. Prove and clean up

- Run the repo's typecheck, lint, and tests after edits.
- For every new test or check that replaced a constraint comment, verify it
  fails when the constraint is broken.
- Report: comments deleted, constraints encoded (with their new type/test/lint),
  workarounds flagged, and comments kept with why.
