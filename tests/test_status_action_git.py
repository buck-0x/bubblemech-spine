"""Carrier chain through Git for the status Action (templates/status_action.py).

Every test builds real repositories in a temporary directory: a bare `origin` and a working clone.
"""

import base64
import pathlib
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from unittest import mock


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

STAGING_MAIN = (sa.Step("staging", "In Staging"), sa.Step("main", "In Main"))
DEV_STAGING_MAIN = (sa.Step("dev", "In Dev"),) + STAGING_MAIN
T0 = datetime(2026, 10, 1, tzinfo=timezone.utc)


def run(cwd, *args):
    done = subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True)
    return done.stdout.strip()


class CountingGit(sa.Git):
    """A Git that records which pull request heads it fetched."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.pull_fetches = []

    def fetch_pr_head(self, number):
        self.pull_fetches.append(number)
        super().fetch_pr_head(number)


class Fixture:
    """A bare origin and a working clone with real commits. `main` starts with one commit.

    Every commit adds its own file, so merges, squashes, and cherry-picks never conflict.
    """

    def __init__(self, root):
        self.root = pathlib.Path(root)
        self.origin = self.root / "origin.git"
        self.work = self.root / "work"
        self.files = 0
        self.clocks = 0
        run(self.root, "init", "-q", "--bare", "-b", "main", str(self.origin))
        run(self.root, "init", "-q", "-b", "main", str(self.work))
        run(self.work, "config", "user.name", "Test")
        run(self.work, "config", "user.email", "test@example.com")
        run(self.work, "config", "commit.gpgsign", "false")
        run(self.work, "remote", "add", "origin", f"file://{self.origin}")
        self.commit("base")

    def git(self, *args):
        return run(self.work, *args)

    def commit(self, message):
        self.files += 1
        (self.work / f"file{self.files}.txt").write_text(f"{message}\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", message)
        return self.git("rev-parse", "HEAD")

    def checkout(self, branch, start=None):
        """Switch to `branch`; with `start`, (re)create it there."""
        self.git("checkout", "-q", *(["-B", branch, start] if start else [branch]))

    def merge(self, source, target):
        self.checkout(target)
        self.git("merge", "-q", "--no-ff", "-m", f"merge {source}", source)
        return self.git("rev-parse", "HEAD")

    def squash(self, source, target):
        self.checkout(target)
        self.git("merge", "-q", "--squash", source)
        self.git("commit", "-q", "-m", f"squash {source}")
        return self.git("rev-parse", "HEAD")

    def cherry_pick(self, sha, target):
        self.checkout(target)
        self.git("cherry-pick", sha)
        return self.git("rev-parse", "HEAD")

    def tip(self, branch):
        return self.git("rev-parse", branch)

    def push(self, *branches):
        self.git("push", "-q", "--force", "origin", *branches)

    def pull_ref(self, number, sha):
        run(self.origin, "update-ref", f"refs/pull/{number}/head", sha)

    def delete_remote_branch(self, branch):
        self.git("push", "-q", "origin", "--delete", branch)

    def clone(self, name, *options):
        path = self.root / name
        run(self.root, "clone", "-q", *options, f"file://{self.origin}", str(path))
        return path

    def pr(self, number, head, base, merge_sha, head_sha, merged=True):
        self.clocks += 1
        return sa.PR(number=number, title=f"PR {number}", body="", head_ref=head, base_ref=base,
                     state="merged" if merged else "open", created_at=T0,
                     merged_at=T0 + timedelta(hours=self.clocks) if merged else None,
                     merge_commit_sha=merge_sha, head_sha=head_sha)


class GitTestCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Fixture(tmp.name)

    def reach(self, pr, steps, merged_by_base=None, git=None, cwd=None):
        """Fetch the path branches as the Action does, then follow the chain."""
        git = git or sa.Git(cwd or self.repo.work)
        git.fetch([s.branch for s in steps])
        return sa.chain_reach(pr, steps, merged_by_base or {}, git)

    def staged_evidence(self):
        """An evidence PR squash-merged into staging; returns the PR and its carrier."""
        r = self.repo
        r.checkout("staging", "main")
        r.checkout("feature/a", "staging")
        head = r.commit("feature a")
        carrier = r.squash("feature/a", "staging")
        r.push("main", "staging")
        return r.pr(1, "feature/a", "staging", carrier, head), carrier

    def stacked_scenario(self):
        """PR #1 merges feature/y into feature/x; PR #2 squash-merges feature/x into staging.

        Returns PR #1, the squash commit on staging, and PR #2.
        """
        r = self.repo
        r.checkout("staging", "main")
        r.checkout("feature/x", "staging")
        r.commit("x work")
        r.checkout("feature/y", "feature/x")
        head = r.commit("y work")
        stacked_merge = r.merge("feature/y", "feature/x")
        r.commit("more x work")
        staging_merge = r.squash("feature/x", "staging")
        r.push("main", "staging")
        promotion = r.pr(2, "feature/x", "staging", staging_merge, r.tip("feature/x"))
        evidence = r.pr(1, "feature/y", "feature/x", stacked_merge, head)
        return evidence, staging_merge, promotion


class ChainReachTests(GitTestCase):
    def test_merge_commit_promotion_reaches_main(self):
        r = self.repo
        evidence, carrier = self.staged_evidence()
        r.merge("staging", "main")
        r.push("main")
        self.assertEqual(self.reach(evidence, STAGING_MAIN), sa.Reach(1, carrier))

    def test_the_entry_branch_alone_is_index_zero(self):
        evidence, carrier = self.staged_evidence()
        self.assertEqual(self.reach(evidence, STAGING_MAIN), sa.Reach(0, carrier))

    def test_squash_promotions_over_two_hops(self):
        r = self.repo
        r.checkout("dev", "main")
        head = r.commit("feature a")
        dev_merge = r.commit("on dev")  # the evidence PR's merge commit on dev
        r.checkout("staging", "main")
        staging_merge = r.squash("dev", "staging")
        main_merge = r.squash("staging", "main")
        r.push("main", "dev", "staging")
        evidence = r.pr(1, "feature/a", "dev", dev_merge, head)
        promote_staging = r.pr(2, "dev", "staging", staging_merge, r.tip("dev"))
        promote_main = r.pr(3, "staging", "main", main_merge, r.tip("staging"))
        reach = self.reach(evidence, DEV_STAGING_MAIN,
                           {"staging": [promote_staging], "main": [promote_main]})
        self.assertEqual(reach, sa.Reach(2, main_merge))

    def test_a_tip_reached_step_still_collects_its_squash_promotions(self):
        r = self.repo
        r.checkout("dev", "main")
        head = r.commit("feature a")
        dev_merge = r.commit("on dev")
        r.checkout("staging", "main")
        staging_merge = r.squash("dev", "staging")
        main_merge = r.squash("staging", "main")
        r.checkout("feature/b", "dev")  # cut from dev, so it carries the evidence commit
        r.commit("feature b")
        r.merge("feature/b", "staging")  # a merge commit: staging's tip now holds dev_merge itself
        r.push("main", "dev", "staging")
        evidence = r.pr(1, "feature/a", "dev", dev_merge, head)
        promote_staging = r.pr(2, "dev", "staging", staging_merge, r.tip("dev"))
        promote_main = r.pr(3, "staging", "main", main_merge, staging_merge)
        reach = self.reach(evidence, DEV_STAGING_MAIN,
                           {"staging": [promote_staging], "main": [promote_main]})
        self.assertEqual(reach, sa.Reach(2, main_merge))

    def test_rebase_promotion(self):
        r = self.repo
        evidence, carrier = self.staged_evidence()
        r.checkout("main", "main")
        r.commit("independent work on main")  # so the rebase merge writes a new commit
        rebased = r.cherry_pick(carrier, "main")
        r.push("main")
        promotion = r.pr(2, "staging", "main", rebased, r.tip("staging"))
        reach = self.reach(evidence, STAGING_MAIN, {"main": [promotion]})
        self.assertEqual(reach, sa.Reach(1, rebased))

    def test_hotfix_into_main_enters_later(self):
        r = self.repo
        r.checkout("staging", "main")
        r.checkout("hotfix", "main")
        head = r.commit("hotfix")
        carrier = r.squash("hotfix", "main")
        r.push("main", "staging")
        evidence = r.pr(1, "hotfix", "main", carrier, head)
        self.assertEqual(self.reach(evidence, STAGING_MAIN), sa.Reach(1, carrier))

    def test_stacked_pr_then_squash_into_staging(self):
        evidence, staging_merge, promotion = self.stacked_scenario()
        self.repo.push("feature/x")
        self.assertEqual(self.reach(evidence, STAGING_MAIN, {"staging": [promotion]}),
                         sa.Reach(0, staging_merge))

    def test_earliest_promotion_pr_wins(self):
        r = self.repo
        evidence, carrier = self.staged_evidence()
        first = r.squash("staging", "main")
        first_head = r.tip("staging")
        r.checkout("staging")
        r.commit("more on staging")
        second = r.squash("staging", "main")
        r.push("main", "staging")
        earlier = r.pr(2, "staging", "main", first, first_head)
        later = r.pr(3, "staging", "main", second, r.tip("staging"))
        # Listed latest first, so only the merge time can pick the winner.
        reach = self.reach(evidence, STAGING_MAIN, {"main": [later, earlier]})
        self.assertEqual(reach, sa.Reach(1, first))

    def merged_into_feature_branch(self):
        """An evidence PR merged into feature/x, which never reaches a path branch."""
        r = self.repo
        r.checkout("staging", "main")
        r.checkout("feature/z", "main")
        head = r.commit("side work")
        r.checkout("feature/x", "main")
        carrier = r.merge("feature/z", "feature/x")
        r.push("main", "staging", "feature/x")
        return r.pr(1, "feature/z", "feature/x", carrier, head), carrier

    def test_unreached_is_off_path(self):
        evidence, _ = self.merged_into_feature_branch()
        self.assertEqual(self.reach(evidence, STAGING_MAIN), sa.Reach(None, None))

    def test_a_carrier_absent_locally_is_off_path_not_an_error(self):
        # The merge commit sits on a feature branch the Action never fetches.
        evidence, carrier = self.merged_into_feature_branch()
        fresh = self.repo.clone("fresh", "--single-branch", "--branch", "main")
        self.assertFalse(sa.Git(fresh).has_commit(carrier))
        self.assertEqual(self.reach(evidence, STAGING_MAIN, cwd=fresh), sa.Reach(None, None))

    def test_a_path_branch_carrier_missing_after_the_fetch_is_an_error(self):
        # The hotfix is merged into main after the Action fetched, so its merge commit is absent
        # locally; that is a stale fetch, not an off-path PR.
        r = self.repo
        r.checkout("staging", "main")
        r.push("main", "staging")
        fresh = r.clone("fresh")
        git = sa.Git(fresh)
        git.fetch(["staging", "main"])
        r.checkout("hotfix", "main")
        head = r.commit("hotfix")
        carrier = r.squash("hotfix", "main")
        r.push("main")
        evidence = r.pr(1, "hotfix", "main", carrier, head)
        self.assertFalse(git.has_commit(carrier))
        with self.assertRaises(sa.GitHistoryError):
            sa.chain_reach(evidence, STAGING_MAIN, {}, git)

    def test_a_step_branch_that_was_never_fetched_is_an_error(self):
        # The carrier is absent too, so no ancestry command would ever name the missing ref.
        evidence, carrier = self.merged_into_feature_branch()
        fresh = self.repo.clone("fresh", "--single-branch", "--branch", "main")
        git = sa.Git(fresh)
        git.fetch(["main"])
        self.assertFalse(git.has_commit(carrier))
        with self.assertRaises(sa.GitHistoryError):
            sa.chain_reach(evidence, STAGING_MAIN, {}, git)

    def test_an_unreached_step_does_not_stop_the_walk(self):
        # staging is unreached (a hotfix on main), yet the three-step walk still reaches main.
        r = self.repo
        r.checkout("dev", "main")
        r.checkout("staging", "main")
        r.checkout("hotfix", "main")
        head = r.commit("hotfix")
        carrier = r.squash("hotfix", "main")
        r.push("main", "dev", "staging")
        evidence = r.pr(1, "hotfix", "main", carrier, head)
        self.assertEqual(self.reach(evidence, DEV_STAGING_MAIN), sa.Reach(2, carrier))

    def test_a_merged_pr_without_a_merge_commit_is_an_error(self):
        evidence = self.repo.pr(1, "feature/a", "staging", None, "h" * 40)
        self.repo.checkout("staging", "main")
        self.repo.push("main", "staging")
        with self.assertRaises(sa.GitHistoryError):
            self.reach(evidence, STAGING_MAIN)


class MissingHeadTests(GitTestCase):
    def deleted_feature_branch(self, publish_pull_ref):
        """The stacked scenario after feature/x was deleted; returns the evidence PR, the squash
        commit, the promotion PR, and a fresh clone that holds none of feature/x's commits."""
        evidence, staging_merge, promotion = self.stacked_scenario()
        r = self.repo
        r.push("feature/x")
        if publish_pull_ref:
            r.pull_ref(2, r.tip("feature/x"))
        r.delete_remote_branch("feature/x")
        return evidence, staging_merge, promotion, r.clone("fresh")

    def test_missing_head_fetches_pull_ref(self):
        evidence, staging_merge, promotion, fresh = self.deleted_feature_branch(publish_pull_ref=True)
        git = CountingGit(fresh)
        self.assertFalse(git.has_commit(promotion.head_sha))
        reach = self.reach(evidence, STAGING_MAIN, {"staging": [promotion]}, git=git)
        self.assertEqual(reach, sa.Reach(0, staging_merge))
        self.assertEqual(git.pull_fetches, [promotion.number])
        self.assertTrue(git.has_commit(promotion.head_sha))

    def test_a_head_missing_after_the_fetch_is_an_error(self):
        evidence, _, promotion, fresh = self.deleted_feature_branch(publish_pull_ref=False)
        with self.assertRaises(sa.GitHistoryError):
            self.reach(evidence, STAGING_MAIN, {"staging": [promotion]}, git=CountingGit(fresh))

    def test_a_present_head_is_not_fetched(self):
        r = self.repo
        evidence, _ = self.staged_evidence()
        r.squash("staging", "main")
        r.push("main")
        promotion = r.pr(2, "staging", "main", r.tip("main"), r.tip("staging"))
        git = CountingGit(r.work)
        self.reach(evidence, STAGING_MAIN, {"main": [promotion]}, git=git)
        self.assertEqual(git.pull_fetches, [])


class ShallowTests(GitTestCase):
    def test_shallow_clone_raises(self):
        r = self.repo
        second = r.commit("second commit")  # a one-commit history is never shallow
        r.push("main")
        shallow = r.clone("shallow", "--depth", "1")
        git = sa.Git(shallow)
        self.assertTrue(git.is_shallow())
        git.fetch(["main"])
        evidence = r.pr(1, "feature/a", "main", second, second)
        with self.assertRaises(sa.GitHistoryError):  # though origin/main does contain the carrier
            sa.chain_reach(evidence, (sa.Step("main", "In Main"),), {}, git)

    def test_a_full_clone_is_not_shallow(self):
        self.assertFalse(sa.Git(self.repo.work).is_shallow())


class GitTests(GitTestCase):
    def test_is_ancestor_reports_true_false_and_errors(self):
        r = self.repo
        first = r.tip("main")
        second = r.commit("second")
        git = sa.Git(r.work)
        self.assertTrue(git.is_ancestor(first, second))
        self.assertFalse(git.is_ancestor(second, first))
        with self.assertRaises(sa.GitHistoryError):  # a missing commit is not "not an ancestor"
            git.is_ancestor("0" * 40, second)

    def test_has_commit(self):
        git = sa.Git(self.repo.work)
        self.assertTrue(git.has_commit(self.repo.tip("main")))
        self.assertFalse(git.has_commit("0" * 40))

    def test_fetch_brings_branch_tips_and_tags(self):
        r = self.repo
        r.checkout("staging", "main")
        tagged = r.commit("release")
        r.git("tag", "v1.0.0")
        r.push("main", "staging")
        r.git("push", "-q", "origin", "v1.0.0")
        fresh = r.clone("fresh", "--single-branch", "--branch", "main", "--no-tags")
        git = sa.Git(fresh)
        self.assertFalse(git.has_commit(tagged))
        git.fetch(["staging", "main"])
        self.assertEqual(git.tip("staging"), tagged)
        self.assertEqual(git.tip("main"), r.tip("main"))
        self.assertEqual(git.tags_containing(tagged), ["v1.0.0"])

    def test_tip_of_an_unfetched_branch_is_an_error(self):
        with self.assertRaises(sa.GitHistoryError):
            sa.Git(self.repo.work).tip("nope")

    def test_tags_containing_lists_every_containing_tag(self):
        r = self.repo
        base = r.tip("main")
        r.git("tag", "v0.1.0")
        r.commit("later")
        r.git("tag", "v0.2.0")
        self.assertEqual(sa.Git(r.work).tags_containing(base), ["v0.1.0", "v0.2.0"])
        with self.assertRaises(sa.GitHistoryError):
            sa.Git(r.work).tags_containing("0" * 40)

    def test_fetch_pr_head_for_a_missing_ref_is_an_error(self):
        with self.assertRaises(sa.GitHistoryError):
            sa.Git(self.repo.work).fetch_pr_head(99)

    def test_tracked_lists_committed_and_staged_files_and_not_untracked_ones(self):
        work = self.repo.work
        for path in ("linear-project.md", "ui/linear-project.md", "ui/kit/linear-project.md", "docs/other.md"):
            (work / path).parent.mkdir(parents=True, exist_ok=True)
            (work / path).write_text("x\n")
        self.repo.git("add", "linear-project.md", "ui/linear-project.md")
        self.repo.git("commit", "-q", "-m", "folder files")
        self.repo.git("add", "ui/kit/linear-project.md")
        (work / "api").mkdir()
        (work / "api/linear-project.md").write_text("untracked\n")
        self.assertEqual(sa.Git(work).tracked(sa.FOLDER_PATHSPEC),
                         ["linear-project.md", "ui/kit/linear-project.md", "ui/linear-project.md"])

    def test_tracked_is_empty_without_a_match(self):
        self.assertEqual(sa.Git(self.repo.work).tracked(sa.FOLDER_PATHSPEC), [])

    def test_tracked_outside_a_repository_is_an_error(self):
        with self.assertRaises(sa.GitHistoryError):
            sa.Git(self.repo.root).tracked(sa.FOLDER_PATHSPEC)

    def test_read_returns_the_work_tree_text_and_fails_as_a_git_error(self):
        (self.repo.work / "note.md").write_text("hello\n")
        git = sa.Git(self.repo.work)
        self.assertEqual(git.read("note.md"), "hello\n")
        with self.assertRaises(sa.GitHistoryError):
            git.read("missing.md")


class TokenTests(GitTestCase):
    TOKEN = "ghs_s3cretTOKENvalue"

    def header(self):
        return base64.b64encode(f"x-access-token:{self.TOKEN}".encode()).decode()

    def argv_of_runs(self, git, action):
        with mock.patch.object(sa.subprocess, "run", wraps=subprocess.run) as spy:
            action(git)
        return [call.args[0] for call in spy.call_args_list]

    def test_the_token_travels_only_in_the_extraheader_config(self):
        self.repo.checkout("staging", "main")
        self.repo.push("main", "staging")
        argvs = self.argv_of_runs(sa.Git(self.repo.work, self.TOKEN), lambda g: g.fetch(["staging"]))
        expected = f"http.https://github.com/.extraheader=AUTHORIZATION: basic {self.header()}"
        self.assertTrue(argvs)
        for argv in argvs:
            self.assertEqual(argv[:3], ["git", "-c", expected])
            self.assertNotIn(self.TOKEN, " ".join(argv))

    def test_without_a_token_git_runs_plain(self):
        main = self.repo.tip("main")
        argvs = self.argv_of_runs(sa.Git(self.repo.work), lambda g: g.has_commit(main))
        self.assertEqual(argvs, [["git", "cat-file", "-e", f"{main}^{{commit}}"]])

    def test_the_token_stays_out_of_repr_and_errors(self):
        git = sa.Git(self.repo.work, self.TOKEN)
        self.assertNotIn(self.TOKEN, repr(git))
        self.assertNotIn(self.header(), repr(git))
        echoed = f"fatal: unable to access: AUTHORIZATION: basic {self.header()} and {self.TOKEN}"
        failed = subprocess.CompletedProcess([], 128, stdout="", stderr=echoed)
        with mock.patch.object(sa.subprocess, "run", return_value=failed):
            with self.assertRaises(sa.GitHistoryError) as caught:
                git.fetch_pr_head(1)
        message = str(caught.exception)
        self.assertNotIn(self.TOKEN, message)
        self.assertNotIn(self.header(), message)
        self.assertIn("fetch", message)


if __name__ == "__main__":
    unittest.main()
