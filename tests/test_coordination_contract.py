"""Phrase-level checks for the session-coordination surfaces.

These catch a renamed section, a dropped rule, or a field or code spelled two ways. They do not read the
instructions for meaning, run the lease script (tests/test_agent_lease.py does), or run an agent.
"""

import pathlib
import re
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
REFERENCE, SECTION = ROOT / "references/coordination.md", ROOT / "templates/coordination-section.linear.md"
DASHES = (chr(0x2014), chr(0x2013))

HEADINGS = ["Standing authority", "What always stops for a person", "Shared resources and the lease",
            "Local resources", "The task brief", "The result", "The section's lines", "The lease script"]
BRIEF = ["Task:", "Repository:", "Base:", "Head:", "Scope:", "Depends on:", "Shared resources:",
         "Local resources:", "Checks:", "Authority:", "Stop at:", "Stop and return if:", "Return:"]
RESULT = ["Result:", "Issue:", "PR:", "Stopped at:", "Checks:", "Leases:", "Concerns:", "Next:"]
OUTCOMES = ["done", "done-with-concerns", "blocked", "needs-context"]
CODES = ["ok", "already_applied", "lease_held", "lease_expired", "not_a_repo", "error"]
OPERATIONS = ["take", "heartbeat", "renew", "release", "list"]
PLACEHOLDERS = {"{{MAX_WORKERS}}", "{{LEASE_SCRIPT}}", "{{LOCAL_RESOURCES}}", "{{ALWAYS_ASK}}",
                "{{STANDING_AUTHORITY}}", "{{SHARED_RESOURCES}}"}
FILES = (REFERENCE, SECTION, pathlib.Path(__file__), ROOT / "tests/test_agent_lease.py",
         ROOT / "templates/agent-lease.sh")  # every file the coordination work creates
LIFECYCLE = ROOT / "skills/linear-tracking/SKILL.md"
ADDITIONS = [  # the four passages the lifecycle skill gained, word for word
    "6. When the contract has a `## Coordination` section, read it and the plugin's `references/coordination.md` "
    "(two directories up from this skill), and apply that reference at the boundaries below. A contract without "
    "the section changes nothing here: no standing authority, no lease, no result block. A task brief from "
    "`coordinate-sessions` gives the issue, the exact base and head, the scope, and the stop point; re-read the "
    "issue as always, since the brief copies no acceptance criteria.",
    "When the contract has a `## Coordination` section, cut the branch from the brief's `Base` SHA when there is "
    "a brief, and before the step a \"Shared resources\" row names in its \"Take before\" cell, take that row's "
    "lease as `references/coordination.md`, \"Shared resources and the lease\", describes; a refused take or a "
    "script that cannot run stops only that step.",
    "When the contract has a `## Coordination` section, first check standing authority "
    "(`references/coordination.md`, \"Standing authority\"): the baseline, the contract's list, an `Authority:` "
    "line on the issue or its parent, and an existing answer in the comments. Stop only for what none of them "
    "covers or for anything under \"What always stops for a person\". A held lease or a brief that is wrong is "
    "not a question for a person: it is `blocked` or `needs-context` in the result.",
    "When the contract has a `## Coordination` section, heartbeat each lease you hold immediately before the "
    "effect it guards (the merge, the deploy command) and do not perform the effect on a refusal; release each "
    "lease when its row's \"Hold until\" is true and anything still held at finish. Under that section, merge your own PR only when "
    "a standing grant or your human partner's own word covers merging; otherwise stop at `PR ready`. Stopping at `PR ready` is not finish: keep a "
    "lease whose \"Hold until\" is not yet true and list it under `Leases:` in the result. When you were started "
    "with a task brief, end your last message with the result block of `references/coordination.md`, "
    "\"The result\".",
]


def section_of(path, heading):
    """The text from the heading line titled `heading`, at any level, up to the next heading of the same or a
    higher level. A `#` line inside a fenced block is not a heading."""
    fence, level, found = "", 0, []
    for line in path.read_text().splitlines():
        mark = re.match(r"\s*(`{3,}|~{3,})(.*)", line)
        title = None if fence else re.match(r"(#{1,6})\s+(.*?)\s*$", line)
        if mark and not fence:
            fence = mark[1]
        elif mark and mark[1].startswith(fence) and not mark[2].strip():
            fence = ""
        if title and level and len(title[1]) <= level:
            break
        if title and not level and title[2] == heading:
            level = len(title[1])
        if level:
            found.append(line)
    if not level:
        raise AssertionError(f"no heading {heading!r} in {path}")
    return "\n".join(found)


def first_block(text):
    """The lines of the first fenced block in `text`."""
    return re.search(r"(?ms)^```\w*\n(.*?)^```$", text)[1].splitlines()


def items(text):
    """The top-level list items in `text`."""
    return re.findall(r"(?m)^(?:-|\d+\.) .+$", text)


class SectionOfTest(unittest.TestCase):
    def test_it_ends_at_the_same_or_a_higher_level_and_skips_fences(self):
        with tempfile.TemporaryDirectory() as folder:
            path = pathlib.Path(folder) / "a.md"
            path.write_text("# T\n### 5f. One\na\n````md\n```\n## no\n````\n#### Sub\nb\n### Two\nc\n## Three\nd\n")
            self.assertEqual(section_of(path, "5f. One"),
                             "### 5f. One\na\n````md\n```\n## no\n````\n#### Sub\nb")
            self.assertEqual(section_of(path, "Two"), "### Two\nc")
            self.assertEqual(section_of(path, "Three"), "## Three\nd")
            for absent in ("no", "5f"):
                with self.assertRaises(AssertionError):
                    section_of(path, absent)


class ReferenceTest(unittest.TestCase):
    def test_the_sections_other_files_cite_exist(self):
        for heading in HEADINGS:
            self.assertTrue(section_of(REFERENCE, heading).startswith("## "), heading)

    def test_the_brief_and_result_blocks_hold_their_fields_in_order(self):
        for heading, fields in (("The task brief", BRIEF), ("The result", RESULT)):
            block = first_block(section_of(REFERENCE, heading))
            self.assertEqual([line.split(":")[0] + ":" for line in block], fields)
        self.assertEqual(block[0], "Result: " + " | ".join(OUTCOMES))

    def test_every_code_and_operation_is_named(self):
        text = section_of(REFERENCE, "The lease script")
        for word in CODES + OPERATIONS:
            self.assertIn(f"`{word}`", text)

    def test_the_always_ask_list_has_the_specs_eight_items(self):
        text = section_of(REFERENCE, "What always stops for a person")
        self.assertEqual(len(items(text)), 8)
        self.assertIn("A grant never widens itself", text)

    def test_the_fixed_stop_list_has_five_items(self):
        self.assertEqual(len(items(section_of(REFERENCE, "The fixed stop list"))), 5)
        self.assertIn("### The fixed stop list", section_of(REFERENCE, "The task brief"))

    def test_the_grant_line_has_one_form(self):
        self.assertIn("`Authority: <grant> (<who>, <YYYY-MM-DD>)`", section_of(REFERENCE, "Standing authority"))

    def test_the_source_of_the_script_is_recorded(self):
        text = section_of(REFERENCE, "The lease script")
        for word in ("d5a7e32", "f625a90ebe88716e5e4321ff5bd9773906af589f",
                     "skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh"):
            self.assertIn(word, text)

    def test_a_cell_nobody_can_convert_is_no_working_lease(self):
        text = section_of(REFERENCE, "The section's lines")
        self.assertRegex(text, r"whole number followed by `m` or `h`")
        self.assertIn("is treated as no working lease", text)

    def test_meta_is_a_url_or_plain_words(self):
        self.assertIn("never a title", section_of(REFERENCE, "Shared resources and the lease"))

    def test_the_script_is_run_quoted_against_the_target(self):
        self.assertIn('"<target root>/<lease script>" -C "<target root>"',
                      section_of(REFERENCE, "Shared resources and the lease"))

    def test_stopping_at_pr_ready_keeps_the_lease(self):
        self.assertIn("Stopping at `PR ready` is not finish", section_of(REFERENCE, "Shared resources and the lease"))

    def test_a_missing_script_line_is_no_working_lease(self):
        self.assertIn("A section with no `Lease script` line has no working lease",
                      section_of(REFERENCE, "The section's lines"))

    def test_list_never_decides_that_a_resource_is_free(self):
        self.assertIn("Never conclude from `list` that a resource is free",
                      section_of(REFERENCE, "Shared resources and the lease"))


class SectionTemplateTest(unittest.TestCase):
    def test_the_template_is_the_specs_shape(self):
        text = SECTION.read_text()
        self.assertEqual(set(re.findall(r"\{\{[A-Z_]+\}\}", text)), PLACEHOLDERS)
        self.assertIn("- Coordinator seat: TTL `60m`, max `12h`", text)
        self.assertIn("| Name | Guards | Take before | Hold until | TTL | Max |", text)
        self.assertEqual(re.findall(r"(?m)^#+ .+$", text),
                         ["## Coordination", "### Standing authority", "### Shared resources"])


class FundamentalsTest(unittest.TestCase):
    def test_fundamentals_states_the_three_rules_and_that_they_are_opt_in(self):
        text = section_of(ROOT / "references/fundamentals.md", "Coordination")
        for phrase in ("## Coordination", "standing authority", "shared resource", "local resource",
                       "references/coordination.md", "A contract without the section behaves as before"):
            self.assertIn(phrase, text)
        self.assertNotIn("\u2014", text)


class LifecycleTest(unittest.TestCase):
    def test_the_lifecycle_additions_are_each_conditional_on_the_section(self):
        text = LIFECYCLE.read_text()
        for sentence in ADDITIONS:
            self.assertIn(sentence, text)
            self.assertIn("`## Coordination` section", sentence)


class NoEmDashTest(unittest.TestCase):
    def test_no_em_dash_in_the_new_files(self):
        for path in FILES:
            for dash in DASHES:
                self.assertNotIn(dash, path.read_text(), path.name)


if __name__ == "__main__":
    unittest.main()
