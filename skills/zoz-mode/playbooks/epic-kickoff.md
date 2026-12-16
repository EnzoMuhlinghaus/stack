# Epic kickoff

The user is starting an epic. Read it, plan it, and get agreement before any
worker starts.

## Read the epic

Read the epic itself and every sub-issue, with all of its comments. Comments
carry the decisions, the corrections, and the scope changes that descriptions
miss. Follow the links they point at and read those too. Note what is already
done and what the repo's own rules say about the work.

## Order the issues

Order the issues so that no issue depends on a later one. Put the shared ground
first: schema, types, contracts, anything several issues build on. An issue
whose dependency you find late is a plan that was wrong, so say so before the
workers start.

## Pick a worker per issue

For each issue, decide:

- **Worker**: `pi` with an effort level (`low` for mechanical work, `high` for
  bounded investigation and default coding, `max` for judgement, money, or
  security). Visual work goes to a Claude worker: Sonnet to capture and check
  screenshots, Opus for design judgement.
- **Loop review**: yes when the change touches money, security, or state, or
  when the user asked for it. No for mechanical and docs work.
- **Worktree**: every issue that edits files gets its own worktree and branch,
  since each one ends in its own PR.
- **Merge**: who merges its PR under the repo's rules.

## Present the batch and wait

Show the user the batch in one message: each issue with its number and title,
its worker and effort, whether it gets loop review, who merges it, and what it
depends on. Name the riskiest issue and why.

Then wait for agreement. Do not start an orchestrator, start a worker, open a
branch, or file anything before the user agrees. When the user changes the order
or a worker, show the updated batch and wait again.

Once agreed, hand the batch to a dedicated Orchestrator via
`playbooks/main-session.md` so the Main Session stays quiet while the batch
runs.
