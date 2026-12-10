"""Phrase-level consistency checks for the cross-repository surfaces.

These catch a renamed section, a dropped rule, or a report line spelled two ways. They do not read the
instructions for meaning, exercise Linear or GitHub, or run an agent.
"""

import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
REFERENCE = "references/cross-repo.md"
TRACKER = "templates/issue-tracker.linear.md"
SPINE_SECTION = "templates/spine-section.linear.md"
DASHES = (chr(0x2014), chr(0x2013))
OPENING = "**Tickets that land in another repository.**"
LINE = "Lands in: https://<host>/<owner>/<name>"
SUFFIX = "(awaiting placement)"

SYNC_TODOS = {
    "place": "SYNC-TODO: place <ID> in <repository>",
    "check": "SYNC-TODO: check the app grants and Also merged on this team in <lead> and <repository> "
             "when placing <ID>",
    "status": "SYNC-TODO: add <status> to Also merged on this team in <repository>",
    "blocks": "SYNC-TODO: add blocks <blocker ID> -> <blocked ID>",
    "grant": "SYNC-TODO: grant the status Action's app in <repository> access to team <KEY>",
    "unlink": "SYNC-TODO: unlink <parent ID> from PR <number> in <lead>",
    "append": "SYNC-TODO: append deviation to <spec path> in <lead>",
    "merge": "SYNC-TODO: merge deviation PR <number> in <lead>",
    "close": "SYNC-TODO: close deviation PR <number> in <lead>",
    "declined": "SYNC-TODO: cross-repository text not installed",
    "section": "SYNC-TODO: cross-repository text incomplete (<section> not installed)",
    "clause": "SYNC-TODO: cross-repository text incomplete (<clause> not placed)",
}
WARNINGS = {
    "unreadable": "lands-in line unreadable: <ID>",
    "shared": "shared line may be wrong: <project>",
    "worked": "lands in <repository>, worked here: <ID>",
    "awaiting": "ticket awaiting placement: <ID>",
    "status": "status not recognized: <ID> (at <status>)",
}
NOT_YET = "Deviation not yet in spec: <short name>"
# (file, anchor that finds the one bullet or paragraph, fixed phrase). None as the anchor means "the whole file".
CLAUSES = (
    (TRACKER, "- **Children follow their parent:**",
     "except a ticket that lands in another repository, which takes the project that repository's rules give"),
    (TRACKER, "- If the source is an existing Linear issue",
     "a ticket that lands in another repository is still a sub-issue of this source and takes that "
     "repository's project"),
    (TRACKER, "- If the source is an existing Linear issue",
     "a source whose `Spec:` permalink names another repository"),
    (TRACKER, "- **Spine walk before publishing:**", "walk those tickets' scope against that repository's spine"),
    (TRACKER, "- **Finding and reading a spec parent:**", "read the spec on the lead's entry branch"),
    (TRACKER, "- **Finding and reading a spec parent:**", "works only the sub-issues that land in this repository"),
    (TRACKER, "- **Status flow:**", "under a cross-repository parent a PR names its own issue and nothing else"),
    (TRACKER, "- **Completion:**",
     "the PR of an issue under a cross-repository parent carries no word for the parent"),
    (TRACKER, "A PR references one with `Related to <ID>` or not at all",
     "Under a cross-repository parent it is not at all"),
    (TRACKER, "- **Branches carry the identifier:**",
     "under a cross-repository parent it carries only the feature slug"),
    (TRACKER, "- **Closing the parent:**", "Under a cross-repository parent no PR switches to `Fixes <parent-ID>`"),
    (TRACKER, "- **Completion:**", "a parent whose `Spec:` permalink names another repository is left to its lead"),
    (TRACKER, "The session finishing the last implementation dependency",
     "only a session whose target is the lead records that stage"),
    (TRACKER, "**Also merged on this team** names",
     "repositories on another team whose issues block, or are sub-issues of, this repository's"),
    (TRACKER, None, "a deviation found in a member repository lands in the lead's spec file"),
    (TRACKER, "retire its documents", "wherever it lands"),
    (TRACKER, None, "appends any `Deviation not yet in spec:` bullet that the section lacks"),
    (TRACKER, None, "gh pr list --state open --limit <n> --json number,title,files"),
    (TRACKER, None, "gh pr view <number> -R <owner>/<name>"),
    (SPINE_SECTION, "- **Plan retirement.**", "leaves a member ticket's file list and its SPINE-TODO lines alone"),
)


def read(path):
    return (ROOT / path).read_text()


def section(text, heading):
    """The body under one heading, up to the next heading of the same or a higher level."""
    depth = len(heading.split(" ", 1)[0])
    start = text.index(heading + "\n") + len(heading) + 1
    following = re.search(r"(?m)^#{1,%d} " % depth, text[start:])
    return text[start:start + following.start()] if following else text[start:]


def line_with(text, anchor):
    lines = [l for l in text.splitlines() if anchor in l]
    assert len(lines) == 1, (anchor, len(lines))
    return lines[0]


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read(REFERENCE)

    def test_headings(self):
        headings = re.findall(r"(?m)^## (.+)$", self.text)
        self.assertEqual(headings, [
            "The lead repository and its parent", "The `Lands in:` line", "Creating a ticket for a member",
            "Order across repositories", "PR words and branches", "Starting work",
            "Reading the spec from a member", "Recording a deviation from a member", "Whose issue it is",
            "Retirement across repositories", "Placing a ticket", "Listing another repository's status",
            "The edit set's clauses"])

    def test_the_line_and_how_it_is_compared(self):
        body = section(self.text, "## The `Lands in:` line")
        for phrase in (LINE, SUFFIX, "on a line of its own", "by owner and name, without regard to case",
                       "The host is written and not compared", "read as no line", WARNINGS["unreadable"],
                       "renamed, transferred, or cloned from a fork", "never rewrites it on an inference"):
            self.assertIn(phrase, body)

    def test_five_causes_end_in_one_fallback(self):
        body = section(self.text, "## Creating a ticket for a member")
        for phrase in ("no path", "no contract", "another tracker", "Ids Linear does not return",
                       "refuses the ticket as a sub-issue", SYNC_TODOS["place"], SYNC_TODOS["check"],
                       "No local fallback file", "never created in the member without its parent",
                       "One ticket, one repository"):
            self.assertIn(phrase, body)

    def test_recognized_has_one_definition(self):
        body = section(self.text, "## Order across repositories")
        for phrase in ("linear_merge_state", "A pre-merge status is never added to the line",
                       SYNC_TODOS["status"], SYNC_TODOS["blocks"], "by repository and not by team"):
            self.assertIn(phrase, body)

    def test_pr_words_and_the_grant(self):
        body = section(self.text, "## PR words and branches")
        for phrase in ("`Fixes <ticket ID>`", "not `Part of`", "never `Fixes <parent ID>`", "No `Related to`",
                       "only the feature slug", SYNC_TODOS["unlink"], SYNC_TODOS["grant"],
                       "Only a session whose target is the lead"):
            self.assertIn(phrase, body)

    def test_start_work_names_three_readings(self):
        body = section(self.text, "## Starting work")
        for phrase in ("before the claim", SUFFIX, "three readings", "With nobody to answer",
                       "works only the sub-issues that land in this repository"):
            self.assertIn(phrase, body)

    def test_spec_and_deviation_commands(self):
        reading = section(self.text, "## Reading the spec from a member")
        self.assertIn("git -C <lead> fetch", reading)
        self.assertIn("git -C <lead> show <remote>/<entry branch>:<spec path>", reading)
        self.assertIn("never runs the spec-parent lookup", reading)
        deviation = section(self.text, "## Recording a deviation from a member")
        for phrase in ("names no issue", "Deviation recorded in spec: <short name>", NOT_YET,
                       SYNC_TODOS["append"], SYNC_TODOS["merge"]):
            self.assertIn(phrase, deviation)

    def test_tie_rule(self):
        body = section(self.text, "## Whose issue it is")
        for phrase in (WARNINGS["worked"], WARNINGS["shared"], WARNINGS["awaiting"],
                       "The status Action does not read the line"):
            self.assertIn(phrase, body)

    def test_retirement(self):
        body = section(self.text, "## Retirement across repositories")
        for phrase in ("gh pr list --state open --limit <n> --json number,title,files", "gh pr diff <number>",
                       "gh pr view <number> -R <owner>/<name>", SYNC_TODOS["close"], "It closes none",
                       "A member repository retires nothing"):
            self.assertIn(phrase, body)

    def test_placement_and_the_status_recipe(self):
        placing = section(self.text, "## Placing a ticket")
        for phrase in ("a person's step", "new identifier", "remove the suffix", "confirm the parent",
                       "both ways"):
            self.assertIn(phrase, placing)
        recipe = section(self.text, "## Listing another repository's status")
        for phrase in ("references/migrate-retrofit.md", "never from the template's literal defaults",
                       "`Role statuses`", "`Secret store`", "no `Status driver` line"):
            self.assertIn(phrase, recipe)

    def test_lists_every_clause_with_its_phrase(self):
        body = section(self.text, "## The edit set's clauses")
        self.assertIn(OPENING, body)
        for _, _, phrase in CLAUSES:
            self.assertIn(phrase, body)
        self.assertEqual(len({phrase for _, _, phrase in CLAUSES}), 20)

    def test_every_report_line_and_warning_is_here(self):
        for text in (*SYNC_TODOS.values(), *WARNINGS.values(), NOT_YET, "(status not recognized)"):
            self.assertIn(text, self.text)

    def test_no_cd_and_no_dashes(self):
        self.assertNotRegex(self.text, r"(?m)^\s*cd \S")
        for dash in DASHES:
            self.assertNotIn(dash, self.text)


class FundamentalsTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/fundamentals.md")

    def test_entity_mapping_rows(self):
        body = section(self.text, "## Entity mapping")
        unit = line_with(body, "| Unit of work")
        self.assertIn("one `Lands in:` line naming the repository its change lands in", unit)
        self.assertIn("created by that repository's contract", unit)
        document = line_with(body, "| In-flight long-form document")
        self.assertIn("a session in another repository records a deviation in the spec's own repository", document)

    def test_project_spine_allows_a_wider_read(self):
        body = section(self.text, "## Project spine")
        self.assertIn("an orientation run may read several repositories that a home repository points at", body)
        self.assertIn("derives the same picture for each and writes nothing", body)

    def test_integration_rule_exception(self):
        body = section(self.text, "## GitHub integration rule")
        container = "`Part of <parent-ID>` for an implementation-scope container"
        exception = "except under a parent with a sub-issue that lands in another repository"
        self.assertLess(body.index(container), body.index(exception))
        self.assertIn("a PR names its own issue only", body)
        self.assertIn("no `Related to` for a release-scope parent either", body)
        self.assertIn("the parent moves by its sub-issues", body)

    def test_counts_and_pointer(self):
        self.assertIn("ten invariants", self.text)
        self.assertEqual(len(re.findall(r"(?m)^## ", self.text)), 11)
        self.assertIn("references/cross-repo.md", self.text)


PLACEHOLDERS = {"DEFAULT_BRANCH", "EXTRA_PROJECTS", "GITHUB_INTEGRATION", "PROJECT_ID", "PROJECT_NAME",
                "PROJECT_PROPERTY", "PROJECT_SHARED", "RELEASE_TRACKING", "TEAM_ID", "TEAM_KEY", "TEAM_PROPERTY"}


class ContractTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = read(TRACKER)
        self.tickets = section(self.text, "## Publishing tickets (to-tickets)")

    def test_opening_words_start_one_bullet_of_the_tickets_section(self):
        self.assertEqual(self.text.count(OPENING), 1)
        self.assertIn("- " + OPENING, self.tickets)

    def test_ticket_bullets(self):
        added = self.tickets[self.tickets.index("- " + OPENING):]
        for phrase in ("Lands in: https://<host>/<owner>/<name>", SUFFIX, "references/cross-repo.md",
                       "created by the rules of the repository it lands in", "`Fixes <ticket ID>`",
                       SYNC_TODOS["place"], SYNC_TODOS["check"], SYNC_TODOS["status"], SYNC_TODOS["blocks"],
                       SYNC_TODOS["grant"]):
            self.assertIn(phrase, added)

    def test_every_clause_sits_in_its_bullet(self):
        for path, anchor, phrase in CLAUSES:
            text = read(path)
            self.assertEqual(text.count(phrase), 1, phrase)
            if anchor is not None:
                self.assertIn(phrase, line_with(text, anchor), phrase)

    def test_clauses_without_a_single_line_sit_in_their_section(self):
        deviations = section(self.text, "## Recording deviations")
        for phrase in ("a deviation found in a member repository lands in the lead's spec file", NOT_YET,
                       SYNC_TODOS["append"], SYNC_TODOS["merge"], "names no issue"):
            self.assertIn(phrase, deviations)
        retiring = section(self.text, "## Retiring specs and plans")
        first = retiring[retiring.index("1. **Reconcile the Deviations section**"):
                         retiring.index("2. **Amend the spine**")]
        for phrase in ("appends any `Deviation not yet in spec:` bullet that the section lacks",
                       "gh pr list --state open --limit <n> --json number,title,files", "gh pr diff <number>",
                       "gh pr view <number> -R <owner>/<name>", SYNC_TODOS["close"]):
            self.assertIn(phrase, first)

    def test_branches_bullet_names_the_unattended_report(self):
        self.assertIn(SYNC_TODOS["unlink"], line_with(self.text, "- **Branches carry the identifier:**"))

    def test_also_merged_paragraph_keeps_its_name(self):
        paragraph = line_with(self.text, "**Also merged on this team** names")
        self.assertTrue(paragraph.startswith("**Also merged on this team** names"))
        self.assertIn("`none` when there are none", paragraph)

    def test_placeholder_set_is_unchanged(self):
        self.assertEqual(set(re.findall(r"{{([A-Z_]+)}}", self.text)), PLACEHOLDERS)

    def test_no_dashes_added(self):
        for path in (TRACKER, SPINE_SECTION):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)


TWO_ANSWERS = "name one repository, or sweep"


class TargetRepoReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/target-repo.md")

    def test_one_ticket_per_repository_and_the_question(self):
        body = section(self.text, "## One issue in several repositories")
        for phrase in ("Under a cross-repository parent a ticket never spans repositories",
                       "references/cross-repo.md", "three readings"):
            self.assertIn(phrase, body)

    def test_id_rule_exception(self):
        body = section(self.text, "## Ids Linear does not return")
        for phrase in ("a member's ticket under the lead's parent", "created in the lead", SUFFIX,
                       "No local fallback file is written for it"):
            self.assertIn(phrase, body)

    def test_opening_step(self):
        body = section(self.text, "## Each skill's opening step")
        self.assertTrue(body.lstrip().startswith("A skill that writes works on one target per run"))
        self.assertIn(TWO_ANSWERS, line_with(body, "- `orient-spine`"))
        self.assertIn("whether another repository was meant", body)

    def test_last_line(self):
        last = self.text.rstrip().splitlines()[-1]
        self.assertEqual(last, "Every skill that writes works on one target per run; `orient-spine`'s sweep "
                               "reads several and writes to none.")
        self.assertNotIn("no skill sweeps", self.text)


class FolderProjectsReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/folder-projects.md")
        self.shared = section(self.text, "## Shared projects")

    def test_line_decides_before_the_permalink(self):
        line, permalink = "a readable `Lands in:` line", "its parent's `Spec:` permalink ties it to nothing"
        self.assertIn(line, self.shared)
        self.assertIn(permalink, self.shared)
        for warning in ("unreadable", "shared", "worked", "awaiting"):
            self.assertIn(WARNINGS[warning], self.shared)
        self.assertIn(SUFFIX, self.shared)

    def test_children_rule_points_at_the_reference(self):
        body = section(self.text, "## Where a new item is created")
        self.assertIn("references/cross-repo.md", body)
        self.assertIn("a ticket that lands in another repository", body)


class GraphqlTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/graphql.md")
        self.spine = section(self.text, "## Spine")

    def test_relations_recipe(self):
        body = section(self.text, "### Relations and ties")
        for field in ("relations", "inverseRelations", "relatedIssue", "state", "team", "project",
                      "description", "parent", "attachments", "url"):
            self.assertIn(field, body)
        self.assertIn("keep only the `Lands in:` and `Spec:` lines", body)
        self.assertIn("one single-issue read per open issue", body)

    def test_open_parents_recipe_reads_what_decision_12_needs(self):
        for phrase in ("each sub-issue's state name and labels", "reduced to its `Lands in:` line",
                       "a parent reached from a member"):
            self.assertIn(phrase, self.spine)

    def test_create_and_filter_notes(self):
        mutations = section(self.text, "## Mutations")
        self.assertIn("`parentId` may name an issue on another team", mutations)
        self.assertIn("that repository's rules give", mutations)
        self.assertIn('description: { containsIgnoreCase: "Lands in: " }', self.text)

    def test_every_query_block_is_balanced(self):
        fence = "`" * 3
        for block in re.findall(fence + r"graphql\n(.*?)" + fence, self.text, re.S):
            self.assertEqual(block.count("{"), block.count("}"), block[:60])
            self.assertEqual(block.count("("), block.count(")"), block[:60])


class LifecycleSkillTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/linear-tracking/SKILL.md")

    def test_cites_the_reference(self):
        self.assertIn("references/cross-repo.md", self.text)

    def test_start_work_checks_the_line(self):
        context = section(self.text, "## Establish context")
        for phrase in ("`Lands in:` line", SUFFIX, "before the claim", "three readings",
                       "With nobody to answer"):
            self.assertIn(phrase, context)

    def test_pr_words_hold_whatever_the_contract_says(self):
        paragraph = line_with(self.text, "Whatever the contract's version")
        for phrase in ("cross-repository parent", "no word for the parent", "`Related to`"):
            self.assertIn(phrase, paragraph)

    def test_finish_rows(self):
        boundary = section(self.text, "## At each boundary")
        for phrase in ("Only a session whose target is the lead", "records no stage",
                       "only the feature slug", SYNC_TODOS["unlink"]):
            self.assertIn(phrase, boundary)

    def test_finish_once_routes_a_member_deviation(self):
        body = section(self.text, "## Finish once")
        for phrase in ("names no issue", NOT_YET, SYNC_TODOS["append"], SYNC_TODOS["merge"]):
            self.assertIn(phrase, body)

    def test_an_older_graphql_copy_is_covered(self):
        self.assertIn("relations recipe", line_with(self.text, "supplies what an older copy lacks"))

    def test_scenarios(self):
        scenarios = read("tests/lifecycle-scenarios.md")
        for phrase in ("Lands in:", SUFFIX, "cross-repository parent", "three readings",
                       SYNC_TODOS["unlink"].split(" <")[0]):
            self.assertIn(phrase, scenarios)


class OrientationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/orient-spine/SKILL.md")

    def test_two_answers(self):
        stable = section(self.text, "### 1. Stable read")
        self.assertIn(TWO_ANSWERS, stable)
        self.assertIn("home block", stable)
        self.assertNotIn("whether another repository was meant", self.text)

    def test_work_map_reads_relations(self):
        work_map = section(self.text, "### 2. Work map from Linear")
        for phrase in ("Relations and ties", "references/cross-repo.md", "This repository's",
                       "one single-issue read per open issue"):
            self.assertIn(phrase, work_map)
        self.assertIn("relations recipe", line_with(self.text, "an older"))

    def test_claim_check_ties_and_warns(self):
        claims = section(self.text, "### 3. Claim check")
        for warning in WARNINGS.values():
            self.assertIn(warning, claims)
        self.assertIn("(status not recognized)", self.text)
        self.assertIn("A sub-issue carrying the scope label is left out", claims)

    def test_three_sections_print_only_with_a_row(self):
        briefing = self.text[self.text.index("### 5. Print the briefing"):self.text.index("### 6.")]
        for heading, columns in (("## Led elsewhere", "Issue, Title, State, Parent, Lead"),
                                 ("## Waiting on", "Issue, Blocked by, Blocker's state, Where"),
                                 ("## Others wait on", "Issue, State, Blocks, Where")):
            self.assertIn(heading, self.text)
            self.assertIn(columns, briefing)
        self.assertIn("only when it has a row", briefing)

    def test_common_mistakes(self):
        mistakes = section(self.text, "## Common Mistakes")
        self.assertIn("pre-merge status", mistakes)
        self.assertIn("`Lands in:`", mistakes)


class SweepTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/orient-spine/SKILL.md")
        self.sweep = section(self.text, "## Sweep")

    def test_scope_is_read_from_disk(self):
        for phrase in ("`AGENTS.md`", "`CLAUDE.md`", "imports with `@`", "linear-tracking-home",
                       "resolves outside the repository's root", "prints the list it resolved",
                       "never matched by similarity", "confirms the list"):
            self.assertIn(phrase, self.sweep)

    def test_each_repository_is_its_own_target(self):
        for word in ("Untracked", "Not read", "no spine", "repository not known"):
            self.assertIn(f"`{word}`", self.sweep)
        self.assertIn("git -C", self.sweep)
        self.assertIn("read once", self.sweep)

    def test_merged_briefing(self):
        for heading in ("## Cross-repository features", "## Blocked across repositories", "## By repository"):
            self.assertIn(heading, self.text)
        for phrase in ("Parent, Title, Lead, State", "In flight, Claims to check, Release obligations, Warnings",
                       "`setup-spine`"):
            self.assertIn(phrase, self.sweep)

    def test_writes_nothing(self):
        self.assertIn("writes no file and makes no Linear write", self.sweep)
        offers = self.text[self.text.index("### 6. Offers, after the briefing"):self.text.index("## Sweep")]
        self.assertIn("after a sweep", offers)
        self.assertIn("never a write", offers)

    def test_a_tracked_repository_sweeps_only_when_asked(self):
        self.assertIn("the repositories this one points at", self.sweep)
        self.assertIn("single-repository orientation, as today", self.sweep)


ROWS = ("| Lands-in lines / project |", "| Cross-repository text / contract |", "| App reach / status Action |")


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/settings-validation.md")

    def row(self, lead):
        return line_with(self.text, lead)

    def test_three_rows_under_the_existing_columns(self):
        table = section(self.text, "## Expectations and results")
        for lead in ROWS:
            self.assertIn(lead, table)
            self.assertEqual(self.row(lead).count("|"), 4, lead)

    def test_lands_in_row(self):
        row = self.row(ROWS[0])
        for phrase in ("`WARN`", "`N/A`", "Open issues only", SUFFIX, "set the shared line to `yes`",
                       "move the ticket"):
            self.assertIn(phrase, row)

    def test_text_row_names_a_missing_clause(self):
        row = self.row(ROWS[1])
        for phrase in ("`FAIL`", "`WARN`", "`N/A`", "naming the clause", "## Led elsewhere", "as a lead",
                       "## Promotion path", "references/cross-repo.md"):
            self.assertIn(phrase, row)
        self.assertIn(OPENING, self.text)

    def test_app_reach_row_is_unverified(self):
        row = self.row(ROWS[2])
        for phrase in ("`UNVERIFIED`", "naming each team key", "`N/A`", "blocked by an issue on another team"):
            self.assertIn(phrase, row)

    def test_glossary(self):
        self.assertLess(self.text.index("## Status Action reports"), self.text.index("## Orientation warnings"))
        glossary = section(self.text, "## Orientation warnings")
        for warning in WARNINGS.values():
            self.assertIn(warning, glossary)
        recognized = glossary[glossary.index(WARNINGS["status"]):]
        self.assertIn("linear_merge_state", recognized)
        self.assertIn("pre-merge status", recognized)
        self.assertIn("never added to the line", recognized)

    def test_second_meanings_of_two_action_lines(self):
        reports = section(self.text, "## Status Action reports")
        self.assertIn("led from the repository its permalink names, and nothing needs fixing", reports)
        self.assertIn("two repositories that list one project have different paths", reports)

    def test_queries(self):
        requests = section(self.text, "## GraphQL requests")
        self.assertIn("### Cross-repository rows", requests)
        self.assertIn("containsIgnoreCase", section(self.text, "### Cross-repository rows"))

    def test_skill_collects_the_rows(self):
        skill = read("skills/validate-linear-settings/SKILL.md")
        for name in ("Lands-in lines", "Cross-repository text", "App reach"):
            self.assertIn(name, skill)
        self.assertIn("whether another repository was meant", skill)

    def test_scenarios(self):
        scenarios = read("tests/settings-validation-scenarios.md")
        for name in ("Lands-in lines / project", "Cross-repository text / contract", "App reach / status Action"):
            self.assertIn(name, scenarios)


class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.skill = read("skills/migrate-linear-tracking/SKILL.md")
        self.retrofit = read("references/migrate-retrofit.md")

    def test_named_set_and_detection(self):
        detection = section(self.retrofit, "## Detection")
        item = line_with(detection, "- **Cross-repository text.**")
        for phrase in (OPENING, "one approved edit set", "references/cross-repo.md", "conformant adapters included"):
            self.assertIn(phrase, item)

    def test_three_report_lines_in_both_files(self):
        for key in ("declined", "section", "clause"):
            self.assertIn(SYNC_TODOS[key], self.skill)
            self.assertIn(SYNC_TODOS[key], self.retrofit)

    def test_prerequisites_older_wording_and_overlap(self):
        for phrase in ("framework bindings", "to-spec binding", "Completion scope",
                       "proposed against the installed wording as its own diff", "can be installed in part",
                       "naming the clause by its fixed phrase"):
            self.assertIn(phrase, self.retrofit)
        merge = section(self.retrofit, "## Merge rules")
        self.assertIn("cross-repository text", merge)
        self.assertIn("proposed once", merge)

    def test_promotion_path_is_not_added_by_the_set(self):
        self.assertIn("leaves that paragraph out and reports nothing for it", self.retrofit)
        self.assertIn("not a migration item", self.retrofit)

    def test_confirm_and_report(self):
        confirm = section(self.skill, "## 3. Confirm")
        self.assertIn("Cross-repository text", confirm)
        report = section(self.skill, "## 5. Report")
        self.assertIn("cross-repository text", report)

    def test_setup_asks_nothing_new(self):
        setup = read("skills/setup-linear-tracking/SKILL.md")
        self.assertNotIn("Lands in:", setup)


EARLIER_SPEC = "docs/specs/2026-11-28-target-repo-and-folder-projects-design.md"
THIS_SPEC = "2026-12-05-cross-repo-parents-and-home-sweep-design.md"


class PackagingTest(unittest.TestCase):
    def setUp(self):
        # Reference sections moved from README.md to docs/guide.md; the acceptance list to tests/README.md.
        self.readme = read("docs/guide.md")
        self.testing = read("tests/README.md")

    def test_file_table_and_sections(self):
        self.assertIn("`references/cross-repo.md`", self.readme)
        app = section(self.readme, "### Linear OAuth app")
        self.assertIn("every team a cross-repository parent's tickets sit on", app)
        self.assertIn("every team a blocker of this repository's issues sits on", app)
        home = section(self.readme, "### Home repositories")
        for phrase in ("lead repository", "sweep", "Linear initiative", "neither reads nor writes"):
            self.assertIn(phrase, home)
        self.assertNotIn("No skill sweeps", self.readme)
        migrating = section(self.readme, "## Migrating existing work")
        self.assertIn("before it leads a cross-repository spec", migrating)

    def test_scenarios_36_to_40_and_scenario_32(self):
        acceptance = section(self.testing, "## Acceptance test")
        for number in range(36, 41):
            self.assertRegex(acceptance, r"(?m)^%d\. " % number)
        thirty_two = line_with(acceptance, "32. ")
        self.assertIn(TWO_ANSWERS, thirty_two)
        self.assertNotIn("asks whether another repository was meant", thirty_two)
        self.assertIn("tests/cross-repo-scenarios.md", acceptance)

    def test_out_of_scope_no_longer_lists_this_work(self):
        out = section(self.readme, "## Out of scope")
        self.assertNotIn("cross-repository parents and an orientation sweep", out)
        self.assertIn(THIS_SPEC, out)

    def test_scenario_file_is_tagged(self):
        text = read("tests/cross-repo-scenarios.md")
        rows = re.findall(r"(?m)^(\d+)\. (.+)$", text)
        self.assertGreaterEqual(len(rows), 80)
        self.assertEqual([int(n) for n, _ in rows], list(range(1, len(rows) + 1)))
        defined = set()
        for path in ROOT.glob("tests/test_*.py"):
            defined.update(re.findall(r"def (test_\w+)", path.read_text()))
        for number, row in rows:
            tags = re.findall(r"`(unit: test_\w+|simulated|live)`", row)
            self.assertTrue(tags, number)
            for tag in tags:
                if tag.startswith("unit: "):
                    self.assertIn(tag[6:], defined, number)

    def test_earlier_spec_is_annotated_not_rewritten(self):
        status = line_with(read(EARLIER_SPEC), "**Status:**")
        self.assertIn(THIS_SPEC, status)
        for phrase in ("description line", "decision 12", "decision 19", "decision 25"):
            self.assertIn(phrase, status)

    def test_no_dashes_in_new_files(self):
        for path in ("tests/cross-repo-scenarios.md", "tests/cross-repo-validation.md"):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)


if __name__ == "__main__":
    unittest.main()
