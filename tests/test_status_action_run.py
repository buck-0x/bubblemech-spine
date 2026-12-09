"""The status Action's full sweep (templates/status_action.py, `run`).

Git is real: a bare `origin` and a working clone in a temporary directory, which the run's Git fetches
from. Linear and GitHub are fakes holding issues and pull requests in memory. Linear writes change the
held issues, so a second run sees the first run's writes. This repository is org/a.
"""

import dataclasses
import pathlib
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

NOW = datetime(2026, 11, 4, 12, 0, tzinfo=timezone.utc)
REPO = "org/a"
UNKNOWN = "f" * 40  # a well-formed commit id that no test repository holds

TYPES = {
    "Backlog": "backlog", "Todo": "unstarted", "Ready for Dev": "unstarted", "In Progress": "started",
    "In Review": "started", "Needs Human": "started", "In Staging": "started", "In Main": "started",
    "In QA": "started", "Done": "completed", "Canceled": "canceled",
}  # In QA is another repository's path status on the team
S = {name: sa.State(f"state-{name}", name, kind) for name, kind in TYPES.items()}
ROLES = {"todo": "Todo", "in_progress": "In Progress", "in_review": "In Review", "needs_human": "Needs Human"}
SPEC = "Spec: https://github.com/org/a/blob/0123456789abcdef0123456789abcdef01234567/docs/specs/2026-10-01-x.md\n"
BLOCK = """Release notes.

## Release evidence

- [ ] Ready for Dev: ENG-1
- [ ] Dev Acceptance: deployed <artifact> to dev
"""


def contract(steps, driver="action", release=None, also_merged=()):
    return sa.Contract(
        team_key="ENG", team_id="team-1", project_id="proj-1", integration=True, steps=steps, release=release,
        driver=driver, also_merged=frozenset(also_merged), roles=dict(ROLES),
        stages={"Ready for Dev": "Ready for Dev"}, scope_label="scope:release", secret_store="repository")


THREE_ROWS = contract((sa.Step("staging", "In Staging"), sa.Step("main", "In Main"), sa.Step(None, "Done")),
                      release=sa.ReleaseRecord("tags", "v*", "*-*", "Release"))
ONE_ROW = contract((sa.Step("main", "Done"),), driver="linear")


def git(cwd, *args):
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


def merged_pr(number, title, head_ref, base, merge_sha, head_sha, merged_at, body=""):
    return sa.PR(number=number, title=title, body=body, head_ref=head_ref, base_ref=base, state="merged",
                 created_at=merged_at - timedelta(days=1), merged_at=merged_at, merge_commit_sha=merge_sha,
                 head_sha=head_sha)


def open_pr(number, title, created_at):
    return sa.PR(number=number, title=title, body="", head_ref=f"feature/{number}", base_ref="staging",
                 state="open", created_at=created_at, merged_at=None, merge_commit_sha=None, head_sha=UNKNOWN)


def issue(identifier, status, *, labels=(), description="", children=(), blockers=()):
    return sa.Issue(id=f"id-{identifier}", identifier=identifier, team_id="team-1", state=S[status],
                    labels=frozenset(labels), description=description, children=tuple(children),
                    blockers=tuple(blockers))


def parent(identifier, status, children):
    """A to-spec parent: the agent label and a commit-pinned Spec line."""
    return issue(identifier, status, labels=("agent",), description=SPEC, children=children)


def pr_attachment(number, repository=REPO, status="merged", merged_at=None):
    metadata = {"status": status}
    if merged_at is not None:
        metadata["mergedAt"] = merged_at.isoformat()
    return {"url": f"https://github.com/{repository}/pull/{number}", "title": f"PR #{number}", "subtitle": "",
            "metadata": metadata}


def record(repository, status, written, last=False, no_part=False):
    """A path record attachment as a repository's Action writes it."""
    return sa.encode_record(sa.PathRecord(repository, status, last, no_part, written))


def change(at, before, after):
    return sa.Change(at, S[before], S[after])


class Repo:
    """A bare origin and a working clone; `main` and `staging` start at the same commit.

    Every commit adds its own file, so squashes and merges never conflict. The run's Git works in the
    clone, so its fetch updates refs/remotes/origin/* from the origin.
    """

    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.origin = self.root / "origin.git"
        self.work = self.root / "work"
        self.files = 0
        git(self.root, "init", "-q", "--bare", "-b", "main", str(self.origin))
        git(self.root, "init", "-q", "-b", "main", str(self.work))
        for key, value in (("user.name", "Test"), ("user.email", "test@example.com"), ("commit.gpgsign", "false")):
            git(self.work, "config", key, value)
        git(self.work, "remote", "add", "origin", f"file://{self.origin}")
        self.commit("base")
        git(self.work, "branch", "staging")
        self.push("main", "staging")
        self.git = sa.Git(self.work)

    def commit(self, message):
        self.files += 1
        (self.work / f"file{self.files}.txt").write_text(f"{message}\n")
        git(self.work, "add", "-A")
        git(self.work, "commit", "-q", "-m", message)
        return git(self.work, "rev-parse", "HEAD")

    def push(self, *refs):
        git(self.work, "push", "-q", "--force", "origin", *refs)

    def feature(self, number, title, merged_at, base="staging", body=""):
        """A feature branch with one commit, squash-merged into `base` and pushed: its merged PR."""
        branch = f"feature/{number}"
        git(self.work, "checkout", "-q", "-B", branch, base)
        head = self.commit(f"feature {number}")
        git(self.work, "checkout", "-q", base)
        git(self.work, "merge", "-q", "--squash", branch)
        git(self.work, "commit", "-q", "-m", f"{title} (#{number})")
        self.push(base)
        return merged_pr(number, title, branch, base, git(self.work, "rev-parse", "HEAD"), head, merged_at, body)

    def promote(self, number, merged_at, squash=False):
        """Promote `staging` into `main` with a merge commit (or a squash) and push: the promotion PR."""
        head = git(self.work, "rev-parse", "staging")
        git(self.work, "checkout", "-q", "main")
        if squash:
            git(self.work, "merge", "-q", "--squash", "staging")
            git(self.work, "commit", "-q", "-m", "Promote staging to main")
        else:
            git(self.work, "merge", "-q", "--no-ff", "-m", "Promote staging to main", "staging")
        self.push("main")
        return merged_pr(number, "Promote staging to main", "staging", "main", git(self.work, "rev-parse", "HEAD"),
                         head, merged_at)

    def backmerge(self, number, merged_at):
        """Squash `main` back into `staging` and push: the back-merge PR."""
        head = git(self.work, "rev-parse", "main")
        git(self.work, "checkout", "-q", "staging")
        git(self.work, "merge", "-q", "--squash", "main")
        git(self.work, "commit", "-q", "-m", "Back-merge main into staging")
        self.push("staging")
        return merged_pr(number, "Back-merge main into staging", "main", "staging",
                         git(self.work, "rev-parse", "HEAD"), head, merged_at)

    def tag(self, name, branch="main"):
        git(self.work, "tag", name, branch)
        git(self.work, "push", "-q", "origin", name)

    def folder_file(self, path, text):
        """A tracked folder file in the work tree, staged and not committed. Write it after the history
        is built, right before the sweep: a later `commit` would carry it onto a branch."""
        target = self.work / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text)
        git(self.work, "add", "--", path)


class FakeLinear:
    """The LinearClient surface the run uses, over issues held in memory.

    `writes` lists every write in order. A status write also appends to the issue's history at `clock`.
    Hooks: `readable` (team access), `down` (every call raises `failure`, LinearUnavailable by default),
    `down_after_writes` (Linear goes down after that many status writes), `unreadable_history`,
    `readback` (the status a person sets during the write, which the read-back then reports), `edits`
    (a description a person writes right after the home project's listing), and `moves` (a status a
    person sets right after the run's first read of the issue).

    `project` is the home project's (`proj-1`) issues; `folder_projects` maps any other project id to
    its issues. A project id in `missing`, or one the fake does not hold, is one Linear does not return
    (ProjectNotFound); one in `outage` fails its listing as an outage.
    """

    def __init__(self, *issues, project=(), folder_projects=None, missing=()):
        self.issues = {i.identifier: i for i in issues}
        self.project = list(project)
        self.folder_projects = {key: list(listed) for key, listed in (folder_projects or {}).items()}
        self.missing = set(missing)
        self.outage = set()
        self.history_of = {}
        self.attached = {}
        self.readable = True
        self.down = False
        self.failure = sa.LinearUnavailable
        self.down_after_writes = None
        self.unreadable_history = set()
        self.readback = {}
        self.edits = {}
        self.moves = {}
        self.clock = NOW
        self.calls = []
        self.writes = []

    def _call(self, name, *args):
        self.calls.append((name, *args))
        if self.down:
            raise self.failure("Linear is down")

    def _identifier(self, issue_id):
        return next(i.identifier for i in self.issues.values() if i.id == issue_id)

    def _set(self, identifier, state):
        current = self.issues[identifier]
        self.history_of.setdefault(identifier, []).append(sa.Change(self.clock, current.state, state))
        self.issues[identifier] = dataclasses.replace(current, state=state)

    def can_read_team(self, team_id):
        self._call("can_read_team", team_id)
        return self.readable

    def team_states(self, team_id):
        self._call("team_states", team_id)
        return list(S.values())

    def issue(self, identifier):
        self._call("issue", identifier)
        found = self.issues.get(identifier)
        if identifier in self.moves:
            self._set(identifier, self.moves.pop(identifier))
        return found

    def issues_in_states(self, team_id, state_ids):
        self._call("issues_in_states", team_id, tuple(state_ids))
        found = [i for i in self.issues.values() if i.team_id == team_id and i.state.id in state_ids]
        for i in found:
            if i.identifier in self.moves:
                self._set(i.identifier, self.moves.pop(i.identifier))
        return found

    def issues_with_attachment(self, url):
        self._call("issues_with_attachment", url)
        return [i for i in self.issues.values() if any(a["url"] == url for a in self.attached.get(i.identifier, ()))]

    def project_issues(self, project_id):
        self._call("project_issues", project_id)
        if project_id in self.outage:
            raise sa.LinearUnavailable("Linear is down")
        projects = {"proj-1": self.project, **self.folder_projects}
        if project_id in self.missing or project_id not in projects:
            raise sa.ProjectNotFound("Linear returned no such project")
        listed = [self.issues[identifier] for identifier in projects[project_id]]
        if project_id == "proj-1":
            for identifier, text in self.edits.items():
                self.issues[identifier] = dataclasses.replace(self.issues[identifier], description=text)
        return listed

    def spec_parents(self, team_id, repository):
        self._call("spec_parents", team_id, repository)
        needle = f"Spec: https://github.com/{repository}/blob/".casefold()
        return [i for i in self.issues.values() if i.team_id == team_id
                and i.state.type not in ("completed", "canceled") and needle in i.description.casefold()]

    def history(self, issue_id):
        identifier = self._identifier(issue_id)
        self._call("history", identifier)
        if identifier in self.unreadable_history:
            raise sa.LinearUnavailable("Linear sent a history entry with no usable time")
        return sorted(self.history_of.get(identifier, ()), key=lambda c: c.at)

    def attachments(self, issue_id):
        identifier = self._identifier(issue_id)
        self._call("attachments", identifier)
        return [dict(a) for a in self.attached.get(identifier, ())]

    def set_state(self, issue_id, state_id):
        identifier = self._identifier(issue_id)
        self._call("set_state", identifier, state_id)
        written = next(s for s in S.values() if s.id == state_id)
        self.writes.append(("status", identifier, written.name))
        self._set(identifier, written)
        if identifier in self.readback:
            self._set(identifier, self.readback[identifier])
        if self.down_after_writes is not None and sum(w[0] == "status" for w in self.writes) >= self.down_after_writes:
            self.down = True
        return self.issues[identifier].state

    def set_description(self, issue_id, text):
        identifier = self._identifier(issue_id)
        self._call("set_description", identifier)
        self.writes.append(("description", identifier, text))
        self.issues[identifier] = dataclasses.replace(self.issues[identifier], description=text)
        return text

    def upsert_attachment(self, issue_id, payload):
        identifier = self._identifier(issue_id)
        self._call("upsert_attachment", identifier)
        self.writes.append(("record", identifier, payload))
        kept = [a for a in self.attached.get(identifier, ()) if a["url"] != payload["url"]]
        self.attached[identifier] = [*kept, payload]


class FakeGitHub:
    """The GitHubClient surface the run uses. merged_prs keeps the real client's cut: a PR last updated
    before `since` is not listed (its update time is its merge time here). `elsewhere` holds PRs that
    only pr(number) returns; a number in `unavailable` makes pr(number) fail, and `listing_fails` makes
    merged_prs fail."""

    def __init__(self, merged=(), opened=(), elsewhere=()):
        self.merged = list(merged)
        self.opened = list(opened)
        self.elsewhere = list(elsewhere)
        self.unavailable = set()
        self.listing_fails = False
        self.since = []
        self.calls = []

    def merged_prs(self, since):
        self.calls.append(("merged_prs", since))
        self.since.append(since)
        if self.listing_fails:
            raise sa.GitHubUnavailable("GitHub rate limit reached (HTTP 429)")
        return [pr for pr in self.merged if pr.merged_at >= since]

    def open_prs(self):
        self.calls.append(("open_prs",))
        return list(self.opened)

    def pr(self, number):
        self.calls.append(("pr", number))
        if number in self.unavailable:
            raise sa.GitHubUnavailable("GitHub refused a request (HTTP 502)")
        return {pr.number: pr for pr in [*self.merged, *self.opened, *self.elsewhere]}[number]

    def releases(self):
        self.calls.append(("releases",))
        return []


class NoGit:
    """A Git the run must not touch, in a checkout with no folder file."""

    def tracked(self, pathspec):
        return []

    def __getattr__(self, name):
        raise AssertionError(f"git.{name} was called")


def applied(identifier, before, after, pr=None, cause=None):
    return sa.Applied(identifier, before, after, pr, cause)


class RunTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Repo(tmp.name)

    def sweep(self, linear, github, contract=THREE_ROWS, now=NOW, **options):
        return sa.run(contract, linear, github, self.repo.git, REPO, now, **options)


class SimpleRepositoryTests(RunTestCase):
    def test_simple_merge_linear_closed_changes_nothing(self):
        pr = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=2), base="main")
        linear = FakeLinear(issue("ENG-1", "Done"))
        linear.attached["ENG-1"] = [pr_attachment(1, merged_at=pr.merged_at)]
        result = self.sweep(linear, FakeGitHub([pr]), ONE_ROW)
        self.assertEqual(result, sa.RunResult([], [], []))
        self.assertEqual(linear.writes, [])

    def test_missed_merge_sets_done_with_cause(self):
        r = self.repo
        missed = r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=3), base="main")
        contributing = r.feature(2, "Part of ENG-2", NOW - timedelta(hours=2), base="main")
        unapplied = r.feature(3, "Fixes ENG-3", NOW - timedelta(hours=1), base="main")
        # ENG-2 is a to-spec parent in the project, so it is in scope; Linear attaches its Part of PR.
        linear = FakeLinear(issue("ENG-1", "In Review"), parent("ENG-2", "In Progress", ()),
                            issue("ENG-3", "In Review"), project=["ENG-2"])
        linear.attached["ENG-2"] = [pr_attachment(2, merged_at=contributing.merged_at)]
        linear.attached["ENG-3"] = [pr_attachment(3, merged_at=unapplied.merged_at)]
        result = self.sweep(linear, FakeGitHub([missed, contributing, unapplied]), ONE_ROW)
        self.assertEqual(result.changes, [
            applied("ENG-1", "In Review", "Done", 1, "no PR attachment in Linear"),
            applied("ENG-3", "In Review", "Done", 3, "Linear did not apply its merge rule"),
        ])
        self.assertEqual(linear.writes, [("status", "ENG-1", "Done"), ("status", "ENG-3", "Done")])
        self.assertEqual((result.reports, result.failures), ([], []))


class PathTests(RunTestCase):
    def test_three_steps_advance_on_each_event(self):
        r = self.repo
        linear = FakeLinear(issue("ENG-1", "In Review"))
        github = FakeGitHub([r.feature(1, "Fixes ENG-1", NOW - timedelta(minutes=5))])
        runs = [self.sweep(linear, github)]

        linear.clock = NOW + timedelta(hours=1)
        github.merged.append(r.promote(2, NOW + timedelta(minutes=55)))
        runs.append(self.sweep(linear, github, now=linear.clock))

        linear.clock = NOW + timedelta(hours=2)
        r.tag("v1.0.0")
        runs.append(self.sweep(linear, github, now=linear.clock))

        self.assertEqual([run.changes for run in runs], [
            [applied("ENG-1", "In Review", "In Staging", 1)],
            [applied("ENG-1", "In Staging", "In Main", 1)],
            [applied("ENG-1", "In Main", "Done", 1)],
        ])
        self.assertEqual([(run.reports, run.failures) for run in runs], [([], [])] * 3)

    def test_hotfix_squashed_back_into_staging_still_reaches_main(self):
        r = self.repo
        hotfix = r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=5), base="main")
        back = r.backmerge(2, NOW - timedelta(hours=3))
        r.tag("v1.0.1")
        linear = FakeLinear(issue("ENG-1", "In Review"))
        result = self.sweep(linear, FakeGitHub([hotfix, back]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "Done", 1)], [], []))

    def test_open_second_pr_blocks_and_reports_age(self):
        merged = self.repo.feature(11, "Fixes ENG-1", NOW - timedelta(days=1))
        second = open_pr(12, "Fixes ENG-1", NOW - timedelta(days=3, hours=1))
        linear = FakeLinear(issue("ENG-1", "In Review"))
        result = self.sweep(linear, FakeGitHub([merged], [second]))
        self.assertEqual(result.changes, [])
        self.assertEqual(result.reports, ["path open PR: ENG-1 (PR #12, open 3 days)"])
        self.assertEqual(linear.writes, [])

    def test_person_moved_back_is_held_own_repair_is_not(self):
        r = self.repo
        merged_at = NOW - timedelta(days=2)
        one = r.feature(1, "Fixes ENG-1", merged_at)
        two = r.feature(2, "Fixes ENG-2", merged_at + timedelta(minutes=1))
        promotion = r.promote(3, NOW - timedelta(days=1))
        repair = change(merged_at + timedelta(hours=1), "In Review", "In Staging")  # the Action's own repair
        linear = FakeLinear(issue("ENG-1", "In Progress"), issue("ENG-2", "In Staging"))
        linear.history_of["ENG-1"] = [repair, change(merged_at + timedelta(hours=2), "In Staging", "In Progress")]
        linear.history_of["ENG-2"] = [repair]
        result = self.sweep(linear, FakeGitHub([one, two, promotion]))
        self.assertEqual(result.changes, [applied("ENG-2", "In Staging", "In Main", 2)])
        self.assertEqual(result.reports, ["path held: ENG-1 (moved back to In Progress)"])
        self.assertEqual(linear.writes, [("status", "ENG-2", "In Main")])

    def test_old_issue_extends_lookback(self):
        r = self.repo
        entered = NOW - timedelta(days=45)
        # The integration does not cover this repository, so no attachment names the PR. It merged, and was
        # last updated, two days before anyone set In Staging; the listing still reaches it.
        old = r.feature(1, "Fixes ENG-1", entered - timedelta(days=2))
        promotion = r.promote(2, NOW - timedelta(days=1))
        # ENG-2 belongs to another repository on the team: at a shared path status with no PR here.
        linear = FakeLinear(issue("ENG-1", "In Staging"), issue("ENG-2", "In Staging"))
        linear.history_of["ENG-1"] = [change(entered, "In Review", "In Staging")]
        linear.history_of["ENG-2"] = [change(NOW - timedelta(days=10), "In Review", "In Staging")]
        github = FakeGitHub([old, promotion])
        result = self.sweep(linear, github)
        self.assertEqual(github.since, [entered - timedelta(days=30)])  # a full lookback before the oldest entry
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Staging", "In Main", 1)], [], []))

    def test_a_merged_entry_extends_lookback_from_its_first_change(self):
        r = self.repo
        entered = NOW - timedelta(days=45)
        old = r.feature(1, "Fixes ENG-1", entered - timedelta(days=2))
        promotion = r.promote(2, NOW - timedelta(days=1))
        linear = FakeLinear(issue("ENG-1", "In Staging"))
        # One merged entry: the move onto the path began 45 days ago and the same actor's last change was later.
        merged = sa.Change(NOW - timedelta(days=3), S["In Review"], S["In Staging"], entered)
        linear.history_of["ENG-1"] = [merged]
        github = FakeGitHub([old, promotion])
        result = self.sweep(linear, github)
        self.assertEqual(github.since, [entered - timedelta(days=30)])
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Staging", "In Main", 1)], [], []))

    def test_a_round_trip_after_the_merge_holds(self):
        r = self.repo
        merged_at = NOW - timedelta(days=2)
        one = r.feature(1, "Fixes ENG-1", merged_at)
        linear = FakeLinear(issue("ENG-1", "In Progress"))
        # In Progress to In Review before the merge and back after it, by one person: one merged entry.
        linear.history_of["ENG-1"] = [sa.Change(merged_at + timedelta(hours=1), S["In Progress"], S["In Progress"],
                                                merged_at - timedelta(minutes=1))]
        result = self.sweep(linear, FakeGitHub([one]))
        self.assertEqual(result.reports, ["path held: ENG-1 (moved back to In Progress)"])
        self.assertEqual(linear.writes, [])

    def test_attachment_pr_outside_lookback_counts(self):
        r = self.repo
        entered = NOW - timedelta(days=5)  # a person set In Staging long after Linear missed the merge
        old = r.feature(7, "Fixes ENG-1", NOW - timedelta(days=45))  # before the listing's start
        promotion = r.promote(8, NOW - timedelta(days=1))
        linear = FakeLinear(issue("ENG-1", "In Staging"))
        linear.history_of["ENG-1"] = [change(entered, "In Review", "In Staging")]
        linear.attached["ENG-1"] = [pr_attachment(7, merged_at=old.merged_at)]
        github = FakeGitHub([old, promotion])
        result = self.sweep(linear, github)
        self.assertIn(("pr", 7), github.calls)
        self.assertEqual(result.changes, [applied("ENG-1", "In Staging", "In Main", 7)])

    def test_release_record_raises_last_branch_reach(self):
        r = self.repo
        feature = r.feature(1, "Fixes ENG-1", NOW - timedelta(days=3))
        promotion = r.promote(2, NOW - timedelta(days=2), squash=True)  # main's carrier is the squash commit
        linear = FakeLinear(issue("ENG-1", "In Main"))
        github = FakeGitHub([feature, promotion])
        r.tag("v1.4.0-rc.1")
        prerelease = self.sweep(linear, github)
        r.tag("v1.4.0")
        release = self.sweep(linear, github)
        self.assertEqual((prerelease.changes, prerelease.reports), ([], []))
        self.assertEqual(release.changes, [applied("ENG-1", "In Main", "Done", 1)])


    def test_a_malformed_release_reply_is_a_failure_line(self):
        r = self.repo
        feature = r.feature(1, "Fixes ENG-1", NOW - timedelta(days=3))
        promotion = r.promote(2, NOW - timedelta(days=2))
        r.tag("v1.4.0")
        other = r.feature(3, "Fixes ENG-3", NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-1", "In Main"), issue("ENG-3", "In Review"))
        github = FakeGitHub([feature, promotion, other])
        github.releases = lambda: [{"tag_name": "v1.4.0"}]  # no draft or prerelease field
        releases = contract(THREE_ROWS.steps, release=sa.ReleaseRecord("github-releases"))
        result = self.sweep(linear, github, releases)
        self.assertEqual(result, sa.RunResult([applied("ENG-3", "In Review", "In Staging", 3)], [],
                                              ["path evidence unavailable: ENG-1 (GitHub unavailable)"]))
        self.assertEqual(linear.writes, [("status", "ENG-3", "In Staging")])


class WriteTests(RunTestCase):
    def test_team_unreadable_fails_before_any_write(self):
        merged = merged_pr(1, "Fixes ENG-1", "feature/1", "staging", UNKNOWN, UNKNOWN, NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-1", "In Review"))
        linear.readable = False
        github = FakeGitHub([merged])
        result = sa.run(THREE_ROWS, linear, github, NoGit(), REPO, NOW)
        self.assertEqual(result, sa.RunResult([], [], [
            "Linear team not readable: ENG (grant the status Action's OAuth app access to team ENG)"]))
        self.assertEqual(linear.calls, [("can_read_team", "team-1")])
        self.assertEqual((github.calls, linear.writes), ([], []))

    def test_linear_down_fails_then_next_run_completes_once(self):
        r = self.repo
        github = FakeGitHub([r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=2)),
                             r.feature(2, "Fixes ENG-2", NOW - timedelta(hours=1))])
        linear = FakeLinear(issue("ENG-1", "In Review"), issue("ENG-2", "In Review"))
        linear.down_after_writes = 1
        first = self.sweep(linear, github)
        self.assertEqual(first.changes, [applied("ENG-1", "In Review", "In Staging", 1)])
        self.assertEqual(first.failures, ["Linear unavailable: ENG-2"])

        linear.down, linear.down_after_writes = False, None
        second = self.sweep(linear, github, now=NOW + timedelta(hours=1))
        self.assertEqual(second, sa.RunResult([applied("ENG-2", "In Review", "In Staging", 2)], [], []))
        self.assertEqual(linear.writes, [("status", "ENG-1", "In Staging"), ("status", "ENG-2", "In Staging")])

    def test_dry_run_writes_nothing(self):
        r = self.repo
        one = r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=2))
        spanning = r.feature(2, "Fixes ENG-2", NOW - timedelta(hours=1))
        release = issue("ENG-9", "Backlog", labels=("scope:release",), description=BLOCK, children=("ENG-1",))
        linear = FakeLinear(issue("ENG-1", "In Review"), issue("ENG-2", "In Review"), release, project=["ENG-9"])
        linear.attached["ENG-2"] = [pr_attachment(2, merged_at=spanning.merged_at),
                                    pr_attachment(5, "org/b", status="open")]
        result = self.sweep(linear, FakeGitHub([one, spanning]), dry_run=True)
        self.assertEqual(linear.writes, [])
        self.assertEqual(result.changes, [
            applied("ENG-1", "In Review", "In Staging", 1),
            applied("ENG-9", "Backlog", "Ready for Dev"),  # ENG-1 would reach In Staging first
        ])
        self.assertEqual(result.failures, [])

    def test_read_back_mismatch_reports(self):
        merged = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-1", "In Review"))
        linear.readback["ENG-1"] = S["In Progress"]
        result = self.sweep(linear, FakeGitHub([merged]))
        self.assertEqual(result.changes, [applied("ENG-1", "In Review", "In Staging", 1)])
        self.assertEqual(result.reports, ["status changed during write: ENG-1 (now In Progress)"])

    def test_fresh_status_is_decided_again(self):
        r = self.repo
        github = FakeGitHub([r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=2)),
                             r.feature(2, "Fixes ENG-2", NOW - timedelta(hours=1))])
        linear = FakeLinear(issue("ENG-1", "In Review"), issue("ENG-2", "In Review"))
        linear.moves = {"ENG-1": S["Needs Human"], "ENG-2": S["In Progress"]}  # after the run first reads them
        result = self.sweep(linear, github)
        self.assertEqual((result.changes, linear.writes), ([], []))
        self.assertEqual(result.reports, ["path not advanced: ENG-1 (at Needs Human)",
                                          "path held: ENG-2 (moved back to In Progress)"])

    def test_per_issue_failures_do_not_stop_the_run(self):
        r = self.repo
        lost = merged_pr(1, "Fixes ENG-1", "feature/1", "staging", UNKNOWN, UNKNOWN, NOW - timedelta(hours=3))
        third = r.feature(3, "Fixes ENG-3", NOW - timedelta(hours=2))
        fourth = r.feature(4, "Fixes ENG-4", NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-1", "In Review"), issue("ENG-2", "In Staging"), issue("ENG-3", "In Review"),
                            issue("ENG-4", "In Review"))
        linear.attached["ENG-2"] = [pr_attachment(7, merged_at=NOW - timedelta(days=50))]
        linear.unreadable_history.add("ENG-3")
        github = FakeGitHub([lost, third, fourth])
        github.unavailable.add(7)
        result = self.sweep(linear, github)
        self.assertEqual(result.failures, [
            "path evidence unavailable: ENG-1 (git history unavailable)",
            "path evidence unavailable: ENG-2 (GitHub unavailable)",
            "path history unreadable: ENG-3",
        ])
        self.assertEqual(result.changes, [applied("ENG-4", "In Review", "In Staging", 4)])
        self.assertEqual(linear.writes, [("status", "ENG-4", "In Staging")])

    def test_listing_failure_stops_the_run(self):
        linear = FakeLinear(issue("ENG-1", "In Review"))
        github = FakeGitHub()
        github.listing_fails = True
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([], [], ["run stopped: GitHub unavailable"]))
        self.assertEqual(linear.writes, [])

    def test_refused_token_stops_the_run_and_keeps_its_writes(self):
        r = self.repo
        github = FakeGitHub([r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=2)),
                             r.feature(2, "Fixes ENG-2", NOW - timedelta(hours=1))])
        linear = FakeLinear(issue("ENG-1", "In Review"), issue("ENG-2", "In Review"))
        linear.down_after_writes, linear.failure = 1, sa.LinearAuthError
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "In Staging", 1)], [],
                                              ["run stopped: Linear token unavailable"]))

    def test_prs_listed_before_the_fetch(self):
        github = FakeGitHub([self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=1))])
        listed_at_fetch = []

        class WatchedGit(sa.Git):
            def fetch(self, branches):
                listed_at_fetch.append(list(github.calls))
                super().fetch(branches)

        result = sa.run(THREE_ROWS, FakeLinear(issue("ENG-1", "In Review")), github, WatchedGit(self.repo.work),
                        REPO, NOW)
        self.assertEqual(listed_at_fetch, [[("merged_prs", NOW - timedelta(days=30)), ("open_prs",)]])
        self.assertEqual(result.changes, [applied("ENG-1", "In Review", "In Staging", 1)])


class ParentTests(RunTestCase):
    def test_parent_waits_for_unmerged_sibling(self):
        r = self.repo
        children = ("ENG-11", "ENG-12", "ENG-13")
        linear = FakeLinear(parent("ENG-10", "In Progress", children), *(issue(c, "In Review") for c in children),
                            project=["ENG-10", *children])
        github = FakeGitHub([r.feature(11, "Fixes ENG-11", NOW - timedelta(hours=3)),
                             r.feature(12, "Fixes ENG-12", NOW - timedelta(hours=2), body="Fixes ENG-10")],
                            [open_pr(13, "Fixes ENG-13", NOW - timedelta(days=1))])
        first = self.sweep(linear, github)
        self.assertEqual(first.changes, [applied("ENG-11", "In Review", "In Staging", 11),
                                         applied("ENG-12", "In Review", "In Staging", 12)])
        self.assertEqual(first.reports, ["parent ahead of sub-issues: ENG-10"])

        github.opened = []
        github.merged.append(r.feature(13, "Fixes ENG-13", NOW + timedelta(hours=1)))
        second = self.sweep(linear, github, now=NOW + timedelta(hours=2))
        self.assertEqual(second.changes, [applied("ENG-10", "In Progress", "In Staging", 12),
                                          applied("ENG-13", "In Review", "In Staging", 13)])
        self.assertEqual(second.reports, [])

    def test_parent_with_old_completed_child_moves(self):
        r = self.repo
        old = r.feature(21, "Fixes ENG-21", NOW - timedelta(days=60))  # not in the listing
        sibling = r.feature(22, "Fixes ENG-22", NOW - timedelta(days=1))
        linear = FakeLinear(parent("ENG-20", "In Progress", ("ENG-21", "ENG-22")), issue("ENG-21", "Done"),
                            issue("ENG-22", "In Review"), project=["ENG-20"])
        linear.history_of["ENG-21"] = [change(NOW - timedelta(days=60), "In Review", "Done")]
        result = self.sweep(linear, FakeGitHub([old, sibling]))
        self.assertEqual(result.changes, [applied("ENG-20", "In Progress", "In Staging", 22),
                                          applied("ENG-22", "In Review", "In Staging", 22)])

    def test_parent_without_sub_issues_moves_on_its_own_pr(self):
        own = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=1))
        linear = FakeLinear(parent("ENG-1", "In Progress", ()), project=["ENG-1"])
        result = self.sweep(linear, FakeGitHub([own]))
        self.assertEqual(result.changes, [applied("ENG-1", "In Progress", "In Staging", 1)])

    def test_all_canceled_parent_reported(self):
        linear = FakeLinear(parent("ENG-1", "In Progress", ("ENG-2", "ENG-3")), issue("ENG-2", "Canceled"),
                            issue("ENG-3", "Canceled"), project=["ENG-1"])
        result = self.sweep(linear, FakeGitHub())
        self.assertEqual(result, sa.RunResult([], ["parent sub-issues all canceled: ENG-1"], []))
        self.assertEqual(linear.writes, [])

    def test_sub_issue_merged_in_another_repository_counts(self):
        sibling = self.repo.feature(22, "Fixes ENG-22", NOW - timedelta(hours=1))
        # ENG-21 has no PR here; it sits at In QA, another repository's path status on the team.
        linear = FakeLinear(parent("ENG-20", "In Progress", ("ENG-21", "ENG-22")), issue("ENG-21", "In QA"),
                            issue("ENG-22", "In Review"), project=["ENG-20"])
        shared = contract(THREE_ROWS.steps, release=THREE_ROWS.release, also_merged={"In QA"})
        result = self.sweep(linear, FakeGitHub([sibling]), shared)
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Staging", 22),
                                               applied("ENG-22", "In Review", "In Staging", 22)], [], []))

    def test_foreign_to_spec_parent_is_not_moved(self):
        r = self.repo
        children = ("ENG-41", "ENG-42")
        foreign = issue("ENG-40", "In Progress", labels=("agent",), description=SPEC.replace("/org/a/", "/org/b/"),
                        children=children)
        linear = FakeLinear(foreign, *(issue(c, "In Review") for c in children), project=["ENG-40", *children])
        github = FakeGitHub([r.feature(41, "Fixes ENG-41", NOW - timedelta(hours=3)),
                             r.feature(42, "Fixes ENG-42", NOW - timedelta(hours=2))])
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([applied("ENG-41", "In Review", "In Staging", 41),
                                               applied("ENG-42", "In Review", "In Staging", 42)],
                                              ["spec in another repository: ENG-40"], []))

    def test_foreign_to_spec_parent_not_reported_while_a_sub_issue_is_open(self):
        r = self.repo
        children = ("ENG-41", "ENG-42")
        foreign = issue("ENG-40", "In Progress", labels=("agent",), description=SPEC.replace("/org/a/", "/org/b/"),
                        children=children)
        linear = FakeLinear(foreign, issue("ENG-41", "In Review"), issue("ENG-42", "In Progress"),
                            project=["ENG-40", *children])
        result = self.sweep(linear, FakeGitHub([r.feature(41, "Fixes ENG-41", NOW - timedelta(hours=3))]))
        self.assertEqual(result, sa.RunResult([applied("ENG-41", "In Review", "In Staging", 41)], [], []))

    def test_foreign_to_spec_parent_at_a_path_status_is_not_moved(self):
        r = self.repo
        feature = r.feature(41, "Fixes ENG-41", NOW - timedelta(hours=4))
        promotion = r.promote(43, NOW - timedelta(hours=3))
        foreign = issue("ENG-40", "In Staging", labels=("agent",), description=SPEC.replace("/org/a/", "/org/b/"),
                        children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "In Staging"), project=["ENG-40", "ENG-41"])
        linear.history_of["ENG-40"] = [change(NOW - timedelta(hours=2), "In Progress", "In Staging")]
        # org/b's own PR put it at In Staging, so it is org/b's to move.
        linear.attached["ENG-40"] = [pr_attachment(9, repository="org/b", merged_at=NOW - timedelta(hours=2))]
        result = self.sweep(linear, FakeGitHub([feature, promotion]))
        self.assertEqual(result.changes, [applied("ENG-41", "In Staging", "In Main", 41)])
        self.assertNotIn("spec in another repository: ENG-40", result.reports)

    def test_issue_with_its_own_pr_and_an_open_sub_issue_is_promoted(self):
        r = self.repo
        own = r.feature(1, "Fixes ENG-1", NOW - timedelta(hours=4))
        promotion = r.promote(3, NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-1", "In Staging", children=("ENG-2",)), issue("ENG-2", "Todo"),
                            project=["ENG-1", "ENG-2"])
        linear.history_of["ENG-1"] = [change(NOW - timedelta(hours=4), "In Review", "In Staging")]
        result = self.sweep(linear, FakeGitHub([own, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Staging", "In Main", 1)], [], []))

    def test_approval_from_outside_the_order_is_not_a_hold(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=1), "Needs Human", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31)], [], []))

    def test_approved_parent_moved_back_after_approval_is_held(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=2), "Needs Human", "In Main"),
                                       change(NOW - timedelta(hours=1), "In Main", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([], ["path held: ENG-30 (moved back to In Staging)"], []))
        self.assertEqual(linear.writes, [])

    def _approved_with_part_of(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31\n\nPart of ENG-30", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        return FakeGitHub([first, promotion])

    def test_part_of_attachment_does_not_stop_an_approved_parent(self):
        github = self._approved_with_part_of()
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Staging"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=2), "In Progress", "In Staging")]
        linear.attached["ENG-30"] = [pr_attachment(31, merged_at=NOW - timedelta(hours=4))]
        result = self.sweep(linear, github)
        self.assertEqual(result.changes, [applied("ENG-30", "In Staging", "In Main", 31),
                                          applied("ENG-31", "In Staging", "In Main", 31)])

    def test_to_spec_parent_closed_by_hand_with_a_part_of_attachment_is_not_held(self):
        github = self._approved_with_part_of()
        linear = FakeLinear(parent("ENG-30", "In Staging", ("ENG-31",)), issue("ENG-31", "In Main"),
                            project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=2), "Needs Human", "In Staging")]
        linear.attached["ENG-30"] = [pr_attachment(31, merged_at=NOW - timedelta(hours=4))]
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31)], [], []))

    def test_another_repositorys_path_record_with_a_part_stops_an_approved_parent(self):
        github = self._approved_with_part_of()
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Staging"), project=["ENG-30", "ENG-31"])
        linear.attached["ENG-30"] = [record("org/b", "In Staging", NOW - timedelta(hours=2))]
        result = self.sweep(linear, github)
        self.assertNotIn("ENG-30", [change.identifier for change in result.changes])

    def test_path_record_with_a_part_elsewhere_stops_a_parent_this_repository_does_not_touch(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.attached["ENG-30"] = [record("org/b", "In Staging", NOW - timedelta(hours=2))]
        self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(linear.writes, [])

    def test_part_of_pr_that_closes_no_sub_issue_is_not_the_parents_own(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=5))
        notes = r.feature(32, "Update the notes\n\nPart of ENG-30", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.attached["ENG-30"] = [pr_attachment(32, merged_at=NOW - timedelta(hours=4))]
        self.sweep(linear, FakeGitHub([first, notes, promotion]))
        self.assertIn(("status", "ENG-30", "In Main"), linear.writes)

    def _approved_with_attached(self, body, number=32, repository=REPO, status="merged", spec=False):
        """ENG-30 approved at In Staging, ENG-31 at In Main, and one more PR attached to ENG-30."""
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=5))
        prs = [first]
        if repository == REPO and status == "merged":
            prs.append(r.feature(number, body, NOW - timedelta(hours=4)))
        prs.append(r.promote(33, NOW - timedelta(hours=3)))
        opened = [open_pr(number, body, NOW - timedelta(hours=1))] if repository == REPO and status == "open" else []
        if spec:
            parent_issue = parent("ENG-30", "In Staging", ("ENG-31",))
        else:
            parent_issue = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(parent_issue, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=2), "Needs Human", "In Staging")]
        merged_at = NOW - timedelta(hours=4) if status == "merged" else None
        linear.attached["ENG-30"] = [pr_attachment(number, repository=repository, status=status, merged_at=merged_at)]
        return linear, self.sweep(linear, FakeGitHub(prs, opened=opened))

    def test_part_of_in_every_list_form_is_a_sub_issues_pr(self):
        for body in ("Update the notes\n\nPart of [ENG-30](https://linear.app/x/issue/ENG-30)",
                     "Update the notes\n\nPart of: ENG-30", "Update the notes\n\nPart of ENG-29, ENG-30",
                     "Update the notes\n\nPart of https://linear.app/x/issue/ENG-30/slug",
                     "Update the notes\n\nPart of:\nENG-30"):
            with self.subTest(body=body):
                linear, result = self._approved_with_attached(body)
                self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31)], [], []))

    def test_part_of_across_a_blank_line_is_not_a_sub_issues_pr(self):
        linear, result = self._approved_with_attached("This is the last part of\n\nENG-30, done here")
        self.assertEqual(result.reports, ["parent not followed: ENG-30 (PR #32)"])
        self.assertEqual(linear.writes, [])

    def test_pr_closing_a_sub_issue_is_a_sub_issues_pr(self):
        linear, result = self._approved_with_attached("Fixes ENG-31 too\n\nRefs ENG-30")
        self.assertEqual(result.changes, [applied("ENG-30", "In Staging", "In Main", 32)])

    def test_revert_pr_attached_to_a_parent_is_not_its_own(self):
        linear, result = self._approved_with_attached('Revert "Fixes ENG-31"')
        self.assertIn(("status", "ENG-30", "In Main"), linear.writes)

    def test_parents_own_pr_without_a_closing_word_is_reported(self):
        for status in ("merged", "open"):
            with self.subTest(status=status):
                linear, result = self._approved_with_attached("Refs ENG-30", status=status)
                self.assertEqual(result, sa.RunResult([], ["parent not followed: ENG-30 (PR #32)"], []))

    def test_open_pr_elsewhere_stops_an_approved_parent(self):
        linear, result = self._approved_with_attached("", number=9, repository="org/b", status="open")
        self.assertEqual(linear.writes, [])

    def test_to_spec_parent_approved_by_hand_with_a_refs_pr_is_not_held(self):
        linear, result = self._approved_with_attached("Refs ENG-30", spec=True)
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31)], [], []))

    def test_parent_before_the_path_is_not_followed_even_in_scope(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=6))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Progress", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.attached["ENG-30"] = [record(REPO, None, NOW - timedelta(hours=6), no_part=True)]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([], [], []))

    def test_foreign_parent_moved_back_during_the_run_is_reported_once(self):
        r = self.repo
        first = r.feature(41, "Fixes ENG-41", NOW - timedelta(hours=4))
        promotion = r.promote(43, NOW - timedelta(hours=3))
        foreign = issue("ENG-40", "In Staging", labels=("agent",), description=SPEC.replace("/org/a/", "/org/b/"),
                        children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "In Main"), project=["ENG-40", "ENG-41"])
        linear.history_of["ENG-40"] = [change(NOW - timedelta(hours=1), "Needs Human", "In Staging")]
        linear.moves["ENG-40"] = S["In Progress"]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result.reports.count("spec in another repository: ENG-40"), 1)

    def test_foreign_spec_owner_compares_case_insensitively(self):
        spec = SPEC.replace("/org/a/", "/Org/B/")
        foreign = issue("ENG-40", "In Review", labels=("agent",), description=spec, children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "Done"), project=["ENG-40", "ENG-41"])
        linear.attached["ENG-40"] = [pr_attachment(9, repository="org/b", status="open")]
        self.assertEqual(self.sweep(linear, FakeGitHub()).reports, [])

    def test_foreign_parent_outside_the_project_gets_no_note(self):
        r = self.repo
        first = r.feature(41, "Fixes ENG-41", NOW - timedelta(hours=4))
        promotion = r.promote(43, NOW - timedelta(hours=3))
        foreign = issue("ENG-40", "In Staging", labels=("agent",), description=SPEC.replace("/org/a/", "/org/b/"),
                        children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "In Staging"), project=["ENG-41"])
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-41", "In Staging", "In Main", 41)], [], []))

    def test_approved_parent_moved_back_through_needs_human_is_held(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(minutes=50), "Needs Human", "In Main"),
                                       change(NOW - timedelta(minutes=40), "In Main", "Needs Human"),
                                       change(NOW - timedelta(minutes=30), "Needs Human", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([], ["path held: ENG-30 (moved back to In Staging)"], []))

    def test_approved_parent_moved_back_with_no_from_status_is_held(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [sa.Change(NOW - timedelta(minutes=50), None, S["In Main"]),
                                       sa.Change(NOW - timedelta(minutes=30), None, S["In Staging"])]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([], ["path held: ENG-30 (moved back to In Staging)"], []))

    def test_parent_outside_the_configured_project_is_not_followed(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Staging"), project=["ENG-31"])
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result.changes, [applied("ENG-31", "In Staging", "In Main", 31)])

    def test_foreign_spec_report_reads_a_sub_issue_outside_the_project(self):
        spec = SPEC.replace("/org/a/", "/org/b/")
        foreign = issue("ENG-40", "In Progress", labels=("agent",), description=spec, children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "Done"), project=["ENG-40"])
        result = self.sweep(linear, FakeGitHub())
        self.assertEqual(result.reports, ["spec in another repository: ENG-40"])

    def test_foreign_spec_report_skips_a_parent_the_spec_repository_works(self):
        spec = SPEC.replace("/org/a/", "/org/b/")
        foreign = issue("ENG-40", "In Review", labels=("agent",), description=spec, children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "Done"), project=["ENG-40", "ENG-41"])
        linear.attached["ENG-40"] = [pr_attachment(9, repository="org/b", status="open")]
        result = self.sweep(linear, FakeGitHub())
        self.assertEqual(result.reports, [])

    def test_own_pr_linked_without_a_closing_word_is_not_an_approval(self):
        own = self.repo.feature(5, "Refactor the widget", NOW - timedelta(hours=4))
        linear = FakeLinear(issue("ENG-30", "In Staging", children=("ENG-31",)), issue("ENG-31", "Done"),
                            project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=4), "In Review", "In Staging")]
        linear.attached["ENG-30"] = [pr_attachment(5, merged_at=NOW - timedelta(hours=4))]
        result = self.sweep(linear, FakeGitHub([own]))
        self.assertEqual(linear.writes, [])
        self.assertEqual(result.failures, [])

    def test_own_open_pr_stops_an_approved_parent(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        github = FakeGitHub([first, promotion], opened=[open_pr(35, "Fixes ENG-30", NOW - timedelta(hours=1))])
        self.sweep(linear, github)
        self.assertNotIn(("status", "ENG-30", "In Main"), linear.writes)

    def test_reopened_parent_approved_again_follows(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=9))
        promotion = r.promote(33, NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-30", "In Staging", children=("ENG-31",)), issue("ENG-31", "In Main"),
                            project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=8), "In Progress", "Done"),
                                       change(NOW - timedelta(hours=7), "Done", "In Progress"),
                                       change(NOW - timedelta(hours=6), "In Progress", "Needs Human"),
                                       change(NOW - timedelta(hours=5), "Needs Human", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31)], [], []))

    def test_closed_pr_or_no_part_record_elsewhere_does_not_stop_an_approved_parent(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        for attachment in (pr_attachment(9, repository="org/b", status="closed"),
                           record("org/b", None, NOW - timedelta(hours=2), no_part=True)):
            with self.subTest(attachment=attachment["url"]):
                human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
                linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
                linear.attached["ENG-30"] = [attachment]
                self.sweep(linear, FakeGitHub([first, promotion]))
                self.assertIn(("status", "ENG-30", "In Main"), linear.writes)

    def test_foreign_spec_report_survives_attachments_from_before_a_rename(self):
        feature = self.repo.feature(41, "Fixes ENG-41\n\nPart of ENG-40", NOW - timedelta(hours=3))
        spec = SPEC.replace("/org/a/", "/org/b/")
        foreign = issue("ENG-40", "In Progress", labels=("agent",), description=spec, children=("ENG-41", "ENG-42"))
        linear = FakeLinear(foreign, issue("ENG-41", "In Review"), issue("ENG-42", "Done"),
                            project=["ENG-40", "ENG-41", "ENG-42"])
        linear.attached["ENG-40"] = [pr_attachment(7, repository="org/b", merged_at=NOW - timedelta(days=9)),
                                     pr_attachment(41, merged_at=NOW - timedelta(hours=3))]
        result = self.sweep(linear, FakeGitHub([feature]))
        self.assertIn("spec in another repository: ENG-40", result.reports)

    def test_foreign_spec_report_sub_issue_rules(self):
        spec = SPEC.replace("/org/a/", "/org/b/")

        def foreign(identifier, children, status="In Progress"):
            return issue(identifier, status, labels=("agent",), description=spec, children=children)

        linear = FakeLinear(
            foreign("ENG-40", ("ENG-41", "ENG-42", "ENG-43", "ENG-99")),  # one merged, the rest skipped
            issue("ENG-41", "Done"), issue("ENG-42", "Canceled"),
            issue("ENG-43", "In Progress", labels=("scope:release",)),
            foreign("ENG-50", ("ENG-51",)), issue("ENG-51", "Canceled"),  # all canceled
            foreign("ENG-60", ()),  # no sub-issues
            foreign("ENG-70", ("ENG-71",), status="Canceled"), issue("ENG-71", "Done"),  # closed parent
            foreign("ENG-80", ("ENG-81",)), issue("ENG-81", "Done"),  # PRs that do not stop the report
            project=["ENG-40", "ENG-41", "ENG-42", "ENG-43", "ENG-50", "ENG-51", "ENG-60", "ENG-70", "ENG-71",
                     "ENG-80", "ENG-81"])
        linear.attached["ENG-80"] = [pr_attachment(8, repository="org/c", status="open"),
                                     pr_attachment(9, repository="org/b", status="closed")]
        result = self.sweep(linear, FakeGitHub())
        self.assertEqual(sorted(line for line in result.reports if line.startswith("spec in another")),
                         ["spec in another repository: ENG-40", "spec in another repository: ENG-80"])

    def test_foreign_spec_report_never_fails_the_run(self):
        class Unreadable(FakeLinear):
            def attachments(self, issue_id):
                if issue_id == "id-ENG-40":
                    raise sa.LinearUnavailable("Linear is down")
                return super().attachments(issue_id)

        spec = SPEC.replace("/org/a/", "/org/b/")
        foreign = issue("ENG-40", "In Progress", labels=("agent",), description=spec, children=("ENG-41",))
        result = self.sweep(Unreadable(foreign, issue("ENG-41", "Done"), project=["ENG-40", "ENG-41"]), FakeGitHub())
        self.assertEqual(result, sa.RunResult([], [], []))

    def test_approved_foreign_parent_follows_and_is_reported(self):
        r = self.repo
        feature = r.feature(41, "Fixes ENG-41", NOW - timedelta(hours=4))
        promotion = r.promote(43, NOW - timedelta(hours=3))
        foreign = issue("ENG-40", "In Staging", labels=("agent",), description=SPEC.replace("/org/a/", "/org/b/"),
                        children=("ENG-41",))
        linear = FakeLinear(foreign, issue("ENG-41", "In Staging"), project=["ENG-40", "ENG-41"])
        linear.history_of["ENG-40"] = [change(NOW - timedelta(hours=2), "In Progress", "In Staging")]
        result = self.sweep(linear, FakeGitHub([feature, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-40", "In Staging", "In Main", 41),
                                               applied("ENG-41", "In Staging", "In Main", 41)],
                                              ["spec in another repository: ENG-40"], []))

    def test_parent_on_the_path_by_another_repositorys_pr_is_not_moved(self):
        r = self.repo
        feature = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Staging"), project=["ENG-30", "ENG-31"])
        linear.attached["ENG-30"] = [pr_attachment(9, repository="org/b", merged_at=NOW - timedelta(hours=2))]
        result = self.sweep(linear, FakeGitHub([feature, promotion]))
        self.assertEqual(result.changes, [applied("ENG-31", "In Staging", "In Main", 31)])

    def test_approval_after_an_earlier_move_back_clears_the_hold(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Main"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=2), "Needs Human", "In Review"),
                                       change(NOW - timedelta(hours=1), "In Review", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31)], [], []))

    def test_approval_into_a_later_path_status_is_not_a_hold(self):
        human = issue("ENG-30", "In Main", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "Done"), project=["ENG-30", "ENG-31"])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=1), "Needs Human", "In Main")]
        linear.history_of["ENG-31"] = [change(NOW - timedelta(hours=2), "In Main", "Done")]
        result = self.sweep(linear, FakeGitHub())
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Main", "Done")], [], []))

    def test_foreign_spec_report_skips_merged_and_release_parents_and_off_path_prs(self):
        r = self.repo
        git(r.work, "checkout", "-q", "-b", "scratch", "staging")
        off_path = r.feature(51, "Fixes ENG-51", NOW - timedelta(hours=3), base="scratch")
        spec = SPEC.replace("/org/a/", "/org/b/")
        shared = contract(THREE_ROWS.steps, release=THREE_ROWS.release, also_merged={"In QA"})
        linear = FakeLinear(
            issue("ENG-40", "In QA", labels=("agent",), description=spec, children=("ENG-41",)),
            issue("ENG-41", "In QA"),
            issue("ENG-50", "In Progress", labels=("agent",), description=spec, children=("ENG-51",)),
            issue("ENG-51", "In Progress"),
            issue("ENG-60", "In Progress", labels=("agent", "scope:release"), description=spec, children=("ENG-61",)),
            issue("ENG-61", "Done"),
            project=["ENG-40", "ENG-41", "ENG-50", "ENG-51", "ENG-60", "ENG-61"])
        result = self.sweep(linear, FakeGitHub([off_path]), shared)
        self.assertEqual([line for line in result.reports if line.startswith("spec in another")], [])

    def test_other_parent_before_the_entry_step_waits_for_a_person(self):
        r = self.repo
        children = ("ENG-31", "ENG-32")
        human = issue("ENG-30", "In Progress", description="A parent a human wrote.", children=children)
        linear = FakeLinear(human, *(issue(c, "In Review") for c in children), project=["ENG-30", *children])
        github = FakeGitHub([r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=3)),
                             r.feature(32, "Fixes ENG-32", NOW - timedelta(hours=2))])
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([applied("ENG-31", "In Review", "In Staging", 31),
                                               applied("ENG-32", "In Review", "In Staging", 32)], [], []))

    def test_approved_parent_follows_its_sub_issues(self):
        r = self.repo
        children = ("ENG-31", "ENG-32")
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        second = r.feature(32, "Fixes ENG-32", NOW - timedelta(hours=3))
        promotion = r.promote(33, NOW - timedelta(hours=1))
        # A person approved the parent at the entry step after its last sub-issue merged.
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=children)
        linear = FakeLinear(human, *(issue(c, "In Staging") for c in children), project=["ENG-30", *children])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=2), "In Progress", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, second, promotion]))
        self.assertEqual(result.changes, [applied("ENG-30", "In Staging", "In Main", 32),
                                          applied("ENG-31", "In Staging", "In Main", 31),
                                          applied("ENG-32", "In Staging", "In Main", 32)])

    def test_approved_parent_waits_for_its_slowest_sub_issue(self):
        r = self.repo
        children = ("ENG-31", "ENG-32")
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        second = r.feature(32, "Fixes ENG-32", NOW - timedelta(hours=2))  # after the promotion
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=children)
        linear = FakeLinear(human, issue("ENG-31", "In Main"), issue("ENG-32", "In Staging"),
                            project=["ENG-30", *children])
        linear.history_of["ENG-30"] = [change(NOW - timedelta(hours=1), "In Progress", "In Staging")]
        result = self.sweep(linear, FakeGitHub([first, promotion, second]))
        self.assertEqual(result.changes, [])
        self.assertEqual(linear.writes, [])

    def test_release_scope_sub_issue_does_not_cap_the_parent(self):
        r = self.repo
        # ENG-39 is a release-scope sub-issue at Backlog: off the path, so it never holds the parent back.
        linear = FakeLinear(parent("ENG-30", "In Progress", ("ENG-31", "ENG-39")), issue("ENG-31", "In Review"),
                            issue("ENG-39", "Backlog", labels=("scope:release",)), project=["ENG-30", "ENG-31"])
        github = FakeGitHub([r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=3)),
                             r.feature(30, "Fixes ENG-30", NOW - timedelta(hours=2))])
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Progress", "In Staging", 30),
                                               applied("ENG-31", "In Review", "In Staging", 31)], [], []))
        self.assertEqual(linear.writes, [("status", "ENG-30", "In Staging"), ("status", "ENG-31", "In Staging")])

    def test_parent_with_only_release_scope_sub_issues_moves_on_its_own_pr(self):
        own = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=1))
        linear = FakeLinear(parent("ENG-1", "In Progress", ("ENG-9",)),
                            issue("ENG-9", "Backlog", labels=("scope:release",)), project=["ENG-1"])
        result = self.sweep(linear, FakeGitHub([own]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Progress", "In Staging", 1)], [], []))
        self.assertEqual(linear.writes, [("status", "ENG-1", "In Staging")])

    def test_parent_cap_never_lifts_a_spanning_hold(self):
        child = self.repo.feature(11, "Fixes ENG-11", NOW - timedelta(hours=1), body="Part of ENG-10")
        linear = FakeLinear(parent("ENG-10", "In Progress", ("ENG-11",)), issue("ENG-11", "In Review"),
                            project=["ENG-10"])
        # The PR that closes the parent is open in org/b.
        linear.attached["ENG-10"] = [pr_attachment(11, merged_at=child.merged_at),
                                     pr_attachment(5, "org/b", status="open")]
        result = self.sweep(linear, FakeGitHub([child]))
        self.assertEqual(result, sa.RunResult([applied("ENG-11", "In Review", "In Staging", 11)], [], []))
        self.assertEqual(linear.writes, [("record", "ENG-10", record("org/a", None, NOW, no_part=True)),
                                         ("status", "ENG-11", "In Staging")])

    def test_kept_part_record_holds_the_parent(self):
        r = self.repo
        old = r.feature(1, "Fixes ENG-20", NOW - timedelta(days=41))  # the parent's own PR, out of the listing
        child = r.feature(21, "Fixes ENG-21", NOW - timedelta(hours=1))
        b_merged = NOW - timedelta(hours=2)
        linear = FakeLinear(parent("ENG-20", "In Progress", ("ENG-21",)), issue("ENG-21", "In Review"),
                            project=["ENG-20"])
        # The integration does not cover this repository; its record from an earlier run shows a part.
        linear.attached["ENG-20"] = [record("org/a", "In Staging", NOW - timedelta(days=40)),
                                     pr_attachment(6, "org/b", merged_at=b_merged),
                                     record("org/b", None, b_merged + timedelta(minutes=5), no_part=True)]
        result = self.sweep(linear, FakeGitHub([old, child]))
        self.assertEqual(result, sa.RunResult([applied("ENG-21", "In Review", "In Staging", 21)], [], []))
        self.assertEqual(linear.writes, [("status", "ENG-21", "In Staging")])

    def test_parent_cap_moves_a_spanning_parent_no_repository_closes(self):
        child = self.repo.feature(21, "Fixes ENG-21", NOW - timedelta(hours=1), body="Part of ENG-20")
        b_merged = NOW - timedelta(hours=2)
        linear = FakeLinear(parent("ENG-20", "In Progress", ("ENG-21",)), issue("ENG-21", "In Review"),
                            project=["ENG-20"])
        # org/b's PR only contributes to the parent, and its record says so.
        linear.attached["ENG-20"] = [pr_attachment(21, merged_at=child.merged_at),
                                     pr_attachment(6, "org/b", merged_at=b_merged),
                                     record("org/b", None, b_merged + timedelta(minutes=5), no_part=True)]
        result = self.sweep(linear, FakeGitHub([child]))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Staging", 21),
                                               applied("ENG-21", "In Review", "In Staging", 21)], [], []))


class SpanningTests(RunTestCase):
    def test_spanning_issue_writes_record_and_waits(self):
        mine = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-1", "In Review"))
        linear.attached["ENG-1"] = [pr_attachment(1, merged_at=mine.merged_at),
                                    pr_attachment(5, "org/b", status="open")]
        github = FakeGitHub([mine])
        first = self.sweep(linear, github)
        record = sa.encode_record(sa.PathRecord("org/a", "In Staging", False, False, NOW))
        self.assertEqual(record["url"], sa.record_url("org/a"))
        self.assertEqual((first.changes, linear.writes), ([], [("record", "ENG-1", record)]))

        # org/b's PR merges and its Action records its part at its last step. Forty days on, PR #1 is
        # outside the lookback, so only this repository's record keeps the issue in scope.
        b_merged = NOW + timedelta(days=1)
        linear.attached["ENG-1"][1] = pr_attachment(5, "org/b", merged_at=b_merged)
        linear.attached["ENG-1"].append(
            sa.encode_record(sa.PathRecord("org/b", "Done", True, False, b_merged + timedelta(minutes=10))))
        later = NOW + timedelta(days=40)
        second = self.sweep(linear, github, now=later)
        self.assertIn(("issues_with_attachment", sa.record_url("org/a")), linear.calls)
        self.assertEqual(second.changes, [applied("ENG-1", "In Review", "In Staging", 1)])
        self.assertEqual(linear.writes[1:], [
            ("record", "ENG-1", sa.encode_record(sa.PathRecord("org/a", "In Staging", False, False, later))),
            ("status", "ENG-1", "In Staging"),
        ])
        self.assertEqual((first.reports, second.reports), ([], []))

    def test_open_closing_pr_is_a_part_not_no_part(self):
        # Linear lists only org/b's PR: the integration does not cover this repository, whose Fixes PR is open.
        opened = open_pr(2, "Fixes ENG-1", NOW - timedelta(days=3, hours=1))
        b_merged = NOW - timedelta(days=1)
        linear = FakeLinear(issue("ENG-1", "In Staging"))
        linear.attached["ENG-1"] = [pr_attachment(5, "org/b", merged_at=b_merged),
                                    record("org/b", "In Staging", b_merged + timedelta(minutes=5))]
        result = self.sweep(linear, FakeGitHub(opened=[opened]))
        self.assertEqual(linear.writes, [("record", "ENG-1", record("org/a", None, NOW))])  # no step reached, a part
        self.assertEqual(result, sa.RunResult([], ["path open PR: ENG-1 (PR #2, open 3 days)",
                                                   "path ahead of evidence: ENG-1"], []))

    def test_closed_unmerged_pr_leaves_no_part(self):
        # The integration does not cover this repository: Linear lists only org/b's PR.
        opened = open_pr(2, "Fixes ENG-1", NOW - timedelta(days=3, hours=1))
        b_merged = NOW - timedelta(days=4)
        b_record = sa.PathRecord("org/b", "In Staging", False, False, b_merged + timedelta(minutes=5))
        linear = FakeLinear(issue("ENG-1", "In Staging"))
        linear.attached["ENG-1"] = [pr_attachment(5, "org/b", merged_at=b_merged), sa.encode_record(b_record)]
        github = FakeGitHub(opened=[opened])
        first = self.sweep(linear, github)

        def org_b_view():
            attachments = linear.attached["ENG-1"]
            return sa.spanning_target("ENG-1", b_record, sa.decode_records(attachments), sa.linked_prs(attachments))

        stepless_part = org_b_view()
        github.opened = []  # PR #2 closes unmerged
        later = NOW + timedelta(days=1)
        second = self.sweep(linear, github, now=later)
        self.assertEqual(first, sa.RunResult([], ["path open PR: ENG-1 (PR #2, open 3 days)",
                                                  "path ahead of evidence: ENG-1"], []))
        self.assertEqual(second, sa.RunResult([], [], []))
        self.assertEqual(linear.writes, [("record", "ENG-1", record("org/a", None, NOW)),
                                         ("record", "ENG-1", record("org/a", None, later, no_part=True))])
        self.assertEqual(stepless_part, (None, "spans repositories: paths disagree: ENG-1"))
        self.assertEqual(org_b_view(), ("In Staging", None))

    def test_spanning_holds_report_only_their_reason(self):
        r = self.repo
        behind = r.feature(1, "Fixes ENG-1", NOW - timedelta(days=2))
        promotion = r.promote(9, NOW - timedelta(days=1))
        staged = [r.feature(n, f"Fixes ENG-{n}", NOW - timedelta(hours=5 - n)) for n in (2, 3, 4)]
        b_merged = NOW - timedelta(hours=6)
        linear = FakeLinear(issue("ENG-1", "In Staging"), issue("ENG-2", "In Main"), issue("ENG-3", "In Staging"),
                            issue("ENG-4", "In Staging"))
        linear.attached = {
            "ENG-1": [pr_attachment(5, "org/b", status="open")],  # behind this repository's In Main evidence
            "ENG-2": [pr_attachment(6, "org/b", status="open")],  # past this repository's In Staging evidence
            "ENG-3": [pr_attachment(7, "org/b", merged_at=b_merged),
                      record("org/b", "In Main", b_merged + timedelta(minutes=5))],  # a part at another status
            "ENG-4": [pr_attachment(8, "org/b", merged_at=b_merged)],  # org/b has written no record
        }
        result = self.sweep(linear, FakeGitHub([behind, promotion, *staged]))
        self.assertEqual(result.reports, ["path ahead of evidence: ENG-2", "spans repositories: paths disagree: ENG-3",
                                          "spans repositories: ENG-4 (no record from org/b)"])
        self.assertEqual((result.changes, result.failures), ([], []))
        self.assertEqual([write[:2] for write in linear.writes],
                         [("record", "ENG-1"), ("record", "ENG-2"), ("record", "ENG-3"), ("record", "ENG-4")])

    def test_another_repositorys_later_merge_ends_a_hold(self):
        mine = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(days=3))
        b_merged = NOW - timedelta(days=1)
        linear = FakeLinear(issue("ENG-1", "In Progress"))
        linear.history_of["ENG-1"] = [
            change(mine.merged_at + timedelta(hours=1), "In Review", "In Staging"),
            change(NOW - timedelta(days=2), "In Staging", "In Progress"),  # org/b's follow-up PR opened
        ]
        linear.attached["ENG-1"] = [pr_attachment(1, merged_at=mine.merged_at),
                                    pr_attachment(5, "org/b", merged_at=b_merged),
                                    record("org/b", "Done", b_merged + timedelta(minutes=5), last=True)]
        result = self.sweep(linear, FakeGitHub([mine]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Progress", "In Staging", 1)], [], []))

    def test_part_record_kept_when_evidence_leaves_the_listing(self):
        # This repository's PR merged 41 days ago, and Linear does not attach it, so this run finds no PR.
        old = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(days=41))
        written = NOW - timedelta(days=40)
        linear = FakeLinear(issue("ENG-1", "In Review"))
        linear.attached["ENG-1"] = [record("org/a", "In Staging", written),
                                    pr_attachment(5, "org/b", merged_at=written - timedelta(hours=1)),
                                    record("org/b", "In Main", written + timedelta(hours=1))]
        result = self.sweep(linear, FakeGitHub([old]))
        self.assertEqual((result, linear.writes), (sa.RunResult([], [], []), []))


class ReadyForDevTests(RunTestCase):
    def test_ready_for_dev_records_line_then_status(self):
        dependency = self.repo.feature(1, "Fixes ENG-1", datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc))
        release = issue("ENG-9", "Backlog", labels=("scope:release",), description=BLOCK, children=("ENG-1",),
                        blockers=("ENG-8",))
        # ENG-8 is another release-scope issue, so it is no implementation dependency.
        linear = FakeLinear(issue("ENG-1", "In Review"), issue("ENG-8", "Backlog", labels=("scope:release",)),
                            release, project=["ENG-9"])
        edited = BLOCK.replace("Release notes.", "Release notes, edited.")
        linear.edits["ENG-9"] = edited  # a person edits the description after the run first reads it
        result = self.sweep(linear, FakeGitHub([dependency]))
        ticked = edited.replace("- [ ] Ready for Dev: ENG-1", "- [x] Ready for Dev: ENG-1 (PR #1, merged 2026-11-03)")
        self.assertEqual(linear.writes, [("status", "ENG-1", "In Staging"), ("description", "ENG-9", ticked),
                                         ("status", "ENG-9", "Ready for Dev")])
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "In Staging", 1),
                                               applied("ENG-9", "Backlog", "Ready for Dev")], [], []))

    def test_needs_human_is_reported_not_overwritten(self):
        dependency = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=5))
        release = issue("ENG-9", "Needs Human", labels=("scope:release",), description=BLOCK, children=("ENG-1",))
        linear = FakeLinear(issue("ENG-1", "In Staging"), release, project=["ENG-9"])
        result = self.sweep(linear, FakeGitHub([dependency]))
        self.assertEqual(linear.writes, [])
        self.assertEqual(result.reports, ["Ready for Dev not recorded: ENG-9 (at Needs Human)"])

    def test_later_stage_ticked_is_reported(self):
        dependency = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=5))
        text = BLOCK.replace("- [ ] Dev Acceptance", "- [x] Dev Acceptance")
        release = issue("ENG-9", "In Progress", labels=("scope:release",), description=text, children=("ENG-1",))
        linear = FakeLinear(issue("ENG-1", "In Staging"), release, project=["ENG-9"])
        result = self.sweep(linear, FakeGitHub([dependency]))
        self.assertEqual(linear.writes, [])
        self.assertEqual(result.reports, ["Ready for Dev not recorded: ENG-9 (Dev Acceptance ticked before Ready for Dev)"])

    def test_a_ticked_line_holds_silently(self):
        dependency = self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=5))
        ticked = BLOCK.replace("- [ ] Ready for Dev: ENG-1", "- [x] Ready for Dev: ENG-1 (PR #1)")
        for status, text in (("Needs Human", ticked),
                             ("In Progress", ticked.replace("- [ ] Dev Acceptance", "- [x] Dev Acceptance"))):
            with self.subTest(status=status):
                release = issue("ENG-9", status, labels=("scope:release",), description=text, children=("ENG-1",))
                linear = FakeLinear(issue("ENG-1", "In Staging"), release, project=["ENG-9"])
                result = self.sweep(linear, FakeGitHub([dependency]))
                self.assertEqual((linear.writes, result.reports), ([], []))


def elsewhere(identifier, name, kind="started", labels=()):
    """A ticket on another team, in no project of this repository: a same-named status has another id."""
    return sa.Issue(id=f"id-{identifier}", identifier=identifier, team_id="team-2",
                    state=sa.State(f"team-2-{name}", name, kind), labels=frozenset(labels), description="",
                    children=(), blockers=())


class CrossRepositoryParentTests(RunTestCase):
    """This repository leads: to-spec parent ENG-20, its own ticket ENG-21, and tickets that land elsewhere."""

    def lead(self, *others, at="In Review"):
        children = ("ENG-21", *(i.identifier for i in others))
        return FakeLinear(parent("ENG-20", "In Progress", children), issue("ENG-21", at), *others,
                          project=["ENG-20", "ENG-21"])

    def promoted(self):
        r = self.repo
        return [r.feature(21, "Fixes ENG-21", NOW - timedelta(hours=4)), r.promote(23, NOW - timedelta(hours=3))]

    def own_ticket(self):
        return applied("ENG-21", "In Review", "In Main", 21)

    def test_sub_issue_on_another_team_counts_by_status_name(self):
        result = self.sweep(self.lead(elsewhere("APP-5", "In Staging")), FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Staging", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_on_another_team_at_a_completed_state_is_at_the_last_step(self):
        result = self.sweep(self.lead(elsewhere("APP-5", "Shipped", "completed")), FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Main", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_at_an_also_merged_status_is_at_the_entry_step(self):
        listed = contract(THREE_ROWS.steps, release=THREE_ROWS.release, also_merged={"In QA"})
        result = self.sweep(self.lead(elsewhere("APP-5", "In QA")), FakeGitHub(self.promoted()), listed)
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Staging", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_at_an_unrecognized_status_holds_the_parent_and_prints_nothing(self):
        result = self.sweep(self.lead(elsewhere("APP-5", "Code Review")), FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([self.own_ticket()], [], []))

    def test_sub_issue_read_as_not_found_is_skipped(self):
        """What a missing app grant can look like: the parent moves with APP-5 open."""
        linear = FakeLinear(parent("ENG-20", "In Progress", ("ENG-21", "APP-5")), issue("ENG-21", "In Review"),
                            project=["ENG-20", "ENG-21"])
        result = self.sweep(linear, FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Main", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_read_refused_fails_the_parent(self):
        class Refused(FakeLinear):
            def issue(self, identifier):
                if identifier == "APP-5":
                    raise sa.LinearUnavailable("Linear refused the read")
                return super().issue(identifier)

        linear = Refused(parent("ENG-20", "In Progress", ("ENG-21", "APP-5")), issue("ENG-21", "In Review"),
                         project=["ENG-20", "ENG-21"])
        result = self.sweep(linear, FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([self.own_ticket()], [], ["Linear unavailable: ENG-20"]))

    def test_branch_carrying_the_parents_identifier_is_evidence_for_the_parent(self):
        """The case decision 7's branch rule avoids: an integration branch named for the parent."""
        integration = dataclasses.replace(self.repo.feature(25, "Haptic channel", NOW - timedelta(hours=2)),
                                          head_ref="eng-20-haptic-channel")
        self.assertEqual(sa.evidence_ids(integration, "ENG"), {"ENG-20"})
        linear = self.lead(elsewhere("APP-5", "In Progress"), at="In Progress")
        result = self.sweep(linear, FakeGitHub([integration]))
        self.assertEqual(result, sa.RunResult([], ["parent ahead of sub-issues: ENG-20"], []))

    def test_leads_parent_at_a_members_status_is_reported_not_advanced(self):
        """The lead's side of two repositories with different paths (decision 7, last bullet)."""
        two_rows = contract((sa.Step("staging", "In Staging"), sa.Step("main", "Done")))
        feature = self.repo.feature(21, "Fixes ENG-21", NOW - timedelta(hours=4))
        linear = FakeLinear(parent("ENG-20", "In Main", ("ENG-21",)), issue("ENG-21", "In Staging"),
                            project=["ENG-20", "ENG-21"])
        result = self.sweep(linear, FakeGitHub([feature]), two_rows)
        self.assertEqual(result, sa.RunResult([], ["path not advanced: ENG-20 (at In Main)"], []))


class MemberTicketTests(RunTestCase):
    def test_pr_linked_from_the_lead_holds_the_ticket_as_spanning(self):
        """The case decision 10 avoids: a spec-only PR in the lead that names the member's ticket."""
        mine = self.repo.feature(41, "Fixes ENG-41", NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-41", "In Review"))
        linear.attached["ENG-41"] = [pr_attachment(41, merged_at=mine.merged_at),
                                     pr_attachment(57, "org/b", status="open")]
        first = self.sweep(linear, FakeGitHub([mine]))
        self.assertEqual(first, sa.RunResult([], [], []))
        self.assertEqual([w[:2] for w in linear.writes], [("record", "ENG-41")])
        linear.attached["ENG-41"][1] = pr_attachment(57, "org/b", merged_at=NOW)
        second = self.sweep(linear, FakeGitHub([mine]), now=NOW + timedelta(hours=1))
        self.assertEqual(second, sa.RunResult([], ["spans repositories: ENG-41 (no record from org/b)"], []))


class CrossTeamBlockerTests(RunTestCase):
    """A release-scope issue whose blocker sits on another team (decision 7, the grant the other way)."""

    def release(self):
        return issue("ENG-9", "Backlog", labels=("scope:release",), description=BLOCK, children=("ENG-1",),
                     blockers=("APP-7",))

    def dependency(self):
        return self.repo.feature(1, "Fixes ENG-1", datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc))

    def test_blocker_read_as_not_found_is_dropped_and_ready_for_dev_is_recorded(self):
        linear = FakeLinear(issue("ENG-1", "In Review"), self.release(), project=["ENG-9"])
        result = self.sweep(linear, FakeGitHub([self.dependency()]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "In Staging", 1),
                                               applied("ENG-9", "Backlog", "Ready for Dev")], [], []))

    def test_readable_open_blocker_on_another_team_holds_ready_for_dev(self):
        linear = FakeLinear(issue("ENG-1", "In Review"), self.release(), elsewhere("APP-7", "In Progress"),
                            project=["ENG-9"])
        result = self.sweep(linear, FakeGitHub([self.dependency()]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "In Staging", 1)], [], []))


DS = ("# Linear project for this folder\n\n- Project: `Design System` (id `proj-ds`)\n"
      "- Shared with other repositories: `no`\n")


class FolderProjectRunTests(RunTestCase):
    """The sweep reads the home project, each folder project a tracked `linear-project.md` names, and
    this repository's to-spec parents wherever they sit."""

    def listings(self, linear):
        return [call for call in linear.calls if call[0] == "project_issues"]

    def one_issue(self, **linear_options):
        """An issue in review whose PR here merged into staging: the run moves it to In Staging."""
        github = FakeGitHub([self.repo.feature(1, "Fixes ENG-1", NOW - timedelta(hours=1))])
        return FakeLinear(issue("ENG-1", "In Review"), **linear_options), github

    MOVED = applied("ENG-1", "In Review", "In Staging", 1)

    def test_no_folder_file_lists_only_the_home_project(self):
        linear, github = self.one_issue(project=["ENG-1"])
        result = self.sweep(linear, github)
        self.assertEqual(self.listings(linear), [("project_issues", "proj-1")])
        self.assertEqual(result, sa.RunResult([self.MOVED], [], []))

    def test_approved_parent_in_a_folder_project_is_followed(self):
        # test_parent_outside_the_configured_project_is_not_followed's parent, in a folder project.
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        human = issue("ENG-30", "In Staging", description="A parent a human wrote.", children=("ENG-31",))
        linear = FakeLinear(human, issue("ENG-31", "In Staging"), folder_projects={"proj-ds": ["ENG-30", "ENG-31"]})
        r.folder_file("ui/linear-project.md", DS)
        result = self.sweep(linear, FakeGitHub([first, promotion]))
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31),
                                               applied("ENG-31", "In Staging", "In Main", 31)], [], []))

    def test_a_project_named_by_two_folders_is_listed_once(self):
        linear, github = self.one_issue(folder_projects={"proj-ds": ["ENG-1"]})
        self.repo.folder_file("ui/linear-project.md", DS)
        self.repo.folder_file("apps/web/linear-project.md", DS)
        result = self.sweep(linear, github)
        self.assertEqual(self.listings(linear), [("project_issues", "proj-1"), ("project_issues", "proj-ds")])
        self.assertEqual(result, sa.RunResult([self.MOVED], [], []))

    def test_a_folder_file_naming_the_home_project_is_redundant(self):
        linear, github = self.one_issue(project=["ENG-1"])
        self.repo.folder_file("ui/linear-project.md", DS.replace("proj-ds", "proj-1"))
        result = self.sweep(linear, github)
        self.assertEqual(self.listings(linear), [("project_issues", "proj-1")])
        self.assertEqual(result, sa.RunResult([self.MOVED], [], []))

    def test_unusable_folder_file_fails_the_run_and_other_issues_move(self):
        linear, github = self.one_issue()
        self.repo.folder_file("ui/linear-project.md", DS.replace("proj-ds", "{{FOLDER_PROJECT_ID}}"))
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult(
            [self.MOVED], [], ["folder project ignored: ui/linear-project.md (placeholder values)"]))
        self.assertEqual(self.listings(linear), [("project_issues", "proj-1")])

    def test_folder_project_linear_does_not_return(self):
        linear, github = self.one_issue(missing={"proj-ds"})
        self.repo.folder_file("ui/linear-project.md", DS)
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([self.MOVED], [], ["folder project not found: ui/linear-project.md"]))

    def test_a_missing_project_named_by_two_folders_is_asked_once_and_named_per_file(self):
        linear, github = self.one_issue(missing={"proj-ds"})
        self.repo.folder_file("ui/linear-project.md", DS)
        self.repo.folder_file("apps/web/linear-project.md", DS)
        result = self.sweep(linear, github)
        self.assertEqual(self.listings(linear), [("project_issues", "proj-1"), ("project_issues", "proj-ds")])
        self.assertEqual(result.failures, ["folder project not found: apps/web/linear-project.md",
                                           "folder project not found: ui/linear-project.md"])

    def test_home_project_not_returned_stops_the_run(self):
        linear, github = self.one_issue(missing={"proj-1"})
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([], [], ["run stopped: home project not found"]))
        self.assertEqual(linear.writes, [])

    def test_an_outage_on_a_folder_listing_stops_the_run(self):
        linear, github = self.one_issue(folder_projects={"proj-ds": []})
        linear.outage = {"proj-ds"}
        self.repo.folder_file("ui/linear-project.md", DS)
        result = self.sweep(linear, github)
        self.assertEqual(result, sa.RunResult([], [], ["run stopped: Linear unavailable"]))
        self.assertEqual(linear.writes, [])

    def test_a_failed_tracked_files_read_stops_the_run(self):
        class NoListing(sa.Git):
            def tracked(self, pathspec):
                raise sa.GitHistoryError("x")

        linear, github = self.one_issue()
        result = sa.run(THREE_ROWS, linear, github, NoListing(self.repo.work), REPO, NOW)
        self.assertEqual(result, sa.RunResult([], [], ["run stopped: git history unavailable"]))
        self.assertEqual(linear.writes, [])

    def test_to_spec_parent_outside_every_listed_project_is_followed(self):
        merged = self.repo.feature(31, "Fixes ENG-31", NOW - timedelta(hours=2))
        linear = FakeLinear(parent("ENG-30", "In Review", ["ENG-31"]), issue("ENG-31", "In Review"),
                            project=["ENG-31"])
        result = self.sweep(linear, FakeGitHub([merged]))
        self.assertIn(("spec_parents", "team-1", REPO), linear.calls)
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Review", "In Staging", 31),
                                               applied("ENG-31", "In Review", "In Staging", 31)], [], []))

    def test_issues_listed_from_a_shared_project_are_remembered(self):
        linear = FakeLinear(*(issue(i, "In Review") for i in ("ENG-1", "ENG-2", "ENG-3")), project=["ENG-1"],
                            folder_projects={"proj-ds": ["ENG-2"], "proj-docs": ["ENG-3"]})
        linear.attached["ENG-3"] = [record(REPO, None, NOW - timedelta(hours=1), no_part=True)]
        # One file saying yes marks the project shared, whatever another file for it says.
        self.repo.folder_file("ui/linear-project.md", DS)
        self.repo.folder_file("apps/web/linear-project.md", DS.replace("`no`", "`yes`"))
        self.repo.folder_file("docs/linear-project.md", DS.replace("proj-ds", "proj-docs"))

        def collected(contract):
            sweep = sa._Sweep(contract, linear, FakeGitHub(), self.repo.git, REPO, NOW, False)
            sweep.collect(30)
            return sweep

        sweep = collected(THREE_ROWS)
        self.assertEqual((sweep._project, sweep._shared, sweep._recorded),
                         ({"ENG-1", "ENG-2", "ENG-3"}, {"ENG-2"}, {"ENG-3"}))
        self.assertEqual(sweep.failures, [])
        self.assertEqual(collected(dataclasses.replace(THREE_ROWS, project_shared=True))._shared, {"ENG-1", "ENG-2"})


SHARED = dataclasses.replace(THREE_ROWS, project_shared=True)


class SharedProjectRunTests(RunTestCase):
    """In a project marked shared with other repositories, an approved parent is followed only when the
    run sees this repository in its work, and `spec in another repository` needs a merge here."""

    FOLLOWED = applied("ENG-30", "In Staging", "In Main")

    def human(self, *sub_issues, **linear_options):
        """A parent a person wrote and approved at In Staging, in the home project with its sub-issues."""
        listed = {"project": ["ENG-30", *(i.identifier for i in sub_issues)]} if not linear_options else {}
        approved = issue("ENG-30", "In Staging", description="A parent a human wrote.",
                         children=tuple(i.identifier for i in sub_issues))
        return FakeLinear(approved, *sub_issues, **listed, **linear_options)

    def test_untied_approved_parent_in_a_shared_project_is_neither_followed_nor_reported(self):
        linear = self.human(issue("ENG-31", "In Main"))
        result = self.sweep(linear, FakeGitHub(), SHARED)
        self.assertEqual((result, linear.writes), (sa.RunResult([], [], []), []))

    def test_the_same_parent_in_an_unshared_project_is_followed(self):
        linear = self.human(issue("ENG-31", "In Main"))
        result = self.sweep(linear, FakeGitHub(), THREE_ROWS)
        self.assertEqual(result, sa.RunResult([self.FOLLOWED], [], []))

    def test_untied_approved_parent_in_a_shared_folder_project_is_not_followed(self):
        linear = self.human(issue("ENG-31", "In Main"), folder_projects={"proj-ds": ["ENG-30", "ENG-31"]})
        self.repo.folder_file("ui/linear-project.md", DS.replace("`no`", "`yes`"))
        result = self.sweep(linear, FakeGitHub(), THREE_ROWS)
        self.assertEqual((result, linear.writes), (sa.RunResult([], [], []), []))

    def test_approved_parent_tied_by_a_sub_issue_pr_in_the_listing(self):
        r = self.repo
        first = r.feature(31, "Fixes ENG-31", NOW - timedelta(hours=4))
        promotion = r.promote(33, NOW - timedelta(hours=3))
        linear = self.human(issue("ENG-31", "In Staging"))
        result = self.sweep(linear, FakeGitHub([first, promotion]), SHARED)
        self.assertEqual(result, sa.RunResult([applied("ENG-30", "In Staging", "In Main", 31),
                                               applied("ENG-31", "In Staging", "In Main", 31)], [], []))

    def test_a_release_scope_sub_issues_pr_does_not_tie_the_parent(self):
        release = self.repo.feature(32, "Fixes ENG-32", NOW - timedelta(hours=4))
        linear = self.human(issue("ENG-31", "In Main"), issue("ENG-32", "In Progress", labels=("scope:release",)),
                            project=["ENG-30", "ENG-31"])
        result = self.sweep(linear, FakeGitHub([release]), SHARED)
        self.assertEqual((result, linear.writes), (sa.RunResult([], [], []), []))

    def test_approved_parent_tied_by_a_part_of_pr_attached_to_it(self):
        # The PR merged before the listing's start; Linear still attaches it to the parent.
        merged_at = NOW - timedelta(days=60)
        notes = merged_pr(32, "Part of ENG-30", "feature/32", "staging", UNKNOWN, UNKNOWN, merged_at)
        linear = self.human(issue("ENG-31", "In Main"))
        linear.attached["ENG-30"] = [pr_attachment(32, merged_at=merged_at)]
        result = self.sweep(linear, FakeGitHub(elsewhere=[notes]), SHARED)
        self.assertEqual(result, sa.RunResult([self.FOLLOWED], [], []))

    def test_approved_parent_tied_by_this_repositorys_path_record(self):
        for carrier in ("ENG-30", "ENG-31"):
            with self.subTest(carrier=carrier):
                linear = self.human(issue("ENG-31", "In Main"))
                linear.attached[carrier] = [record(REPO, "In Main", NOW - timedelta(hours=2))]
                result = self.sweep(linear, FakeGitHub(), SHARED)
                self.assertEqual(result, sa.RunResult([self.FOLLOWED], [], []))

    def test_to_spec_parent_in_a_shared_project_is_followed_without_a_tie(self):
        linear = FakeLinear(parent("ENG-30", "In Staging", ("ENG-31",)), issue("ENG-31", "In Main"),
                            project=["ENG-30", "ENG-31"])
        result = self.sweep(linear, FakeGitHub(), SHARED)
        self.assertEqual(result, sa.RunResult([self.FOLLOWED], [], []))

    def foreign(self, status):
        """Another repository's to-spec parent in this repository's home project, with one sub-issue."""
        spec = SPEC.replace("/org/a/", "/org/b/")
        other = issue("ENG-40", "In Progress", labels=("agent",), description=spec, children=("ENG-41",))
        return FakeLinear(other, issue("ENG-41", status), project=["ENG-40"])

    def test_foreign_spec_line_in_a_shared_project_needs_a_merge_here(self):
        # test_foreign_spec_report_reads_a_sub_issue_outside_the_project's arrangement, which reports.
        self.assertEqual(self.sweep(self.foreign("Done"), FakeGitHub(), THREE_ROWS).reports,
                         ["spec in another repository: ENG-40"])
        self.assertEqual(self.sweep(self.foreign("Done"), FakeGitHub(), SHARED), sa.RunResult([], [], []))

    def test_foreign_spec_line_in_a_shared_project_after_a_merge_here(self):
        merged = self.repo.feature(41, "Fixes ENG-41", NOW - timedelta(hours=2))
        result = self.sweep(self.foreign("In Review"), FakeGitHub([merged]), SHARED)
        self.assertEqual(result, sa.RunResult([applied("ENG-41", "In Review", "In Staging", 41)],
                                              ["spec in another repository: ENG-40"], []))

    def test_ready_for_dev_is_unchanged_in_a_shared_project(self):
        dependency = self.repo.feature(1, "Fixes ENG-1", datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc))

        def swept(contract):
            release = issue("ENG-9", "Backlog", labels=("scope:release",), description=BLOCK, children=("ENG-1",))
            linear = FakeLinear(issue("ENG-1", "In Review"), release, project=["ENG-9"])
            return self.sweep(linear, FakeGitHub([dependency]), contract), linear.writes

        shared, unshared = swept(SHARED), swept(THREE_ROWS)
        self.assertEqual(shared, unshared)
        self.assertIn(applied("ENG-9", "Backlog", "Ready for Dev"), shared[0].changes)


if __name__ == "__main__":
    unittest.main()
