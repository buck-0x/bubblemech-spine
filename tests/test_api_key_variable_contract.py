"""The contract's `API key variable` line: the text that describes it, and the base invocation that reads it."""
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import contract_upgrade as cu  # noqa: E402

PATTERN = "`^[A-Za-z_][A-Za-z0-9_]*$`"
LINE = "- API key variable:"
SHELLS = [s for s in ("bash", "zsh", "sh") if shutil.which(s)]


def read(path):
    return (ROOT / path).read_text()


def base_invocation():
    """The first bash block of the GraphQL reference: the one form every recipe reuses."""
    return re.search(r"```bash\n(.*?)```", read("references/graphql.md"), re.S)[1]


def contract(line):
    """The template's "Where issues live" value lines, with the API key line replaced or dropped."""
    text = read("templates/issue-tracker.linear.md")
    return text.replace(f"{LINE} `{{{{API_KEY_VARIABLE}}}}`\n", "" if line is None else line + "\n")


class BaseInvocationTest(unittest.TestCase):
    """Runs the reference's block against a scratch contract, with a stand-in for curl.

    Assertions compare to booleans, so a failure never prints what a shell sent or said."""

    def run_block(self, line, env, shell):
        with tempfile.TemporaryDirectory() as tmp:
            root = pathlib.Path(tmp)
            (root / "docs/agents").mkdir(parents=True)
            (root / "docs/agents/issue-tracker.md").write_text(contract(line))
            (root / "bin").mkdir()
            fake = root / "bin/curl"
            fake.write_text('#!/bin/sh\nprintf "%s\\n" "$@" > "$CURL_ARGS"\n')
            fake.chmod(0o755)
            args = root / "curl-args"
            done = subprocess.run(
                [shell, "-c", base_invocation()], cwd=root, capture_output=True, text=True,
                env={"PATH": f"{root / 'bin'}{os.pathsep}{os.environ['PATH']}", "CURL_ARGS": str(args),
                     "HOME": str(root), "ZDOTDIR": str(root), **env})   # no startup file: zsh reads ~/.zshenv for -c
            sent = args.read_text() if args.exists() else None
            return done, sent, sorted(p.name for p in root.iterdir())

    def each_shell(self):
        self.assertTrue(SHELLS)
        for shell in SHELLS:
            with self.subTest(shell=shell):
                yield shell

    def test_absent_line_reads_linear_api_key(self):
        for shell in self.each_shell():
            done, sent, _ = self.run_block(None, {"LINEAR_API_KEY": "default-key", "OTHER_KEY": "other"}, shell)
            self.assertEqual(done.returncode, 0)
            self.assertTrue("Authorization: default-key\n" in sent, "the default variable's value was not sent")

    def test_named_variable_is_used_with_or_without_backticks(self):
        env = {"LINEAR_API_KEY": "default-key", "WORKSPACE_TWO_KEY": "second-key"}
        for shell in self.each_shell():
            for line in (f"{LINE} `WORKSPACE_TWO_KEY`", f"{LINE} WORKSPACE_TWO_KEY", f"{LINE} `WORKSPACE_TWO_KEY`  "):
                done, sent, _ = self.run_block(line, env, shell)
                self.assertEqual(done.returncode, 0, line)
                self.assertTrue("Authorization: second-key\n" in sent, line)
                self.assertFalse("default-key" in sent, line)

    def test_malformed_line_stops_before_any_request(self):
        env = {"LINEAR_API_KEY": "default-key", "FOO": "foo-key"}
        for shell in self.each_shell():
            for value in ("`$(touch pwned)`", "$(touch pwned)", "`FOO BAR`", "FOO; touch pwned", "`1FOO`", "`FOO-BAR`",
                          "`FOO` `BAR`", "", "``", "`{{API_KEY_VARIABLE}}`", "`FOO`: the key", "-n FOO", "`FOO\\`"):
                done, sent, left = self.run_block(f"{LINE} {value}".rstrip(), env, shell)
                self.assertNotEqual(done.returncode, 0, value)
                self.assertTrue(sent is None, value)
                self.assertTrue("not a plain environment variable name" in done.stderr, value)
                self.assertNotIn("pwned", left, value)
                self.assertFalse("-key" in done.stdout + done.stderr, value)

    def test_unset_variable_is_reported_under_its_own_name(self):
        for shell in self.each_shell():
            done, sent, _ = self.run_block(f"{LINE} `WORKSPACE_TWO_KEY`", {"LINEAR_API_KEY": "default-key"}, shell)
            self.assertNotEqual(done.returncode, 0)
            self.assertTrue(sent is None, "fell back to another variable")   # another workspace's key
            self.assertTrue("WORKSPACE_TWO_KEY is not set" in done.stderr)
            self.assertFalse("LINEAR_API_KEY" in done.stderr)
            self.assertFalse("default-key" in done.stdout + done.stderr)
            done, sent, _ = self.run_block(None, {}, shell)
            self.assertTrue(sent is None, "sent a request with no key in the environment")
            self.assertTrue("LINEAR_API_KEY is not set" in done.stderr)

    def test_block_holds_no_tracing_or_echo_of_the_value(self):
        block = base_invocation()
        self.assertNotIn("set -x", block)
        self.assertNotIn("curl -v", block)
        self.assertEqual(block.count("printenv"), 2)   # the emptiness test and the header, nothing else


class ContractTextTest(unittest.TestCase):
    def test_template_carries_the_line_last_among_the_value_lines(self):
        lines = read("templates/issue-tracker.linear.md").splitlines()
        index = lines.index(f"{LINE} `{{{{API_KEY_VARIABLE}}}}`")
        self.assertTrue(lines[index - 1].startswith("- Repository property:"))
        self.assertEqual(lines[index + 1], "")
        rung = next(line for line in lines if line.startswith("2. No MCP but"))
        for phrase in ("`API key variable` line", "`LINEAR_API_KEY` when the line is absent", PATTERN,
                       "reported and never used as a name"):
            self.assertIn(phrase, rung)

    def test_examples_carry_the_default(self):
        for path in ("docs/examples/issue-tracker.powertrain.md", "docs/examples/issue-tracker.simple.md"):
            self.assertIn(f"{LINE} `LINEAR_API_KEY`\n", read(path), path)

    def test_map_lists_the_value_line_and_migration_reports_it(self):
        row = next(r for r in cu.load_map().rows if r.block == "API key variable")
        self.assertEqual((row.kind, row.section), ("value line", "Where issues live"))
        self.assertIn("reads as `LINEAR_API_KEY`", row.note)
        self.assertFalse(row.note.startswith("machine-read"))   # the status Action uses OAuth and never reads it

        def reported(text):
            return [d.kind for d in cu.differences(text) if d.block == "API key variable"]
        self.assertEqual(reported(contract(None)), ["absent"])
        self.assertEqual(reported(contract(f"{LINE} `WORKSPACE_TWO_KEY`")), [])

    def test_setup_and_migration_fill_the_placeholder(self):
        setup = read("skills/setup-linear-tracking/SKILL.md")
        self.assertIn("`{{API_KEY_VARIABLE}}`: the variable name recorded in step 1, or `LINEAR_API_KEY`", setup)
        self.assertIn("otherwise use the default without a question", setup)
        self.assertIn("Ask for the variable's name, never the key", setup)
        self.assertIn(PATTERN, setup)
        migrate = read("skills/migrate-linear-tracking/SKILL.md")
        self.assertIn("| API key variable (`{{API_KEY_VARIABLE}}`) |", migrate)
        self.assertIn("listed for correction and never used as a name", migrate)
        self.assertIn("`{{API_KEY_VARIABLE}}`", read("references/migrate-retrofit.md"))

    def test_validator_reports_a_malformed_line(self):
        reference = read("references/settings-validation.md")
        row = next(line for line in reference.splitlines() if line.startswith("| API key variable / local |"))
        for phrase in (PATTERN, "`FAIL`", "An absent line is `N/A`", "never printed"):
            self.assertIn(phrase, row)
        self.assertIn('--header "Authorization: $(printenv "$key_var")"', reference)
        skill = read("skills/validate-linear-settings/SKILL.md")
        self.assertIn("`API key variable / local` row's `FAIL`", skill)
        self.assertIn("the report names that variable", skill)

    def test_no_file_sends_the_hardcoded_variable(self):
        """Wherever the GraphQL rung is described, the name is the contract's, with the default named."""
        for path in ("references/graphql.md", "references/settings-validation.md", "references/fundamentals.md",
                     "references/target-repo.md", "templates/issue-tracker.linear.md",
                     "skills/setup-linear-tracking/SKILL.md", "skills/migrate-linear-tracking/SKILL.md",
                     "skills/validate-linear-settings/SKILL.md", "README.md", "docs/guide.md"):
            text = read(path)
            self.assertIn("API key variable", text, path)
            for sent in re.findall(r"Authorization: \$\S+", text):
                if path == "references/graphql.md" and sent == 'Authorization: $LINEAR_API_KEY"`':
                    continue   # the prose example of writing the checked name directly
                self.assertTrue(sent.startswith("Authorization: $(printenv"), (path, sent))
        for path in ("skills/orient-spine/SKILL.md", "skills/linear-tracking/SKILL.md"):
            self.assertIn("`API key variable` line", read(path), path)   # an older repo copy lacks the read


if __name__ == "__main__":
    unittest.main()
