"""Release records for the status Action (templates/status_action.py).

Git cases use real temporary repositories. The GitHub client is a separate unit, so a small fake with
exactly the five methods the release code may call stands in for it; it answers with REST-shaped dicts.
"""

import pathlib
import subprocess
import sys
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

UNKNOWN = "f" * 40  # a well-formed commit id that no test repository holds


def run(cwd, *args):
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


class Repo:
    """A working repository with real commits; `main` runs base -> carrier -> later.

    `side` is a commit on a branch from base, so it is not a descendant of the carrier.
    """

    def __init__(self, root):
        self.path = pathlib.Path(root)
        self.files = 0
        run(self.path, "init", "-q", "-b", "main")
        run(self.path, "config", "user.name", "Test")
        run(self.path, "config", "user.email", "test@example.com")
        run(self.path, "config", "commit.gpgsign", "false")
        self.base = self.commit("base")
        self.carrier = self.commit("carrier")
        self.later = self.commit("later")
        run(self.path, "checkout", "-q", "-B", "side", self.base)
        self.side = self.commit("side")
        run(self.path, "checkout", "-q", "main")
        self.git = sa.Git(self.path)

    def commit(self, message):
        self.files += 1
        (self.path / f"file{self.files}.txt").write_text(f"{message}\n")
        run(self.path, "add", "-A")
        run(self.path, "commit", "-q", "-m", message)
        return run(self.path, "rev-parse", "HEAD")

    def tag(self, name, sha):
        run(self.path, "tag", name, sha)


class FakeGitHub:
    """The GitHub surface the release code may call, and nothing else.

    An unknown run id raises KeyError, so a lookup the test did not expect fails loudly.
    """

    def __init__(self, releases=(), deployments=None, statuses=None, runs=None, workflow_runs=None):
        self._releases = list(releases)
        self._deployments = deployments or {}  # environment -> deployments
        self._statuses = statuses or {}  # deployment id -> statuses
        self._runs = runs or {}  # run id -> run
        self._workflow_runs = workflow_runs or {}  # (workflow name, head sha) -> runs

    def releases(self):
        return self._releases

    def deployments(self, environment):
        return self._deployments.get(environment, [])

    def deployment_statuses(self, deployment_id):
        return self._statuses.get(deployment_id, [])

    def run(self, run_id):
        return self._runs[run_id]

    def workflow_runs(self, name, head_sha):
        return self._workflow_runs.get((name, head_sha), [])


def release(tag, draft=False, prerelease=False):
    return {"tag_name": tag, "draft": draft, "prerelease": prerelease}


def deployment(deployment_id, sha):
    return {"id": deployment_id, "sha": sha}


def status(state, run_id=None, log_url=None):
    if log_url is None:
        log_url = f"https://github.com/acme/app/actions/runs/{run_id}/job/1" if run_id else ""
    return {"state": state, "log_url": log_url}


def workflow_run(run_id, name, head_sha, conclusion="success"):
    return {"id": run_id, "name": name, "head_sha": head_sha, "conclusion": conclusion}


class RepoTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Repo(tmp.name)


class TagMatchesTests(unittest.TestCase):
    def test_tag_glob_and_except(self):
        rec = sa.ReleaseRecord("tags", "v*", "*-*")
        self.assertTrue(sa.tag_matches("v1.3.0", rec))
        self.assertFalse(sa.tag_matches("v1.3.0-rc.1", rec))
        self.assertTrue(sa.tag_matches("v1.3.0-rc.1", sa.ReleaseRecord("tags", "v*")))

    def test_the_glob_matches_the_whole_tag_name_and_case_exactly(self):
        rec = sa.ReleaseRecord("tags", "v*")
        self.assertFalse(sa.tag_matches("release-v1", rec))
        self.assertFalse(sa.tag_matches("V1.0.0", rec))
        self.assertTrue(sa.tag_matches("v", rec))
        self.assertFalse(sa.tag_matches("v1.0.0", sa.ReleaseRecord("tags", "v1.0")))


class TagRecordTests(RepoTestCase):
    def reached(self, record, carrier=None):
        return sa.release_reached(carrier or self.repo.carrier, record, self.repo.git, None)

    def test_tag_must_contain_carrier(self):
        r = self.repo
        rec = sa.ReleaseRecord("tags", "v*")
        r.tag("v1.0.0", r.base)  # older than the carrier
        self.assertFalse(self.reached(rec))
        r.tag("v1.1.0", r.later)  # a descendant of the carrier
        self.assertTrue(self.reached(rec))

    def test_the_tag_on_the_carrier_itself_counts(self):
        self.repo.tag("v1.0.0", self.repo.carrier)
        self.assertTrue(self.reached(sa.ReleaseRecord("tags", "v*")))

    def test_a_tag_on_an_unrelated_commit_does_not_count(self):
        self.repo.tag("v1.0.0", self.repo.side)
        self.assertFalse(self.reached(sa.ReleaseRecord("tags", "v*")))

    def test_no_tags_at_all_is_not_reached(self):
        self.assertFalse(self.reached(sa.ReleaseRecord("tags", "v*")))

    def test_an_excluded_tag_does_not_count_but_another_containing_tag_does(self):
        r = self.repo
        rec = sa.ReleaseRecord("tags", "v*", "*-*")
        r.tag("v2.0.0-rc.1", r.later)
        self.assertFalse(self.reached(rec))
        r.tag("v2.0.0", r.later)
        self.assertTrue(self.reached(rec))

    def test_a_tag_that_does_not_match_the_glob_does_not_count(self):
        self.repo.tag("build-7", self.repo.later)
        self.assertFalse(self.reached(sa.ReleaseRecord("tags", "v*")))

    def test_via_workflow_is_ignored(self):
        # `via` only adds a workflow_run trigger to the workflow; the fake GitHub is None, so any call fails.
        self.repo.tag("v1.0.0", self.repo.later)
        self.assertTrue(self.reached(sa.ReleaseRecord("tags", "v*", workflow="Release")))


class GitHubReleaseTests(RepoTestCase):
    RECORD = sa.ReleaseRecord("github-releases")

    def reached(self, releases, carrier=None, record=None):
        github = FakeGitHub(releases=releases)
        return sa.release_reached(carrier or self.repo.carrier, record or self.RECORD, self.repo.git, github)

    def test_github_release_skips_draft_and_prerelease(self):
        r = self.repo
        for name in ("v1.0.0", "v1.1.0-rc.1", "v1.2.0"):
            r.tag(name, r.later)
        releases = [release("v1.0.0", draft=True), release("v1.1.0-rc.1", prerelease=True)]
        self.assertFalse(self.reached(releases))
        self.assertTrue(self.reached(releases + [release("v1.2.0")]))

    def test_the_release_tag_must_contain_the_carrier(self):
        r = self.repo
        r.tag("v0.9.0", r.base)
        r.tag("v1.0.0", r.later)
        self.assertFalse(self.reached([release("v0.9.0")]))
        self.assertTrue(self.reached([release("v0.9.0"), release("v1.0.0")]))

    def test_a_release_whose_tag_is_not_in_the_checkout_does_not_count(self):
        self.repo.tag("v1.0.0", self.repo.later)
        self.assertFalse(self.reached([release("v2.0.0")]))

    def test_no_releases_is_not_reached(self):
        self.repo.tag("v1.0.0", self.repo.later)
        self.assertFalse(self.reached([]))

    def test_any_published_release_counts_whatever_its_name_and_via_workflow_is_ignored(self):
        self.repo.tag("build-7", self.repo.later)
        record = sa.ReleaseRecord("github-releases", workflow="Release")
        self.assertTrue(self.reached([release("build-7")], record=record))


class DeployRecordTests(RepoTestCase):
    RECORD = sa.ReleaseRecord("deploy", workflow="Deploy", environment="production")

    def reached(self, github, carrier=None, record=None):
        return sa.release_reached(carrier or self.repo.carrier, record or self.RECORD, self.repo.git, github)

    def deployed(self, run_name="Deploy", sha=None, url=None, state="success"):
        """A production deployment of `sha` with one status; run 77 carries `run_name`."""
        sha = sha or self.repo.later
        return FakeGitHub(
            deployments={"production": [deployment(1, sha)]},
            statuses={1: [status(state, 77, url)]},
            runs={77: workflow_run(77, run_name, sha)})

    def test_deploy_needs_named_workflow(self):
        self.assertTrue(self.reached(self.deployed("Deploy")))
        self.assertFalse(self.reached(self.deployed("Preview")))

    def test_deploy_sha_must_descend_from_carrier(self):
        self.assertFalse(self.reached(self.deployed(sha=self.repo.side)))
        self.assertFalse(self.reached(self.deployed(sha=self.repo.base)))

    def test_deploying_the_carrier_itself_counts(self):
        self.assertTrue(self.reached(self.deployed(sha=self.repo.carrier)))

    def test_deploy_needs_a_success_status(self):
        r = self.repo
        for state in ("failure", "error", "in_progress", "queued", "pending", "inactive"):
            with self.subTest(state=state):
                self.assertFalse(self.reached(self.deployed(state=state)))
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("success", 77), status("inactive", 77), status("failure", 78)]},
            runs={77: workflow_run(77, "Deploy", r.later), 78: workflow_run(78, "Preview", r.later)})
        self.assertTrue(self.reached(github))

    def test_only_the_named_environment_counts(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"staging": [deployment(1, r.later)]},
            statuses={1: [status("success", 77)]},
            runs={77: workflow_run(77, "Deploy", r.later)})
        self.assertFalse(self.reached(github))

    def test_the_run_id_comes_from_the_log_url(self):
        for url in ("https://github.com/acme/app/actions/runs/77",
                    "https://github.com/acme/app/actions/runs/77/job/1",
                    "https://github.com/acme/app/actions/runs/77/attempts/2"):
            with self.subTest(url=url):
                self.assertTrue(self.reached(self.deployed(url=url)))

    def test_a_deployment_whose_sha_is_not_in_the_checkout_is_skipped(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, UNKNOWN), deployment(2, r.later)]},
            statuses={1: [status("success", 76)], 2: [status("success", 77)]},
            runs={77: workflow_run(77, "Deploy", r.later)})  # run 76 is unknown: it must not be asked for
        self.assertTrue(self.reached(github))
        only_unknown = FakeGitHub(
            deployments={"production": [deployment(1, UNKNOWN)]}, statuses={1: [status("success", 76)]})
        self.assertFalse(self.reached(only_unknown))

    def test_a_later_deployment_can_qualify_when_an_earlier_one_does_not(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.side), deployment(2, r.later), deployment(3, r.later)]},
            statuses={1: [status("success", 75)], 2: [status("success", 76)], 3: [status("success", 77)]},
            runs={76: workflow_run(76, "Preview", r.later), 77: workflow_run(77, "Deploy", r.later)})
        self.assertTrue(self.reached(github))

    def test_any_success_status_from_the_named_workflow_counts(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("success", 76), status("success", 77)]},
            runs={76: workflow_run(76, "Preview", r.later), 77: workflow_run(77, "Deploy", r.later)})
        self.assertTrue(self.reached(github))

    def test_without_a_run_id_it_falls_back_to_the_workflows_successful_runs_for_the_sha(self):
        r = self.repo
        for url in ("", "https://deploy.example.com/logs/42", "https://github.com/acme/app/actions/workflows/deploy.yml"):
            with self.subTest(url=url):
                github = FakeGitHub(
                    deployments={"production": [deployment(1, r.later)]},
                    statuses={1: [status("success", log_url=url)]},
                    workflow_runs={("Deploy", r.later): [workflow_run(80, "Deploy", r.later)]})
                self.assertTrue(self.reached(github))

    def test_the_fallback_needs_a_successful_run_for_this_workflow_and_sha(self):
        r = self.repo
        statuses = {1: [status("success", log_url="")]}
        deployments = {"production": [deployment(1, r.later)]}
        cases = {
            "failed run": {("Deploy", r.later): [workflow_run(80, "Deploy", r.later, "failure")]},
            "run without a conclusion": {("Deploy", r.later): [workflow_run(80, "Deploy", r.later, None)]},
            "no runs": {},
            "runs for another sha": {("Deploy", r.base): [workflow_run(80, "Deploy", r.base)]},
            "runs of another workflow": {("Preview", r.later): [workflow_run(80, "Preview", r.later)]},
        }
        for label, runs in cases.items():
            with self.subTest(label):
                github = FakeGitHub(deployments=deployments, statuses=statuses, workflow_runs=runs)
                self.assertFalse(self.reached(github))

    def test_a_status_with_a_run_id_does_not_fall_back(self):
        # Run 77 is a Preview run; a successful Deploy run for the same sha must not rescue it.
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("success", 77)]},
            runs={77: workflow_run(77, "Preview", r.later)},
            workflow_runs={("Deploy", r.later): [workflow_run(80, "Deploy", r.later)]})
        self.assertFalse(self.reached(github))

    def test_one_status_with_a_run_id_rules_out_the_fallback_for_the_others(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("success", log_url=""), status("success", 77)]},
            runs={77: workflow_run(77, "Preview", r.later)},
            workflow_runs={("Deploy", r.later): [workflow_run(80, "Deploy", r.later)]})
        self.assertFalse(self.reached(github))

    def test_a_failed_status_does_not_use_the_fallback(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("failure", log_url="")]},
            workflow_runs={("Deploy", r.later): [workflow_run(80, "Deploy", r.later)]})
        self.assertFalse(self.reached(github))

    def test_no_deployments_is_not_reached(self):
        self.assertFalse(self.reached(FakeGitHub()))

    def test_a_missing_log_url_falls_back(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [{"state": "success"}, {"state": "success", "log_url": None}]},
            workflow_runs={("Deploy", r.later): [workflow_run(80, "Deploy", r.later)]})
        self.assertTrue(self.reached(github))

    def test_an_absurdly_long_run_number_is_not_a_run_id(self):
        r = self.repo
        github = FakeGitHub(
            deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("success", log_url=f"https://github.com/a/b/actions/runs/{'9' * 5000}")]},
            workflow_runs={("Deploy", r.later): [workflow_run(80, "Deploy", r.later)]})
        self.assertTrue(self.reached(github))


class ReleaseReachedTests(RepoTestCase):
    RECORDS = (sa.ReleaseRecord("tags", "v*"), sa.ReleaseRecord("github-releases"),
               sa.ReleaseRecord("deploy", workflow="Deploy", environment="production"))

    def test_no_carrier_reaches_no_release(self):
        # The carrier is None when the PR reached no branch step; nothing may be asked of Git or GitHub.
        for record in self.RECORDS:
            with self.subTest(kind=record.kind):
                self.assertFalse(sa.release_reached(None, record, None, None))

    def test_a_carrier_git_cannot_find_is_an_error_not_a_no(self):
        r = self.repo
        github = FakeGitHub(
            releases=[release("v1.0.0")], deployments={"production": [deployment(1, r.later)]},
            statuses={1: [status("success", 77)]}, runs={77: workflow_run(77, "Deploy", r.later)})
        r.tag("v1.0.0", r.later)
        for record in self.RECORDS:
            with self.subTest(kind=record.kind):
                with self.assertRaises(sa.GitHistoryError):
                    sa.release_reached(UNKNOWN, record, r.git, github)

    def test_a_malformed_github_reply_is_github_unavailable(self):
        r = self.repo
        r.tag("v1.0.0", r.later)
        sha = r.later
        releases, deploy = self.RECORDS[1], self.RECORDS[2]
        cases = {
            "release missing draft": (releases, FakeGitHub(releases=[{"tag_name": "v1.0.0", "prerelease": False}])),
            "release missing tag_name": (releases, FakeGitHub(releases=[{"draft": False, "prerelease": False}])),
            "release not an object": (releases, FakeGitHub(releases=["v1.0.0"])),
            "release tag_name not a string": (releases, FakeGitHub(releases=[release(None)])),
            "release draft not a boolean": (releases, FakeGitHub(releases=[release("v1.0.0", draft=None)])),
            "deployment missing sha": (deploy, FakeGitHub(deployments={"production": [{"id": 1}]})),
            "deployment sha not a string": (deploy, FakeGitHub(deployments={"production": [deployment(1, None)]})),
            "deployment missing id": (deploy, FakeGitHub(deployments={"production": [{"sha": sha}]})),
            "deployment not an object": (deploy, FakeGitHub(deployments={"production": [sha]})),
            "status not an object": (deploy, FakeGitHub(deployments={"production": [deployment(1, sha)]},
                                                        statuses={1: ["success"]})),
            "run missing name": (deploy, FakeGitHub(deployments={"production": [deployment(1, sha)]},
                                                    statuses={1: [status("success", 77)]}, runs={77: {"id": 77}})),
            "workflow run not an object": (deploy, FakeGitHub(deployments={"production": [deployment(1, sha)]},
                                                              statuses={1: [status("success")]},
                                                              workflow_runs={("Deploy", sha): ["success"]})),
        }
        for name, (record, github) in cases.items():
            with self.subTest(name):
                with self.assertRaises(sa.GitHubUnavailable):
                    sa.release_reached(r.carrier, record, r.git, github)

    def test_an_unknown_kind_is_an_error(self):
        with self.assertRaises(ValueError):
            sa.release_reached(self.repo.carrier, sa.ReleaseRecord("rollout"), self.repo.git, None)


if __name__ == "__main__":
    unittest.main()
