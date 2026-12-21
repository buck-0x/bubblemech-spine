"""Phrase-level consistency checks for the target-repository surfaces.

These catch a renamed section, a dropped rule, a command form that changed, or a
pointer that lost its markers. They do not read the instructions for meaning,
exercise Linear or GitHub, or run an agent.
"""

import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
DASHES = (chr(0x2014), chr(0x2013))


def read(path):
    return (ROOT / path).read_text()


def section(text, heading):
    """Body of a level-2 section, ignoring headings inside fenced code."""
    start = text.index(heading)
    lines = text[start + len(heading):].splitlines(keepends=True)
    out, fenced = [], False
    for line in lines:
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            break
        out.append(line)
    return "".join(out)


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/target-repo.md")

    def test_headings(self):
        for heading in ("## Resolve the target", "## Run against the target", "## Check where writes land",
                        "## Per session and per target", "## One issue in several repositories",
                        "## Ids Linear does not return", "## Each skill's opening step"):
            self.assertIn(heading, self.text)

    def test_commands(self):
        for command in ("git -C <directory> rev-parse --show-toplevel",
                        "git rev-parse --path-format=absolute --git-common-dir",
                        "git -C <target root> diff --cached --name-only", "git check-ignore -q",
                        "-R <owner>/<name>", "repos/<owner>/<name>/", "--hostname <host>"):
            self.assertIn(command, self.text)

    def test_a_cd_is_not_one_of_the_forms(self):
        body = section(self.text, "## Run against the target")
        self.assertIn("A `cd` is not one of the forms", body)
        self.assertNotRegex(self.text, r"(?m)^\s*cd \S")

    def test_event_without_a_path_and_the_question(self):
        body = section(self.text, "## Resolve the target")
        for phrase in ("nearest existing ancestor", "the target already used for that issue in this session",
                       "asks which repository the issue is being worked in", "never matched by similarity"):
            self.assertIn(phrase, body)

    def test_span_check_reads_every_contract(self):
        body = section(self.text, "## One issue in several repositories")
        for phrase in ("GitHub integration installed: true", "one issue per repository",
                       "spans repositories: <ID> (no record from <repository>)"):
            self.assertIn(phrase, body)

    def test_id_rules_and_both_next_steps(self):
        body = section(self.text, "## Ids Linear does not return")
        for phrase in ("team *id*", "never a key or a name", "the identifier Linear returns",
                       "sign in there", "validate-linear-settings", "migrate-linear-tracking"):
            self.assertIn(phrase, body)

    def test_every_skill_has_an_opening_step(self):
        body = section(self.text, "## Each skill's opening step")
        for skill in ("linear-tracking", "orient-spine", "setup-linear-tracking", "migrate-linear-tracking",
                      "validate-linear-settings", "setup-spine", "amend-spine"):
            self.assertIn("`%s`" % skill, body)
        self.assertIn("whether another repository was meant", body)

    def test_fallback_is_under_the_target(self):
        body = section(self.text, "## Per session and per target")
        for phrase in ("<target>/.scratch/<feature-slug>/issues/", "stage nothing", "SYNC-TODO:"):
            self.assertIn(phrase, body)

    def test_a_target_outside_the_session_is_granted_first(self):
        body = section(self.text, "## Run against the target")
        for phrase in ("--add-dir", "never worked around", "may ask for approval where plain `git` does not"):
            self.assertIn(phrase, body)

    def test_a_linked_worktree_takes_its_fallback_files_with_it(self):
        body = section(self.text, "## Per session and per target")
        self.assertIn("before the worktree is removed", body)


class PointerTest(unittest.TestCase):
    def test_home_block(self):
        text = read("templates/home-block.agents.md")
        self.assertTrue(text.startswith("<!-- linear-tracking-home:begin -->"))
        self.assertTrue(text.rstrip().endswith("<!-- linear-tracking-home:end -->"))
        for phrase in ("docs/agents/issue-tracker.md", "names Linear", "name that repository"):
            self.assertIn(phrase, text)
        self.assertNotIn("{{", text)
        self.assertLessEqual(len(text.splitlines()), 8)

    def test_tracking_block(self):
        text = read("templates/tracking-block.agents.md")
        self.assertTrue(text.startswith("<!-- linear-tracking:begin -->\n"))
        self.assertTrue(text.endswith("<!-- linear-tracking:end -->\n"))
        self.assertIn("this repository's `docs/agents/issue-tracker.md`", text)
        self.assertIn("from whatever directory the session started in", text)

    def test_install_pointer_scopes_its_load_check(self):
        text = read("references/install-tracking-pointer.md")
        self.assertIn("a session that started in that repository", text)

    def test_no_dashes(self):
        for path in ("references/target-repo.md", "templates/home-block.agents.md",
                     "templates/tracking-block.agents.md"):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)


class FundamentalsTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/fundamentals.md")

    def test_config_as_flag_is_per_repository(self):
        body = section(self.text, "## Config-as-flag")
        for phrase in ("when work first belongs to it", "a repository without one is untracked",
                       "one home project", "another project of the same team",
                       "except what a folder project receives or what follows this repository's to-spec parent"):
            self.assertIn(phrase, body)
        self.assertNotIn("one repo binds to exactly one project", self.text)

    def test_retired_spec_document_follows_its_parent(self):
        row = next(line for line in section(self.text, "## Entity mapping").splitlines()
                   if line.startswith("| Retired spec"))
        self.assertIn("its parent issue's project", row)
        self.assertIn("otherwise in the home project", row)
        self.assertNotIn("in the project,", row)

    def test_pointers(self):
        for heading in ("## Lifecycle skill and activation", "## Escalation criteria"):
            self.assertIn("home pointer", section(self.text, heading), heading)

    def test_counts_do_not_change(self):
        self.assertIn("the principle and ten invariants below", self.text)
        self.assertEqual(len(re.findall(r"(?m)^## ", self.text)), 11)


class LifecycleSkillTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/linear-tracking/SKILL.md")
        self.front = self.text.split("---")[1]

    def test_description_reaches_outside_the_working_directory(self):
        self.assertIn("including one outside the working directory", self.front)
        self.assertNotIn("in a repository whose docs/agents/issue-tracker.md names Linear", self.front)

    def test_cites_both_references(self):
        self.assertIn("references/target-repo.md", self.text)
        self.assertIn("references/folder-projects.md", self.text)

    def test_step_one_and_three(self):
        for phrase in ("ends tracking for that repository only", "SYNC-TODO: folder project text not installed",
                       "team id", "one of this repository's projects", "GitHub integration installed"):
            self.assertIn(phrase, self.text)
        self.assertNotIn("Everything you create still goes in the home project", self.text)

    def test_guards_for_older_contracts(self):
        paragraph = next(p for p in self.text.split("\n\n") if p.startswith("Whatever the contract's version"))
        self.assertIn("the project does not matter", paragraph)
        self.assertIn("whose preface names this parent issue's URL", paragraph)

    def test_failure_and_recovery_is_under_the_target(self):
        body = section(self.text, "## Failure and recovery")
        for phrase in ("git check-ignore -q", "Project: <name> (id <id>)", "names the target"):
            self.assertIn(phrase, body)

    def test_finish_once_spans_repositories(self):
        self.assertIn("each repository's commits", section(self.text, "## Finish once"))

    def test_pr_review_names_the_target(self):
        self.assertIn("-R <owner>/<name>", read("references/pr-review.md"))


class SpineSkillsTest(unittest.TestCase):
    def test_opening_step_and_back_link(self):
        for path in ("skills/setup-spine/SKILL.md", "skills/amend-spine/SKILL.md"):
            text = read(path)
            self.assertIn("references/target-repo.md", text, path)
            self.assertIn("whether another repository was meant", text, path)
            self.assertIn("Project spine (<owner>/<name>): <link>", text, path)

    def test_an_old_line_counts_or_is_left_alone(self):
        for path in ("skills/setup-spine/SKILL.md", "skills/amend-spine/SKILL.md"):
            text = read(path)
            self.assertIn("counts as present", text, path)
            self.assertIn("left alone", text, path)

    def test_back_link_goes_on_the_home_project_only(self):
        self.assertIn("home project only", read("skills/setup-spine/SKILL.md"))


def test_names():
    names = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        names.update(re.findall(r"(?m)^\s+def (test_\w+)\(", path.read_text()))
    return names


class PackagingTest(unittest.TestCase):
    def test_readme(self):
        # Reference sections moved from README.md to docs/guide.md; the acceptance list to tests/README.md.
        testing = read("tests/README.md")
        readme = read("docs/guide.md") + testing
        for phrase in ("### Home repositories", "<!-- linear-tracking-home:begin -->", "linear-project.md",
                       "references/target-repo.md", "references/folder-projects.md",
                       "tests/target-repo-scenarios.md", "tests/folder-project-scenarios.md",
                       "at user level, or in the home repository"):
            self.assertIn(phrase, readme)
        numbers = [int(n) for n in re.findall(r"(?m)^(\d+)\. ", section(testing, "## Acceptance test"))]
        self.assertEqual(sorted(numbers), list(range(1, 43)))

    def test_scenario_files_are_tagged(self):
        known = test_names()
        for path in ("tests/target-repo-scenarios.md", "tests/folder-project-scenarios.md"):
            rows = re.findall(r"(?m)^(\d+)\. (.+)$", read(path))
            self.assertEqual([int(n) for n, _ in rows], list(range(1, len(rows) + 1)), path)
            self.assertGreaterEqual(len(rows), 20, path)
            for number, text in rows:
                tags = re.findall(r"`unit: (test_\w+)`|`(simulated)`|`(live)`", text)
                self.assertTrue(tags, "%s scenario %s has no tag" % (path, number))
                for unit, _, _ in tags:
                    if unit:
                        self.assertIn(unit, known, "%s scenario %s" % (path, number))

    def test_earlier_specs_are_annotated_not_rewritten(self):
        # The promotion-path spec writes its header lines without bold ("Status:"), so either form is read.
        for path in ("docs/specs/2026-09-20-require-project-design.md",
                     "docs/specs/2026-10-26-team-scope-and-repo-property-design.md",
                     "docs/specs/2026-10-27-promotion-path-design.md"):
            status = next(l for l in read(path).splitlines() if l.startswith(("**Status:**", "Status:")))
            self.assertIn("2026-11-28-target-repo-and-folder-projects-design.md", status, path)


if __name__ == "__main__":
    unittest.main()
