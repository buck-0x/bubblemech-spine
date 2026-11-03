#!/usr/bin/env python3
"""Keep Linear issue statuses in step with Git along a repository's promotion path.

A GitHub Action runs this script. Installed as .github/scripts/status_action.py.
Standard library only; Python 3.10 or newer.

Sections, in file order:
  Contract: read the tracker contract (docs/agents/issue-tracker.md).
  Linking: decide which Linear issues a pull request links as evidence.
  Git: follow a pull request's merge commit across squash and rebase hops to the path steps.
  Release: decide whether the last branch step's carrier commit reached the release record.
"""

import base64
import fnmatch
import os
import pathlib
import re
import subprocess
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime


# ---------------------------------------------------------------------------
# Contract: parse the rendered copy of templates/issue-tracker.linear.md
# ---------------------------------------------------------------------------

class ContractError(Exception):
    """The tracker contract cannot be read, or it breaks a promotion path rule."""


@dataclass(frozen=True)
class Step:
    """One row of the promotion path: a branch to reach, or (branch None) a release."""

    branch: str | None
    status: str

    @property
    def is_release(self) -> bool:
        return self.branch is None


@dataclass(frozen=True)
class ReleaseRecord:
    """Where a release is recorded. kind is "tags", "github-releases", or "deploy"."""

    kind: str
    pattern: str | None = None
    exclude: str | None = None
    workflow: str | None = None
    environment: str | None = None


@dataclass(frozen=True)
class Contract:
    team_key: str
    team_id: str
    project_id: str
    integration: bool
    steps: tuple[Step, ...]
    release: ReleaseRecord | None
    driver: str
    also_merged: frozenset[str]
    roles: dict[str, str]  # todo, in_progress, in_review, needs_human -> status name
    stages: dict[str, str]  # mapped release stage -> status; no `none` rows, no Done row
    scope_label: str
    secret_store: str

    @property
    def entry_branch(self) -> str:
        return self.steps[0].branch

    @property
    def branch_steps(self) -> tuple[Step, ...]:
        return tuple(s for s in self.steps if not s.is_release)

    @property
    def last_status(self) -> str:
        return self.steps[-1].status

    @property
    def is_multi_row(self) -> bool:
        return len(self.steps) > 1

    @property
    def stage_statuses(self) -> frozenset[str]:
        return frozenset(self.stages.values())


_TAGS_RECORD = re.compile(r"tags matching (\S+)(?: except (\S+))?(?: via (.+))?")
_RELEASES_RECORD = re.compile(r"GitHub Releases(?: via (.+))?")
_DEPLOY_RECORD = re.compile(r"deploy workflow (.+) to (.+)")  # greedy: splits on the last " to "


def parse_release_record(text: str) -> ReleaseRecord:
    """Parse the Release record grammar; a deploy workflow's name may contain " to "."""
    text = text.strip()
    if m := _TAGS_RECORD.fullmatch(text):
        return ReleaseRecord("tags", pattern=m[1], exclude=m[2], workflow=m[3])
    if m := _RELEASES_RECORD.fullmatch(text):
        return ReleaseRecord("github-releases", workflow=m[1])
    if (m := _DEPLOY_RECORD.fullmatch(text)) and m[1].strip() and m[2].strip():
        return ReleaseRecord("deploy", workflow=m[1].strip(), environment=m[2].strip())
    raise ContractError(
        f"Release record {text!r} is not one of: tags matching <glob> [except <glob>] "
        "[via <workflow>]; GitHub Releases [via <workflow>]; deploy workflow <workflow> to <environment>")


_STAGES = ("Ready for Dev", "Dev Acceptance", "Ready for Production", "Production Acceptance", "Done")
_ROLE_KEYS = {"Todo": "todo", "In Progress": "in_progress", "In Review": "in_review",
              "Needs Human": "needs_human"}
_HEADING = re.compile(r"(#{1,6})\s+(.+?)\s*")
_BULLET = re.compile(r"\s*[-*]\s+([^:`]+?)\s*:\s*(.*?)\s*")
_ROLE_ENTRY = re.compile(r"([A-Za-z][A-Za-z ]*?)\s*`([^`]+)`")
_SEPARATOR_CELL = re.compile(r":?-+:?")
_SECRET_STORE = re.compile(r"repository|organization|environment \S.*")


def _section(text: str, heading: str) -> list[str] | None:
    """Lines under `heading` (for example "## Promotion path"), or None when it is absent.

    The section runs to the next heading of the same or a higher level. Fenced code
    is skipped, so an example inside a fence is neither a heading nor a row.
    """
    marks, _, title = heading.partition(" ")
    lines: list[str] = []
    found = fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif fenced:
            continue
        elif m := _HEADING.fullmatch(line):
            if found and len(m[1]) <= len(marks):
                break
            found = found or (len(m[1]) == len(marks) and m[2] == title)
        elif found:
            lines.append(line)
    return lines if found else None


def _require_section(text: str, heading: str) -> list[str]:
    lines = _section(text, heading)
    if lines is None:
        raise ContractError(f"the contract has no '{heading}' section")
    return lines


def _bullets(lines: list[str]) -> dict[str, str]:
    """`- Label: value` lines as label -> raw value; the first line for a label wins."""
    found: dict[str, str] = {}
    for line in lines:
        if m := _BULLET.fullmatch(line):
            found.setdefault(m[1], m[2])
    return found


def _plain(value: str) -> str:
    """A table cell or line value without its backticks."""
    return value.replace("`", "").strip()


def _cells(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _table_rows(lines: list[str]) -> list[list[str]]:
    """Cells of each table line, separator rows dropped."""
    rows = [_cells(line) for line in lines if line.lstrip().startswith("|")]
    return [r for r in rows if not all(_SEPARATOR_CELL.fullmatch(c) for c in r)]


def _id_pair(bullets: dict[str, str], label: str) -> tuple[str, str]:
    """`Name` (id `value`) from a "Where issues live" bullet."""
    m = re.match(r"`([^`]+)`\s*\(id\s*`([^`]+)`\)", bullets.get(label, ""))
    if not m:
        raise ContractError(f"'Where issues live' needs a '{label}: `<name>` (id `<id>`)' line")
    return m[1], m[2]


def _stage_table(lines: list[str]) -> tuple[dict[str, str], str]:
    """The mapped release stages and the Done status, from the stage mapping table."""
    stages: dict[str, str] = {}
    done = ""
    for cells in _table_rows(lines):
        if len(cells) != 3 or cells[0] not in _STAGES:
            continue
        status = _plain(cells[2])
        if cells[0] == "Done":
            done = status
        elif status and status.lower() != "none":
            stages[cells[0]] = status
    if not done or done.lower() == "none":
        raise ContractError("the stage table's Done row must name this team's completed status")
    return stages, done


def _path_steps(lines: list[str], bullets: dict[str, str]) -> tuple[tuple[Step, ...], ReleaseRecord | None]:
    """The promotion path table and, when it has a release row, its release record."""
    steps = []
    for cells in _table_rows(lines):
        if cells[0].lower() == "step":  # the header row
            continue
        if len(cells) != 3 or not cells[0] or not _plain(cells[2]):
            raise ContractError(f"Promotion path row '{' | '.join(cells)}' needs a step and this team's status")
        # The release row is the bare word; a backticked `release` names a branch.
        steps.append(Step(None if cells[0].lower() == "release" else _plain(cells[0]), _plain(cells[2])))
    if not steps or steps[0].is_release:
        raise ContractError("Promotion path needs at least one branch row, and the first row must be a branch")
    releases = [i for i, s in enumerate(steps) if s.is_release]
    if len(releases) > 1:
        raise ContractError("Promotion path allows at most one release row")
    if releases and releases[0] != len(steps) - 1:
        raise ContractError("Promotion path: the release row must come last")
    if not releases:
        return tuple(steps), None
    if "Release record" not in bullets:
        raise ContractError("Promotion path has a release row, so it needs a 'Release record' line")
    return tuple(steps), parse_release_record(_plain(bullets["Release record"]))


def _roles(bullets: dict[str, str]) -> dict[str, str]:
    roles = {"todo": "Todo", "in_progress": "In Progress", "in_review": "In Review",
             "needs_human": "Needs Human"}
    for label, status in _ROLE_ENTRY.findall(bullets.get("Role statuses", "")):
        if label not in _ROLE_KEYS:
            raise ContractError(f"Role statuses names '{label}'; roles are {', '.join(_ROLE_KEYS)}")
        roles[_ROLE_KEYS[label]] = status.strip()
    return roles


def parse_contract(text: str, default_branch: str) -> Contract:
    """Read a rendered tracker contract. Without a Promotion path section the path is one row."""
    issues = _bullets(_require_section(text, "## Where issues live"))
    team_key, team_id = _id_pair(issues, "Team")
    project_id = _id_pair(issues, "Project")[1]
    integration = _plain(issues.get("GitHub integration installed", ""))
    if integration not in ("true", "false"):
        raise ContractError("'GitHub integration installed' must read `true` or `false`")

    scope = _require_section(text, "## Completion scope and release stages")
    stages, done_status = _stage_table(scope)
    label = re.search(r"`([^`]+)`", _bullets(scope).get("Scope label", ""))
    if not label:
        raise ContractError("the completion scope section needs a 'Scope label: `<label>`' line")

    path = _section(text, "## Promotion path")
    bullets = _bullets(path or [])
    if path is None:
        steps, release = (Step(default_branch, done_status),), None
    else:
        steps, release = _path_steps(path, bullets)

    driver = _plain(bullets.get("Status driver", "")) or ("action" if len(steps) > 1 else "linear")
    if driver not in ("linear", "action"):
        raise ContractError(f"Status driver must be `linear` or `action`, not '{driver}'")
    secret_store = _plain(bullets.get("Secret store", "")) or "repository"
    if not _SECRET_STORE.fullmatch(secret_store):
        raise ContractError(
            f"Secret store must be `repository`, `organization`, or `environment <name>`, not '{secret_store}'")
    also_merged = {_plain(name) for name in bullets.get("Also merged on this team", "").split(",")}

    return Contract(
        team_key=team_key,
        team_id=team_id,
        project_id=project_id,
        integration=integration == "true",
        steps=steps,
        release=release,
        driver=driver,
        also_merged=frozenset(n for n in also_merged if n and n.lower() != "none"),
        roles=_roles(bullets),
        stages=stages,
        scope_label=label[1],
        secret_store=secret_store,
    )


# ---------------------------------------------------------------------------
# Linking: which Linear identifiers a pull request links as evidence
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PR:
    """A pull request as the Action reads it from GitHub. state is "open", "closed", or "merged"."""

    number: int
    title: str
    body: str
    head_ref: str
    base_ref: str
    state: str
    created_at: datetime
    merged_at: datetime | None
    merge_commit_sha: str | None
    head_sha: str


# Linear's closing magic words, copied from https://linear.app/docs/github on 2026-11-02. A merged PR
# with one of them before an identifier applies the team's "On PR or commit merge" status. The page's
# non-closing words (ref, refs, references, part of, contributes to, toward, towards) and relation
# words (relates to, related to) link a PR without closing, so they stay out. The list grew twice in
# 2026 (the complete* and implement* forms, then `linear issue`); recheck it whenever the script changes.
CLOSING_WORDS: tuple[str, ...] = (
    "close", "closes", "closed", "closing",
    "fix", "fixes", "fixed", "fixing",
    "resolve", "resolves", "resolved", "resolving",
    "complete", "completes", "completed", "completing",
    "implement", "implements", "implemented", "implementing",
    "linear issue",
)

# An identifier after one of these words in a PR title or description is never linked, even when the
# branch name carries it.
_SUPPRESSING_WORDS = ("skip", "ignore")


def _id_pattern(team_key: str) -> str:
    """One identifier of this team, as a whole segment: ENG-142 but not ENGX-1 or PREENG-2."""
    return rf"(?<![A-Za-z0-9]){re.escape(team_key)}-\d+(?![0-9])"


def _words_pattern(words: tuple[str, ...]) -> str:
    """The words as a whole-word alternation; a space inside a word matches any run of whitespace."""
    longest_first = sorted(words, key=len, reverse=True)
    alternatives = "|".join(r"\s+".join(map(re.escape, w.split())) for w in longest_first)
    return rf"(?<![A-Za-z0-9])(?:{alternatives})(?![A-Za-z0-9])"


def _identifiers(text: str, team_key: str) -> set[str]:
    """Every identifier of the team in `text`, upper-cased."""
    return {m[0].upper() for m in re.finditer(_id_pattern(team_key), text, re.IGNORECASE)}


def _ids_after(words: tuple[str, ...], text: str, team_key: str) -> set[str]:
    """Identifiers of the team that follow one of `words`, including the rest of a list.

    An identifier may be bare, a markdown link's text, or the path of a Linear issue URL; a list
    is comma-separated or joined with `and`; the word may take a colon:
    "Fixes ENG-1, [ENG-2](https://...) and https://linear.app/ws/issue/ENG-3/slug".

    The text is untrusted, so adjacent quantifiers that can match the same characters (such as
    `\\s*:?\\s*`) are avoided: a long run of whitespace must not backtrack quadratically.
    """
    ident = _id_pattern(team_key)
    link = rf"\[\s*({ident})\s*\]\([^)\s]*\)"  # only the link's text names the issue
    url = rf"https?://linear\.app/[^/\s]+/issue/({ident})(?:[/?#][^\s,)>\]]*)?"  # the path names it
    item = rf"(?:{link}|{url}|({ident}))"
    separator = r"(?:\s*,\s*(?:and\s+)?|\s+and\s+)"
    run = re.compile(rf"{_words_pattern(words)}\s*(?::\s*)?({item}(?:{separator}{item})*)", re.IGNORECASE)
    found: set[str] = set()
    for m in run.finditer(text):
        found |= {i[i.lastindex].upper() for i in re.finditer(item, m[1], re.IGNORECASE)}
    return found


def closing_ids(text: str, team_key: str) -> set[str]:
    """Identifiers that a closing word applies to in `text` (a PR title or description)."""
    return _ids_after(CLOSING_WORDS, text, team_key)


def branch_ids(head_ref: str, team_key: str) -> set[str]:
    """Identifiers of the team named as a whole segment of a branch name, for example eng-142."""
    return _identifiers(head_ref, team_key)


def mentioned_ids(pr: PR, team_key: str) -> set[str]:
    """Every identifier of the team in the title, description, or branch, whatever word precedes it."""
    return (_identifiers(pr.title, team_key) | _identifiers(pr.body, team_key)
            | branch_ids(pr.head_ref, team_key))


_REVERT_BRANCH = re.compile(r"revert-\d+-")


def is_revert(pr: PR) -> bool:
    """A revert PR: GitHub's `revert-<number>-<branch>` head branch or a `Revert "` title."""
    return bool(_REVERT_BRANCH.match(pr.head_ref)) or pr.title.startswith('Revert "')


def evidence_ids(pr: PR, team_key: str) -> set[str]:
    """Identifiers this PR links with full automation: a closing word in the title or description, or
    the identifier as a segment of the head branch. `skip` or `ignore` before an identifier removes
    it for the whole PR, branch link included. A revert PR is evidence for nothing."""
    if is_revert(pr):
        return set()
    linked = (closing_ids(pr.title, team_key) | closing_ids(pr.body, team_key)
              | branch_ids(pr.head_ref, team_key))
    suppressed = (_ids_after(_SUPPRESSING_WORDS, pr.title, team_key)
                  | _ids_after(_SUPPRESSING_WORDS, pr.body, team_key))
    return linked - suppressed


# ---------------------------------------------------------------------------
# Git: follow the carrier commit from an evidence PR to the highest path branch it reaches
# ---------------------------------------------------------------------------

class GitHistoryError(Exception):
    """Git history cannot answer the question reliably. The run fails rather than report a false
    "not reached": an unreadable ancestry result is never treated as "not an ancestor"."""


class Git:
    """The git commands the Action needs, run in `cwd`.

    With a token, every command carries it as an HTTP extra header for github.com, which only
    network commands use. The token never appears in an error message or in repr.
    """

    def __init__(self, cwd: pathlib.Path, token: str | None = None):
        self.cwd = cwd
        self._token = token

    def __repr__(self) -> str:
        return f"Git(cwd={str(self.cwd)!r})"

    def _credentials(self) -> str:
        return base64.b64encode(f"x-access-token:{self._token}".encode()).decode()

    def _scrub(self, text: str) -> str:
        if self._token:
            for secret in (self._credentials(), self._token):
                text = text.replace(secret, "***")
        return text

    def _run(self, *args: str) -> subprocess.CompletedProcess:
        command = ["git"]
        if self._token:
            command += ["-c", f"http.https://github.com/.extraheader=AUTHORIZATION: basic {self._credentials()}"]
        try:
            return subprocess.run(
                [*command, *args], cwd=self.cwd, capture_output=True, text=True, errors="replace",
                env={**os.environ, "GIT_TERMINAL_PROMPT": "0"})
        except OSError as error:
            raise GitHistoryError(self._scrub(f"cannot run git {' '.join(args)}: {error}")) from None

    def _output(self, *args: str) -> str:
        """Stdout of a command that must succeed."""
        done = self._run(*args)
        if done.returncode != 0:
            raise GitHistoryError(self._scrub(
                f"git {' '.join(args)} failed ({done.returncode}): {done.stderr.strip()}"))
        return done.stdout.strip()

    def is_shallow(self) -> bool:
        return self._output("rev-parse", "--is-shallow-repository") == "true"

    def fetch(self, branches: Sequence[str]) -> None:
        """Fetch each path branch into refs/remotes/origin/<branch>, plus tags, from origin."""
        refspecs = [f"+refs/heads/{branch}:refs/remotes/origin/{branch}" for branch in branches]
        self._output("fetch", "--tags", "origin", *refspecs)

    def is_ancestor(self, ancestor: str, descendant: str) -> bool:
        """Whether `ancestor` is reachable from `descendant` (a commit is its own ancestor).

        Exit 0 is yes and 1 is no; any other code means git could not tell (a missing commit, an
        unreadable repository), which is an error and never "no".
        """
        done = self._run("merge-base", "--is-ancestor", ancestor, descendant)
        if done.returncode == 0:
            return True
        if done.returncode == 1:
            return False
        raise GitHistoryError(self._scrub(
            f"cannot tell whether {ancestor} is an ancestor of {descendant} "
            f"({done.returncode}): {done.stderr.strip()}"))

    def has_commit(self, sha: str) -> bool:
        return self._run("cat-file", "-e", f"{sha}^{{commit}}").returncode == 0

    def fetch_pr_head(self, number: int) -> None:
        """Fetch a pull request's head commit, which survives deletion of its branch."""
        self._output("fetch", "origin", f"refs/pull/{number}/head")

    def tip(self, branch: str) -> str:
        """The commit of origin/<branch> as last fetched; an error when it was never fetched."""
        done = self._run("rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}^{{commit}}")
        if done.returncode != 0:
            raise GitHistoryError(self._scrub(
                f"origin/{branch} is not available locally ({done.returncode}); fetch it first"))
        return done.stdout.strip()

    def tags_containing(self, sha: str) -> list[str]:
        return self._output("tag", "--contains", sha).splitlines()


@dataclass(frozen=True)
class Reach:
    """The highest branch step a PR's change reached (index into the steps), and the carrier
    commit there. Both are None when no step was reached."""

    index: int | None
    carrier: str | None


def _merge_commit(pr: PR) -> str:
    if pr.merge_commit_sha is None:
        raise GitHistoryError(f"PR #{pr.number} is merged but names no merge commit")
    return pr.merge_commit_sha


def _ensure_head(git: Git, pr: PR) -> None:
    """Make a promotion PR's head commit available, fetching its pull ref once if it is missing."""
    if git.has_commit(pr.head_sha):
        return
    git.fetch_pr_head(pr.number)
    if not git.has_commit(pr.head_sha):
        raise GitHistoryError(f"head commit {pr.head_sha} of PR #{pr.number} is not available")


def chain_reach(pr: PR, steps: Sequence[Step], merged_by_base: Mapping[str, Sequence[PR]],
                git: Git) -> Reach:
    """Follow a merged evidence PR's carrier commit along the branch steps, in order.

    The carrier starts as the PR's merge commit. A step is reached when the carrier is an ancestor
    of origin/<branch>, and the carrier stays. Otherwise it is reached when the carrier is an
    ancestor of the head of a PR merged into that branch (a squash or rebase merge of a promotion,
    or of a feature branch into the entry branch); the earliest such PR by merge time wins and its
    merge commit is the carrier from then on. An unreached step does not stop the walk, so a change
    that enters later (a hotfix merged into `main`) still reaches the later step.

    `steps` are the branch steps; `merged_by_base` maps a branch to the merged PRs into it.
    Raises GitHistoryError when history cannot give a reliable answer: a shallow checkout, a step
    branch that was never fetched, a promotion head that cannot be had, or an evidence PR merged
    into a path branch whose merge commit the checkout lacks (the fetch is stale or the history
    was rewritten).
    """
    if git.is_shallow():
        raise GitHistoryError("the checkout is shallow; the carrier chain needs full history")
    carrier = _merge_commit(pr)
    for step in steps:
        git.tip(step.branch)  # a branch the caller forgot to fetch must fail here, not read as "no"
    if pr.base_ref in {step.branch for step in steps} and not git.has_commit(carrier):
        raise GitHistoryError(
            f"PR #{pr.number} merged into {pr.base_ref}, but its merge commit {carrier} is not in "
            f"the checkout; fetch {pr.base_ref} again or its history was rewritten")

    def contains(descendant: str) -> bool:
        # A merge commit on a branch the Action never fetched (merged into a feature branch, then
        # deleted) is absent from the repository, so it cannot be an ancestor of anything in it:
        # off the path unless a promotion PR's head brings it in. That reading holds only for a PR
        # whose base is not a path branch; the guard above rejects the rest.
        return git.has_commit(carrier) and git.is_ancestor(carrier, descendant)

    reach = Reach(None, None)
    for index, step in enumerate(steps):
        if contains(f"refs/remotes/origin/{step.branch}"):
            reach = Reach(index, carrier)
            continue
        for promotion in sorted(merged_by_base.get(step.branch, ()), key=lambda c: (c.merged_at, c.number)):
            _ensure_head(git, promotion)
            if contains(promotion.head_sha):
                carrier = _merge_commit(promotion)
                reach = Reach(index, carrier)
                break
    return reach


# ---------------------------------------------------------------------------
# Release: has the carrier at the last branch step reached the release record
# ---------------------------------------------------------------------------

# The run a deployment status came from, named by its log URL: .../actions/runs/<id>[/job/<n>]. The
# id is bounded so an absurd number in a status written by anyone with deploy rights is no run id.
_RUN_URL = re.compile(r"/actions/runs/(\d{1,18})(?!\d)")


def tag_matches(tag: str, record: ReleaseRecord) -> bool:
    """Whether a tag name satisfies a `tags` record: the whole name matches the glob, and the
    `except` glob, when there is one, does not. Matching is case-sensitive."""
    if not fnmatch.fnmatchcase(tag, record.pattern):
        return False
    return record.exclude is None or not fnmatch.fnmatchcase(tag, record.exclude)


def _deployed(carrier: str, record: ReleaseRecord, git: Git, github) -> bool:
    """Whether a deployment to the record's environment holds the carrier and succeeded in a run of
    the named workflow.

    A deployment whose commit is not in the checkout is skipped: an unknown commit cannot be shown
    to contain the carrier, and holding the release step back only delays it. GitHub's deployment
    names no workflow, so the run comes from a success status's log URL; when no success status
    has one, the workflow's successful runs for the deployment's commit stand in.
    """
    for deployment in github.deployments(record.environment):
        sha = deployment["sha"]
        if not git.has_commit(sha) or not git.is_ancestor(carrier, sha):
            continue
        successes = [s for s in github.deployment_statuses(deployment["id"]) if s.get("state") == "success"]
        run_ids = dict.fromkeys(int(m[1]) for s in successes if (m := _RUN_URL.search(s.get("log_url") or "")))
        if run_ids:
            if any(github.run(run_id)["name"] == record.workflow for run_id in run_ids):
                return True
        elif successes and any(r.get("conclusion") == "success"
                               for r in github.workflow_runs(record.workflow, sha)):
            return True
    return False


def release_reached(carrier: str | None, record: ReleaseRecord, git: Git, github) -> bool:
    """Whether the release record contains the carrier, the commit at the last branch step.

    - tags: a tag that contains the carrier matches the record's glob.
    - github-releases: a published release (neither draft nor prerelease) whose tag contains it.
    - deploy: see `_deployed`.

    `via <workflow>` on a tags or GitHub Releases record only adds a trigger to the status workflow,
    so `record.workflow` matters here for `deploy` alone. No carrier (the PR reached no branch step)
    reaches nothing. A GitHistoryError from Git, and any exception from `github`, propagate.

    `github` supplies the dict fields named: releases() -> tag_name, draft, prerelease;
    deployments(environment) -> id, sha; deployment_statuses(id) -> state, log_url;
    run(run_id) -> name; workflow_runs(name, head_sha) -> conclusion.
    """
    if carrier is None:
        return False
    if record.kind == "deploy":
        return _deployed(carrier, record, git, github)
    if record.kind not in ("tags", "github-releases"):
        raise ValueError(f"unknown release record kind {record.kind!r}")
    tags = git.tags_containing(carrier)
    if not tags:  # no tag contains the carrier, so neither record kind can hold it: skip the GitHub call
        return False
    if record.kind == "tags":
        return any(tag_matches(tag, record) for tag in tags)
    containing = set(tags)
    return any(not rel["draft"] and not rel["prerelease"] and rel["tag_name"] in containing
               for rel in github.releases())
