---
name: file-pr
description: File a concise pull request. Use when the user asks to file, open, or create a PR.
---

# File PR

Repository rules come first. If the repo's `AGENTS.md`, `CLAUDE.md`, or PR
template sets a PR format (linked issues such as `Closes #N`, required
sections, screenshots), follow it exactly. Use the advice below only for what
the repo leaves open, never as a competing template.

Before filing, check whether a PR for this branch already exists. Review the
diff locally against the base branch (usually `origin/main`) to make sure its
contents match the goal.

PR titles usually become commit messages, so follow the repository's title
conventions. Look at recently merged PRs and Git history for examples. Prefer a
concise, human-readable title that explains why the change matters (illustrative
examples; match the change rather than forcing a metric into every title):

BAD

> ❌ perf(server): negotiate permessage-deflate on the websocket
> ❌ fix(auth): update refresh handler and session store

GOOD

> ✅ perf(server): cut websocket frame size by 70%+ with gzipping
> ✅ fix(auth): stop logging active users out on token refresh

Open the description with a simple explanation of the problem based on the
user's original prompt, then briefly explain the solution. Do not lead with an
implementation inventory (illustrative example):

BAD

> ❌ Refactored SessionStore.save() to clear the expiry timer on refresh, removed legacy cookie fallback from AuthMiddleware, and updated tokenCache TTL propagation across three call sites.

GOOD

> ✅ Users were getting logged out after 15 minutes even while active because token refresh did not reset the session timer. Refresh now extends the active session cleanly.

Embed screenshots, do not link them. Never commit them or push them to a
branch. Pass each file to `--attach` on the create command (up to 50), and have
the body reference it by local path in a Markdown image (`!` + `[alt]` + `(./login.png)`). `gh`
uploads the file and rewrites the reference to the hosted asset. Add alt text
with `--attach './login.png#The login error state'`. Reference the same path
in the body that you pass to `--attach`. For frontend changes, include each
changed state in Light and Dark when the app has both.

Lay screenshots out as Markdown tables for side-by-side review: one row per
state (bold row label), one column per compared variant (Light | Dark, or
Before | After), and one table per viewport. In image cells, use
`<img src="./<file>.png" width="<n>" alt="<state>, <variant>">`
so each pair renders at the same size. Use one width per table: about 240-260 for phone captures,
400-460 for desktop. Put a hyphen (-) in an empty cell. Put short context
sentences under the table, not between images. For example:

```markdown
| State | Light | Dark |
| --- | --- | --- |
| **Home** | <img src="./home-light.png" width="250" alt="Home, light"> | <img src="./home-dark.png" width="250" alt="Home, dark"> |
| **Empty list** | <img src="./empty-light.png" width="250" alt="Empty list, light"> | - |
```

After creating the PR, read the body back with `gh pr view --json body` and
confirm every image points at a hosted asset, not a local path. If an `<img>`
reference was not rewritten, switch that cell to a plain Markdown image of the same path and
run `gh-post pr-edit`.

End the description with the public model name and harness that made the
changes, for example `Created with <model> in <harness>.` Include subagent
models that wrote part of the change. Use the model name the harness reports.
If model identity is unavailable, name the harness without guessing a model.

Open a real PR rather than a draft so review bots run. Submit through
`~/.agents/skills/leaving-pr-comments/scripts/gh-post pr-create` so the em-dash
ban and secret scan run mechanically before hitting GitHub:

```bash
~/.agents/skills/leaving-pr-comments/scripts/gh-post pr-create \
  --title "<title>" --body-file <tmp>/pr-body.md \
  --attach ./home-light.png --attach ./home-dark.png
```

`gh-post pr-create` forwards each `--attach` to `gh pr create`. Keep the
screenshots outside the repo and run from their directory, or pass absolute
paths in both `--attach` and the body.

If `gh pr create` fails because the GraphQL rate limit is used up, validate
first with `gh-post check --title "<title>" --body-file <tmp>/pr-body.md`, then
open it through REST with
`gh api repos/<owner>/<repo>/pulls -f title=... -f head=... -f base=... -F body=@<file>`.
The REST route cannot upload attachments, so wait for the rate limit to reset
rather than pushing screenshots to a branch. If the user also asked
to babysit it, continue with the `babysit-pr` skill.

Do not post a follow-up PR comment unless it serves the user's request. When a
comment is needed, use the `leaving-pr-comments` skill.
