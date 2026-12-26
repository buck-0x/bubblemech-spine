"""Phrase-level checks for the session-coordination surfaces.

These catch a renamed section, a dropped rule, or a field or code spelled two ways. They do not read the
instructions for meaning, run the lease script (tests/test_agent_lease.py does), or run an agent.
"""

import json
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
SKILL = ROOT / "skills/coordinate-sessions/SKILL.md"
STOP = "No Coordination section in this repository's contract; run migrate-linear-tracking to add one."
FILES = (REFERENCE, SECTION, SKILL, SKILL.parent / "agents/openai.yaml", pathlib.Path(__file__), ROOT / "tests/test_agent_lease.py",
         ROOT / "templates/agent-lease.sh", ROOT / "tests/coordination-scenarios.md")  # every file the coordination work creates
SETUP = ROOT / "skills/setup-linear-tracking/SKILL.md"
MIGRATE, RETROFIT = ROOT / "skills/migrate-linear-tracking/SKILL.md", ROOT / "references/migrate-retrofit.md"
VALIDATION = ROOT / "references/settings-validation.md"
LIFECYCLE = ROOT / "skills/linear-tracking/SKILL.md"
ADDITIONS = [  # the four passages the lifecycle skill gained, word for word
    "6. When the contract has a `## Coordination` section, read it and the plugin's `references/coordination.md` "
    "(two directories up from this skill), and apply that reference at the boundaries below. A contract without "
    "the section changes nothing here: no standing authority, no lease, no result block. A task brief from "
    "`coordinate-sessions` gives the issue, the exact base and head, the scope, and the stop point; re-read the "
    "issue as always, since the brief copies no acceptance criteria.",
    "When the contract has a `## Coordination` section, cut the branch from the brief's `Base` SHA when there is "
    "a brief, and before the step a \"Shared resources\" row names in its \"Take before\" cell, take that row's "
    "lease as `references/coordination.md`, \"Shared resources and the lease\", describes; a refused take or "
    "no working lease stops only that step.",
    "When the contract has a `## Coordination` section, first check standing authority "
    "(`references/coordination.md`, \"Standing authority\"): the baseline, the contract's list, an `Authority:` "
    "line on the issue or its parent, and an existing answer in the comments. Stop only for what none of them "
    "covers, or for an action under \"What always stops for a person\" that neither a line in the contract's list names exactly nor your human partner's answer to that exact question covers. A held lease or a brief that is wrong is "
    "not a question for a person: it is `blocked` or `needs-context` in the result.",
    "When the contract has a `## Coordination` section, heartbeat each lease you hold immediately before the "
    "effect it guards (the merge, the deploy command) and perform the effect only when that heartbeat answers `ok`; release each "
    "lease when its row's \"Hold until\" is true and anything still held at finish. Under that section, merge your own PR only when "
    "a standing grant or your human partner's own word covers merging; otherwise stop at `PR ready`. Stopping at `PR ready` is not finish: keep a "
    "lease whose \"Hold until\" is not yet true and list it under `Leases:` in the result, or, with no brief, name it in your report. When you were started "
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


class SkillTest(unittest.TestCase):
    def test_frontmatter(self):
        head = SKILL.read_text().split("\n---", 1)[0]
        self.assertRegex(head, r"(?m)^name: coordinate-sessions$")
        self.assertRegex(head, r"(?m)^disable-model-invocation: true$")

    def test_fixed_strings(self):
        text = SKILL.read_text()
        for word in (STOP, "resource:coordinator", "coordinator:<token>", "--ttl 3600 --max 43200",
                     "references/coordination.md", "references/target-repo.md", *OUTCOMES):
            self.assertIn(word, text)

    def test_every_outcome_word_has_an_action(self):
        actions = re.findall(r"(?m)^- `([\w-]+)`:", section_of(SKILL, "Results"))
        self.assertEqual(actions, OUTCOMES)

    def test_the_sections_it_cites_exist(self):
        cited = re.findall(r'`references/coordination\.md`, "([^"]+)"', SKILL.read_text())
        self.assertIn("The task brief", cited)
        for heading in cited:
            section_of(REFERENCE, heading)

    def test_the_loop_has_seven_steps_in_order(self):
        steps = re.findall(r"(?m)^(\d+)\. \*\*(.+?)\*\*", section_of(SKILL, "The loop"))
        self.assertEqual([int(number) for number, _ in steps], list(range(1, 8)))
        for (_, title), word in zip(steps, ("seat", "in flight", "scope", "dispatchable", "Dispatch", "result", "Repeat")):
            self.assertIn(word, title)
        self.assertIn("a ceiling, not a target", section_of(SKILL, "The loop"))

    def test_lease_commands_are_quoted_against_the_target_and_touch_only_the_seat(self):
        text = SKILL.read_text()
        commands = [line for block in re.findall(r"(?ms)^```bash\n(.*?)^```$", text) for line in block.splitlines()]
        prefix = '"<target root>/<lease script>" -C "<target root>" '
        seat = "resource:coordinator coordinator:<token>"
        self.assertEqual(commands, [prefix + f"take {seat} --ttl 3600 --max 43200", prefix + f"heartbeat {seat}",
                                    prefix + f"renew {seat}", prefix + f"release {seat}", prefix + "list"])
        self.assertNotRegex(text, r"(?m)(^|&& |`)cd ")

    def test_a_result_that_cannot_be_read_is_no_result(self):
        self.assertIn("is treated as a worker that ended without a result", SKILL.read_text())

    def test_results_are_checked_by_what_they_claim(self):
        text = section_of(SKILL, "Results")
        for phrase in ("Compare what the result claims with what you read",
                       "when it says `PR: none`, no PR exists for the branch",
                       "For `done` and `done-with-concerns` only, the required checks passed on that head",
                       "at or past the contract's merge status", "no working lease"):
            self.assertIn(phrase, text)

    def test_blocked_work_is_resumed_only_after_a_visible_change(self):
        self.assertIn("only after a visible change", section_of(SKILL, "Results"))
        self.assertIn("the worker's own `take` still decides", section_of(SKILL, "Results"))
        self.assertIn("revisit each issue this run briefed that returned `blocked`", section_of(SKILL, "The loop"))

    def test_the_run_ends_by_outstanding_results_whoever_started_the_worker(self):
        text = section_of(SKILL, "The loop")
        self.assertIn("every issue this run briefed whose result is outstanding, whoever started the worker", text)
        self.assertIn("no result is outstanding, and no `blocked` issue can be resumed", text)
        self.assertNotRegex(SKILL.read_text(), r"worker you started")

    def test_base_must_contain_only_blockers_merged_into_the_target(self):
        text = section_of(SKILL, "The brief")
        self.assertIn("each blocker whose change merged into this target", text)
        self.assertIn("clears by its Linear status", text)
        section_of(ROOT / "references/cross-repo.md", "Order across repositories")

    def test_a_worker_that_makes_no_progress_is_not_briefed_a_third_time(self):
        self.assertIn("its branch head has not moved since that brief, report it and do not brief it a third time",
                      section_of(SKILL, "Results"))

    def test_the_skill_names_no_host_tool(self):
        for word in ("Task tool", "subagent_type", "start_session"):
            self.assertNotIn(word, SKILL.read_text())

    def test_claude_lists_the_skill(self):
        self.assertIn("./skills/coordinate-sessions",
                      json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["skills"])


class SetupTest(unittest.TestCase):
    def test_step_5f_asks_the_specs_questions_in_order(self):
        step = section_of(SETUP, "5f. Offer coordination")
        asked = ["merge your own PR", "automated reviewer", "approved parent", "always be asked",
                 "shared resources", "collides", "Max workers", "scripts/agent-lease.sh"]
        self.assertEqual(sorted(asked, key=step.index), asked)
        self.assertIn("Default no", step)

    def test_step_5f_is_the_last_optional_step_before_the_files_are_written(self):
        steps = re.findall(r"(?m)^### (\w+)\.", SETUP.read_text())
        self.assertEqual(steps[steps.index("6") - 1], "5f")

    def test_step_6_names_every_placeholder_and_installs_the_script(self):
        text = section_of(SETUP, "6. Write the config files")
        for word in (*PLACEHOLDERS, "templates/coordination-section.linear.md", "COORDINATION-SECTION",
                     "templates/agent-lease.sh", "chmod +x", "hash-object", "None granted."):
            self.assertIn(word, text)

    def test_setup_refuses_an_invalid_row(self):
        for phrase in ("over 24 hours", "TTL over its maximum", "`coordinator` is reserved"):
            self.assertIn(phrase, section_of(SETUP, "5f. Offer coordination"))

    def test_the_section_is_written_only_after_the_script_is_checked(self):
        text = section_of(SETUP, "6. Write the config files")
        self.assertIn("If step 5f was yes, install the lease script first (item 5)", text)
        self.assertRegex(text, r"(?m)^5\. Install the lease script")
        self.assertIn("if step 5f was no, or the script was not installed, leave the marker in place", text)

    def test_the_script_is_staged_and_lands_with_the_contract(self):
        text = section_of(SETUP, "6. Write the config files")
        self.assertIn("git add <lease script path> # only when item 5 installed the script (its check passed)", text)
        self.assertIn("does not approve and gives no other path, the script is not installed", text)
        self.assertRegex(text, r"contract-only PR \([^)]*the lease script")

    def test_the_blob_id_is_recorded_only_in_the_reference(self):
        self.assertNotIn("f625a90", SETUP.read_text())


class MigrationTest(unittest.TestCase):
    def test_the_four_items(self):
        text = RETROFIT.read_text()
        for phrase in ("COORDINATION-SECTION", "both or neither", "defaulting to no",
                       "ls-files 'SKILL.md' '*/SKILL.md'", "docs/agents/coordination-*.md",
                       "never rewrites or deletes", "adds no `SYNC-TODO`"):
            self.assertIn(phrase, text)

    def test_the_items_sit_in_detection_and_the_merge_rules(self):
        self.assertRegex(section_of(RETROFIT, "Detection"), r"(?m)^- Coordination: ")
        rule = re.search(r"(?m)^- \*\*Coordination section:\*\* .+$", section_of(RETROFIT, "Merge rules"))[0]
        self.assertIn("preserve it verbatim", rule)

    def test_the_installed_script_is_read_from_the_fetched_entry_branch(self):
        text = section_of(RETROFIT, "Detection")
        self.assertIn('git -C "<target root>" fetch <remote> <entry branch>', text)
        self.assertIn('ls-tree FETCH_HEAD -- "<lease script path>"', text)
        self.assertNotIn("ls-tree <remote>/<entry branch>", text)
        self.assertIn('git hash-object "<plugin>/templates/agent-lease.sh"', text)

    def test_the_skill_carries_the_items_into_the_manifest(self):
        text = MIGRATE.read_text()
        self.assertIn("**Coordination, every lane.**", text)
        self.assertIn("setup step 5f", text)

    def test_the_gate_and_the_write_cover_the_items(self):
        self.assertRegex(section_of(MIGRATE, "3. Confirm"), r"(?m)^- Coordination: ")
        execute = section_of(MIGRATE, "4. Execute")
        self.assertIn("setup step 6", execute)
        self.assertIn("git add <lease script path> # only when this run installed or replaced the script "
                      "(its check passed)", execute)

    def test_no_marker_means_neither_section_nor_script(self):
        text = section_of(RETROFIT, "Detection")
        self.assertIn("check that the contract as it will be written carries the `COORDINATION-SECTION` marker", text)
        self.assertIn("Without the marker, install neither the section nor the script", text)
        execute = section_of(MIGRATE, "4. Execute")
        self.assertLess(execute.index("no marker means neither the section nor the script"),
                        execute.index("With the marker, install the lease script"))

    def test_every_contract_only_pr_list_carries_the_lease_script(self):
        for path, count in ((SETUP, 1), (MIGRATE, 2), (RETROFIT, 1), (ROOT / "references/folder-projects.md", 1)):
            lists = re.findall(r"contract-only PR (\([^)]*nothing else\))", path.read_text())
            self.assertEqual(lists, ["(the contract, the workflow file, any folder file, and the lease script when "
                                     "the contract has the Coordination section, nothing else)"] * count, path.name)


class ValidationTest(unittest.TestCase):
    def test_two_local_rows(self):
        text = VALIDATION.read_text()
        self.assertIn("| Coordination section / local |", text)
        self.assertIn("| Lease script / local |", text)
        for row in (r for r in text.splitlines() if r.startswith(("| Coordination section / local", "| Lease script / local"))):
            self.assertIn("`N/A`", row)

    def test_the_section_row_names_the_five_lines_of_the_template(self):
        row = next(r for r in VALIDATION.read_text().splitlines() if r.startswith("| Coordination section / local"))
        labels = re.findall(r"(?m)^- ([\w ]+):", SECTION.read_text())
        self.assertEqual(len(labels), 5)
        for label in labels:
            self.assertIn(f"`{label}`", row)

    def test_the_skill_and_a_scenario_cover_the_rows(self):
        self.assertIn("coordination rows", (ROOT / "skills/validate-linear-settings/SKILL.md").read_text())
        scenarios = (ROOT / "tests/settings-validation-scenarios.md").read_text()
        for row in ("Coordination section / local", "Lease script / local"):
            self.assertIn(row, scenarios)


MODIFIED = (  # the older files the coordination work edited; the plan itself is history and is left out
    ".claude-plugin/plugin.json", ".claude-plugin/marketplace.json", ".codex-plugin/plugin.json", "CONTRIBUTING.md",
    "README.md", "docs/guide.md", "docs/specs/2026-12-11-session-coordination-design.md",
    "references/contract-upgrade.md", "references/folder-projects.md", "references/fundamentals.md",
    "references/migrate-retrofit.md", "references/settings-validation.md", "references/target-repo.md",
    "scripts/contract_upgrade.py", "skills/linear-tracking/SKILL.md", "skills/migrate-linear-tracking/SKILL.md",
    "skills/setup-linear-tracking/SKILL.md", "skills/validate-linear-settings/SKILL.md",
    "templates/issue-tracker.linear.md", "tests/README.md", "tests/lifecycle-scenarios.md",
    "tests/settings-validation-scenarios.md", "tests/test_completion_scope_contract.py",
    "tests/test_contract_upgrade.py", "tests/test_cross_repo_contract.py", "tests/test_promotion_path_contract.py",
    "tests/test_repo_consistency.py", "tests/test_target_repo_contract.py",
)
# split so that this file, which the scan covers, does not hold the spellings it forbids
MISSPELLED = ("lease" "-held", "needs " "context", "done with " "concerns", "PR" "-ready", "coordinate-" "session ",
              "Co-" "ordination")


class DocsTest(unittest.TestCase):
    def test_the_docs_name_the_skill_in_both_agents(self):
        for path in ("README.md", "tests/README.md"):
            text = (ROOT / path).read_text()
            self.assertIn("/coordinate-sessions", text, path)
            self.assertIn("$bubblemech-spine:coordinate-sessions", text, path)

    def test_the_guide_gives_the_steps_a_person_takes(self):
        text = section_of(ROOT / "docs/guide.md", "Coordinating sessions")
        for phrase in ("release resource:", "agent-leases", "cancel superseded runs", "harness-plugin",
                       "one clone on one machine", '"<target root>/<lease script>" -C "<target root>" list',
                       '"<target root>/<lease script>" -C "<target root>" release resource:<name> <holder>'):
            self.assertIn(phrase, text)

    def test_scenarios_45_to_55_are_listed(self):
        text = (ROOT / "tests/README.md").read_text()
        numbers = [str(n) for n in range(45, 56)]
        self.assertEqual(re.findall(r"(?m)^(4[5-9]|5[0-5])\. ", text), numbers)
        rows = re.findall(r"(?m)^(\d+)\. (.+)$", (ROOT / "tests/coordination-scenarios.md").read_text())
        self.assertEqual([number for number, _ in rows], numbers)
        known = set()
        for path in ROOT.glob("tests/test_*.py"):
            known.update(re.findall(r"(?m)^\s+def (test_\w+)\(", path.read_text()))
        for number, row in rows:
            self.assertTrue(re.findall(r"`(?:unit: test_\w+|simulated|live)`", row), number)
            self.assertEqual(set(re.findall(r"`unit: (test_\w+)`", row)) - known, set(), number)

    def test_fixed_strings_are_spelled_one_way_everywhere(self):
        for path in (*FILES, *(ROOT / name for name in MODIFIED)):
            text = path.read_text()
            for word in MISSPELLED:
                self.assertNotIn(word, text, path.name)


class NoEmDashTest(unittest.TestCase):
    def test_no_em_dash_in_the_new_files(self):
        for path in FILES:
            for dash in DASHES:
                self.assertNotIn(dash, path.read_text(), path.name)


if __name__ == "__main__":
    unittest.main()
