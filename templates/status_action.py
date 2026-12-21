#!/usr/bin/env python3
"""Keep Linear issue statuses in step with Git along a repository's promotion path.

A GitHub Action runs this script. Installed as .github/scripts/status_action.py.
Standard library only; Python 3.10 or newer.

Sections, in file order:
  Contract: read the tracker contract (docs/agents/issue-tracker.md).
  Linking: decide which Linear issues a pull request links as evidence.
  Git: follow a pull request's merge commit across squash and rebase hops to the path steps.
  Release: decide whether the last branch step's carrier commit reached the release record.
  Rule: order the team's statuses, combine an issue's evidence, find holds, and decide its status.
  Spanning: share progress on an issue whose PRs span repositories through path records.
  Ready for Dev: tick a release-scope issue's Ready for Dev line once its dependencies have merged.
  Linear: the GraphQL client, with a per-run client-credentials token.
  GitHub: the read-only REST client.
  Run: one full sweep over the issues in scope, then the writes.
  Summary and command line: the job summary and `main`.
"""

import argparse
import base64
import dataclasses
import fnmatch
import functools
import http.client
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone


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
    scope_label: str  # "" when release tracking is off, so no label set contains it
    secret_store: str
    project_shared: bool = False  # other repositories use the home project too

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


_ID_PAIR = re.compile(r"`([^`]+)`\s*\(id\s*`([^`]+)`\)")


def _id_pair(bullets: dict[str, str], label: str) -> tuple[str, str]:
    """`Name` (id `value`) from a "Where issues live" bullet."""
    m = _ID_PAIR.match(bullets.get(label, ""))
    if not m:
        raise ContractError(f"'Where issues live' needs a '{label}: `<name>` (id `<id>`)' line")
    return m[1], m[2]


def _shared(bullets: dict[str, str]) -> bool:
    """Whether the `Shared with other repositories` line reads yes. Never an error: an absent line,
    an unexpanded placeholder, and any other value all read as not shared."""
    return _plain(bullets.get("Shared with other repositories", "")).lower() == "yes"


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


# "overrides" counts only before a colon: "this overrides `x`" is prose
_OVERRIDE = re.compile(r"override(?:s\s*:|\s*:?)\s*`([^`]*)`|overrides?\s*:\s*(none\b)?", re.I)


def _scope_label(value: str) -> str:
    """The Scope label line's label: its `override:` value unless that reads none, else the leading value."""
    label = re.search(r"`([^`]+)`", value)
    if not label:
        raise ContractError("the completion scope section needs a 'Scope label: `<label>`' line")
    found = _OVERRIDE.search(value, label.end())  # after the label, whose own name may end in 'override'
    if not found:
        return label[1]
    override = (found[1] or found[2] or "").strip()
    if not override:  # an override nobody can read must not pass as the default label
        raise ContractError("the Scope label line's override is unreadable: write (override: `<label>`) or "
                            "(override: `none`) on the same line as 'Scope label:'")
    return label[1] if override.lower() == "none" else override


def parse_contract(text: str, default_branch: str) -> Contract:
    """Read a rendered tracker contract. Without a Promotion path section the path is one row."""
    issues = _bullets(_require_section(text, "## Where issues live"))
    team_key, team_id = _id_pair(issues, "Team")
    project_id = _id_pair(issues, "Project")[1]
    integration = _plain(issues.get("GitHub integration installed", ""))
    if integration not in ("true", "false"):
        raise ContractError("'GitHub integration installed' must read `true` or `false`")

    scope = _section(text, "## Completion scope and release stages")
    if scope is None:
        # A contract rendered before release tracking existed reads as release tracking off: no stages, no
        # release-scope issue, and Done as the completed status of a path without a Promotion path section.
        stages, done_status, scope_label = {}, "Done", ""
    else:
        stages, done_status = _stage_table(scope)
        # Release tracking off makes the section inert: no issue is release scope, whatever its labels.
        if _plain(_bullets(scope).get("Release tracking", "")).lower() == "off":
            stages, scope_label = {}, ""
        else:
            scope_label = _scope_label(_bullets(scope).get("Scope label", ""))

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
        scope_label=scope_label,
        secret_store=secret_store,
        project_shared=_shared(issues),
    )


# ---------------------------------------------------------------------------
# Folder projects: tracked linear-project.md files that name another project of the team
# ---------------------------------------------------------------------------

FOLDER_PATHSPEC = ":(glob)**/linear-project.md"
FOLDER_HEADING = "# Linear project for this folder"


@dataclass(frozen=True)
class FolderProject:
    """A usable folder file: its path from the repository root, and the project it names."""

    path: str
    project_id: str
    shared: bool


def _opens_with_folder_heading(text: str) -> bool:
    first = next((line for line in text.splitlines() if line.strip()), "")
    return first.rstrip() == FOLDER_HEADING


def folder_projects(files: Mapping[str, str]) -> tuple[list[FolderProject], list[str]]:
    """The usable folder files and a failure line for each unusable one, both in path order.

    `files` maps each tracked linear-project.md, by its path from the repository root with `/`
    separators, to its text. A file that does not open with the heading is somebody else's: it is
    neither usable nor a failure. A file at the root is invalid and nests nothing; nesting is judged
    against every other file with the heading, usable or not. A failure line names the path and the
    reason, never the file's text.
    """
    kept = sorted(path for path, text in files.items() if _opens_with_folder_heading(text))
    folders = {path: path.rpartition("/")[0] for path in kept}
    found: list[FolderProject] = []
    lines: list[str] = []
    for path in kept:
        folder = folders[path]
        outer = max((o for o in kept if folders[o] and folder.startswith(folders[o] + "/")),
                    key=lambda o: len(folders[o]), default=None)
        bullets = _bullets(files[path].splitlines())
        pair = _ID_PAIR.match(bullets.get("Project", ""))
        if not folder:
            reason = "at the repository root"
        elif outer:
            reason = f"nested under {outer}"
        elif not pair:
            reason = "no project line"
        elif "{{" in pair[1] or "{{" in pair[2]:
            reason = "placeholder values"
        else:
            found.append(FolderProject(path, pair[2], _shared(bullets)))
            continue
        lines.append(f"folder project ignored: {path} ({reason})")
    return found, lines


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


def _ids_after(words: tuple[str, ...], text: str, team_key: str, *, across_lines: bool = False,
               next_line: bool = False) -> set[str]:
    """Identifiers of the team that follow one of `words`, including the rest of a list.

    An identifier may be bare, a markdown link's text, or the path of a Linear issue URL; a list
    is comma-separated or joined with `and`; the word may take a colon:
    "Fixes ENG-1, [ENG-2](https://...) and https://linear.app/ws/issue/ENG-3/slug".

    Linking too much is the unsafe direction (a false evidence PR moves an issue past its real
    evidence), so by default the gaps after the word and between list items are horizontal
    whitespace only, and a URL stops before trailing punctuation: "Fixes <url>/slug. And ENG-6"
    links only the URL's issue. `across_lines` lets the gaps span line breaks, for the suppressing
    words, where reaching further is the safe direction. `next_line` allows a single line break
    between the word and the first identifier ("Part of:" then the identifier on the next line),
    never a blank line, and keeps the list itself on that line.

    The text is untrusted, so adjacent quantifiers that can match the same characters (such as
    `\\s*:?\\s*`) are avoided: a long run of whitespace must not backtrack quadratically.
    """
    gap = r"\s" if across_lines else r"[ \t]"
    ident = _id_pattern(team_key)
    link = rf"\[\s*({ident})\s*\]\([^)\s]*\)"  # only the link's text names the issue
    # The path names the issue; the tail never ends in sentence punctuation.
    url = rf"https?://linear\.app/[^/\s]+/issue/({ident})(?:[/?#](?:[^\s,)>\]]*[^\s,)>\].;:!?])?)?"
    item = rf"(?:{link}|{url}|({ident}))"
    separator = rf"(?:{gap}*,{gap}*(?:and{gap}+)?|{gap}+and{gap}+)"
    lead = rf"{gap}*(?::{gap}*)?" + (r"(?:\r?\n[ \t]*)?" if next_line and not across_lines else "")
    run = re.compile(rf"{_words_pattern(words)}{lead}({item}(?:{separator}{item})*)", re.IGNORECASE)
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
    suppressed = (_ids_after(_SUPPRESSING_WORDS, pr.title, team_key, across_lines=True)
                  | _ids_after(_SUPPRESSING_WORDS, pr.body, team_key, across_lines=True))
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

    def tracked(self, pathspec: str) -> list[str]:
        """The paths Git tracks under `cwd` that match `pathspec`, sorted. A staged file counts; an
        untracked one does not."""
        return sorted(path for path in self._output("ls-files", "-z", "--", pathspec).split(chr(0)) if path)

    def read(self, path: str) -> str:
        """The work tree's text of `path`, which is relative to `cwd`."""
        try:
            return (self.cwd / path).read_text(encoding="utf-8", errors="replace")
        except OSError:
            raise GitHistoryError(f"cannot read {path}") from None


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

    The carriers start as the PR's merge commit. A step is reached when any carrier is an ancestor
    of origin/<branch>. Otherwise it is reached when any carrier is an ancestor of the head of a PR
    merged into that branch (a squash or rebase merge of a promotion, of a back-merge, or of a
    feature branch into the entry branch); the earliest such PR by merge time names the reach.
    Every such PR's merge commit joins the carriers, and at a step the tip already reaches every
    such PR from another path branch's does too, so a later squash promotion of it still counts. Earlier carriers stay, so a hotfix merged into `main` and squashed
    back into `staging` still reaches `main` through its own merge commit. An unreached step does
    not stop the walk, so a change that enters later (a hotfix merged into `main`) still reaches
    the later step. The reach names the carrier that reached its step.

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

    def contains(carrier: str, descendant: str) -> bool:
        # A merge commit on a branch the Action never fetched (merged into a feature branch, then
        # deleted) is absent from the repository, so it cannot be an ancestor of anything in it:
        # off the path unless a promotion PR's head brings it in. That reading holds only for a PR
        # whose base is not a path branch; the guard above rejects the rest.
        return git.has_commit(carrier) and git.is_ancestor(carrier, descendant)

    branches = {step.branch for step in steps}
    carriers = [carrier]
    reach = Reach(None, None)
    for index, step in enumerate(steps):
        tip = f"refs/remotes/origin/{step.branch}"
        found = next((c for c in carriers if contains(c, tip)), None)
        # A step the tip already reaches still collects the squash merges of path branches into it
        # (promotions and back-merges), since a later step may hold the change only through one of
        # them; feature PRs need no scan there, which keeps the head fetches to the unreached case.
        for promotion in sorted(merged_by_base.get(step.branch, ()), key=lambda c: (c.merged_at, c.number)):
            if found is not None and promotion.head_ref not in branches:
                continue
            _ensure_head(git, promotion)
            if any(contains(c, promotion.head_sha) for c in carriers):
                merge = _merge_commit(promotion)
                if merge not in carriers:
                    carriers.append(merge)
                found = found or merge
        if found is not None:
            reach = Reach(index, found)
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


def _reply_object(item: object) -> Mapping:
    """One object of a GitHub release-surface reply; GitHubUnavailable when it is not an object, so a
    malformed reply is a failure line, not a traceback."""
    if not isinstance(item, Mapping):
        raise GitHubUnavailable("GitHub's reply had an unexpected shape")
    return item


def _reply_field(item: object, key: str, kind: type) -> object:
    """A required field of a GitHub release-surface reply object, of type `kind`; GitHubUnavailable
    when the object, the field, or its type is wrong (a boolean is never an int here)."""
    value = _reply_object(item).get(key)
    if not isinstance(value, kind) or (kind is int and isinstance(value, bool)):
        raise GitHubUnavailable("GitHub's reply had an unexpected shape")
    return value


def _deployed(carrier: str, record: ReleaseRecord, git: Git, github) -> bool:
    """Whether a deployment to the record's environment holds the carrier and succeeded in a run of
    the named workflow.

    A deployment whose commit is not in the checkout is skipped: an unknown commit cannot be shown
    to contain the carrier, and holding the release step back only delays it. GitHub's deployment
    names no workflow, so the run comes from a success status's log URL; when no success status
    has one, the workflow's successful runs for the deployment's commit stand in.
    """
    for deployment in github.deployments(record.environment):
        sha = _reply_field(deployment, "sha", str)
        deployment_id = _reply_field(deployment, "id", int)
        if not git.has_commit(sha) or not git.is_ancestor(carrier, sha):
            continue
        statuses = [_reply_object(s) for s in github.deployment_statuses(deployment_id)]
        successes = [s for s in statuses if s.get("state") == "success"]
        run_ids = dict.fromkeys(int(m[1]) for s in successes if (m := _RUN_URL.search(s.get("log_url") or "")))
        if run_ids:
            if any(_reply_field(github.run(run_id), "name", str) == record.workflow for run_id in run_ids):
                return True
        elif successes and any(_reply_object(r).get("conclusion") == "success"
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
    reaches nothing. A GitHistoryError from Git, and any exception from `github`, propagate; a reply
    missing a field named below, or holding it with the wrong type, raises GitHubUnavailable.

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
    return any(not _reply_field(rel, "draft", bool) and not _reply_field(rel, "prerelease", bool)
               and _reply_field(rel, "tag_name", str) in containing
               for rel in github.releases())


# ---------------------------------------------------------------------------
# Rule: the order of statuses, an issue's evidence and holds, and the status to set (spec section 4)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class State:
    """A Linear workflow state. type is Linear's category: backlog, triage, unstarted, started,
    completed, or canceled."""

    id: str
    name: str
    type: str


@dataclass(frozen=True)
class Issue:
    """A Linear issue as the rule reads it; children and blockers are issue identifiers."""

    id: str
    identifier: str
    team_id: str
    state: State
    labels: frozenset[str]
    description: str
    children: tuple[str, ...] = ()
    blockers: tuple[str, ...] = ()


@dataclass(frozen=True)
class Change:
    """One status change from an issue's history; from_state is None when the history names none.

    Linear merges consecutive changes by the same actor into one history entry, from the first
    change's source to the last change's target. `at` is when the entry last changed (its
    `updatedAt`), so a merged entry is dated by its last change; `first_at` is when it began (its
    `createdAt`), or None when that is `at` too.
    """

    at: datetime
    from_state: State | None
    to_state: State
    first_at: datetime | None = None


_NOT_STARTED = ("backlog", "triage", "unstarted")
_ROLE_LABELS = {key: label for label, key in _ROLE_KEYS.items()}
_FIRST_PATH_RANK = 3  # after the not-started states (0), In Progress (1), and In Review (2)


def _check_distinct(contract: Contract) -> None:
    """Spec section 1: branch rows name distinct branches, and each path status differs from the
    other rows' statuses, from every role status, and from every mapped release stage."""
    branches = [step.branch for step in contract.branch_steps]
    statuses = [step.status for step in contract.steps]
    for branch in branches:
        if branches.count(branch) > 1:
            raise ContractError(f"Promotion path names branch '{branch}' in more than one row")
    for status in statuses:
        if statuses.count(status) > 1:
            raise ContractError(f"Promotion path names status '{status}' in more than one row")
        for key, role_status in contract.roles.items():
            if status == role_status:
                raise ContractError(f"Promotion path status '{status}' is also the {_ROLE_LABELS[key]} role's "
                                    "status; a path status must differ from every role status")
        for stage, stage_status in contract.stages.items():
            if status == stage_status:
                raise ContractError(f"Promotion path status '{status}' is also the {stage} stage's status; "
                                    "a path status must differ from every mapped release stage")


class Order:
    """The rule's order of a team's statuses, checked against the contract.

    Ranks: backlog, triage, and unstarted states 0; In Progress 1; In Review 2; the path's statuses
    3 and up, in path order. Outside the order (rank None): Needs Human, the mapped release stages,
    the statuses merged in another repository, any other started state, and any completed or
    canceled state off the path. Role statuses are matched by the contract's names.

    Raises ContractError when the contract breaks a path rule: a branch or status named twice, a
    path status shared with a role or a stage, a path status or the In Progress or In Review status
    missing on the team, or a path status of the wrong type (the last completed, the rest started).
    """

    def __init__(self, contract: Contract, states: Sequence[State]):
        _check_distinct(contract)
        by_name = {s.name: s for s in states}
        for step in contract.steps:
            if step.status not in by_name:
                raise ContractError(
                    f"the team has no status named '{step.status}', which the Promotion path names")
        for key in ("in_progress", "in_review"):
            if contract.roles[key] not in by_name:
                raise ContractError(
                    f"the team has no status named '{contract.roles[key]}' for the {_ROLE_LABELS[key]} role; "
                    "the contract's `Role statuses` line may need updating")
        self._steps = tuple(by_name[step.status] for step in contract.steps)
        for earlier in self._steps[:-1]:
            if earlier.type != "started":
                raise ContractError(
                    f"Promotion path status '{earlier.name}' must be a started state, not {earlier.type}")
        if self._steps[-1].type != "completed":
            raise ContractError(f"Promotion path's last status '{self._steps[-1].name}' must be a completed "
                                f"state, not {self._steps[-1].type}")
        self._path_index = {s.name: i for i, s in enumerate(self._steps)}
        self._role_ranks = {contract.roles["in_progress"]: 1, contract.roles["in_review"]: 2}
        self._unranked = {contract.roles["needs_human"], *contract.stage_statuses, *contract.also_merged}

    def rank(self, state: State) -> int | None:
        if state.name in self._path_index:
            return _FIRST_PATH_RANK + self._path_index[state.name]
        if state.name in self._role_ranks:
            return self._role_ranks[state.name]
        if state.name in self._unranked or state.type not in _NOT_STARTED:
            return None
        return 0

    def step_state(self, index: int) -> State:
        return self._steps[index]

    def step_index(self, state: State) -> int | None:
        """A path status's step; any completed state counts as the last step."""
        if state.name in self._path_index:
            return self._path_index[state.name]
        return len(self._steps) - 1 if state.type == "completed" else None


@dataclass(frozen=True)
class Evidence:
    """An issue's evidence in this repository (spec section 3).

    index is the evidenced step: the lowest step every evidence PR reached. It is None when an
    evidence PR reached no step (off_path), a closing-linked PR is open (open_prs), or there is no
    evidence PR. latest_merge is the last evidence merge, from which status changes can hold.
    """

    index: int | None
    latest_merge: datetime | None
    open_prs: tuple[PR, ...]
    off_path: tuple[PR, ...]
    prs: tuple[PR, ...]


def aggregate(evidence_prs: Sequence[PR], reaches: Mapping[int, Reach],
              open_closing_prs: Sequence[PR]) -> Evidence:
    """Combine an issue's evidence PRs (with their reaches, keyed by PR number) and its open
    closing-linked PRs. The caller has already raised a release-record reach to the release row."""
    prs = tuple(evidence_prs)
    off_path = tuple(pr for pr in prs if reaches[pr.number].index is None)
    open_prs = tuple(open_closing_prs)
    index = None
    if prs and not off_path and not open_prs:
        index = min(reaches[pr.number].index for pr in prs)
    latest_merge = max((pr.merged_at for pr in prs if pr.merged_at is not None), default=None)
    return Evidence(index, latest_merge, open_prs, off_path, prs)


def find_hold(history: Sequence[Change], since: datetime, evidenced_rank: int, order: Order) -> Change | None:
    """The status change that holds an issue back, or None (spec section 4, "Holds").

    Only changes after `since`, the latest evidence merge, count, taken in time order, and
    direction alone decides. A change is backward when it lands in the order below the evidenced
    rank, coming from a higher rank or from outside the order (Needs Human, completed, canceled).
    A forward change, from a lower rank to a higher one, ends any hold before it. A change that
    ends where it started is a merged history entry whose changes went out and back (In Progress to
    In Review and back, say): its last change was backward, so it holds when it lands below the
    evidenced rank. The latest backward change that no later forward change ended is the hold.
    """
    hold = None
    for change in sorted((c for c in history if c.at > since), key=lambda c: c.at):
        source = None if change.from_state is None else order.rank(change.from_state)
        target = order.rank(change.to_state)
        if target is None:
            continue
        round_trip = change.from_state is not None and change.from_state.id == change.to_state.id
        if (source is None or source > target or round_trip) and target < evidenced_rank:
            hold = change
        elif source is not None and source < target:
            hold = None
    return hold


@dataclass(frozen=True)
class Decision:
    """The rule's outcome for one issue: the status to set (None leaves it) and the reports.
    `run` fills cause."""

    identifier: str
    target: State | None
    reports: tuple[str, ...] = ()
    cause: str | None = None


def _days_before(moment: datetime, now: datetime) -> int:
    return (now - moment).days  # whole days, rounded down


def decide(issue: Issue, evidence: Evidence, history: Sequence[Change], contract: Contract,
           order: Order, now: datetime) -> Decision:
    """Apply the reconciliation rule to one issue (spec section 4).

    Guards, in order: an issue on another team, a release-scope issue, and a completed or canceled
    issue are left alone with no report. Otherwise each off-path PR and then each open PR is
    reported, in PR-number order, whatever follows. Without an evidenced step nothing is written; a
    path status is reported as ahead of the evidence when this repository has PRs for the issue
    (an open follow-up PR, spec scenario 8), and left alone when it has none (another repository's
    issue at a shared path status). With one, a status outside the order is reported as not
    advanced and a status past the evidence as ahead of it; a status at the evidenced step stays,
    so no hold is reported for it. Below the evidenced step a hold is reported as held, and
    otherwise the target is the evidenced step's status.
    """
    identifier = issue.identifier
    if (issue.team_id != contract.team_id or contract.scope_label in issue.labels
            or issue.state.type in ("completed", "canceled")):
        return Decision(identifier, None)
    reports = [f"path evidence off-path: {identifier} (PR #{pr.number} into {pr.base_ref}, "
               f"merged {_days_before(pr.merged_at, now)} days ago)"
               for pr in sorted(evidence.off_path, key=lambda pr: pr.number)]
    reports += [f"path open PR: {identifier} (PR #{pr.number}, open {_days_before(pr.created_at, now)} days)"
                for pr in sorted(evidence.open_prs, key=lambda pr: pr.number)]
    if evidence.index is None:
        if (evidence.prs or evidence.open_prs) and order.step_index(issue.state) is not None:
            reports.append(f"path ahead of evidence: {identifier}")
        return Decision(identifier, None, tuple(reports))

    current = order.rank(issue.state)
    evidenced = order.rank(order.step_state(evidence.index))
    target = None
    if current is None:
        reports.append(f"path not advanced: {identifier} (at {issue.state.name})")
    elif current > evidenced:
        reports.append(f"path ahead of evidence: {identifier}")
    elif current < evidenced:
        if hold := find_hold(history, evidence.latest_merge, evidenced, order):
            reports.append(f"path held: {identifier} (moved back to {hold.to_state.name})")
        else:
            target = order.step_state(evidence.index)
    return Decision(identifier, target, tuple(reports))


_SPEC_PERMALINK_LINE = re.compile(
    r"^Spec: https://github\.com/([^/\s]+/[^/\s]+)/blob/[0-9a-f]{7,40}/docs/specs/\S", re.M)
_PROVENANCE_LINE = re.compile(r"^\s*Migrated from ", re.M)


def spec_repository(issue: Issue) -> str | None:
    """The `owner/name` a to-spec-shaped parent's `Spec:` permalink names (the `agent` label, a
    commit-pinned permalink under docs/specs/, no `Migrated from` line), or None for any other issue."""
    if "agent" not in issue.labels or _PROVENANCE_LINE.search(issue.description):
        return None
    match = _SPEC_PERMALINK_LINE.search(issue.description)
    return match.group(1) if match else None


def is_to_spec_parent(issue: Issue, repository: str) -> bool:
    """The contract's to-spec parent ("Publishing specs (to-spec)"): the `agent` label, a description
    line starting `Spec: ` with a commit-pinned permalink to a file under docs/specs/ of this
    repository (`owner/name`, compared case-insensitively), and no `Migrated from` provenance line. A
    permalink into another repository makes it that repository's to-spec parent, not this one's. The
    caller keeps to issues on the configured team; the project does not matter."""
    if "agent" not in issue.labels or _PROVENANCE_LINE.search(issue.description):
        return False
    return any(match.group(1).casefold() == repository.casefold()
               for match in _SPEC_PERMALINK_LINE.finditer(issue.description))


_BEFORE_THE_PATH = State("", "", "unstarted")  # ranks 0, below every path status


def without_approval(history: Sequence[Change], order: Order) -> list[Change]:
    """An approved parent's history, in time order, with the approval read as a forward change: the
    first change onto the path, when it comes from outside the order (Needs Human, for example) or
    from no named status. That change is a person confirming the parent is complete, not a hold, so
    it ends any earlier hold the way a forward change does. Every other change keeps its direction:
    one into a path status from a ranked status, and any change after the issue reached the path (a
    status on the path or a completed one), so a later move back, through Needs Human or with no
    named status, is still a hold. A parent reopened below the path (In Progress, for example) is
    off the path again, so the next change onto it is a new approval."""
    read, on_path = [], False
    for c in sorted(history, key=lambda c: c.at):
        onto_path = (rank := order.rank(c.to_state)) is not None and rank >= _FIRST_PATH_RANK
        if onto_path and not on_path and (c.from_state is None or order.rank(c.from_state) is None):
            c = dataclasses.replace(c, from_state=_BEFORE_THE_PATH)
        on_path = (on_path or order.step_index(c.to_state) is not None
                   or (c.from_state is not None and order.step_index(c.from_state) is not None))
        if (rank := order.rank(c.to_state)) is not None and rank < _FIRST_PATH_RANK:
            on_path = False
        read.append(c)
    return read


def parent_cap(child_indexes: Mapping[str, int | None], canceled: set[str]) -> int | None:
    """The highest step a followed parent (a to-spec parent, or an approved one) may reach (spec
    section 9): the lowest step reached by a sub-issue that is not canceled. None when one of them reached no step, or when none remains
    (every sub-issue canceled, which the caller reports)."""
    indexes = [index for child, index in child_indexes.items() if child not in canceled]
    if not indexes or None in indexes:
        return None
    return min(indexes)


def linear_merge_state(state: State, contract: Contract) -> str:
    """Whether Linear's status says an issue has merged, for rules that read merged from Linear rather
    than from Git (spec section 1, "Merged and closed"): "merged", "canceled", "open", or "unknown".

    A completed state, a non-final path status, and a status merged in another repository are merged.
    Backlog, triage, and unstarted states, In Progress, In Review, and Needs Human are open. Any other
    state, a mapped release stage included, is unknown.
    """
    if state.type == "completed":
        return "merged"
    if state.type == "canceled":
        return "canceled"
    if state.name in {step.status for step in contract.steps[:-1]} | contract.also_merged:
        return "merged"
    if state.name in contract.stage_statuses:
        return "unknown"
    open_roles = {contract.roles[key] for key in ("in_progress", "in_review", "needs_human")}
    return "open" if state.name in open_roles or state.type in _NOT_STARTED else "unknown"


# ---------------------------------------------------------------------------
# Spanning: path records and issues whose PRs span repositories (spec section 3)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class PathRecord:
    """One repository's part of a spanning issue, kept on the issue as an attachment (spec section 3).

    status is the repository's evidenced status (None when its part reached no step); at_last_step
    says whether that part reached its own last step; no_part means its PRs only contribute.
    written_at is the writer's run time, from the record's metadata; the attachment's own
    updatedAt is never used.
    """

    repository: str
    status: str | None
    at_last_step: bool
    no_part: bool
    written_at: datetime


@dataclass(frozen=True)
class LinkedPR:
    """A pull request that Linear's attachments show linked to an issue. state is "open" (a draft
    included), "merged", or "closed" (unmerged); merged_at is set when state is "merged"."""

    repository: str
    number: int
    state: str
    merged_at: datetime | None


# The metadata keys of Linear's GitHub PR attachments. UNCONFIRMED: the spec lists them as open before
# building. Confirm both against a live attachment; nothing else reads those keys.
PR_ATTACHMENT_FIELDS = {"state": "status", "merged_at": "mergedAt"}

_RECORD_SCHEMA = 1
_RECORD_URL = re.compile(r"^https://github\.com/([^/\s]+/[^/\s]+)/actions/workflows/status-action\.yml$")
_PR_URL = re.compile(r"^https://github\.com/([^/\s]+/[^/\s]+)/pull/(\d+)/?$")


def record_url(repository: str) -> str:
    """The URL that keys a repository's path record, so writing it again replaces it."""
    return f"https://github.com/{repository}/actions/workflows/status-action.yml"


def _utc_text(moment: datetime) -> str:
    if moment.tzinfo is None:
        raise ValueError("a path record's written_at must carry a time zone")
    return moment.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def _read_time(value: object) -> datetime | None:
    """An ISO 8601 time as an aware UTC datetime; None when it is not one or names no zone.
    Python 3.10 reads no `Z` suffix, so it becomes an offset first."""
    if not isinstance(value, str):
        return None
    try:
        moment = datetime.fromisoformat(value[:-1] + "+00:00" if value.endswith("Z") else value)
    except ValueError:
        return None
    return moment.astimezone(timezone.utc) if moment.tzinfo is not None else None


def encode_record(record: PathRecord) -> dict:
    """The attachmentCreate input for a path record (the caller adds the issue id)."""
    if record.no_part:
        subtitle = "no part"
    else:
        subtitle = record.status or "no step reached"
    return {
        "url": record_url(record.repository),
        "title": f"Promotion path: {record.repository}",
        "subtitle": subtitle,
        "metadata": {"schema": _RECORD_SCHEMA, "status": record.status, "atLastStep": record.at_last_step,
                     "noPart": record.no_part, "writtenAt": _utc_text(record.written_at)},
    }


def decode_records(attachments: Sequence[dict]) -> list[PathRecord]:
    """The path records among an issue's attachments, in order. A record is recognized by its URL
    shape and `metadata.schema == 1`; every other attachment is ignored, and so is a record whose
    metadata is malformed (a missing record holds an issue, which is the safe outcome)."""
    records = []
    for attachment in attachments:
        match = _RECORD_URL.match(attachment.get("url") or "")
        metadata = attachment.get("metadata")
        if not match or not isinstance(metadata, Mapping):
            continue
        schema = metadata.get("schema")
        status = metadata.get("status")
        at_last_step = metadata.get("atLastStep")
        no_part = metadata.get("noPart")
        written_at = _read_time(metadata.get("writtenAt"))
        if (schema != _RECORD_SCHEMA or isinstance(schema, bool) or written_at is None
                or not isinstance(at_last_step, bool) or not isinstance(no_part, bool)
                or "status" not in metadata or not (status is None or isinstance(status, str))):
            continue
        records.append(PathRecord(match.group(1), status, at_last_step, no_part, written_at))
    return records


def _pr_state(value: object, merged_at: datetime | None) -> str:
    """Linear's PR state as "open", "merged", or "closed". A draft and any unrecognized value are open,
    the safe direction because an open PR blocks. A merge needs its time to judge a record, so a
    merged PR without one is open too, and a closed PR that carries a merge time is merged."""
    state = value.lower() if isinstance(value, str) else ""
    if state == "closed":
        return "merged" if merged_at is not None else "closed"
    if state == "merged" and merged_at is not None:
        return "merged"
    return "open"


def linked_prs(attachments: Sequence[dict]) -> list[LinkedPR]:
    """The GitHub PRs among an issue's attachments, in order: repository and number from the URL,
    state and merge time from the metadata keys named in PR_ATTACHMENT_FIELDS. Other attachments,
    path records included, are ignored."""
    prs = []
    for attachment in attachments:
        match = _PR_URL.match(attachment.get("url") or "")
        if not match:
            continue
        metadata = attachment.get("metadata")
        metadata = metadata if isinstance(metadata, Mapping) else {}
        merged_at = _read_time(metadata.get(PR_ATTACHMENT_FIELDS["merged_at"]))
        state = _pr_state(metadata.get(PR_ATTACHMENT_FIELDS["state"]), merged_at)
        prs.append(LinkedPR(match.group(1), int(match.group(2)), state, merged_at if state == "merged" else None))
    return prs


def _latest_records(others: Sequence[PathRecord], own_repository: str) -> dict[str, PathRecord]:
    """Each other repository's newest record. This repository's own record, which the caller
    replaces, is not another part."""
    latest: dict[str, PathRecord] = {}
    for record in others:
        kept = latest.get(record.repository)
        if record.repository != own_repository and (kept is None or record.written_at > kept.written_at):
            latest[record.repository] = record
    return latest


def _latest_merges(linked: Sequence[LinkedPR], own_repository: str) -> dict[str, datetime]:
    """The latest merge time among each other repository's linked PRs, for the repositories that
    have a merged one. A repository whose linked PRs were all closed unmerged has nothing to record."""
    latest: dict[str, datetime] = {}
    for pr in linked:
        if pr.repository != own_repository and pr.merged_at is not None:
            latest[pr.repository] = max(pr.merged_at, latest.get(pr.repository, pr.merged_at))
    return latest


def spanning_target(identifier: str, own: PathRecord, others: Sequence[PathRecord],
                    linked: Sequence[LinkedPR]) -> tuple[str | None, str | None]:
    """The status a spanning issue should be at, as this repository sees it (spec section 3,
    "Spanning repositories"): (status, report). A status of None holds the issue; the report, at
    most one, says why. `others` are the other repositories' records and `linked` every linked PR.

    The spec's rule: advance only when every linked PR in every repository has merged or closed,
    every other repository has a record written after its last linked PR merged, and every other
    record shows no part, a part at its last step, or this repository's own evidenced status.

    In order: any open linked PR holds silently (several-PRs rule; the open-PR report is the
    rule's). Each other repository with a merged linked PR needs a record written at or after its
    latest merge, and the first without one (sorted) is reported; a repository whose linked PRs
    were all closed unmerged is not asked for one. Records that say no part are then set aside.
    This repository writes nothing when it has no part or reached no step. Another part that is
    neither at its last step nor at this repository's status holds the issue, reported as
    disagreeing. Otherwise this repository's status is the target; when every part is at its last
    step with differing statuses, only the first repository in sorted order writes.
    """
    if any(pr.state == "open" for pr in linked):
        return None, None
    records = _latest_records(others, own.repository)
    for repository, merged_at in sorted(_latest_merges(linked, own.repository).items()):
        record = records.get(repository)
        if record is None or (merged_at is not None and record.written_at < merged_at):
            return None, f"spans repositories: {identifier} (no record from {repository})"
    if own.no_part or own.status is None:
        return None, None
    parts = [record for record in records.values() if not record.no_part]
    if any(not part.at_last_step and part.status != own.status for part in parts):
        return None, f"spans repositories: paths disagree: {identifier}"
    if own.at_last_step and any(part.status != own.status for part in parts):
        if own.repository != min(part.repository for part in [own, *parts]):
            return None, None
    return own.status, None


# ---------------------------------------------------------------------------
# Ready for Dev: record a release-scope issue's first stage from its merged dependencies (spec section 5)
# ---------------------------------------------------------------------------

_RELEASE_HEADING = re.compile(r"##[ \t]+Release evidence[ \t]*$")
_ANY_HEADING = re.compile(r"#{1,6}[ \t]")
_READY_LINE = re.compile(r"(- \[)([ xX])(\] Ready for Dev:)[^\r\n]*")


def _ready_line(lines: Sequence[str]) -> tuple[int, re.Match] | None:
    """The index and match of the Ready for Dev line inside the `## Release evidence` block, if any."""
    inside = False
    for index, line in enumerate(lines):
        text = line.rstrip("\r\n")
        if _RELEASE_HEADING.fullmatch(text):
            inside = True
        elif inside and _ANY_HEADING.match(text):
            return None
        elif inside and (found := _READY_LINE.match(text)):
            return index, found
    return None


_STAGE_LINE = re.compile(r"- \[[xX]\] (" + "|".join(map(re.escape, _STAGES[1:])) + r"):")


def _later_stage_ticked(description: str) -> str | None:
    """The first stage after Ready for Dev whose line in the release evidence block is ticked."""
    inside = False
    for line in description.splitlines():
        if _RELEASE_HEADING.fullmatch(line):
            inside = True
        elif inside and _ANY_HEADING.match(line):
            return None
        elif inside and (found := _STAGE_LINE.match(line)):
            return found[1]
    return None


def tick_ready_for_dev(description: str, refs: Sequence[str]) -> str | None:
    """Tick the Ready for Dev line of the description's release evidence block, citing refs.

    Only that line changes; every other line stays byte for byte. None when the line is already
    ticked or the block has no such line.
    """
    lines = description.splitlines(keepends=True)
    located = _ready_line(lines)
    if located is None or located[1].group(2) != " ":
        return None
    index, found = located
    ending = lines[index][len(lines[index].rstrip("\r\n")):]
    lines[index] = f"{found.group(1)}x{found.group(3)} {', '.join(refs)}{ending}"
    return "".join(lines)


def _identifier_order(identifier: str) -> tuple[str, int, str]:
    """Numeric within the team key, so ENG-15 sorts before ENG-142."""
    key, _, number = identifier.rpartition("-")
    return (key, int(number), identifier) if number.isdigit() else (identifier, 0, identifier)


def _dependency_ref(dependency: Issue, prs: Sequence[PR], contract: Contract) -> str:
    if linear_merge_state(dependency.state, contract) == "canceled":
        return f"{dependency.identifier} (canceled)"
    merged = [pr for pr in prs if pr.merged_at is not None]
    if not merged:
        return f"{dependency.identifier} (merged)"
    latest = max(merged, key=lambda pr: pr.merged_at)
    day = latest.merged_at.astimezone(timezone.utc).strftime("%Y-%m-%d")
    return f"{dependency.identifier} (PR #{latest.number}, merged {day})"


def ready_for_dev(issue: Issue, dependencies: Sequence[tuple[Issue, Sequence[PR]]],
                  contract: Contract) -> tuple[str | None, str | None, tuple[str, ...]]:
    """Decide the Ready for Dev write: (new description, status to set, reports).

    The caller passes each dependency with its evidence PRs in this repository. Checks stop at the
    first that fails: no Ready for Dev line in a release evidence block; Ready for Dev unmapped; the
    issue already at a mapped stage; a later stage's line ticked; then the dependencies; then the
    issue's own status, which must be not started, In Progress, In Review, or a non-final path
    status, so Needs Human (a pending human answer) or any status the contract does not place before
    the stage is never overwritten. The last two are reported only while the Ready for Dev line is
    unticked; once it is ticked the stage is recorded, and they hold silently. A dependency at a status the contract does
    not recognize is reported (one report each, in identifier order) and nothing is written; an open
    one, or none at all, holds silently. With every dependency merged or canceled the line is ticked
    and the status set; a line a failed earlier run already ticked yields the status alone, finishing
    the two-step write.
    """
    def not_recorded(reason: str) -> tuple[None, None, tuple[str, ...]]:
        return None, None, (f"Ready for Dev not recorded: {issue.identifier} ({reason})",)

    located = _ready_line(issue.description.splitlines(keepends=True))
    if located is None:
        return not_recorded("no release evidence block")
    if "Ready for Dev" not in contract.stages:
        return not_recorded("Ready for Dev unmapped")
    if issue.state.name in contract.stage_statuses:
        return not_recorded("stage already set")
    ticked = located[1].group(2) != " "
    if later := _later_stage_ticked(issue.description):
        # With Ready for Dev ticked too, the stage is recorded and the rest is a session's to set.
        return (None, None, ()) if ticked else not_recorded(f"{later} ticked before Ready for Dev")
    ordered = sorted(dependencies, key=lambda pair: _identifier_order(pair[0].identifier))
    states = [linear_merge_state(dependency.state, contract) for dependency, _ in ordered]
    if "unknown" in states:
        return None, None, tuple(
            f"Ready for Dev not recorded: {issue.identifier} ({dependency.identifier} at {dependency.state.name})"
            for (dependency, _), state in zip(ordered, states) if state == "unknown")
    if not ordered or "open" in states:
        return None, None, ()
    writable = ({contract.roles["in_progress"], contract.roles["in_review"]}
                | {step.status for step in contract.steps[:-1]})
    if issue.state.type not in _NOT_STARTED and issue.state.name not in writable:
        return (None, None, ()) if ticked else not_recorded(f"at {issue.state.name}")
    status = contract.stages["Ready for Dev"]
    refs = [_dependency_ref(dependency, prs, contract) for dependency, prs in ordered]
    return tick_ready_for_dev(issue.description, refs), status, ()


# ---------------------------------------------------------------------------
# Linear: the GraphQL client, with a per-run client-credentials token (spec section 5)
# ---------------------------------------------------------------------------

class LinearUnavailable(Exception):
    """Linear could not be read or written: network, timeout, 5xx, rate limit, or a GraphQL error."""


class LinearAuthError(Exception):
    """No usable token: the token request failed, or a fresh token was still refused."""


class _Rejected(LinearUnavailable):
    """A GraphQL error response; kind is "not_found", "forbidden", or "other"."""

    def __init__(self, message: str, kind: str = "other"):
        super().__init__(message)
        self.kind = kind


class ProjectNotFound(LinearUnavailable):
    """Linear answered, and it has no such project: a not-found error, a null project, or a project
    in the trash. Not an outage, so a caller can go on without this one project."""


def _reply_shape(method):
    """Make a LinearClient method raise LinearUnavailable for a reply of an unexpected shape: a missing
    key (team, nodes, pageInfo, state, a field), or a null or wrong type where an object or a list
    belongs. Without it, KeyError or TypeError would end the run instead of one failure line."""
    @functools.wraps(method)
    def checked(*args, **kwargs):
        try:
            return method(*args, **kwargs)
        except (KeyError, TypeError, AttributeError):
            raise LinearUnavailable("Linear sent a reply with an unexpected shape") from None
    return checked


_STATE_FIELDS = "id name type"
_PAGE_INFO = "pageInfo { hasNextPage endCursor }"
# Moderate page sizes keep a query inside Linear's complexity limit.
_ISSUE_PAGE = 25
_NESTED_PAGE = 20
_FINISH_PAGE = 50
_ISSUE_FIELDS = f"""fragment IssueFields on Issue {{
  id identifier description
  team {{ id }}
  state {{ {_STATE_FIELDS} }}
  labels(first: {_NESTED_PAGE}) {{ nodes {{ name }} {_PAGE_INFO} }}
  children(first: {_NESTED_PAGE}) {{ nodes {{ identifier }} {_PAGE_INFO} }}
  inverseRelations(first: {_NESTED_PAGE}) {{ nodes {{ type issue {{ identifier }} }} {_PAGE_INFO} }}
}}"""
_NESTED_SELECTION = {"labels": "name", "children": "identifier", "inverseRelations": "type issue { identifier }"}


class LinearClient:
    """Linear's GraphQL API as the Action uses it. The token comes from the client credentials grant,
    once per client and again once after a 401. Error text and repr never carry the secret or a token,
    because job output is public in public repositories."""

    SCOPES = "read,issues:create"
    API_URL = "https://api.linear.app/graphql"
    TOKEN_URL = "https://api.linear.app/oauth/token"
    REVOKE_URL = "https://api.linear.app/oauth/revoke"
    TIMEOUT = 30

    def __init__(self, client_id: str, client_secret: str, opener=urllib.request.urlopen):
        self._client_id = client_id
        self._client_secret = client_secret
        self._opener = opener
        self._token: str | None = None

    def __repr__(self) -> str:
        return "LinearClient()"

    # -- transport ----------------------------------------------------------

    def _scrub(self, text: object) -> str:
        text = str(text)
        for secret in (self._client_secret, self._token):
            if secret:
                text = text.replace(secret, "[redacted]")
        return text

    def _post(self, url: str, body: bytes, headers: dict[str, str]) -> bytes:
        """POST and return the reply body. An HTTP error status is raised as urllib.error.HTTPError
        carrying its body already read as `body`; transport failures are OSError or HTTPException."""
        request = urllib.request.Request(url, data=body, headers=headers, method="POST")
        try:
            with self._opener(request, timeout=self.TIMEOUT) as response:
                raw = response.read()
        except urllib.error.HTTPError as error:
            try:
                error.body = error.read()
            except Exception:
                error.body = b""
            finally:
                error.close()
            raise
        return raw

    def _request_token(self) -> None:
        self._token = None
        form = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": self._client_id,
                                       "client_secret": self._client_secret, "scope": self.SCOPES}).encode()
        try:
            reply = _json_or_none(self._post(self.TOKEN_URL, form, {"Content-Type": "application/x-www-form-urlencoded"}))
        except urllib.error.HTTPError as error:
            raise LinearAuthError(f"Linear refused the token request (HTTP {error.code})") from None
        except (OSError, http.client.HTTPException) as error:
            raise LinearAuthError(f"the token request to Linear failed: {type(error).__name__}") from None
        token = reply.get("access_token") if isinstance(reply, dict) else None
        if not isinstance(token, str) or not token:
            raise LinearAuthError("Linear's token reply carried no access token")
        self._token = token

    def _graphql_reply(self, body: bytes) -> object:
        if self._token is None:
            self._request_token()
        headers = {"Content-Type": "application/json", "Authorization": f"Bearer {self._token}"}
        try:
            raw = self._post(self.API_URL, body, headers)
        except urllib.error.HTTPError as error:
            if error.code == 401:
                raise
            reply = _json_or_none(error.body)
            if isinstance(reply, dict) and reply.get("errors"):
                return reply  # Linear reports GraphQL errors, rate limits included, with a 4xx status
            raise LinearUnavailable(f"Linear answered HTTP {error.code}") from None
        except (OSError, http.client.HTTPException) as error:
            raise LinearUnavailable(f"Linear could not be reached: {type(error).__name__}") from None
        reply = _json_or_none(raw)
        if reply is None:
            raise LinearUnavailable("Linear sent a reply that is not JSON")
        return reply

    def graphql(self, query: str, variables: dict) -> dict:
        """Run one query or mutation and return its data. Raises LinearUnavailable for every failure,
        and LinearAuthError when a fresh token is still refused."""
        body = json.dumps({"query": query, "variables": variables}).encode()
        try:
            reply = self._graphql_reply(body)
        except urllib.error.HTTPError:  # a 401
            self._request_token()
            try:
                reply = self._graphql_reply(body)
            except urllib.error.HTTPError as error:
                if error.code == 401:
                    raise LinearAuthError("Linear refused a fresh token (HTTP 401)") from None
                raise LinearUnavailable(f"Linear answered HTTP {error.code}") from None
        if not isinstance(reply, dict):
            raise LinearUnavailable("Linear sent an unexpected reply")
        errors = reply.get("errors")
        if errors:
            raise self._rejection(errors)
        result = reply.get("data")
        if not isinstance(result, dict):
            raise LinearUnavailable("Linear sent a reply with no data")
        return result

    def _rejection(self, errors: object) -> _Rejected:
        first = errors[0] if isinstance(errors, list) and errors and isinstance(errors[0], dict) else {}
        message = str(first.get("message") or "no message")
        extensions = first.get("extensions") if isinstance(first.get("extensions"), dict) else {}
        code = str(extensions.get("code") or "")
        lowered = message.lower()
        if "entity not found" in lowered or code == "ENTITY_NOT_FOUND":
            kind = "not_found"
        elif "forbidden" in lowered or code == "FORBIDDEN" or str(extensions.get("type")).lower() == "forbidden":
            kind = "forbidden"
        else:
            kind = "other"
        suffix = f" ({code})" if code else ""
        return _Rejected(f"Linear reported an error: {self._scrub(message)}{suffix}", kind)

    # -- paging -------------------------------------------------------------

    def _pages(self, query: str, variables: dict, connection) -> list[dict]:
        """Every node of one connection. query declares $after; connection(data) returns the
        connection dict, or None when the parent is missing."""
        nodes: list[dict] = []
        after = None
        while True:
            found = connection(self.graphql(query, {**variables, "after": after}))
            if found is None:
                raise LinearUnavailable("Linear returned no such record to list")
            nodes.extend(found["nodes"])
            info = found["pageInfo"]
            if not info["hasNextPage"]:
                return nodes
            after = info.get("endCursor")
            if not after:
                raise LinearUnavailable("Linear reported another page without a cursor")

    def _finish(self, node: dict) -> dict:
        """Complete an issue node's nested connections that report another page."""
        for field, selection in _NESTED_SELECTION.items():
            found = node[field]
            nodes = list(found["nodes"])
            info = found["pageInfo"]
            query = (f"query($id: String!, $after: String) {{ issue(id: $id) {{ {field}(first: {_FINISH_PAGE}, "
                     f"after: $after) {{ nodes {{ {selection} }} {_PAGE_INFO} }} }} }}")
            while info["hasNextPage"]:
                if not info.get("endCursor"):
                    raise LinearUnavailable("Linear reported another page without a cursor")
                issue = self.graphql(query, {"id": node["id"], "after": info["endCursor"]}).get("issue")
                if issue is None:
                    raise LinearUnavailable("Linear returned no such issue to list")
                nodes.extend(issue[field]["nodes"])
                info = issue[field]["pageInfo"]
            node = {**node, field: {"nodes": nodes, "pageInfo": info}}
        return node

    @staticmethod
    def _issue(node: dict) -> Issue:
        return Issue(
            id=node["id"], identifier=node["identifier"], team_id=node["team"]["id"],
            state=_state(node["state"]), labels=frozenset(n["name"] for n in node["labels"]["nodes"]),
            description=node.get("description") or "",
            children=tuple(n["identifier"] for n in node["children"]["nodes"]),
            blockers=tuple(n["issue"]["identifier"] for n in node["inverseRelations"]["nodes"]
                           if n["type"] == "blocks" and n.get("issue")))

    def _issues(self, nodes: Sequence[dict]) -> list[Issue]:
        return [self._issue(self._finish(node)) for node in nodes]

    # -- reads --------------------------------------------------------------

    @_reply_shape
    def can_read_team(self, team_id: str) -> bool:
        try:
            return self.graphql("query($id: String!) { team(id: $id) { id } }", {"id": team_id}).get("team") is not None
        except _Rejected as error:
            if error.kind in ("not_found", "forbidden"):
                return False
            raise

    @_reply_shape
    def team_states(self, team_id: str) -> list[State]:
        query = (f"query($id: String!, $after: String) {{ team(id: $id) {{ states(first: 100, after: $after) "
                 f"{{ nodes {{ {_STATE_FIELDS} }} {_PAGE_INFO} }} }} }}")
        nodes = self._pages(query, {"id": team_id}, lambda d: d["team"]["states"] if d.get("team") else None)
        return [_state(node) for node in nodes]

    @_reply_shape
    def issue(self, identifier: str) -> Issue | None:
        query = f"query($id: String!) {{ issue(id: $id) {{ ...IssueFields }} }}\n{_ISSUE_FIELDS}"
        try:
            node = self.graphql(query, {"id": identifier}).get("issue")
        except _Rejected as error:
            if error.kind == "not_found":
                return None
            raise
        return None if node is None else self._issues([node])[0]

    @_reply_shape
    def issues_in_states(self, team_id: str, state_ids: Sequence[str]) -> list[Issue]:
        if not state_ids:
            return []
        query = ("query($team: ID!, $states: [ID!], $after: String) { issues(first: %d, after: $after, filter: "
                 "{ team: { id: { eq: $team } }, state: { id: { in: $states } } }) { nodes { ...IssueFields } %s } }\n%s"
                 % (_ISSUE_PAGE, _PAGE_INFO, _ISSUE_FIELDS))
        nodes = self._pages(query, {"team": team_id, "states": list(state_ids)}, lambda d: d["issues"])
        return self._issues(nodes)

    @_reply_shape
    def issues_with_attachment(self, url: str) -> list[Issue]:
        query = ("query($url: String!, $after: String) { attachmentsForURL(url: $url, first: %d, after: $after) "
                 "{ nodes { issue { ...IssueFields } } %s } }\n%s" % (_ISSUE_PAGE, _PAGE_INFO, _ISSUE_FIELDS))
        nodes = self._pages(query, {"url": url}, lambda d: d["attachmentsForURL"])
        unique = {}
        for node in nodes:
            if node.get("issue"):
                unique.setdefault(node["issue"]["id"], node["issue"])
        return self._issues(list(unique.values()))

    @_reply_shape
    def project_issues(self, project_id: str) -> list[Issue]:
        """Every issue of a project. Raises ProjectNotFound when Linear has no such project: a
        not-found error, a null project, or one in the trash, where Linear keeps a deleted project
        for 30 days and may still return it."""
        query = ("query($id: String!, $after: String) { project(id: $id) { trashed issues(first: %d, after: $after) "
                 "{ nodes { ...IssueFields } %s } } }\n%s" % (_ISSUE_PAGE, _PAGE_INFO, _ISSUE_FIELDS))
        missing = "Linear returned no such project"

        def issues(reply: dict) -> dict:
            project = reply.get("project")
            if project is None or project.get("trashed"):
                raise ProjectNotFound(missing)
            return project["issues"]

        try:
            nodes = self._pages(query, {"id": project_id}, issues)
        except _Rejected as error:
            if error.kind == "not_found":
                raise ProjectNotFound(missing) from None
            raise
        return self._issues(nodes)

    @_reply_shape
    def spec_parents(self, team_id: str, repository: str) -> list[Issue]:
        """Every open issue on the team whose description contains a `Spec:` permalink prefix for
        `repository` (`owner/name`), matched without regard to case, whatever project it is in. The
        filter is a substring match, so the caller still applies is_to_spec_parent."""
        query = ("query($team: ID!, $needle: String!, $after: String) { issues(first: %d, after: $after, filter: "
                 '{ team: { id: { eq: $team } }, state: { type: { nin: ["completed", "canceled"] } }, '
                 "description: { containsIgnoreCase: $needle } }) { nodes { ...IssueFields } %s } }\n%s"
                 % (_ISSUE_PAGE, _PAGE_INFO, _ISSUE_FIELDS))
        needle = f"Spec: https://github.com/{repository}/blob/"
        nodes = self._pages(query, {"team": team_id, "needle": needle}, lambda d: d["issues"])
        return self._issues(nodes)

    @_reply_shape
    def history(self, issue_id: str) -> list[Change]:
        """The issue's status changes, oldest first; history entries that changed no status are dropped."""
        query = (f"query($id: String!, $after: String) {{ issue(id: $id) {{ history(first: {_FINISH_PAGE}, "
                 f"after: $after) {{ nodes {{ createdAt updatedAt fromState {{ {_STATE_FIELDS} }} toState {{ {_STATE_FIELDS} }} }} "
                 f"{_PAGE_INFO} }} }} }}")
        nodes = self._pages(query, {"id": issue_id}, lambda d: d["issue"]["history"] if d.get("issue") else None)
        changes = []
        for node in nodes:
            if not node.get("toState"):
                continue
            began = _read_time(node.get("createdAt"))
            if began is None:
                raise LinearUnavailable("Linear sent a history entry with no usable time")
            # A merged entry (see Change) is dated by its last change, so a move back made after the
            # merge is not read as before it.
            ended = _read_time(node.get("updatedAt")) if node.get("updatedAt") is not None else began
            if ended is None:
                raise LinearUnavailable("Linear sent a history entry with no usable time")
            changes.append(Change(max(began, ended), _state(node["fromState"]) if node.get("fromState") else None,
                                  _state(node["toState"]), began if ended > began else None))
        return sorted(changes, key=lambda change: change.at)

    @_reply_shape
    def attachments(self, issue_id: str) -> list[dict]:
        query = (f"query($id: String!, $after: String) {{ issue(id: $id) {{ attachments(first: {_FINISH_PAGE}, "
                 f"after: $after) {{ nodes {{ url title subtitle metadata }} {_PAGE_INFO} }} }} }}")
        return self._pages(query, {"id": issue_id}, lambda d: d["issue"]["attachments"] if d.get("issue") else None)

    # -- writes -------------------------------------------------------------

    def _write(self, query: str, variables: dict, field: str) -> None:
        result = self.graphql(query, variables).get(field)
        if not isinstance(result, dict) or result.get("success") is not True:
            raise LinearUnavailable(f"Linear did not apply {field}")

    @_reply_shape
    def set_state(self, issue_id: str, state_id: str) -> State:
        """Set the status, then return the status Linear reports back."""
        self._write("mutation($id: String!, $state: String!) { issueUpdate(id: $id, input: { stateId: $state }) "
                    "{ success } }", {"id": issue_id, "state": state_id}, "issueUpdate")
        issue = self.graphql(f"query($id: String!) {{ issue(id: $id) {{ state {{ {_STATE_FIELDS} }} }} }}",
                             {"id": issue_id}).get("issue")
        if issue is None:
            raise LinearUnavailable("Linear returned no such issue to read back")
        return _state(issue["state"])

    @_reply_shape
    def set_description(self, issue_id: str, text: str) -> str:
        """Set the description, then return the description Linear reports back."""
        self._write("mutation($id: String!, $description: String!) { issueUpdate(id: $id, "
                    "input: { description: $description }) { success } }",
                    {"id": issue_id, "description": text}, "issueUpdate")
        issue = self.graphql("query($id: String!) { issue(id: $id) { description } }", {"id": issue_id}).get("issue")
        if issue is None:
            raise LinearUnavailable("Linear returned no such issue to read back")
        return issue.get("description") or ""

    @_reply_shape
    def upsert_attachment(self, issue_id: str, payload: dict) -> None:
        """Create the attachment; Linear updates the one with the same URL on the issue."""
        self._write("mutation($input: AttachmentCreateInput!) { attachmentCreate(input: $input) { success } }",
                    {"input": {"issueId": issue_id, **payload}}, "attachmentCreate")

    def revoke(self) -> bool:
        """Revoke this client's token. Never raises; False when there was no token or Linear refused."""
        token = self._token
        if not token:
            return False
        try:
            self._post(self.REVOKE_URL, urllib.parse.urlencode({"token": token}).encode(),
                       {"Content-Type": "application/x-www-form-urlencoded", "Authorization": f"Bearer {token}"})
        except Exception:
            return False
        self._token = None
        return True


def _state(node: Mapping) -> State:
    return State(node["id"], node["name"], node["type"])


def _json_or_none(raw: bytes) -> object:
    try:
        return json.loads(raw)
    except ValueError:
        return None


# ---------------------------------------------------------------------------
# GitHub: the REST client, read-only (spec section 5)
# ---------------------------------------------------------------------------

class GitHubUnavailable(Exception):
    """GitHub could not be read: network, timeout, 5xx, rate limit, any other 4xx, or an unreadable reply."""


_NEXT_LINK = re.compile(r'<([^>]*)>\s*;[^,]*\brel="?next"?')


def _github_time(value: object) -> datetime | None:
    """A GitHub timestamp ("2026-10-30T11:00:00Z") as an aware UTC datetime; None when absent."""
    if value is None:
        return None
    return datetime.fromisoformat(str(value).replace("Z", "+00:00")).astimezone(timezone.utc)


class GitHubClient:
    """The repository's GitHub REST API as the Action reads it. The token needs read access only.
    Every failure is a GitHubUnavailable whose text names only the HTTP status or exception type,
    never the token or a reply body, because job output is public in public repositories."""

    TIMEOUT = 30
    PER_PAGE = 100

    def __init__(self, repository: str, token: str, opener=urllib.request.urlopen,
                 api: str = "https://api.github.com"):
        self._repository = repository
        self._token = token
        self._opener = opener
        self._api = api.rstrip("/")

    def __repr__(self) -> str:
        return f"GitHubClient({self._repository!r})"

    # -- transport ----------------------------------------------------------

    def _url(self, path: str, **query: object) -> str:
        query = urllib.parse.urlencode({**query, "per_page": self.PER_PAGE}, quote_via=urllib.parse.quote)
        return f"{self._api}/repos/{self._repository}{path}?{query}"

    def _get(self, url: str) -> tuple[object, str | None]:
        """GET one URL: the decoded JSON and the `next` page's URL, if any."""
        request = urllib.request.Request(url, method="GET", headers={
            "Authorization": f"Bearer {self._token}",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2022-11-28",
        })
        try:
            with self._opener(request, timeout=self.TIMEOUT) as response:
                raw = response.read()
                link = response.headers.get("Link") if getattr(response, "headers", None) is not None else None
        except urllib.error.HTTPError as error:
            limited = error.code == 429 or (error.code == 403 and error.headers is not None
                                            and error.headers.get("x-ratelimit-remaining") == "0")
            error.close()
            if limited:
                raise GitHubUnavailable(f"GitHub rate limit reached (HTTP {error.code})") from None
            raise GitHubUnavailable(f"GitHub refused a request (HTTP {error.code})") from None
        except (OSError, http.client.HTTPException) as error:
            raise GitHubUnavailable(f"the request to GitHub failed: {type(error).__name__}") from None
        try:
            body = json.loads(raw)
        except ValueError:
            raise GitHubUnavailable("GitHub's reply was not JSON") from None
        match = _NEXT_LINK.search(link or "")
        following = match[1] if match else None
        if following is not None and not following.startswith(self._api + "/"):
            raise GitHubUnavailable("GitHub's next page is not on the API host")
        return body, following

    def _pages(self, url: str, key: str | None = None):
        """Yield each page's items, following `rel="next"` lazily; `key` names the list inside an object."""
        following: str | None = url
        while following is not None:
            body, following = self._get(following)
            items = body.get(key) if key and isinstance(body, dict) else body
            if not isinstance(items, list):
                raise GitHubUnavailable("GitHub's reply had an unexpected shape")
            yield items

    def _list(self, path: str, key: str | None = None, **query: object) -> list[dict]:
        return [item for page in self._pages(self._url(path, **query), key) for item in page]

    def _object(self, path: str) -> dict:
        body, _ = self._get(f"{self._api}/repos/{self._repository}{path}")
        if not isinstance(body, dict):
            raise GitHubUnavailable("GitHub's reply had an unexpected shape")
        return body

    # -- pull requests ------------------------------------------------------

    @staticmethod
    def _to_pr(item: Mapping) -> PR:
        try:
            merged_at = _github_time(item.get("merged_at"))
            state = "merged" if merged_at else ("closed" if item["state"] == "closed" else "open")
            return PR(number=int(item["number"]), title=item.get("title") or "", body=item.get("body") or "",
                      head_ref=item["head"]["ref"], base_ref=item["base"]["ref"], state=state,
                      created_at=_github_time(item["created_at"]), merged_at=merged_at,
                      merge_commit_sha=item.get("merge_commit_sha"), head_sha=item["head"]["sha"])
        except (KeyError, TypeError, ValueError, AttributeError):
            raise GitHubUnavailable("a pull request in GitHub's reply was unreadable") from None

    def merged_prs(self, since: datetime) -> list[PR]:
        """Merged PRs from closed PRs newest-updated first. Stops at the first PR updated before
        `since`; keeps every merged PR seen up to then, including one merged before `since`."""
        merged = []
        for page in self._pages(self._url("/pulls", state="closed", sort="updated", direction="desc")):
            for item in page:
                try:
                    updated = _github_time(item["updated_at"])
                except (KeyError, TypeError, ValueError):
                    raise GitHubUnavailable("a pull request in GitHub's reply was unreadable") from None
                if updated < since:
                    return merged
                if item.get("merged_at"):
                    merged.append(self._to_pr(item))
        return merged

    def open_prs(self) -> list[PR]:
        return [self._to_pr(item) for item in self._list("/pulls", state="open")]

    def pr(self, number: int) -> PR:
        return self._to_pr(self._object(f"/pulls/{int(number)}"))

    def default_branch(self) -> str:
        branch = self._object("").get("default_branch")
        if not isinstance(branch, str) or not branch:
            raise GitHubUnavailable("GitHub's repository reply named no default branch")
        return branch

    # -- release evidence ---------------------------------------------------

    def releases(self) -> list[dict]:
        return self._list("/releases")

    def deployments(self, environment: str) -> list[dict]:
        return self._list("/deployments", environment=environment)

    def deployment_statuses(self, deployment_id: int) -> list[dict]:
        return self._list(f"/deployments/{int(deployment_id)}/statuses")

    def run(self, run_id: int) -> dict:
        return self._object(f"/actions/runs/{int(run_id)}")

    def workflow_runs(self, name: str, head_sha: str) -> list[dict]:
        """Runs for `head_sha` of the workflow whose display name is `name`."""
        runs = self._list("/actions/runs", key="workflow_runs", head_sha=head_sha)
        return [run for run in runs if _reply_object(run).get("name") == name]


# ---------------------------------------------------------------------------
# Run: one full sweep of the issues in scope, then the writes (spec section 5)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Applied:
    """A status the run wrote, or in a dry run would write. pr is the issue's latest-merged evidence PR
    (a followed parent with no PR of its own cites its sub-issues' latest), None for Ready for Dev.
    cause says why Linear missed the merge, when the Action set the entry status Linear should have."""

    identifier: str
    from_status: str
    to_status: str
    pr: int | None
    cause: str | None


@dataclass
class RunResult:
    """What one run did. Any failure fails the run; reports are informational."""

    changes: list[Applied]
    reports: list[str]
    failures: list[str]


CAUSE_NO_ATTACHMENT = "no PR attachment in Linear"
CAUSE_MERGE_RULE = "Linear did not apply its merge rule"

# The hold cutoff when no merge time is known (a followed parent whose sub-issues' PRs are all outside
# the listing): every status change in the history counts, so a person's backward move still holds.
_EARLIEST = datetime.min.replace(tzinfo=timezone.utc)

# The failure that stops a run, by the exception that stopped it. The first matching kind wins, so
# ProjectNotFound comes before LinearUnavailable, which it extends. Only the home project's listing
# lets one through: a folder project Linear does not return is a failure line, and the run goes on.
_STOPPED = ((LinearAuthError, "Linear token unavailable"), (ProjectNotFound, "home project not found"),
            (LinearUnavailable, "Linear unavailable"), (GitHubUnavailable, "GitHub unavailable"),
            (GitHistoryError, "git history unavailable"))


class _HistoryUnreadable(Exception):
    """An issue's Linear history could not be read; its failure line is already recorded."""


@dataclass
class _Plan:
    """One issue's evaluation, carried from the decision to the writes."""

    issue: Issue
    evidence: Evidence  # after the spanning override and the parent cap
    own_prs: tuple[PR, ...]  # this repository's evidence PRs for the issue itself
    attached: frozenset[int]  # this repository's PR numbers among Linear's PR attachments on the issue
    pr: int | None
    record: dict | None  # this repository's path record, when the issue spans repositories
    notes: tuple[str, ...]  # spanning and parent reports
    decision: Decision


def _latest_pr(prs: Sequence[PR]) -> int | None:
    merged = [pr for pr in prs if pr.merged_at is not None]
    return max(merged, key=lambda pr: (pr.merged_at, pr.number)).number if merged else None


def _is_closed(issue: Issue) -> bool:
    return issue.state.type in ("completed", "canceled")


def _by_identifier(issue: Issue) -> tuple[str, int, str]:
    return _identifier_order(issue.identifier)


def _ready_ticked(description: str) -> bool:
    located = _ready_line(description.splitlines(keepends=True))
    return located is not None and located[1].group(2) != " "


class _Sweep:
    """One run's reads, decisions, and writes. `run` calls its steps in spec section 5's order."""

    def __init__(self, contract: Contract, linear: LinearClient, github: GitHubClient, git: Git,
                 repository: str, now: datetime, dry_run: bool):
        self.contract = contract
        self.linear = linear
        self.github = github
        self.git = git
        self.repository = repository
        self.now = now
        self.dry_run = dry_run
        self.changes: list[Applied] = []
        self.failures: list[str] = []
        self.plans: list[_Plan] = []
        self._reports: dict[str, list[str]] = {}  # from the writes, by issue
        self._failed: set[str] = set()
        self._project: set[str] = set()  # the issues of this repository's projects, home and folder
        self._shared: set[str] = set()  # those listed from a project marked shared with other repositories
        self._recorded: set[str] = set()  # the issues carrying this repository's path record
        self._known: dict[str, Issue | None] = {}
        self._histories: dict[str, list[Change]] = {}
        self._approved: set[str] = set()  # approved parents (`_approved_parent`) decided this run
        self._ties: dict[str, bool] = {}  # `_tied`, by parent
        self._reaches: dict[int, Reach] = {}
        self._fetched: dict[int, PR] = {}
        self._planned: dict[str, State] = {}  # a dry run's status targets, which Ready for Dev reads

    # -- outcome ------------------------------------------------------------

    def fail(self, line: str, identifier: str | None = None) -> None:
        self.failures.append(line)
        if identifier is not None:
            self._failed.add(identifier)

    def report(self, identifier: str, line: str) -> None:
        self._reports.setdefault(identifier, []).append(line)

    def stop(self, error: Exception) -> None:
        self.failures.append("run stopped: " + next(text for kind, text in _STOPPED if isinstance(error, kind)))

    def result(self) -> RunResult:
        """Reports by issue, in identifier order: its decision's, then its spanning and parent reports,
        then any from its writes. The same line twice for one issue (the issue read at two moments of
        a run, for example) is kept once."""
        by_issue: dict[str, list[str]] = {}
        for plan in self.plans:
            by_issue.setdefault(plan.issue.identifier, []).extend([*plan.decision.reports, *plan.notes])
        for identifier, lines in self._reports.items():
            by_issue.setdefault(identifier, []).extend(lines)
        reports = [line for identifier in sorted(by_issue, key=_identifier_order)
                   for line in dict.fromkeys(by_issue[identifier])]
        return RunResult(self.changes, reports, self.failures)

    # -- collection ---------------------------------------------------------

    def collect(self, lookback_days: int) -> tuple[list[Issue], list[Issue]]:
        """The issues whose status the run decides, and the release-scope issues awaiting Ready for Dev,
        each in identifier order (spec section 5, "Collects the issues in scope").

        Reads, in order: the team's statuses; the issues at a non-final path status and their histories,
        which extend the lookback; this repository's PR listings, before the fetch, so a PR merged after
        the listing is absent from this run rather than missing locally; the fetch; the issues carrying
        this repository's path record; the home project's issues; the tracked folder files, and each
        folder project's issues (`_list_projects`); the open issues on the team whose description holds
        this repository's `Spec:` permalink prefix, so a to-spec parent is in scope whatever its
        project; then each issue a listed merged PR links that is not read yet.
        """
        team = self.contract.team_id
        states = self.linear.team_states(team)
        self.order = Order(self.contract, states)
        self._states = {state.name: state for state in states}
        non_final = [self.order.step_state(index).id for index in range(len(self.contract.steps) - 1)]
        at_path = [i for i in self.linear.issues_in_states(team, non_final) if self._open_on_team(i)]
        self._list_prs(self._lookback(at_path, lookback_days))
        self.git.fetch([step.branch for step in self.contract.branch_steps])
        recorded = self.linear.issues_with_attachment(record_url(self.repository))
        self._recorded = {issue.identifier for issue in recorded}
        project = self._list_projects()
        permalinked = self.linear.spec_parents(team, self.repository)
        for issue in [*at_path, *recorded, *project, *permalinked]:
            self._known.setdefault(issue.identifier, issue)

        parents = [i for i in [*permalinked, *project] if is_to_spec_parent(i, self.repository)]
        scope = {i.identifier: i for i in [*at_path, *recorded, *parents]}
        for identifier in sorted(set(self._merged_by_id) - set(scope), key=_identifier_order):
            try:
                if (issue := self._lookup(identifier)) is not None:
                    scope[identifier] = issue
            except LinearUnavailable:
                self.fail(f"Linear unavailable: {identifier}", identifier)
        for issue in project:
            self._report_foreign_spec(issue)
        statuses = [i for i in scope.values() if self._open_on_team(i) and i.identifier not in self._failed
                    and self.contract.scope_label not in i.labels]
        ready = [i for i in project if self._awaiting_ready(i)]
        return sorted(statuses, key=_by_identifier), sorted(ready, key=_by_identifier)

    def _list_projects(self) -> list[Issue]:
        """The issues of every project this repository creates in: the home project, then each folder
        project a tracked `linear-project.md` names, in path order, each project listed once. Sets
        `_project` (those issues) and `_shared` (the ones listed from a project marked shared: the home
        project by the contract's line, any project by a folder file for it that says yes).

        A home project Linear does not return stops the run (ProjectNotFound, which `stop` names), as
        do an outage on any listing and a failed read of the tracked files: without that list the run
        does not know its projects. A folder file the run cannot use, and a folder project Linear does
        not return, are each a failure line naming the file, and the run goes on; a missing project is
        asked for once and named for each file."""
        home = self.contract.project_id
        listings = {home: self.linear.project_issues(home)}
        files = {path: self.git.read(path) for path in self.git.tracked(FOLDER_PATHSPEC)}
        folders, unusable = folder_projects(files)
        for line in unusable:
            self.fail(line)
        missing: set[str] = set()
        for folder in folders:
            if folder.project_id not in listings and folder.project_id not in missing:
                try:
                    listings[folder.project_id] = self.linear.project_issues(folder.project_id)
                except ProjectNotFound:
                    missing.add(folder.project_id)
            if folder.project_id in missing:
                self.fail(f"folder project not found: {folder.path}")
        shared = {folder.project_id for folder in folders if folder.shared}
        if self.contract.project_shared:
            shared.add(home)
        project = {issue.identifier: issue for listing in listings.values() for issue in listing}
        self._project = set(project)
        self._shared = {issue.identifier for key, listing in listings.items() if key in shared for issue in listing}
        return list(project.values())

    def _member(self, issue: Issue) -> bool:
        """Whether the issue is this repository's to follow as a parent: listed from one of its
        projects, or its to-spec parent, which the `Spec:` permalink identifies whatever its project."""
        return issue.identifier in self._project or is_to_spec_parent(issue, self.repository)

    def _report_foreign_spec(self, issue: Issue) -> None:
        """Report a to-spec-shaped parent whose `Spec:` permalink names another repository, before the
        entry step, once its implementation-scope sub-issues have all merged or been canceled and at
        least one merged: the run would have moved it as this repository's to-spec parent. A person
        checks whether it belongs to that repository or this one was renamed or transferred. Only
        sub-issues are read when the run has not read them yet, and one gone from Linear is skipped. A
        release-scope parent, one the spec's repository works (an open or merged PR linked from there,
        unless a sub-issue merged by a PR here, which a rename leaves under the old name), or
        one whose Linear status already reads merged (a path status, a status merged in another
        repository, or a completed one), is not reported. A sub-issue counts as merged by its Linear
        status or by a merged PR here into a path branch. The line names the issue only, since job
        summaries can be public. A Linear read that fails leaves the parent unreported; this
        informational line never fails the run.

        In a project marked shared with other repositories (`_shared`), another repository's parent
        is expected, so the line is printed only when a sub-issue merged by a PR here: the rename or
        transfer the line exists for. The limit: a sub-issue whose PR here merged before the listing's
        start does not count, and nothing says so."""
        if (spec_repository(issue) is None or is_to_spec_parent(issue, self.repository) or not issue.children
                or self.contract.scope_label in issue.labels or not self._open_on_team(issue)
                or linear_merge_state(issue.state, self.contract) == "merged"):
            return
        path_branches = {step.branch for step in self.contract.branch_steps}
        merged, merged_here = False, False
        for child_id in issue.children:
            try:
                child = self._lookup(child_id)
            except LinearUnavailable:
                return
            if child is None:
                continue
            if self.contract.scope_label in child.labels or child.state.type == "canceled":
                continue
            here = any(pr.base_ref in path_branches for pr in self._merged_by_id.get(child_id, ()))
            if linear_merge_state(child.state, self.contract) != "merged" and not here:
                return
            merged, merged_here = True, merged_here or here
        if not merged or (not merged_here and issue.identifier in self._shared):
            return
        if not merged_here:
            owner = spec_repository(issue).casefold()
            try:
                linked = linked_prs(self.linear.attachments(issue.id))
            except LinearUnavailable:
                return
            if any(pr.repository.casefold() == owner and pr.state in ("open", "merged") for pr in linked):
                return
        self.report(issue.identifier, f"spec in another repository: {issue.identifier}")

    def _open_on_team(self, issue: Issue) -> bool:
        return issue.team_id == self.contract.team_id and not _is_closed(issue)

    def _awaiting_ready(self, issue: Issue) -> bool:
        """A release-scope issue on the team, open, and not yet at a mapped stage."""
        return (self._open_on_team(issue) and self.contract.scope_label in issue.labels
                and issue.state.name not in self.contract.stage_statuses)

    def _lookback(self, at_path: Sequence[Issue], lookback_days: int) -> datetime:
        """The listing's start: one lookback window before now, or before the moment the oldest issue
        at a non-final path status first entered a path status (from its history), whichever is earlier.

        The window comes before the entry, not at it, because the listing stops at PRs last updated
        before its start, and an evidence PR merges (and is last updated) before its issue enters a path
        status: hours later through a session or the Action, longer when a person sets it.
        """
        start = self.now
        path = {step.status for step in self.contract.steps}
        for issue in at_path:
            try:
                history = self._history(issue)
            except _HistoryUnreadable:
                continue
            start = min([start, *(change.first_at or change.at for change in history
                                  if change.to_state.name in path)])
        return start - timedelta(days=lookback_days)

    def _list_prs(self, since: datetime) -> None:
        """List this repository's merged and open PRs once, and index them by base and by the issues
        they link with full automation (evidence) or name at all (mentions)."""
        merged = self.github.merged_prs(since)
        opened = self.github.open_prs()
        key = self.contract.team_key
        self._listed_prs = {pr.number: pr for pr in [*merged, *opened]}
        self._listed = set(self._listed_prs)
        self._by_base: dict[str, list[PR]] = {}
        self._merged_by_id: dict[str, list[PR]] = {}
        self._open_by_id: dict[str, list[PR]] = {}
        self._mentioned: set[str] = set()
        for pr in merged:
            self._by_base.setdefault(pr.base_ref, []).append(pr)
        for prs, by_id in ((merged, self._merged_by_id), (opened, self._open_by_id)):
            for pr in prs:
                for identifier in evidence_ids(pr, key):
                    by_id.setdefault(identifier, []).append(pr)
                self._mentioned |= mentioned_ids(pr, key)

    def _history(self, issue: Issue) -> list[Change]:
        if issue.identifier not in self._histories:
            try:
                self._histories[issue.identifier] = self.linear.history(issue.id)
            except LinearUnavailable:
                self.fail(f"path history unreadable: {issue.identifier}", issue.identifier)
                raise _HistoryUnreadable from None
        return self._histories[issue.identifier]

    def _lookup(self, identifier: str) -> Issue | None:
        if identifier not in self._known:
            self._known[identifier] = self.linear.issue(identifier)
        return self._known[identifier]

    # -- decisions ----------------------------------------------------------

    def evaluate(self, issues: Sequence[Issue]) -> None:
        for issue in issues:
            if (plan := self._plan(issue)) is not None:
                self.plans.append(plan)

    def _plan(self, issue: Issue) -> _Plan | None:
        """Decide one issue: this repository's evidence, its path record and the spanning override when
        the issue spans repositories, the parent cap, the rule, and the cause. An issue whose
        history, evidence, or Linear data cannot be read becomes a failure line instead."""
        identifier = issue.identifier
        try:
            history = self._history(issue)
            attachments = self.linear.attachments(issue.id)
            linked = linked_prs(attachments)
            own = self._evidence(identifier, self._attached_prs(identifier, linked))
            records = decode_records(attachments)
            attached = frozenset(pr.number for pr in linked if pr.repository == self.repository)
            evidence, notes, record, held = own, (), None, False
            if self._spans(linked, records) and self._involved(identifier, attached, records):
                mine = self._own_record(own)
                kept = self._keeps_part(mine, records)
                record = None if kept else encode_record(mine)
                status, note = spanning_target(identifier, mine, records, linked)
                held = self._held(kept or not mine.no_part, status, note, linked, records)
                evidence = self._spanning_evidence(issue, evidence, status, linked)
                notes = (note,) if note else ()
            evidence, pr, parent_notes = self._capped(issue, evidence, own, held, linked, records)
            in_project = self._member(issue)
            if (in_project and not own.prs and not own.open_prs
                    and self._follows_sub_issues(issue, own, linked, records)):
                self._approved.add(identifier)
                history = self._decision_history(issue)
            if in_project and self._approved_parent(issue, own, linked, records):
                if spec_repository(issue) is not None and not is_to_spec_parent(issue, self.repository):
                    parent_notes = (*parent_notes, f"spec in another repository: {identifier}")
            elif (in_project and issue.children and not own.prs and not own.open_prs
                    and self.order.step_index(issue.state) is not None
                    and not is_to_spec_parent(issue, self.repository)
                    and (number := self._own_attached_pr(issue, linked)) is not None):
                parent_notes = (*parent_notes, f"parent not followed: {identifier} (PR #{number})")
            decision = self._decide(issue, evidence, history, own.prs, attached)
            return _Plan(issue, evidence, own.prs, attached, pr, record, (*notes, *parent_notes), decision)
        except _HistoryUnreadable:
            pass
        except GitHistoryError:
            self.fail(f"path evidence unavailable: {identifier} (git history unavailable)", identifier)
        except GitHubUnavailable:
            self.fail(f"path evidence unavailable: {identifier} (GitHub unavailable)", identifier)
        except LinearUnavailable:
            self.fail(f"Linear unavailable: {identifier}", identifier)
        return None

    def _evidence(self, identifier: str, extra: Sequence[PR] = ()) -> Evidence:
        """This repository's evidence for an issue: the listed PRs that link it with full automation,
        plus `extra` (PRs found through Linear's attachments), each merged one followed along the path."""
        merged = [pr for pr in [*self._merged_by_id.get(identifier, ()), *extra] if pr.state == "merged"]
        opened = [*self._open_by_id.get(identifier, ()), *(pr for pr in extra if pr.state == "open")]
        return aggregate(merged, {pr.number: self._reach(pr) for pr in merged}, opened)

    def _attached_prs(self, identifier: str, linked: Sequence[LinkedPR]) -> list[PR]:
        """This repository's PRs that Linear attaches to the issue but the listings miss (merged before
        the lookback, or opened after the listing), read one by one: those that link the issue with
        full automation and are merged or open."""
        found = []
        for number in sorted({pr.number for pr in linked if pr.repository == self.repository} - self._listed):
            if number not in self._fetched:
                self._fetched[number] = self.github.pr(number)
            pr = self._fetched[number]
            if pr.state in ("merged", "open") and identifier in evidence_ids(pr, self.contract.team_key):
                found.append(pr)
        return found

    def _reach(self, pr: PR) -> Reach:
        """The step a merged PR's change reached: its carrier chain along the branch steps, raised to the
        release row when the release record holds the carrier at the last branch step."""
        if pr.number not in self._reaches:
            branch_steps = self.contract.branch_steps
            reach = chain_reach(pr, branch_steps, self._by_base, self.git)
            last = len(branch_steps) - 1
            if (self.contract.release is not None and reach.index == last
                    and release_reached(reach.carrier, self.contract.release, self.git, self.github)):
                reach = Reach(last + 1, reach.carrier)
            self._reaches[pr.number] = reach
        return self._reaches[pr.number]

    def _spans(self, linked: Sequence[LinkedPR], records: Sequence[PathRecord]) -> bool:
        """Linear attaches a PR from another repository, or another repository's path record is on it."""
        return (any(pr.repository != self.repository for pr in linked)
                or any(record.repository != self.repository for record in records))

    def _involved(self, identifier: str, attached: frozenset[int], records: Sequence[PathRecord]) -> bool:
        """This repository takes part in the issue, so it keeps a record there: a listed PR names the
        issue, Linear attaches a PR from here, or this repository's record is already on it."""
        return (identifier in self._mentioned or bool(attached)
                or any(record.repository == self.repository for record in records))

    def _own_record(self, own: Evidence) -> PathRecord:
        """This repository's part: no part when it has no PR that closes the issue, merged or open;
        otherwise its evidenced status, None when its PRs reached no step or one is still open."""
        status = None if own.index is None else self.order.step_state(own.index).name
        no_part = not (own.prs or own.open_prs)
        return PathRecord(self.repository, status, own.index == len(self.contract.steps) - 1, no_part, self.now)

    def _keeps_part(self, mine: PathRecord, records: Sequence[PathRecord]) -> bool:
        """This run found no PR here that closes the issue, but this repository's record on it shows a
        part that reached a step: leave that record as it is rather than rewrite it as no part. Its
        merged evidence may only have left the listing, and a `no part` record would let another
        repository advance past it. A part that reached no step is recomputed: an open closing PR is
        always in the open listing, so once none is found its PR closed unmerged, which the spec
        ignores, and a stepless part left behind would hold every other repository."""
        own_records = [record for record in records if record.repository == self.repository]
        if not mine.no_part or not own_records:
            return False
        newest = max(own_records, key=lambda record: record.written_at)
        return not newest.no_part and newest.status is not None

    def _held(self, part: bool, status: str | None, note: str | None, linked: Sequence[LinkedPR],
              records: Sequence[PathRecord]) -> bool:
        """Whether the spanning rule holds the issue, which a parent's cap must not lift. It sets
        no status while this repository has a part (computed now, or a record kept), a linked PR is
        open, it reported (a missing or stale record, parts that disagree), or another repository has a
        part, whose Action moves the issue. Only a repository with no part, among repositories none of
        which has one, is not held: no PR is left to move the issue, so its sub-issues may (spec
        section 9)."""
        if status is not None:
            return False
        return (part or note is not None or any(pr.state == "open" for pr in linked)
                or any(record.repository != self.repository and not record.no_part for record in records))

    def _spanning_evidence(self, issue: Issue, evidence: Evidence, status: str | None,
                           linked: Sequence[LinkedPR]) -> Evidence:
        """The evidence under the spanning rule (spec section 3).

        With a status from spanning_target, that status's step. Held (None), the issue stays where it
        is, so nothing is written: at its current path step when this repository's evidence reaches
        it, which `decide` leaves silent; at this repository's own step when the issue is past it, so
        `path ahead of evidence` still says so; otherwise at no step.

        The hold cutoff is the latest merge among this repository's evidence PRs and every linked PR in
        any repository, so another repository's later closing merge ends a hold (spec section 4).
        """
        current = self.order.step_index(issue.state)
        if status is not None:
            index = [step.status for step in self.contract.steps].index(status)
        elif evidence.index is None or current is None:
            index = None
        else:
            index = min(current, evidence.index)
        merges = [moment for moment in (evidence.latest_merge, *(pr.merged_at for pr in linked)) if moment]
        return dataclasses.replace(evidence, index=index, latest_merge=max(merges, default=None))

    def _decision_history(self, issue: Issue) -> list[Change]:
        """The history the rule reads: an approved parent's (`_approved`) with its approval read as a
        forward change (`without_approval`), every other issue's as Linear holds it. Used for the
        first decision and again when the status changed before the write."""
        history = self._history(issue)
        return without_approval(history, self.order) if issue.identifier in self._approved else history

    def _follows_sub_issues(self, issue: Issue, own: Evidence, linked: Sequence[LinkedPR],
                            records: Sequence[PathRecord]) -> bool:
        """Whether a parent's step follows its implementation-scope sub-issues (spec section 9): a
        to-spec parent of this repository always, and an approved parent (`_approved_parent`)."""
        return is_to_spec_parent(issue, self.repository) or self._approved_parent(issue, own, linked, records)

    def _approved_parent(self, issue: Issue, own: Evidence, linked: Sequence[LinkedPR],
                         records: Sequence[PathRecord]) -> bool:
        """Any other implementation-scope parent that sits at a path status with no PR of its own: a
        person set that status after confirming the parent is complete (the end of the contract's
        Completion bullet, on parents that are not to-spec parents), so it follows its sub-issues from
        there. Never one with a PR here (one that closes it, or any other open or merged PR attached
        here that is not a sub-issue's PR, `_own_attached_pr`, which `_plan` reports), and never one
        that another repository works: an open or merged PR linked from there, `Part of` included,
        or a path record from there with a part. Another repository's to-spec parent qualifies once
        a person set the status; `_plan` reports it. Before a person sets the status it is never
        moved by its sub-issues.

        "No PR of its own" is read from what Linear shows. An issue another repository's Action moved
        onto the path with neither an attachment nor a record here looks approved, so on a team
        shared by several repositories keep the GitHub integration on (spec Deviations, 2026-11-13).

        In a project marked shared with other repositories (`_shared`), another repository's approved
        parent is expected, so one is followed only when the run sees this repository in its work
        (`_tied`). An untied one is not followed and not reported: a person sets its status, as they
        set the first one. The limit: sub-issues whose PRs here all merged before the listing's start,
        with nothing attached to the parent and no record, do not tie it, and nothing says so. A
        to-spec parent of this repository needs no tie (`_follows_sub_issues`)."""
        if not issue.children or own.prs or own.open_prs or self.order.step_index(issue.state) is None:
            return False
        if any(r.repository != self.repository and not r.no_part for r in records):
            return False
        if any(pr.repository != self.repository and pr.state in ("open", "merged") for pr in linked):
            return False
        if self._own_attached_pr(issue, linked) is not None:
            return False
        return issue.identifier not in self._shared or self._tied(issue, linked)

    def _tied(self, issue: Issue, linked: Sequence[LinkedPR]) -> bool:
        """Whether the run sees this repository in a parent's work, which a shared project asks for
        before an approved parent is followed. Any of: this repository's path record on the parent or
        on a sub-issue; a sub-issue's PR of this repository, open or merged, that Linear attaches to
        the parent (`_sub_issue_pr`); an open or merged evidence PR of this repository, in the run's
        listing, for one of its implementation-scope sub-issues. Decided once per parent, since
        `_approved_parent` is asked before and after the cap."""
        identifier = issue.identifier
        if identifier not in self._ties:
            self._ties[identifier] = (
                not self._recorded.isdisjoint((identifier, *issue.children))
                or any(pr.repository == self.repository and pr.state in ("open", "merged")
                       and self._sub_issue_pr(self._pr(pr.number), issue) for pr in linked)
                or any(self._works_sub_issue(child_id) for child_id in issue.children))
        return self._ties[identifier]

    def _works_sub_issue(self, child_id: str) -> bool:
        """A listed PR of this repository, open or merged, closes this implementation-scope sub-issue.
        The sub-issue is read only when such a PR exists; one gone from Linear does not count."""
        if child_id not in self._merged_by_id and child_id not in self._open_by_id:
            return False
        child = self._lookup(child_id)
        return child is not None and self.contract.scope_label not in child.labels

    def _own_attached_pr(self, issue: Issue, linked: Sequence[LinkedPR]) -> int | None:
        """The first open or merged PR attached here that is the parent's own work: not a sub-issue's
        PR (`_sub_issue_pr`) and not a revert, which is evidence for nothing. None when there is none."""
        for link in sorted(linked, key=lambda pr: pr.number):
            if link.repository != self.repository or link.state not in ("open", "merged"):
                continue
            pr = self._pr(link.number)
            if not is_revert(pr) and not self._sub_issue_pr(pr, issue):
                return link.number
        return None

    def _pr(self, number: int) -> PR:
        """One of this repository's PRs by number: from the listing, or read once."""
        if number not in self._fetched:
            self._fetched[number] = self._listed_prs.get(number) or self.github.pr(number)
        return self._fetched[number]

    def _sub_issue_pr(self, pr: PR, issue: Issue) -> bool:
        """A sub-issue's PR attached to its parent: it closes one of the parent's sub-issues, or names
        the parent with `Part of` (in any form a closing word takes: a link, a URL, a colon, a list).
        Any other PR attached here is the parent's own work."""
        key = self.contract.team_key
        return (bool(evidence_ids(pr, key) & set(issue.children))
                or issue.identifier in _ids_after(("part of",), pr.title, key, next_line=True)
                                         | _ids_after(("part of",), pr.body, key, next_line=True))

    def _capped(self, issue: Issue, evidence: Evidence, own: Evidence, held: bool,
                linked: Sequence[LinkedPR] = (), records: Sequence[PathRecord] = (),
                ) -> tuple[Evidence, int | None, tuple[str, ...]]:
        """A followed parent's evidence capped by its sub-issues (spec section 9, `_follows_sub_issues`),
        the PR to cite, and the reports. Not applied to a parent with no sub-issues.

        Only implementation-scope sub-issues count: a release-scope one (carrying the scope label) is
        off the path, like a sub-issue gone from Linear. A sub-issue counts at its evidenced step here
        or, with no evidence PR in the listing, at its Linear status's step: a completed one at the last
        step, and one merged in another repository on the team ("Also merged on this team") at the
        entry step. A parent with PRs of its own, or
        held by the spanning rule, keeps its evidence up to the lowest step a sub-issue that is not
        canceled reached: the cap only lowers, and is reported when it holds the parent back. A parent
        with neither takes that step and cites its sub-issues' latest merge. A parent whose sub-issues
        were all canceled is reported and not moved.
        """
        pr = _latest_pr(own.prs)
        if not (issue.children and self._member(issue)
                and self._follows_sub_issues(issue, own, linked, records)):
            return evidence, pr, ()
        indexes: dict[str, int | None] = {}
        canceled: set[str] = set()
        child_prs: list[PR] = []
        for child_id in issue.children:
            child = self._lookup(child_id)
            if child is None or self.contract.scope_label in child.labels:
                continue
            if child.state.type == "canceled":
                canceled.add(child_id)
                indexes[child_id] = None
                continue
            child_evidence = self._evidence(child_id)
            child_prs += child_evidence.prs
            if child_evidence.prs or child_evidence.open_prs:
                indexes[child_id] = child_evidence.index
                continue
            step = self.order.step_index(child.state)
            if step is None and linear_merge_state(child.state, self.contract) == "merged":
                step = 0  # merged in another repository on the team
            indexes[child_id] = step
        if not indexes:  # every sub-issue is gone from Linear or release-scope
            return evidence, pr, ()
        identifier = issue.identifier
        if set(indexes) <= canceled:
            return dataclasses.replace(evidence, index=None), pr, (f"parent sub-issues all canceled: {identifier}",)
        cap = parent_cap(indexes, canceled)
        if own.prs or own.open_prs or held:
            if evidence.index is None or (cap is not None and cap >= evidence.index):
                return evidence, pr, ()
            return dataclasses.replace(evidence, index=cap), pr, (f"parent ahead of sub-issues: {identifier}",)
        merges = [child_pr.merged_at for child_pr in child_prs]
        if evidence.latest_merge is not None:  # a spanning parent's linked merges count too
            merges.append(evidence.latest_merge)
        capped = dataclasses.replace(evidence, index=cap, latest_merge=max(merges, default=_EARLIEST))
        return capped, _latest_pr(child_prs), ()

    def _decide(self, issue: Issue, evidence: Evidence, history: Sequence[Change], own_prs: Sequence[PR],
                attached: frozenset[int]) -> Decision:
        decision = decide(issue, evidence, history, self.contract, self.order, self.now)
        return dataclasses.replace(decision, cause=self._cause(decision.target, own_prs, attached))

    def _cause(self, target: State | None, own_prs: Sequence[PR], attached: frozenset[int]) -> str | None:
        """Why Linear missed the merge, when the driver is `linear` and the Action sets the entry status
        from the issue's own evidence PRs: Linear holds no attachment for any of them, or it does and
        did not apply its merge rule."""
        if (self.contract.driver != "linear" or target is None or not own_prs
                or target.id != self.order.step_state(0).id):
            return None
        return CAUSE_MERGE_RULE if any(pr.number in attached for pr in own_prs) else CAUSE_NO_ATTACHMENT

    # -- writes -------------------------------------------------------------

    def write_records(self) -> None:
        """This repository's path record on each spanning issue, after a fresh read, whether or not its
        status changes. Not on an issue completed or canceled since."""
        for plan in self.plans:
            if plan.record is None or self.dry_run:
                continue
            identifier = plan.issue.identifier
            try:
                fresh = self.linear.issue(identifier)
                if fresh is not None and not _is_closed(fresh):
                    self.linear.upsert_attachment(fresh.id, plan.record)
            except LinearUnavailable:
                self.fail(f"Linear unavailable: {identifier}", identifier)

    def write_statuses(self) -> None:
        for plan in self.plans:
            if plan.decision.target is None:
                continue
            try:
                self._write_status(plan)
            except _HistoryUnreadable:
                pass
            except LinearUnavailable:
                self.fail(f"Linear unavailable: {plan.issue.identifier}", plan.issue.identifier)

    def _write_status(self, plan: _Plan) -> None:
        """Set one decided status after a fresh read. A status that changed since the decision is
        decided again on the fresh status and history. A read-back that differs is reported."""
        issue = plan.issue
        identifier = issue.identifier
        if self.dry_run:
            self._planned[identifier] = plan.decision.target
            self.changes.append(Applied(identifier, issue.state.name, plan.decision.target.name, plan.pr,
                                        plan.decision.cause))
            return
        fresh = self.linear.issue(identifier)
        if fresh is None:
            return
        if fresh.state.id != issue.state.id:
            self._histories.pop(identifier, None)
            plan.decision = self._decide(fresh, plan.evidence, self._decision_history(fresh), plan.own_prs,
                                         plan.attached)
        target = plan.decision.target
        if target is None:
            return
        read_back = self.linear.set_state(fresh.id, target.id)
        self.changes.append(Applied(identifier, fresh.state.name, target.name, plan.pr, plan.decision.cause))
        if read_back.id != target.id:
            self.report(identifier, f"status changed during write: {identifier} (now {read_back.name})")

    def write_ready(self, candidates: Sequence[Issue]) -> None:
        for issue in candidates:
            try:
                self._write_ready(issue)
            except LinearUnavailable:
                self.fail(f"Linear unavailable: {issue.identifier}", issue.identifier)

    def _dependencies(self, issue: Issue) -> list[tuple[Issue, list[PR]]]:
        """A release-scope issue's implementation dependencies (its sub-issues and blockers without the
        scope label), each read fresh, with its evidence PRs in this repository. Read after the status
        writes, so a dependency this run moved counts; a dry run takes it at the status it would set."""
        pairs = []
        for identifier in sorted(set(issue.children) | set(issue.blockers), key=_identifier_order):
            dependency = self.linear.issue(identifier)
            if dependency is None or self.contract.scope_label in dependency.labels:
                continue
            if identifier in self._planned:
                dependency = dataclasses.replace(dependency, state=self._planned[identifier])
            pairs.append((dependency, self._merged_by_id.get(identifier, [])))
        return pairs

    def _write_ready(self, issue: Issue) -> None:
        """Record Ready for Dev (spec section 5): decided on fresh dependencies, then decided again on the
        issue re-read immediately before the write. The line is written first and read back, then the
        status. A dry run lists the status and writes nothing."""
        identifier = issue.identifier
        dependencies = self._dependencies(issue)
        description, status, reports = ready_for_dev(issue, dependencies, self.contract)
        if status is not None and not self.dry_run:
            issue = self.linear.issue(identifier)
            if issue is None or _is_closed(issue):
                return
            description, status, reports = ready_for_dev(issue, dependencies, self.contract)
        for line in reports:
            self.report(identifier, line)
        if status is None:
            return
        target = self._states.get(status)
        if target is None:
            self.fail(f"Ready for Dev not recorded: {identifier} (the team has no status {status})", identifier)
            return
        if self.dry_run:
            self.changes.append(Applied(identifier, issue.state.name, target.name, None, None))
            return
        if description is not None and not _ready_ticked(self.linear.set_description(issue.id, description)):
            self.report(identifier, f"Ready for Dev not recorded: {identifier} (description changed during write)")
            return
        read_back = self.linear.set_state(issue.id, target.id)
        self.changes.append(Applied(identifier, issue.state.name, target.name, None, None))
        if read_back.id != target.id:
            self.report(identifier, f"status changed during write: {identifier} (now {read_back.name})")


def run(contract: Contract, linear: LinearClient, github: GitHubClient, git: Git, repository: str, now: datetime,
        lookback_days: int = 30, dry_run: bool = False) -> RunResult:
    """One full sweep for `repository` ("owner/name"), the repository the run reads (spec section 5).

    It first confirms the app can read the configured team; when it cannot, the run fails with one line
    naming the grant, before any other read. Then it collects the issues in scope, decides each, and
    writes in this order: path records on spanning issues, statuses, then Ready for Dev (the line, then
    the status). Each write follows a fresh read and is read back. A dry run reads and decides as usual,
    writes nothing, and lists every status it would write.

    An issue whose history, evidence, or Linear data cannot be read becomes a failure line naming it,
    and the run goes on. So does a folder file the run cannot use, or a folder project Linear does not
    return: a failure line naming the file, with every other issue moved as usual. A failure while
    collecting (a listing, the fetch, the tracked folder files, a home project Linear does not return)
    or a refused token stops the run with one failure line, keeping what it already wrote.
    A ContractError (the team's statuses break
    the contract) propagates before any write. `now` must carry a time zone.
    """
    if now.tzinfo is None:
        raise ValueError("run needs a timezone-aware now")
    sweep = _Sweep(contract, linear, github, git, repository, now, dry_run)
    try:
        if not linear.can_read_team(contract.team_id):
            key = contract.team_key
            return RunResult([], [], [f"Linear team not readable: {key} "
                                      f"(grant the status Action's OAuth app access to team {key})"])
        statuses, candidates = sweep.collect(lookback_days)
        sweep.evaluate(statuses)
        sweep.write_records()
        sweep.write_statuses()
        sweep.write_ready(candidates)
    except (LinearAuthError, LinearUnavailable, GitHubUnavailable, GitHistoryError) as error:
        sweep.stop(error)
    return sweep.result()


# ---------------------------------------------------------------------------
# Summary and command line: the job summary and `main`
# ---------------------------------------------------------------------------

DRY_RUN_LINE = "Dry run: nothing was written."


def _change_line(change: Applied) -> str:
    line = f"{change.identifier}: {change.from_status} -> {change.to_status}"
    if change.pr is None:
        return line
    cause = f", cause: {change.cause}" if change.cause else ""
    return f"{line} (PR #{change.pr}{cause})"


def render_summary(result: RunResult) -> str:
    """The job summary: identifiers and statuses only, never a title or a person. Empty sections are omitted."""
    sections = []
    for heading, lines in (("Changes", [_change_line(change) for change in result.changes]),
                           ("Reports", result.reports), ("Failures", result.failures)):
        if lines:
            sections.append(f"### {heading}\n\n" + "\n".join(f"- {line}" for line in lines) + "\n")
    return "\n".join(sections)


_REQUIRED_ENVIRONMENT = ("LINEAR_CLIENT_ID", "LINEAR_CLIENT_SECRET", "GITHUB_TOKEN", "GITHUB_REPOSITORY")


# ---------------------------------------------------------------------------
# Workflow template: rendered from the contract at install
# ---------------------------------------------------------------------------

_PLAIN_SCALAR = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_./-]*")
_YAML_WORDS = frozenset({"true", "false", "yes", "no", "on", "off", "null", "y", "n"})
_YAML_NUMBER = re.compile(r"[-+]?(\d[\d_]*)?\.?\d*(e[-+]?\d+)?|0[xo][0-9a-f]+", re.I)


def _yaml_scalar(value: str) -> str:
    """The value as a YAML scalar: plain when YAML would read it back as the same string, else single-quoted."""
    if (_PLAIN_SCALAR.fullmatch(value) and value.lower() not in _YAML_WORDS
            and not _YAML_NUMBER.fullmatch(value)):
        return value
    return "'" + value.replace("'", "''") + "'"


def _workflow_run(name: str) -> list[str]:
    # A JSON string is a valid double-quoted YAML scalar.
    return ["  workflow_run:", f"    workflows: [{json.dumps(name)}]", "    types: [completed]"]


def _release_triggers(record: ReleaseRecord | None) -> list[str]:
    """Trigger lines that follow the push branches. The script filters tags itself, so these only decide when a run starts."""
    if record is None:
        return []
    lines: list[str] = []
    if record.kind == "tags":
        lines += ["    tags:", f"      - {_yaml_scalar(record.pattern)}"]
        if record.exclude:
            lines.append(f"      - {_yaml_scalar('!' + record.exclude)}")
    elif record.kind == "github-releases":
        lines += ["  release:", "    types: [published]"]
    if record.workflow:  # a tag or release made with another workflow's GITHUB_TOKEN starts no run
        lines += _workflow_run(record.workflow)
    return lines


def render_workflow(template: str, contract: Contract) -> str:
    """Fill the template's marker lines from the contract: path branches, release triggers, entry branch, environment.

    Raises ValueError when the template lacks a marker, so a stale copy of it cannot render silently.
    """
    store = contract.secret_store
    environment = store.removeprefix("environment ").strip() if store.startswith("environment ") else None
    blocks = {
        "PATH-BRANCHES": [f"      - {_yaml_scalar(step.branch)}" for step in contract.branch_steps],
        "RELEASE-TRIGGERS": _release_triggers(contract.release),
        "ENVIRONMENT": [f"    environment: {_yaml_scalar(environment)}"] if environment else [],
    }
    out, seen = [], set()
    for line in template.splitlines():
        text = line.strip()
        if text.startswith("# ") and text[2:] in blocks:
            seen.add(text[2:])
            out += blocks[text[2:]]
        elif text.endswith(" # ENTRY-BRANCH") or text.endswith(": # ENTRY-BRANCH"):
            seen.add("ENTRY-BRANCH")
            out.append(line.removesuffix("# ENTRY-BRANCH") + _yaml_scalar(contract.entry_branch))
        else:
            out.append(line)
    missing = sorted((set(blocks) | {"ENTRY-BRANCH"}) - seen)
    if missing:
        raise ValueError(f"workflow template lacks marker line(s): {', '.join(missing)}")
    return "\n".join(out) + "\n"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="status_action.py", description=__doc__.splitlines()[0])
    parser.add_argument("--contract", default="docs/agents/issue-tracker.md")
    parser.add_argument("--default-branch", default="")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--lookback-days", type=int, default=30)
    parser.add_argument("--render-workflow", metavar="TEMPLATE",
                        help="print the workflow template rendered from the contract, then exit; needs no network")
    return parser


def _emit(text: str, summary_path: str | None) -> None:
    print(text)
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as handle:
            handle.write(text + "\n")


def _print_workflow(args: argparse.Namespace) -> int:
    """`--render-workflow`: read only the contract and the template; print the rendered workflow."""
    try:
        template = pathlib.Path(args.render_workflow).read_text(encoding="utf-8")
        text = pathlib.Path(args.contract).read_text(encoding="utf-8")
    except OSError as error:
        name = error.filename or args.contract
        what = "workflow template" if name == args.render_workflow else "tracker contract"
        print(f"{what} unreadable: {name} ({error.strerror or type(error).__name__})")
        return 1
    try:
        contract = parse_contract(text, args.default_branch)
        if not contract.entry_branch:
            raise ContractError("--default-branch is required when the contract has no Promotion path section")
        rendered = render_workflow(template, contract)
    except (ContractError, ValueError) as error:
        print(str(error))
        return 1
    sys.stdout.write(rendered)
    return 0


def main(argv: Sequence[str]) -> int:
    """Run one sweep of the repository in the current directory. Returns 1 on any failure."""
    args = _parser().parse_args(argv)
    if args.render_workflow:
        return _print_workflow(args)
    for name in _REQUIRED_ENVIRONMENT:
        if not os.environ.get(name):
            print(f"{name} is not set")
            return 1
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    repository = os.environ["GITHUB_REPOSITORY"]
    github = GitHubClient(repository, os.environ["GITHUB_TOKEN"])
    linear = LinearClient(os.environ["LINEAR_CLIENT_ID"], os.environ["LINEAR_CLIENT_SECRET"])
    try:
        try:
            text = pathlib.Path(args.contract).read_text(encoding="utf-8")
        except OSError as error:
            print(f"tracker contract unreadable: {args.contract} ({error.strerror or type(error).__name__})")
            return 1
        try:
            default_branch = args.default_branch or github.default_branch()
            contract = parse_contract(text, default_branch)
            git = Git(pathlib.Path.cwd(), os.environ["GITHUB_TOKEN"])
            result = run(contract, linear, github, git, repository, datetime.now(timezone.utc),
                         lookback_days=args.lookback_days, dry_run=args.dry_run)
        except ContractError as error:
            print(str(error))
            return 1
        except GitHubUnavailable:
            print("GitHub unavailable: the default branch could not be read")
            return 1
        parts = ([DRY_RUN_LINE + "\n"] if args.dry_run else []) + [render_summary(result)]
        _emit("\n".join(parts), summary_path)
        return 1 if result.failures else 0
    finally:
        linear.revoke()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
