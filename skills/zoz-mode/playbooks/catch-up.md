# Catch up

The user is back after time away. Tell them what waits on them first, then what
happened, in plain words.

## Open with what waits

Run `~/.agents/skills/zoz-mode/scripts/needs-you list --open` first so no
offloaded orchestrator ask is missed.

First sentence: what waits on the user, or that nothing does (`all clear`). If
nothing happened and nothing waits, say that and stop.

## What happened, briefly

Keep this part short enough to read at a glance. Sum up what changed for the
user, not how you did it. Say "the tests pass", not "CI is green". Leave out
hashes, counts, and file paths unless one is needed to decide something. Name
each PR, branch, or worker by a name the user knows. Name any bug found and
fixed on the way, and say what is still running or broken. Leave out anything
the open calls already say.

## Then each call

For each open item in `needs-you` (or any call only the user can decide), give:

- **The call**: what to pick, such as merge, approve, or choose an option.
- **Your pick**: what you would do, and anything that must happen first or
  cannot be undone.
- **The evidence**: what the pick rests on, in one line.
- **The risk**: what could go wrong, even when it is low. Say what waiting
  costs when it costs more than time.

List the riskiest first. A link can add depth, but your message alone must be
enough to decide. Never invent a call to fill the message.
