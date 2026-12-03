"""The status Action's workflow template and its rendering (templates/status-action.yml, `render_workflow`)."""

import contextlib
import io
import os
import pathlib
import re
import sys
import unittest
from unittest import mock

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402
from test_status_action_parse import (  # noqa: E402
    MAIN_ROW, RELEASE_ROW, ROLES_LINE, SINGLE_ROW, STAGING_ROW, TABLE_HEAD, THREE_ROWS, contract_text)

TEMPLATE_PATH = ROOT / "templates/status-action.yml"
TEMPLATE = TEMPLATE_PATH.read_text()


def path_with(record, rows=STAGING_ROW + MAIN_ROW + RELEASE_ROW, extra=""):
    return TABLE_HEAD + rows + "\n" + (f"- Release record: `{record}`\n" if record else "") + extra


def render(path=THREE_ROWS, default_branch="main"):
    return sa.render_workflow(TEMPLATE, sa.parse_contract(contract_text(path), default_branch))


def block(text, start, stop):
    """The lines from the one starting with `start` up to (not including) the next line starting with `stop`."""
    lines = text.splitlines()
    first = next(i for i, line in enumerate(lines) if line.startswith(start))
    last = next((i for i in range(first + 1, len(lines)) if lines[i].startswith(stop)), len(lines))
    return "\n".join(lines[first:last])


class RenderedThreeRowTests(unittest.TestCase):
    def setUp(self):
        self.text = render()

    def test_no_markers_remain(self):
        for marker in ("PATH-BRANCHES", "RELEASE-TRIGGERS", "ENTRY-BRANCH", "ENVIRONMENT"):
            self.assertNotIn(f"# {marker}", self.text)

    def test_push_branches_are_the_path_branches(self):
        push = block(self.text, "  push:", "  workflow_run:")
        self.assertIn("    branches:\n      - staging\n      - main\n", push)
        self.assertEqual(re.findall(r"^      - (.+)$", block(push, "    branches:", "    tags:"), re.M),
                         ["staging", "main"])

    def test_tags_filter_follows_the_record_with_its_exclusion(self):
        self.assertIn("    tags:\n      - 'v*'\n      - '!*-*'\n", self.text)

    def test_workflow_run_follows_the_named_workflow(self):
        self.assertIn('  workflow_run:\n    workflows: ["Release"]\n    types: [completed]\n', self.text)

    def test_schedule_every_six_hours(self):
        self.assertIn("  schedule:\n    - cron: '17 */6 * * *'\n", self.text)

    def test_dispatch_inputs(self):
        dispatch = block(self.text, "  workflow_dispatch:", "  schedule:")
        self.assertIn("      dry_run:", dispatch)
        self.assertIn("      lookback_days:", dispatch)
        self.assertIn("type: boolean", dispatch)

    def test_concurrency_never_cancels(self):
        concurrency = block(self.text, "concurrency:", "permissions:")
        self.assertIn("cancel-in-progress: false", concurrency)
        self.assertIn("github.repository", concurrency)
        self.assertIn("github.workflow", concurrency)

    def test_permissions_are_read_only_and_exact(self):
        permissions = block(self.text, "permissions:", "jobs:")
        self.assertEqual(re.findall(r"^  (\S+): (\S+)$", permissions, re.M),
                         [("contents", "read"), ("pull-requests", "read"), ("deployments", "read"),
                          ("actions", "read")])

    def test_checkout(self):
        checkout = block(self.text, "      - uses: actions/checkout", "      - name:")
        self.assertIn("ref: staging", checkout)
        self.assertIn("fetch-depth: 0", checkout)
        self.assertIn("persist-credentials: false", checkout)

    def test_every_action_is_pinned_by_commit(self):
        uses = re.findall(r"^\s*-?\s*uses:\s*(\S+)", self.text, re.M)
        self.assertTrue(uses)
        for ref in uses:
            self.assertRegex(ref, r"^[\w.-]+/[\w.-]+@[0-9a-f]{40}$")
        self.assertRegex(self.text, r"actions/checkout@[0-9a-f]{40} # v\d+(\.\d+)*\n")

    def test_secrets_and_token(self):
        self.assertIn("LINEAR_CLIENT_ID: ${{ secrets.LINEAR_CLIENT_ID }}", self.text)
        self.assertIn("LINEAR_CLIENT_SECRET: ${{ secrets.LINEAR_CLIENT_SECRET }}", self.text)
        self.assertIn("GITHUB_TOKEN: ${{ github.token }}", self.text)

    def test_command_line(self):
        self.assertIn("python3 .github/scripts/status_action.py --contract docs/agents/issue-tracker.md", self.text)
        step_env = block(self.text, "        env:", "        run:")
        self.assertIn("          DEFAULT_BRANCH: ${{ github.event.repository.default_branch }}", step_env)
        self.assertIn('--default-branch "$DEFAULT_BRANCH"', self.text)
        self.assertIn("--lookback-days", self.text)
        self.assertIn("--dry-run", self.text)
        self.assertIn("${{ inputs.lookback_days || '30' }}", self.text)

    def test_no_expression_is_expanded_into_shell_text(self):
        lines = self.text.splitlines()
        run_lines = []
        for i, line in enumerate(lines):
            match = re.match(r"^(\s*)(?:- )?run:", line)
            if not match:
                continue
            run_lines.append(line)
            indent = len(match.group(1))
            for follow in lines[i + 1:]:
                if follow.strip() and len(follow) - len(follow.lstrip()) <= indent:
                    break
                run_lines.append(follow)
        self.assertTrue(run_lines)
        for line in run_lines:
            self.assertNotIn("${{", line)

    def test_no_environment_line_for_a_repository_secret(self):
        self.assertNotRegex(self.text, r"(?m)^    environment:")

    def test_no_pull_request_trigger(self):
        self.assertNotIn("pull_request", self.text)


class ReleaseTriggerTests(unittest.TestCase):
    def triggers(self, record, **kwargs):
        text = render(path_with(record, **kwargs))
        return block(text, "on:", "concurrency:")

    def test_tags_without_exclusion_or_workflow(self):
        on = self.triggers("tags matching v*")
        self.assertIn("    tags:\n      - 'v*'\n", on)
        self.assertNotIn("!", on)
        self.assertNotIn("workflow_run", on)
        self.assertNotIn("release:", on)

    def test_github_releases(self):
        on = self.triggers("GitHub Releases")
        self.assertIn("  release:\n    types: [published]\n", on)
        self.assertNotIn("tags:", on)
        self.assertNotIn("workflow_run", on)

    def test_github_releases_via_workflow(self):
        on = self.triggers("GitHub Releases via Publish")
        self.assertIn("  release:\n    types: [published]\n", on)
        self.assertIn('  workflow_run:\n    workflows: ["Publish"]\n    types: [completed]\n', on)

    def test_deploy_workflow(self):
        on = self.triggers("deploy workflow Deploy to production")
        self.assertIn('  workflow_run:\n    workflows: ["Deploy"]\n    types: [completed]\n', on)
        self.assertNotIn("tags:", on)
        self.assertNotIn("release:", on)

    def test_workflow_name_is_quoted_safely(self):
        on = self.triggers('deploy workflow Ship: "it" to production')
        self.assertIn('workflows: ["Ship: \\"it\\""]', on)

    def test_no_release_row(self):
        text = render(path_with(None, rows=STAGING_ROW + MAIN_ROW))
        self.assertNotIn("tags:", text)
        self.assertNotIn("workflow_run", text)
        self.assertNotIn("release:", text)
        self.assertIn("    branches:\n      - staging\n      - main\n", text)


class OneRowTests(unittest.TestCase):
    def test_the_one_row_branch_only(self):
        text = render(SINGLE_ROW, default_branch="trunk")
        self.assertIn("    branches:\n      - main\n", text)
        self.assertIn("ref: main", text)
        for absent in ("tags:", "workflow_run", "release:"):
            self.assertNotIn(absent, text)

    def test_absent_section_is_a_one_row_default(self):
        text = sa.render_workflow(TEMPLATE, sa.parse_contract(contract_text(None), "trunk"))
        self.assertIn("    branches:\n      - trunk\n", text)
        self.assertEqual(len(re.findall(r"^      - ", block(text, "  push:", "  schedule:"), re.M)), 1)


class SecretStoreTests(unittest.TestCase):
    def test_environment_store_adds_the_environment_line(self):
        text = render(THREE_ROWS + "- Secret store: `environment status-action`\n")
        self.assertRegex(text, r"(?m)^    environment: status-action$")
        self.assertLess(text.index("    environment:"), text.index("    steps:"))

    def test_other_stores_add_none(self):
        for store in ("repository", "organization"):
            text = render(THREE_ROWS + f"- Secret store: `{store}`\n")
            self.assertNotIn("environment:", text)


class QuotingTests(unittest.TestCase):
    def test_values_that_yaml_would_misread_are_quoted(self):
        for value, expected in (("v*", "'v*'"), ("true", "'true'"), ("12", "'12'"), ("it's", "'it''s'"),
                                ("!x", "'!x'"), ("release/1.x", "release/1.x"), ("main", "main")):
            self.assertEqual(sa._yaml_scalar(value), expected)


class RenderErrorTests(unittest.TestCase):
    def test_template_missing_a_marker_is_rejected(self):
        with self.assertRaises(ValueError):
            sa.render_workflow(TEMPLATE.replace("# ENTRY-BRANCH", "ref: main"),
                               sa.parse_contract(contract_text(THREE_ROWS), "main"))


class RenderCommandTests(unittest.TestCase):
    def run_main(self, *argv, contract_text_value=None):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            contract_path = pathlib.Path(tmp) / "tracker.md"
            contract_path.write_text(contract_text(THREE_ROWS) if contract_text_value is None else contract_text_value)
            out = io.StringIO()
            with mock.patch.dict(os.environ, {}, clear=True), \
                    mock.patch.object(sa, "LinearClient", side_effect=AssertionError("no Linear")), \
                    mock.patch.object(sa, "GitHubClient", side_effect=AssertionError("no GitHub")), \
                    contextlib.redirect_stdout(out):
                code = sa.main(["--render-workflow", str(TEMPLATE_PATH), "--contract", str(contract_path), *argv])
        return code, out.getvalue()

    def test_prints_the_rendered_workflow_without_environment_or_network(self):
        code, out = self.run_main("--default-branch", "main")
        self.assertEqual(code, 0)
        self.assertEqual(out, render() + "\n" if not render().endswith("\n") else render())

    def test_render_workflow_never_reads_a_folder_file(self):
        plain = self.run_main("--default-branch", "main")
        with mock.patch.object(sa, "Git", side_effect=AssertionError("no Git")):
            self.assertEqual(self.run_main("--default-branch", "main"), plain)
        self.assertEqual(plain[0], 0)

    def test_contract_error_prints_one_line(self):
        code, out = self.run_main("--default-branch", "main", contract_text_value="# nothing here\n")
        self.assertEqual(code, 1)
        self.assertEqual(len(out.splitlines()), 1)

    def test_missing_default_branch_with_a_one_row_path_fails(self):
        code, out = self.run_main(contract_text_value=contract_text(None))
        self.assertEqual(code, 1)
        self.assertIn("--default-branch", out)

    def test_unreadable_template_fails(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {}, clear=True), contextlib.redirect_stdout(out):
            code = sa.main(["--render-workflow", "/nonexistent/status-action.yml"])
        self.assertEqual(code, 1)
        self.assertIn("workflow template unreadable", out.getvalue())


if __name__ == "__main__":
    unittest.main()
