"""Pure, deterministic PR readiness and formatting policy for pr-wait.

Keeping all parsing, check collapsing, bot classification, and stop decisions
here makes every past watcher edge case permanently unit-testable without
touching GitHub or spawning subprocesses.
"""

from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass
from typing import Any

Json = dict[str, Any]

# CI and deploy bots report through checks. Their PR comments are status reports.
STATUS_BOTS = ("github-actions", "vercel", "netlify", "railway", "cloudflare")
FAILED = ("fail", "cancel")
# gh pr checks buckets, worst first. Duplicate names (push and pull_request runs
# of one job) collapse to the worst bucket.
RANK = {"fail": 4, "cancel": 3, "pending": 2, "pass": 1, "skipping": 0}
TRANSIENT = re.compile(
    r"HTTP (5\d\d|429)|rate limit|timed? ?out|connection (reset|refused)|EOF|"
    r"temporar|could not resolve host|TLS handshake|Something went wrong",
    re.IGNORECASE,
)


def bot_name(
    text: str | None,
    gating_bots: tuple[str, ...],
    advisory_bots: tuple[str, ...],
) -> str | None:
    """Which review bot a login or check name belongs to, if any."""
    lowered = (text or "").lower()
    return next((bot for bot in gating_bots + advisory_bots if bot in lowered), None)


def who(node: Json) -> tuple[str, bool]:
    author = node.get("author") or {}
    return author.get("login") or "ghost", author.get("__typename") == "Bot"


def plain(body: str) -> str:
    body = re.sub(r"<!--.*?-->", " ", body or "", flags=re.DOTALL)
    return html.unescape(re.sub(r"<[^>]+>", " ", body))


def snippet(body: str, limit: int = 100) -> str:
    text = re.sub(r"\s+", " ", plain(body)).strip()
    return text if len(text) <= limit else text[: limit - 3] + "..."


def verdict(body: str) -> str:
    """The verdict or confidence line of a review bot summary, if it has one."""
    for line in plain(body).splitlines():
        if re.search(r"verdict|confidence score", line, re.IGNORECASE):
            return snippet(line.replace("*", ""), 80)
    return ""


def headline(body: str) -> str:
    """The first line of a bot review, where bots put their outcome."""
    for line in plain(body).splitlines():
        line = line.strip().lstrip("#").replace("*", "").strip()
        if line:
            return snippet(line, 80)
    return ""


def digest(body: str) -> str:
    return hashlib.sha1(re.sub(r"\s+", " ", plain(body)).encode()).hexdigest()[:12]


def parse_pr_ref(raw: str | None, repo: str | None) -> tuple[str | None, int]:
    """Parse a PR number or GitHub PR URL without calling gh.

    Raises ValueError with an actionable message on invalid input.
    """
    if raw is None or not raw.strip():
        raise ValueError(
            "missing PR number. Did a variable expand to nothing? Usage: pr-wait <pr> [--repo owner/name]"
        )
    cleaned = raw.strip()
    url = re.fullmatch(r"https?://github\.com/([^/\s]+/[^/\s]+)/pull/(\d+)(?:[/?#]\S*)?", cleaned)
    number = re.fullmatch(r"#?(\d+)", cleaned)
    if url:
        repo = repo or url.group(1)
        pr = int(url.group(2))
    elif number:
        pr = int(number.group(1))
    else:
        raise ValueError(f"'{raw}' is not a PR number or PR URL")
    if pr <= 0:
        raise ValueError(f"'{raw}' is not a valid PR number")
    if repo is not None and not re.fullmatch(r"[\w.-]+/[\w.-]+", repo):
        raise ValueError(f"'{repo}' is not owner/name")
    return repo, pr


def collapse_checks(rows: list[Json]) -> dict[str, Json]:
    """Collapse duplicate check names by keeping the worst bucket according to RANK."""
    checks: dict[str, Json] = {}
    for row in rows:
        current = checks.get(row["name"])
        if current is None or RANK.get(row["bucket"], 2) > RANK.get(current["bucket"], 2):
            checks[row["name"]] = row
    return checks


@dataclass(frozen=True)
class StopDecision:
    code: int | None
    lines: tuple[str, ...]
    mark_checks_reported: bool = False


def decide_stop(
    *,
    until: str,
    merge_state: str,
    base: str,
    short: str,
    fail_lines: list[str],
    green: bool,
    reviewed: list[str],
    gating_bots: tuple[str, ...],
    unresolved: list[str],
    summary: str,
    behind_suffix: str,
) -> StopDecision:
    """Pure stop/exit-code verdict for a single poll."""
    if until == "any-change":
        return StopDecision(code=None, lines=())
    if merge_state == "DIRTY":
        return StopDecision(code=1, lines=(f"merge state is DIRTY: the branch conflicts with {base}, rebase it",))
    if fail_lines:
        return StopDecision(code=1, lines=tuple(fail_lines))
    if green and until == "green":
        return StopDecision(
            code=0,
            lines=(f"green on {short}: {summary}{behind_suffix}",),
            mark_checks_reported=True,
        )
    if green and (reviewed or not gating_bots):
        if unresolved:
            return StopDecision(
                code=1,
                lines=(f"blocked by {len(unresolved)} unresolved threads on {short}: {' '.join(unresolved)}",),
            )
        if merge_state == "BEHIND":
            return StopDecision(
                code=1,
                lines=(f"merge state is BEHIND: update the branch from {base} before merging",),
            )
        return StopDecision(
            code=0,
            lines=(f"ready on {short}: {summary}{behind_suffix}",),
            mark_checks_reported=True,
        )
    return StopDecision(code=None, lines=())
