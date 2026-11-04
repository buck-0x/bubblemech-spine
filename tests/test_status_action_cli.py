"""The status Action's job summary and command line (templates/status_action.py, `render_summary`, `main`).

`parse_contract`, `run`, and the three clients are replaced with fakes; the tests check what `main`
wires together, prints, writes, and returns.
"""

import contextlib
import io
import os
import pathlib
import sys
import tempfile
import unittest
from datetime import datetime, timezone
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

ENV = {"LINEAR_CLIENT_ID": "cid", "LINEAR_CLIENT_SECRET": "s3cret-value", "GITHUB_TOKEN": "ghs_tokenvalue",
       "GITHUB_REPOSITORY": "org/a"}


def applied(identifier="ENG-1", frm="In Review", to="Done", pr=88, cause=None):
    return sa.Applied(identifier, frm, to, pr, cause)


class FakeLinear:
    instances = []

    def __init__(self, client_id, client_secret):
        self.revoked = 0
        self.revoke_result = True
        FakeLinear.instances.append(self)

    def revoke(self):
        self.revoked += 1
        return self.revoke_result


class FakeGitHub:
    instances = []

    def __init__(self, repository, token):
        self.repository = repository
        self.asked = 0
        FakeGitHub.instances.append(self)

    def default_branch(self):
        self.asked += 1
        return "trunk"


class FakeGit:
    def __init__(self, cwd, token=None):
        self.cwd = cwd


class SummaryTests(unittest.TestCase):
    def test_summary_has_identifiers_and_statuses_only(self):
        result = sa.RunResult([applied()], ["path held: ENG-2 (moved back to Todo)"], [])
        text = sa.render_summary(result)
        for private in ("Fix the login bug", "Alice Example"):
            self.assertNotIn(private, text)
        self.assertIn("ENG-1", text)

    def test_summary_change_line(self):
        text = sa.render_summary(sa.RunResult([applied(cause="no PR attachment in Linear")], [], []))
        self.assertIn("ENG-1: In Review -> Done (PR #88, cause: no PR attachment in Linear)", text)

    def test_change_line_without_cause_or_pr(self):
        text = sa.render_summary(sa.RunResult([applied(cause=None), applied("ENG-2", "Todo", "Ready for Dev", None)],
                                              [], []))
        self.assertIn("ENG-1: In Review -> Done (PR #88)\n", text)
        self.assertIn("ENG-2: Todo -> Ready for Dev\n", text)
        self.assertNotIn("ENG-2: Todo -> Ready for Dev (", text)

    def test_summary_sections(self):
        full = sa.render_summary(sa.RunResult([applied()], ["path ahead of evidence: ENG-3"],
                                              ["Linear unavailable: x"]))
        self.assertLess(full.index("### Changes"), full.index("### Reports"))
        self.assertLess(full.index("### Reports"), full.index("### Failures"))
        self.assertIn("path ahead of evidence: ENG-3", full)
        self.assertIn("Linear unavailable: x", full)
        only_reports = sa.render_summary(sa.RunResult([], ["r"], []))
        self.assertIn("### Reports", only_reports)
        self.assertNotIn("### Changes", only_reports)
        self.assertNotIn("### Failures", only_reports)
        self.assertNotIn("###", sa.render_summary(sa.RunResult([], [], [])))


class MainTests(unittest.TestCase):
    def setUp(self):
        FakeLinear.instances, FakeGitHub.instances = [], []
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.summary_path = pathlib.Path(self.tmp.name) / "summary.md"
        self.contract_path = pathlib.Path(self.tmp.name) / "tracker.md"
        self.contract_path.write_text("contract text")
        self.env = dict(ENV, GITHUB_STEP_SUMMARY=str(self.summary_path))
        self.parsed = []
        self.runs = []
        self.run_result = sa.RunResult([applied()], [], [])
        self.run_error = None

    def fake_parse(self, text, default_branch):
        self.parsed.append((text, default_branch))
        return "CONTRACT"

    def fake_run(self, contract, linear, github, git, repository, now, lookback_days=30, dry_run=False):
        self.runs.append(dict(contract=contract, repository=repository, now=now, lookback_days=lookback_days,
                              dry_run=dry_run, git=git))
        if self.run_error:
            raise self.run_error
        return self.run_result

    def main(self, *argv, env=None):
        out = io.StringIO()
        environment = self.env if env is None else env
        with mock.patch.dict(os.environ, environment, clear=True), \
                mock.patch.object(sa, "parse_contract", self.fake_parse), \
                mock.patch.object(sa, "run", self.fake_run), \
                mock.patch.object(sa, "LinearClient", FakeLinear), \
                mock.patch.object(sa, "GitHubClient", FakeGitHub), \
                mock.patch.object(sa, "Git", FakeGit), \
                contextlib.redirect_stdout(out):
            code = sa.main(["--contract", str(self.contract_path), *argv])
        return code, out.getvalue()

    def test_success_prints_summary_and_exits_zero(self):
        code, out = self.main("--default-branch", "main", "--lookback-days", "7")
        self.assertEqual(code, 0)
        self.assertIn("ENG-1: In Review -> Done (PR #88)", out)
        self.assertEqual(self.parsed, [("contract text", "main")])
        self.assertEqual(self.runs[0]["repository"], "org/a")
        self.assertEqual(self.runs[0]["lookback_days"], 7)
        self.assertFalse(self.runs[0]["dry_run"])
        self.assertIsNotNone(self.runs[0]["now"].tzinfo)
        self.assertEqual(self.runs[0]["git"].cwd, pathlib.Path.cwd())

    def test_exit_code_one_on_failure(self):
        self.run_result = sa.RunResult([], [], ["Linear team not readable: ENG (grant the status Action's OAuth app "
                                                "access to team ENG)"])
        code, out = self.main("--default-branch", "main")
        self.assertEqual(code, 1)
        self.assertIn("### Failures", out)
        self.assertIn("Linear team not readable: ENG", out)

    def test_summary_appended_to_step_summary_file(self):
        self.summary_path.write_text("earlier step\n")
        code, out = self.main("--default-branch", "main")
        written = self.summary_path.read_text()
        self.assertTrue(written.startswith("earlier step\n"))
        self.assertIn("ENG-1: In Review -> Done (PR #88)", written)
        self.assertEqual(code, 0)

    def test_empty_default_branch_asks_github(self):
        self.main("--default-branch", "")
        self.assertEqual(self.parsed[0][1], "trunk")
        self.assertEqual(FakeGitHub.instances[0].asked, 1)

    def test_given_default_branch_is_not_asked(self):
        self.main("--default-branch", "main")
        self.assertEqual(FakeGitHub.instances[0].asked, 0)

    def test_revoke_attempted_after_run(self):
        code, _ = self.main("--default-branch", "main")
        self.assertEqual(FakeLinear.instances[0].revoked, 1)
        self.assertEqual(code, 0)

    def test_revoke_attempted_when_run_raises(self):
        self.run_error = RuntimeError("boom")
        with self.assertRaises(RuntimeError):
            self.main("--default-branch", "main")
        self.assertEqual(FakeLinear.instances[0].revoked, 1)

    def test_revoke_false_does_not_change_exit_code(self):
        original = FakeLinear.__init__

        def init(this, *args):
            original(this, *args)
            this.revoke_result = False

        with mock.patch.object(FakeLinear, "__init__", init):
            code, _ = self.main("--default-branch", "main")
        self.assertEqual(code, 0)

    def test_contract_error_exits_one(self):
        def bad_parse(text, default_branch):
            raise sa.ContractError("promotion path: `staging` and `main` share a status")

        with mock.patch.object(self, "fake_parse", bad_parse):
            code, out = self.main("--default-branch", "main")
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "promotion path: `staging` and `main` share a status")
        self.assertEqual(self.runs, [])

    def test_contract_error_from_run_exits_one_and_revokes(self):
        self.run_error = sa.ContractError("status `Done` is missing on the team")
        code, out = self.main("--default-branch", "main")
        self.assertEqual(code, 1)
        self.assertEqual(out.strip(), "status `Done` is missing on the team")
        self.assertEqual(FakeLinear.instances[0].revoked, 1)

    def test_missing_contract_file_exits_one(self):
        self.contract_path.unlink()
        code, out = self.main("--default-branch", "main")
        self.assertEqual(code, 1)
        self.assertEqual(len(out.strip().splitlines()), 1)

    def test_missing_environment_variable_names_it_only(self):
        for name in ENV:
            env = {k: v for k, v in self.env.items() if k != name}
            code, out = self.main("--default-branch", "main", env=env)
            self.assertEqual(code, 1)
            self.assertEqual(out.strip().splitlines(), [f"{name} is not set"])
            for value in ENV.values():
                self.assertNotIn(value, out)
        self.assertEqual(self.runs, [])

    def test_dry_run_says_so_before_the_summary_and_in_the_file(self):
        code, out = self.main("--default-branch", "main", "--dry-run")
        self.assertTrue(self.runs[0]["dry_run"])
        self.assertLess(out.index("Dry run: nothing was written."), out.index("### Changes"))
        self.assertIn("Dry run: nothing was written.", self.summary_path.read_text())
        self.assertEqual(code, 0)

    def test_output_never_holds_secrets(self):
        _, out = self.main("--default-branch", "main")
        for value in ENV.values():
            if value != "org/a":
                self.assertNotIn(value, out + self.summary_path.read_text())


if __name__ == "__main__":
    unittest.main()
