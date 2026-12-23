---
name: worker
description: Launch one Orca worker on a named model (flash, sonnet, opus, neon). Use only when the user explicitly asks for a worker or subworker, as in "/worker flash ...", "spin a worker on sonnet to do that", or "use a deepseek subworker". Takes precedence over orchestration for those requests. Never use it on your own initiative, because a task looks delegable, when a model is merely mentioned, or for Cloudflare Workers.
argument-hint: "[flash|sonnet|opus|neon] [effort] <task>"
---

# Worker

Hand one task to one worker through `dispatch-worker`. Do not do the task
yourself, use a built-in subagent, or call `orca orchestration worker-start` or
an agent CLI directly.

1. **Pick the model.** Pass the user's word to `--as`: `flash` (DeepSeek),
   `sonnet`, `opus`, or `neon` (Gemini). With no model named, omit `--as` to get
   the role's default. Pass `--effort` only when the user names one.
2. **Pick the role.** `worker` by default, `visual` for UI or screenshots,
   `reviewer` for a review, `copywriter` for copy. The last two are read-only.
3. **Write the spec** to a new file outside any git repo. The worker sees none
   of this conversation, so resolve "that" into the goal, repo path, relevant
   files, decisions already made, scope limits, and the check that proves it.
   Ask the user only if you cannot tell what the task is.
4. **Launch it:**

   ```bash
   ~/.agents/skills/zoz-mode/scripts/dispatch-worker \
     --as <model> --role <role> \
     --spec-file <tmp>/spec.md --worktree current \
     --task-title "<short title>"
   ```

   If you or another worker will edit this worktree meanwhile, create a child
   first (`orca worktree create --name <name> --parent-worktree active --json`)
   and pass its selector to `--worktree`. A child does not contain uncommitted
   changes.
   If the script refuses, report its error. Do not launch another way.
5. **Tell the user** in one line which model is running and on what, then end
   your turn. Orca wakes you when the worker finishes, so do not poll.
6. **Check the result.** Read the full diff or report and rerun the proving
   check yourself, then report what changed and what you verified.
