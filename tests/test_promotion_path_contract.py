"""Phrase-level checks that the tracker contract template carries the promotion path.

These catch a dropped section, a rule left keyed to the old "closed" moment, or a
default section the status Action cannot parse. They do not read the instructions
for meaning or exercise Linear.
"""

import json
import pathlib
import re
import sys
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

TEMPLATE = ROOT / "templates/issue-tracker.linear.md"
PATH_HEADING = "## Promotion path"
SCOPE_HEADING = "## Completion scope and release stages"


def section(text, heading):
    """Body of a level-2 section, ignoring headings inside fenced code."""
    start = text.index(heading)
    out, fenced = [], False
    for line in text[start + len(heading):].splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith("## "):
            break
        out.append(line)
    return "".join(out)


def bullet(text, fragment):
    """The one line of `text` that contains `fragment`."""
    lines = [line for line in text.splitlines() if fragment in line]
    assert len(lines) == 1, (fragment, len(lines))
    return lines[0]


def rendered(text):
    for key, value in {"TEAM_KEY": "ENG", "TEAM_ID": "team-1", "PROJECT_NAME": "Proj",
                       "PROJECT_ID": "proj-1", "PROJECT_SHARED": "no", "GITHUB_INTEGRATION": "true",
                       "RELEASE_TRACKING": "off", "DEFAULT_BRANCH": "main"}.items():
        text = text.replace("{{%s}}" % key, value)
    return text


class TemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = TEMPLATE.read_text()
        self.path = section(self.text, PATH_HEADING)

    def test_section_precedes_completion_scope(self):
        self.assertLess(self.text.index(PATH_HEADING), self.text.index(SCOPE_HEADING))

    def test_default_section_is_the_one_row_path(self):
        unfenced = re.sub(r"```.*?```", "", self.path, flags=re.S)
        rows = [l for l in unfenced.splitlines() if l.startswith("|")]
        self.assertEqual(len(rows), 3, "header, separator, one row")
        self.assertEqual([c.strip() for c in rows[2].strip("|").split("|")][0::2],
                         ["`{{DEFAULT_BRANCH}}`", "`Done`"])
        for line in ["- Status driver: `linear`",
                     "- Also merged on this team: `none`",
                     "- Role statuses: Todo `Todo`, In Progress `In Progress`, "
                     "In Review `In Review`, Needs Human `Needs Human`",
                     "- Secret store: `repository`"]:
            self.assertIn(line + "\n", self.path)
        self.assertNotIn("\n- Release record:", unfenced)

    def test_release_row_is_bare_wherever_shown(self):
        self.assertIn("| release |", self.text)
        self.assertNotIn("| `release` |", self.text)

    def test_rendered_template_parses_to_one_row(self):
        c = sa.parse_contract(rendered(self.text), "main")
        self.assertEqual(c.steps, (sa.Step("main", "Done"),))
        self.assertEqual((c.driver, c.release, c.entry_branch, c.secret_store), ("linear", None, "main", "repository"))
        self.assertEqual(c.also_merged, frozenset())

    def test_status_flow(self):
        flow = bullet(self.text, "**Status flow:**")
        self.assertIn("never set a status ahead of its evidence", flow)
        self.assertIn("set the entry step's status", flow)
        self.assertIn("The rule for every route: never set a status ahead of its evidence.", flow)
        self.assertIn("`Status repaired to <status>: <cause>`", flow)
        self.assertNotIn("do not set those two by hand", flow)
        self.assertNotIn("happen automatically via PR magic words", flow)

    def test_closing_the_parent(self):
        body = bullet(self.text, "**Closing the parent:**")
        self.assertIn("last unmerged sub-issue", body)
        self.assertNotIn("last open sub-issue", body)
        self.assertIn("every implementation-scope sub-issue merged or canceled", body)
        self.assertIn("lowest step reached by an implementation-scope sub-issue that is not canceled", body)

    def test_ready_for_dev_evidence_and_feature_pattern(self):
        self.assertIn("has merged (reached the entry step) or was canceled", self.text)
        self.assertIn("has not merged", section(self.text, SCOPE_HEADING))

    def test_retirement_trigger(self):
        body = section(self.text, "## Retiring specs and plans")
        self.assertIn("a to-spec parent has merged (reached the entry step) and each implementation-scope child "
                      "has merged or been canceled, retire its documents", body)
        self.assertIn("the trigger is merged, not Done", body)
        self.assertIn("for a release-scope parent the trigger stays Done", body)
        self.assertNotIn("reaching Done", body)

    def test_branches_bullet_counts_as_merged(self):
        self.assertIn("counts as merged", bullet(self.text, "**Branches carry the identifier:**"))

    def test_promotion_prs_and_commit_messages(self):
        flow = section(self.text, "## Working conventions (every session)")
        self.assertIn("carry no magic words", flow)
        self.assertRegex(flow, r"never in commit messages")

    def test_entry_branch_in_landing_and_links(self):
        landing = bullet(self.text, "**Commit the spec file alone**")
        self.assertIn("entry branch", landing)
        self.assertIn("entry branch", bullet(self.text, "**Repo links outlive branches:**"))

    def test_default_merge_to_done_rule_is_conditional(self):
        scope = section(self.text, SCOPE_HEADING)
        self.assertRegex(scope, r"one-row path, the default merge-to-Done rule stays")

    def test_explanations_never_shadow_a_parsed_line(self):
        labels = ["Status driver", "Also merged on this team", "Role statuses", "Secret store", "Release record"]
        unfenced = re.sub(r"```.*?```", "", self.path, flags=re.S)
        for label in labels:
            self.assertEqual(len(re.findall(r"(?m)^\s*[-*]\s+%s\s*:" % label, unfenced)),
                             0 if label == "Release record" else 1, label)

    def test_each_optional_line_can_be_omitted(self):
        text = rendered(self.text)
        defaults = {"Status driver": ("driver", "linear"), "Secret store": ("secret_store", "repository"),
                    "Also merged on this team": ("also_merged", frozenset()),
                    "Role statuses": ("roles", sa.parse_contract(text, "main").roles)}
        for label, (attr, expected) in defaults.items():
            line = re.search(r"(?m)^- %s:.*\n" % label, text)[0]
            c = sa.parse_contract(text.replace(line, "", 1), "main")
            self.assertEqual(getattr(c, attr), expected, label)
            self.assertEqual(c.steps, (sa.Step("main", "Done"),), label)

    def test_multi_row_example_parses_when_copied(self):
        fenced = re.search(r"```markdown\n(.*?)```", self.path, re.S)[1]
        text = rendered(self.text)
        a = text.index(PATH_HEADING)
        b = text.index(SCOPE_HEADING)
        c = sa.parse_contract(text[:a] + PATH_HEADING + "\n\n" + fenced + "\n" + text[b:], "main")
        self.assertEqual([s.status for s in c.steps], ["In Staging", "In Main", "Done"])
        self.assertEqual((c.entry_branch, c.driver, c.secret_store), ("staging", "action", "repository"))
        self.assertIsNotNone(c.release)
        self.assertEqual(c.also_merged, frozenset())

    def test_multi_row_default_merge_rule_and_path_facts(self):
        self.assertIn("effective merge rule for targets outside the path must be \"no action\"", self.path)
        self.assertIn("Release-scope issues stay off the path", self.path)
        self.assertIn("long-lived and never rewritten", self.path)

    def test_completion_trigger_by_scope(self):
        done = bullet(self.text, "- **Completion:**")
        self.assertIn("for an implementation-scope issue, when it has merged", done)
        self.assertIn("for a release-scope issue, at completion as before", done)

    def test_ready_for_dev_action_scope_and_canceled(self):
        scope = section(self.text, SCOPE_HEADING)
        self.assertIn("has not merged and was not canceled", scope)
        self.assertIn("satisfies the line and is named as dropped", scope)
        self.assertIn("Ready for Dev only, and only when a `## Release evidence` block exists", scope)

    def test_no_em_dash_outside_the_existing_literal(self):
        base = re.sub(r"UNVERIFIED — manual verification required", "", self.text)
        self.assertNotIn("—", base)


FUNDAMENTALS = ROOT / "references/fundamentals.md"
LIFECYCLE = ROOT / "skills/linear-tracking/SKILL.md"
PR_REVIEW = ROOT / "references/pr-review.md"


def table_row(text, label):
    """The one table row of `text` whose first cell is `label`."""
    rows = [line for line in text.splitlines() if line.startswith("| %s |" % label)]
    assert len(rows) == 1, (label, len(rows))
    return rows[0]


class LifecycleTest(unittest.TestCase):
    def setUp(self):
        self.fund = FUNDAMENTALS.read_text()
        self.skill = LIFECYCLE.read_text()
        self.review = PR_REVIEW.read_text()

    def test_fundamentals_integration_rule_is_the_repair_rule(self):
        rule = section(self.fund, "## GitHub integration rule")
        self.assertIn("never set a status ahead of its evidence", rule)
        self.assertIn("status Action", rule)
        self.assertIn("`Status repaired to <status>: <cause>`", rule)
        self.assertNotIn("never set them manually", rule)

    def test_fundamentals_defines_merged_and_closed(self):
        scope = section(self.fund, "## Completion scope")
        self.assertIn("**Merged**", scope)
        self.assertIn("**Closed**", scope)

    def test_fundamentals_release_scope_sentence(self):
        scope = section(self.fund, "## Completion scope")
        self.assertIn("never by Linear's Git automation", scope)
        self.assertNotIn("is set manually after the evidence is recorded", scope)

    def test_fundamentals_escalation_names_the_action(self):
        self.assertIn("status Action", section(self.fund, "## Escalation criteria"))

    def test_fundamentals_section_count_unchanged(self):
        self.assertEqual(len(re.findall(r"(?m)^## ", self.fund)), 11)

    def test_start_row_reads_blockers_as_merged_or_canceled(self):
        row = table_row(self.skill, "Start work")
        self.assertNotIn("closed when completed or canceled", row)
        self.assertIn("merged, meaning reached the entry step, or was canceled", row)

    def test_resume_row_rechecks_blockers_as_merged(self):
        self.assertIn("merged or canceled", table_row(self.skill, "Resume or recover context"))

    def test_finish_repair_line_and_integration_off_route(self):
        self.assertIn("`Status repaired to <status>: <cause>`", section(self.skill, "## Finish once"))
        row = table_row(self.skill, "Finish implementation")
        self.assertIn("only the entry status", row)
        self.assertNotIn("manual transitions without it", row)
        self.assertIn("neither merged nor been canceled", row)
        self.assertNotIn("unmerged implementation dependency", row)

    def test_finish_repair_never_fights_the_action(self):
        finish = section(self.skill, "## Finish once")
        self.assertIn("never fight", finish)
        self.assertIn("A stacked PR merged into a feature branch sets nothing", finish)

    def test_release_row_has_no_closed_dependencies(self):
        row = table_row(self.skill, "Advance a release stage")
        self.assertNotIn("closed implementation dependencies", row)
        self.assertIn("implementation dependencies merged or canceled", row)

    def test_to_spec_paragraph_keys_to_merged(self):
        finish = section(self.skill, "## Finish once")
        self.assertIn("last unmerged sub-issue", finish)
        self.assertNotIn("last open sub-issue", finish)
        self.assertNotIn("closed and no PR remains", finish)

    def test_finish_links_use_entry_branch_and_qualify_older_contracts(self):
        finish = section(self.skill, "## Finish once")
        self.assertIn("rewritten to the entry-branch path", finish)
        self.assertNotIn("default-branch path", finish)
        self.assertIn("qualifies an older contract's \"never set them manually\"", finish)
        self.assertIn("leaves Needs Human, a hold", finish)
        self.assertIn("every implementation-scope sub-issue has merged or been canceled, at least one merged", finish)
        self.assertIn("move nothing by these rules", finish)

    def test_fundamentals_keys_and_exception(self):
        rule = section(self.fund, "## GitHub integration rule")
        self.assertIn("The one case where a session sets a status without a PR", rule)
        scope = section(self.fund, "## Completion scope")
        self.assertIn("Neither is a status name. In a one-row path the two coincide.", scope)
        self.assertIn("retirement of a plan or spec keys to the parent merged and each child merged or canceled", scope)
        self.assertIn("A merge, promotion, or release status", section(self.fund, "## Escalation criteria"))

    def test_merged_but_unreviewed_reads_at_or_past(self):
        self.assertIn("at or past", section(self.review, "## Tracking outcome"))
        self.assertIn("already at or past its merge status", self.skill)

    def test_implement_spec_row_counts_as_merged(self):
        row = table_row(self.skill, "mattpocock `implement-spec` integration branch")
        self.assertIn("counts as merged", row)
        self.assertNotIn("counts as closed", row)

    def test_pending_review_is_qualified_by_the_entry_step(self):
        finish = section(self.skill, "## Finish once")
        self.assertIn("Report pending review as pending, not as complete, even after the change has reached the entry step", finish)
        self.assertNotIn("Reaching the entry step", finish)
        self.assertNotIn("pending, not Done", finish)

    def test_pr_review_integration_off_line_names_the_action(self):
        outcome = section(self.review, "## Tracking outcome")
        self.assertIn("Without it use the configured review state", outcome)
        self.assertIn("status Action", outcome)
        self.assertIn("only the entry step's status", outcome)

    def test_no_em_dash_in_edited_files(self):
        for text in (self.fund, self.skill, self.review):
            self.assertNotIn("\u2014", text)


GRAPHQL = ROOT / "references/graphql.md"
WAYFINDING = ROOT / "templates/wayfinding-section.linear.md"
ORIENT = ROOT / "skills/orient-spine/SKILL.md"


def subsection(text, heading):
    """Body of a level-3 section of a reference, ignoring headings inside fenced code."""
    start = text.index("\n" + heading + "\n") + len(heading) + 1
    out, fenced = [], False
    for line in text[start:].splitlines(keepends=True):
        if line.lstrip().startswith(("```", "~~~")):
            fenced = not fenced
        elif not fenced and line.startswith(("## ", "### ")):
            break
        out.append(line)
    return "".join(out)


class MergedReadTest(unittest.TestCase):
    def setUp(self):
        self.graphql = GRAPHQL.read_text()
        self.wayfinding = WAYFINDING.read_text()
        self.orient = ORIENT.read_text()

    def test_wayfinding_blocker_rule_reads_merged(self):
        rule = bullet(self.wayfinding, "A ticket is unblocked when")
        self.assertIn("merged or canceled", rule)
        self.assertIn("Promotion path", rule)
        self.assertIn("Also merged on this team", rule)
        self.assertIn("counts as not merged and is reported", rule)
        self.assertNotIn("every issue blocking it is closed", rule)

    def test_frontier_recipe_reads_merged(self):
        frontier = section(self.graphql, "## Wayfinding")
        self.assertIn("inverseRelations(first: 50)", frontier)
        self.assertIn("issue { identifier state { name type } }", frontier)
        self.assertIn("Also merged on this team", frontier)
        self.assertIn("non-final", frontier)
        self.assertIn("not merged and is reported", frontier)

    def test_open_blocker_recipe_reads_merged(self):
        recipe = section(self.graphql, "## Lifecycle reads")
        self.assertIn("Also merged on this team", recipe)
        self.assertIn("non-final", recipe)
        self.assertIn("not merged and is reported", recipe)
        self.assertNotIn("closed", bullet(recipe, "Incoming dependencies"))

    def test_orient_spine_open_blockers_read_merged(self):
        line = bullet(self.orient, "**Release obligations:**")
        self.assertIn("its open blockers (open sub-issues and `blocks` sources that have not merged", line)
        self.assertIn("Also merged on this team", line)
        self.assertIn("reported", line)
        self.assertNotIn("open `blocks` sources", line)

    def test_status_action_headings(self):
        for heading in ("### Issue history", "### PR attachments", "### Client-credentials token",
                        "### Path record", "### Status Action writes", "### Loops"):
            self.assertEqual(self.graphql.count("\n" + heading + "\n"), 1, heading)

    def test_path_record_names_attachments_for_url(self):
        body = subsection(self.graphql, "### Path record")
        self.assertIn("attachmentsForURL", body)
        self.assertIn(sa.record_url("OWNER/REPO"), body.replace("<owner>/<repo>", "OWNER/REPO"))

    def test_recipes_copy_the_client_queries(self):
        """Every query the client's public methods send is a block of the Status Action section."""
        page = {"nodes": [], "pageInfo": {"hasNextPage": False, "endCursor": None}}
        issue = {"id": "i", "identifier": "T-1", "description": "", "team": {"id": "t"},
                 "state": {"id": "s", "name": "Todo", "type": "unstarted"}, "labels": page, "children": page,
                 "inverseRelations": page, "history": page, "attachments": page}
        reply = {"team": {"id": "t", "states": page}, "issue": issue, "issues": page, "attachmentsForURL": page,
                 "project": {"trashed": False, "issues": page}, "issueUpdate": {"success": True},
                 "attachmentCreate": {"success": True}}
        sent = []
        client = sa.LinearClient("id", "secret")
        client.graphql = lambda query, variables: sent.append(query) or reply
        calls = {"can_read_team": ("t",), "team_states": ("t",), "issue": ("T-1",), "issues_in_states": ("t", ["s"]),
                 "issues_with_attachment": ("u",), "project_issues": ("p",), "spec_parents": ("t", "o/n"),
                 "history": ("i",), "attachments": ("i",), "set_state": ("i", "s"), "set_description": ("i", "d"),
                 "upsert_attachment": ("i", {})}
        public = {name for name, member in vars(sa.LinearClient).items()
                  if callable(member) and not name.startswith("_")} - {"graphql", "revoke"}
        self.assertEqual(public, set(calls))  # a new method that queries Linear joins this test
        for name, args in calls.items():
            before = len(sent)
            getattr(client, name)(*args)
            self.assertGreater(len(sent), before, name)

        def squash(text):
            return " ".join(text.split())

        blocks = {squash(block) for block in
                  re.findall(r"```graphql\n(.*?)```", section(self.graphql, "\n## Status Action\n"), re.S)}
        fragment = squash(sa._ISSUE_FIELDS)
        self.assertIn(fragment, blocks)
        for query in sent:
            self.assertIn(squash(squash(query).replace(fragment, "")), blocks)

        # the finishing query is prose in the reference: per field, the fragment's selection, 50 at a time
        more = {"nodes": [], "pageInfo": {"hasNextPage": True, "endCursor": "c"}}
        del sent[:]
        client._finish({**issue, "labels": more, "children": more, "inverseRelations": more})
        reads = subsection(self.graphql, "### Issue reads")
        self.assertIn("at `first: 50`", reads)
        self.assertEqual(len(sent), 3)
        for query, (field, selection) in zip(sent, sa._NESTED_SELECTION.items()):
            self.assertIn(f"`{field}`", reads)
            self.assertIn(f"issue(id: $id) {{ {field}(first: 50, after: $after) {{ nodes {{ {selection} }} ", query)
            self.assertIn(f"{field}(first: 20) {{ nodes {{ {selection} }} ", fragment)

    def test_history_recipe_dates_entries_as_the_client_does(self):
        history = subsection(self.graphql, "### Issue history")
        self.assertIn("confirmed live on 2026-11-17", history)
        self.assertNotIn("unconfirmed", history)
        self.assertIn("the later of `createdAt` and `updatedAt`", history)

    def test_pr_attachment_keys_are_marked_unconfirmed(self):
        attachments = subsection(self.graphql, "### PR attachments")
        for key in sa.PR_ATTACHMENT_FIELDS.values():
            self.assertIn(key, attachments)
        self.assertIn("Both keys are unconfirmed", attachments)

    def test_token_recipe(self):
        body = subsection(self.graphql, "### Client-credentials token")
        self.assertIn(sa.LinearClient.TOKEN_URL, body)
        self.assertIn("grant_type=client_credentials", body)
        self.assertIn("scope=read,issues:create", body)
        self.assertIn("(the client sends form parameters)", body)
        self.assertIn("HTTP Basic", body)
        self.assertIn("The token lasts 30 days and there is no refresh token", body)
        self.assertIn('echo "token received"', body)
        self.assertIn(sa.LinearClient.REVOKE_URL, body)
        self.assertIn("the header `Authorization: Bearer <access_token>`", body)
        self.assertIn("It revokes a client-credentials token (confirmed live", body)

    def test_path_record_marks_replacement_unconfirmed(self):
        body = subsection(self.graphql, "### Path record")
        self.assertIn("replacing the record; that is unconfirmed against a live workspace", body)
        self.assertIn("whether the `issues:create` scope covers attachment create and update", body)

    def test_write_recipes_describe_the_read_backs_exactly(self):
        body = subsection(self.graphql, "### Status Action writes")
        self.assertIn("A status write is read back, and a status that differs from the target is reported as "
                      "`status changed during write: <ID> (now <status>)`.", body)
        self.assertIn("`Ready for Dev not recorded: <ID> (description changed during write)`", body)
        self.assertIn("A path record write is checked for `success` only; it is not read back.", body)
        self.assertIn("that replacement is unconfirmed", body)
        self.assertIn("The client checks `success` and reads nothing back", body)
        self.assertIn("These error shapes are unconfirmed against a live workspace.", body)
        for fragment in ("stateId: $state", "description: $description", "attachmentCreate(input: $input)", "issueId"):
            self.assertIn(fragment, body)

    def test_loops_recipe(self):
        body = subsection(self.graphql, "### Loops")
        self.assertIn("`Team.loops` and `Organization.loops`", body)
        self.assertIn("triggerType", body)
        self.assertIn("team { id key }", body)
        self.assertIn("is unconfirmed", body)

    def test_completed_blocker_is_not_called_closed(self):
        self.assertIn("(a completed state counts as merged)", self.graphql)
        self.assertNotIn("closed too", self.graphql)
        self.assertNotIn("closed for unblocking", self.wayfinding)

    def test_no_em_dash(self):
        for text in (self.graphql, self.wayfinding, self.orient):
            self.assertNotIn("\u2014", text)


FUNDAMENTALS = ROOT / "references/fundamentals.md"
SETUP_SPINE = ROOT / "skills/setup-spine/SKILL.md"
AMEND_SPINE = ROOT / "skills/amend-spine/SKILL.md"
MIGRATE = ROOT / "skills/migrate-linear-tracking/SKILL.md"
SPINE_SECTION = ROOT / "templates/spine-section.linear.md"
# Reference sections moved from README.md to docs/guide.md; the acceptance list to tests/README.md.
README = ROOT / "docs/guide.md"
TESTING = ROOT / "tests/README.md"
SYMREF = "git ls-remote --symref <remote> HEAD"


class EntryBranchTest(unittest.TestCase):
    def setUp(self):
        self.fundamentals = FUNDAMENTALS.read_text()
        self.setup = SETUP_SPINE.read_text()
        self.amend = AMEND_SPINE.read_text()
        self.orient = ORIENT.read_text()
        self.migrate = MIGRATE.read_text()
        self.spine_section = SPINE_SECTION.read_text()
        self.graphql = GRAPHQL.read_text()
        self.readme = README.read_text()

    def test_source_of_truth_links_use_entry_branch(self):
        body = section(self.fundamentals, "## Source-of-truth principle")
        self.assertIn("the path on the entry branch", body)
        self.assertIn("the entry-branch path or a commit-pinned permalink", body)
        self.assertNotIn("default-branch", body)
        self.assertNotIn("path on the default branch", body)

    def test_fundamentals_spine_sections(self):
        spine = section(self.fundamentals, "## Project spine")
        self.assertIn("entry branch", spine)
        self.assertIn("first row", spine)
        self.assertIn(SYMREF, spine)
        self.assertNotIn("default branch is the canonical", spine)
        gate = subsection(self.fundamentals, "### Spine merge gate")
        self.assertIn("entry branch", gate)
        self.assertIn("first row", gate)
        self.assertIn(SYMREF, gate)
        self.assertIn("skips at run time", gate)
        self.assertNotIn("on default,", gate)
        self.assertNotIn("current default", gate)
        self.assertNotIn("fresh default", gate)

    def test_fundamentals_keeps_eleven_sections(self):
        self.assertEqual(len(re.findall(r"^## ", self.fundamentals, re.M)), 11)

    def test_setup_spine(self):
        self.assertIn("without rewriting their contents", self.setup)
        pre = subsection(self.setup, "### 1. Preconditions")
        self.assertIn("entry branch", pre)
        self.assertIn(SYMREF, pre)
        link = subsection(self.setup, "### 6. Link both ways")
        self.assertIn("<entry branch>", link)
        self.assertNotIn("<default branch>", link)
        commit = subsection(self.setup, "### 7. Show, then commit and activate")
        self.assertIn("entry branch", commit)
        self.assertNotIn("fetched default branch", commit)
        self.assertNotIn("reaches default", commit)

    def test_amend_spine(self):
        pre = subsection(self.amend, "### 1. Preconditions")
        self.assertIn(SYMREF, pre)
        self.assertLess(pre.index("fetch that exact branch"), pre.index("entry branch"))
        self.assertIn("Read `docs/agents/issue-tracker.md` from the fetched default branch", pre)
        self.assertIn("fetch that branch from the same remote and verify its tip", pre)
        self.assertIn("The PR base must be the entry branch", pre)
        self.assertIn("amendment branch from the fetched entry-branch tip", pre)
        push = subsection(self.amend, "### 7. Commit and merge through the gate")
        self.assertIn("open a PR against the entry branch", push)
        self.assertNotIn("against that remote's default branch", self.amend)
        self.assertIn("fetch the entry branch again", self.amend)

    def test_orient_spine(self):
        stable = subsection(self.orient, "### 1. Stable read")
        self.assertIn("entry branch", stable)
        self.assertIn("local spine differs from canonical entry branch", stable)
        self.assertNotIn("canonical default branch", stable)

    def test_migrate_gate_check(self):
        gate = bullet(self.migrate, "**Spine merge gate, when a spine exists.**")
        self.assertIn("entry branch", gate)
        self.assertIn("first row", gate)
        self.assertIn(SYMREF, gate)
        self.assertIn("required check", gate)
        self.assertIn("on the entry branch", gate)

    def test_spine_section_template(self):
        amend = bullet(self.spine_section, "**Amend only at events**")
        self.assertIn("canonical entry branch", amend)
        self.assertNotIn("canonical default branch", amend)

    def test_spine_link_recipe(self):
        self.assertIn("`LINK` is the entry-branch link", self.graphql)
        self.assertNotIn("default-branch link", self.graphql)

    def test_readme_gate_paragraphs(self):
        intro = bullet(self.readme, "The project spine gives sessions orientation.")
        self.assertIn("freshly fetched entry branch", intro)
        gate = bullet(self.readme, "After the ratification PR containing")
        self.assertIn("reaches the entry branch", gate)
        self.assertIn("on the entry branch", gate)
        self.assertIn("skips at run time", gate)
        self.assertNotIn("reaches the default branch", gate)

    def test_no_em_dash(self):
        for text in (self.setup, self.amend, self.orient, self.migrate, self.spine_section,
                     self.graphql, self.fundamentals):
            self.assertNotIn("\u2014", text)


class ValidationTest(unittest.TestCase):
    LITERALS = ("UNVERIFIED \u2014 manual verification required",
                "UNVERIFIED \u2014 confirm this repository in Linear's GitHub integration settings",
                "N/A \u2014 Linear tracking not configured")
    ROWS = ("Promotion path / local", "Path states / team", "Status driver / local",
            "Status Action / repository", "Path automation / team and path branches",
            "Default merge rule / team", "Commit-message linking / team and repository",
            "Path branches / repository", "Spine gate / entry branch", "Shared team / team",
            "Loops / team and workspace")

    def setUp(self):
        self.ref = (ROOT / "references/settings-validation.md").read_text()
        self.skill = (ROOT / "skills/validate-linear-settings/SKILL.md").read_text()
        self.scenarios = (ROOT / "tests/settings-validation-scenarios.md").read_text()

    def test_rows_exist(self):
        for label in self.ROWS:
            table_row(self.ref, label)

    def test_release_automations_row_names_path_status(self):
        row = table_row(self.ref, "Release automations / team")
        self.assertIn("path status", row)
        self.assertIn("UNVERIFIED \u2014 manual verification required", row)

    def test_path_states_compares_role_statuses(self):
        row = table_row(self.ref, "Path states / team")
        self.assertIn("Role statuses", row)
        self.assertIn("Triage labels", row)
        self.assertIn("WARN", row)
        self.assertIn("disagree", row)

    def test_one_row_linear_case(self):
        row = table_row(self.ref, "PR automations / team and target branch")
        self.assertIn("one-row `linear` case", row)
        self.assertIn("Path automation / team and path branches", row)

    def test_default_merge_rule_fails_other_than_no_action(self):
        row = table_row(self.ref, "Default merge rule / team")
        self.assertIn("no action", row)
        self.assertIn("FAIL", row)
        self.assertIn("multi-row", row)

    def test_status_action_row_compares_rendered_workflow(self):
        row = table_row(self.ref, "Status Action / repository")
        self.assertIn("--render-workflow <plugin>/templates/status-action.yml", row)
        self.assertIn(".github/workflows/status-action.yml", row)
        self.assertIn(".github/scripts/status_action.py", row)
        self.assertIn("names the file", row)
        self.assertIn("migrate-linear-tracking", row)
        self.assertIn("UNVERIFIED", row)

    def test_status_action_row_reads_each_file_on_the_branch_that_runs_it(self):
        row = table_row(self.ref, "Status Action / repository")
        self.assertNotIn("are installed on the default branch", row)
        self.assertIn("`.github/workflows/status-action.yml` is installed on the default branch", row)
        self.assertIn("and on the entry branch", row)
        self.assertIn("`.github/scripts/status_action.py` on the entry branch", row)
        self.assertIn("not required, and not checked, on the default branch", row)
        checks = section(self.ref, "### Path checks")
        self.assertIn('git show "$remote/$entry:.github/scripts/status_action.py"', checks)
        self.assertIn('for branch in "$default" "$entry"', checks)
        self.assertNotIn("Compare against the default branch's copy of each file", checks)

    def test_loops_row_is_informational_and_never_fails(self):
        row = table_row(self.ref, "Loops / team and workspace")
        self.assertIn("Informational", row)
        self.assertIn("### Loops", row)
        self.assertIn("UNVERIFIED", row)
        self.assertIn("never FAIL", row)

    def test_action_report_strings_listed(self):
        body = section(self.ref, "## Status Action reports")
        failures, informational = body.split("Informational reports")
        for text in ("path evidence unavailable: <ID>", "Linear unavailable: <ID>",
                     "path history unreadable: <ID>", "run stopped: <reason>",
                     "Ready for Dev not recorded: <ID> (the team has no status <name>)"):
            self.assertIn(text, failures)
            self.assertNotIn(text, informational)
        for text in ("path held: <ID>", "spans repositories: paths disagree: <ID>",
                     "Ready for Dev not recorded: <ID> (description changed during write)",
                     "status changed during write: <ID>",
                     "<ID>: <from> -> <to> (PR #<n>, cause: <cause>)"):
            self.assertIn(text, informational)
            self.assertNotIn(text, failures)
        self.assertIn("not an Action report", informational)

    def test_skill_lists_new_rows_and_stays_read_only(self):
        self.assertIn("promotion path", self.skill)
        self.assertIn("Status Action", self.skill)
        self.assertIn("Loops", self.skill)
        self.assertIn("--render-workflow", self.skill)
        self.assertIn("Read-only boundary", self.skill)

    def test_scenarios_cover_each_row(self):
        for label in (*self.ROWS, "Release automations / team"):
            rows = [line for line in self.scenarios.splitlines()
                    if line.startswith("| ") and label in line.split("|")[1]]
            self.assertEqual(len(rows), 1, label)
            cells = [cell.strip() for cell in rows[0].strip("|").split("|")]
            self.assertEqual(len(cells), 3, label)
            self.assertTrue(re.search(r"PASS|WARN|FAIL|UNVERIFIED|N/A|informational", cells[2]), label)

    def test_no_em_dash_beyond_literal(self):
        for text in (self.ref, self.skill, self.scenarios):
            cleaned = text
            for literal in self.LITERALS:
                cleaned = cleaned.replace(literal, "")
            self.assertNotIn("\u2014", cleaned)


SETUP = ROOT / "skills/setup-linear-tracking/SKILL.md"


class SetupTest(unittest.TestCase):
    """Phrase-level checks that setup configures the path and installs the Action as built."""

    def setUp(self):
        self.skill = SETUP.read_text()
        self.readme = README.read_text()
        self.template = TEMPLATE.read_text()

    def step(self, heading):
        return subsection(self.skill, heading)

    def test_lists_eight_placeholders_and_default_branch_resolution(self):
        body = self.step("### 6. Write the config files")
        self.assertIn("substituting every placeholder; none may remain", body)
        for key in ("TEAM_KEY", "TEAM_ID", "PROJECT_NAME", "PROJECT_ID", "PROJECT_SHARED",
                    "GITHUB_INTEGRATION", "RELEASE_TRACKING", "DEFAULT_BRANCH"):
            self.assertIn("{{%s}}" % key, body)
            self.assertIn("{{%s}}" % key, self.template)
        self.assertIn("git ls-remote --symref <remote> HEAD", body)
        self.assertIn("never assumed to be `main`", body)

    def test_asks_the_more_than_one_branch_question(self):
        body = self.step("### 5c. Configure the promotion path")
        self.assertIn("more than one branch", body)
        self.assertIn("count as done only when released", body)
        self.assertIn("one-row", body)
        self.assertIn("renamed Done", body)
        self.assertIn("Also merged on this team", body)
        self.assertIn("without changing", body)
        self.assertIn("neither", body)

    def test_role_status_overrides_go_to_both_places(self):
        body = self.step("### 6. Write the config files")
        self.assertIn('"Triage labels"', body)
        self.assertIn("`Role statuses` line", body)
        self.assertIn("both change together, or neither", body)

    def test_landing_order(self):
        body = self.step("### 6. Write the config files")
        self.assertIn("Land the commit on the entry branch first", body)
        self.assertIn("through a contract-only PR", body)
        self.assertIn("before the first promotion", body)
        self.assertIn("then land the contract on the default branch", body)

    def test_walks_through_oauth_app_and_never_creates_it(self):
        body = self.step("### 5d. Walk through the Action's access")
        for phrase in ("client credentials", "read,issues:create", "installs the app once",
                       "cannot read a private team", "actor=app", "redirect URL"):
            self.assertIn(phrase, body)
        self.assertIn("never creates the OAuth app", body)
        self.assertIn("never stores the secret", body)
        self.assertIn("never changes team or repository settings", body)

    def test_secret_store_ladder_and_token_cap(self):
        body = self.step("### 5d. Walk through the Action's access")
        env = body.index("environment")
        org = body.index("organization", env)
        repo = body.index("repository secret", org)
        self.assertLess(env, org)
        self.assertLess(org, repo)
        self.assertIn("1,000", body)
        self.assertIn("share", body)
        self.assertIn("another app", body)

    def test_reports_conflicting_team_settings_with_effect(self):
        body = self.step("### 5d. Walk through the Action's access")
        self.assertIn("other repositories on the team", body)
        self.assertIn("no action", body)

    def test_installs_with_render_workflow(self):
        body = self.step("### 6. Write the config files")
        self.assertIn("--render-workflow", body)
        self.assertIn(".github/scripts/status_action.py", body)
        self.assertIn(".github/workflows/status-action.yml", body)
        self.assertIn("The workflow must also reach the default branch", body)
        self.assertIn("together with the path", body)

    def test_secret_store_line_written_for_one_row_path_too(self):
        body = self.step("### 6. Write the config files")
        self.assertIn("Whenever the Action is installed, write the `Secret store` line", body)
        self.assertIn("on a one-row path as well", body)

    def test_render_goes_through_a_temporary_file(self):
        body = self.step("### 6. Write the config files")
        self.assertIn("> <scratch dir>/status-action.yml && mv <scratch dir>/status-action.yml", body)
        self.assertIn("write no workflow", body)
        self.assertIn("report the one-line error", body)
        self.assertIn("git add .github/CODEOWNERS # only when CODEOWNERS lines were added", body)
        self.assertIn("remove the copied `.github/scripts/status_action.py`", body)

    def test_access_walkthrough_skipped_when_declined_and_lists_validation_conflicts(self):
        body = self.step("### 5d. Walk through the Action's access")
        self.assertIn("when it is declined, skip it and say so", body)
        self.assertIn("no draft, open, review, or mergeable rule on a path branch", body)
        self.assertIn("needs the `action` driver as well", body)

    def test_declining_the_action_on_a_multi_row_path_writes_neither(self):
        body = self.step("### 5c. Configure the promotion path")
        self.assertIn("write no path section", body)
        self.assertIn("installs it together with the path or writes neither", body)

    def test_notes_codeowners(self):
        body = self.step("### 5d. Walk through the Action's access")
        self.assertIn("who owns changes", body)
        self.assertIn("pending human step", body)
        self.assertIn("CODEOWNERS", body)
        self.assertIn(".github/workflows/status-action.yml", body)
        self.assertIn(".github/scripts/status_action.py", body)

    def test_readme_sections(self):
        self.assertRegex(self.readme, r"(?m)^## Status Action$")
        self.assertRegex(self.readme, r"(?m)^### Linear OAuth app$")
        self.assertRegex(self.readme, r"(?m)^### Secret$")
        oauth = subsection(self.readme, "### Linear OAuth app")
        self.assertIn("read,issues:create", oauth)
        self.assertIn("client credentials", oauth)

    def test_no_em_dash(self):
        for text in (self.skill, self.readme):
            self.assertNotIn("\u2014", text.replace("UNVERIFIED \u2014 manual verification required", ""))


RETROFIT = ROOT / "references/migrate-retrofit.md"


class MigrationTest(unittest.TestCase):
    """Phrase-level checks that migration proposes the status Action and the promotion path."""

    def setUp(self):
        self.skill = MIGRATE.read_text()
        self.retro = RETROFIT.read_text()

    def item(self, fragment):
        return bullet(self.retro, fragment)

    def test_action_item_defaults_to_yes_and_carries_role_and_secret_lines(self):
        body = self.item("- Status Action:")
        self.assertIn("own manifest item", body)
        self.assertIn("defaulting to yes", body)
        self.assertIn("`Role statuses` line", body)
        self.assertIn("renames a role status", body)
        self.assertIn("`Secret store` line", body)
        self.assertIn("fail on the canonical name", body)
        self.assertIn("no contract edit", body)

    def test_new_multi_row_section_lands_entry_branch_first(self):
        body = self.item("- Landing order:")
        self.assertIn("entry branch first", body)
        self.assertIn("then the default branch", body)
        self.assertIn("contract-only PR", body)

    def test_file_comparison_renders_safely_and_proposes_replacements(self):
        body = self.item("- Status Action files:")
        self.assertIn("--render-workflow", body)
        self.assertIn("temporary file", body)
        self.assertIn("exit 0", body)
        self.assertIn(".github/scripts/status_action.py", body)
        self.assertIn("templates/status_action.py", body)
        self.assertIn("a replacement for each file that differs", body)
        self.assertIn("never edits the workflow by hand", body)
        self.assertIn("the workflow as installed on the default branch and on the entry branch", body)
        self.assertIn("the script as installed on the entry branch", body)

    def test_wayfinding_closedness_flag(self):
        body = self.item("- Wayfinding closed-ness:")
        self.assertIn("state type", body)
        self.assertIn("flagged", body)
        self.assertIn("never rewritten", body)

    def test_spine_gate_uses_the_proposed_entry_branch(self):
        gate = self.skill[self.skill.index("**Spine merge gate, when a spine exists.**"):]
        gate = gate[:gate.index("Independently inspect the installed `## Spine`")]
        self.assertIn("first row of the proposed Promotion path when the manifest includes a path section", gate)
        self.assertIn("a path proposed in this run moves the gate onto its first row", gate)
        inv = self.skill[self.skill.index("**Promotion path and status Action, every lane.**"):]
        self.assertIn("the proposed first row when this manifest includes a path section", inv)

    def test_secret_store_edit_without_a_rename(self):
        body = self.item("- Status Action:")
        self.assertIn("a store other than `repository`", body)
        self.assertIn("even with no rename", body)
        self.assertIn("reads as `repository`", body)
        self.assertIn("lists all four roles", body)
        self.assertIn("inert one-row section stays", body)

    def test_landing_order_covers_any_change(self):
        body = self.item("- Landing order:")
        self.assertIn("any added or changed multi-row section", body)
        self.assertIn("any change of its first row", body)
        self.assertIn("replacement of an installed Action file", body)

    def test_replacement_renders_with_the_plugin_script(self):
        execute = self.skill[self.skill.index("## 4. Execute"):self.skill.index("## 5. Report")]
        self.assertIn("python3 <plugin>/templates/status_action.py --render-workflow", execute)
        self.assertNotIn("python3 .github/scripts/status_action.py --render-workflow", execute)

    def test_codeowners_shown_at_the_gate(self):
        inv = self.skill[self.skill.index("**Promotion path and status Action, every lane.**"):]
        self.assertIn("CODEOWNERS lines for the workflow and the script, shown as exact text", inv)
        confirm = self.skill[self.skill.index("## 3. Confirm"):self.skill.index("## 4. Execute")]
        self.assertIn("CODEOWNERS lines (shown as exact text)", confirm)

    def test_wayfinding_flag_listed_and_not_a_write(self):
        flagged = self.skill[self.skill.index("**Flagged items, each its own gate line**"):]
        flagged = flagged[:flagged.index("Group large manifests")]
        self.assertIn("reads closed-ness from the state type", flagged)
        self.assertIn("never a write", flagged)
        self.assertIn("reported for a person and never approved as a write", self.retro)

    def test_skill_inventories_the_promotion_items_and_stays_read_only(self):
        body = self.skill[self.skill.index("**Promotion path and status Action, every lane.**"):]
        body = body[:body.index("**Retrofit, when detected:**")]
        self.assertIn("references/migrate-retrofit.md", body)
        self.assertIn("writes nothing", body)
        self.assertIn("never changes team or repository settings", body)
        self.assertIn("effect on the other repositories on the team", body)
        self.assertIn("{{DEFAULT_BRANCH}}", self.retro)

    def test_confirm_and_execute_cover_the_action(self):
        confirm = self.skill[self.skill.index("## 3. Confirm"):self.skill.index("## 4. Execute")]
        self.assertIn("Status Action", confirm)
        execute = self.skill[self.skill.index("## 4. Execute"):self.skill.index("## 5. Report")]
        self.assertIn("--render-workflow", execute)
        self.assertIn("git add .github/scripts/status_action.py .github/workflows/status-action.yml", execute)
        self.assertIn("git add .github/CODEOWNERS", execute)

    def test_no_em_dash(self):
        for text in (self.skill, self.retro):
            self.assertNotIn("\u2014", text.replace("UNVERIFIED \u2014 manual verification required", ""))


SCENARIOS = ROOT / "tests/promotion-path-scenarios.md"
VALIDATION_RECORD = ROOT / "tests/promotion-path-validation.md"
MANIFESTS = (".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".claude-plugin/marketplace.json")


def test_names():
    """Every `test_*` method name defined under tests/, for checking scenario tags."""
    names = set()
    for path in (ROOT / "tests").glob("test_*.py"):
        names.update(re.findall(r"(?m)^\s+def (test_\w+)\(", path.read_text()))
    return names


class PackagingTest(unittest.TestCase):
    def test_manifests_parse_and_read_the_release_version(self):
        for name in MANIFESTS:
            data = json.loads((ROOT / name).read_text())
            versions = []

            def walk(node):
                if isinstance(node, dict):
                    versions.extend(v for k, v in node.items() if k == "version")
                    for child in node.values():
                        walk(child)
                elif isinstance(node, list):
                    for child in node:
                        walk(child)

            walk(data)
            self.assertEqual(versions, ["0.13.2"] * (2 if name.endswith("marketplace.json") else 1), name)

    def test_codex_marketplace_parses_and_carries_no_version(self):
        data = json.loads((ROOT / ".agents/plugins/marketplace.json").read_text())
        self.assertNotIn("version", json.dumps(data))

    def test_readme_says_the_plugin_writes_no_releases(self):
        readme = README.read_text()
        self.assertIn("writes no releases", readme)
        self.assertNotIn("does not read or write releases", readme)

    def test_readme_points_at_the_scenarios_and_validation_record(self):
        testing = TESTING.read_text()
        self.assertIn("tests/promotion-path-scenarios.md", testing)
        self.assertIn("tests/promotion-path-validation.md", testing)

    def test_scenarios_file_lists_39_tagged_scenarios(self):
        rows = re.findall(r"(?m)^(\d+)\. (.+)$", SCENARIOS.read_text())
        self.assertEqual([int(n) for n, _ in rows], list(range(1, 40)))
        known = test_names()
        for number, text in rows:
            tags = re.findall(r"`unit: (test_\w+)`|`(live)`|`(phase 2)`", text)
            self.assertTrue(tags, "scenario %s has no tag" % number)
            for unit, _, _ in tags:
                if unit:
                    self.assertIn(unit, known, "scenario %s names a missing test" % number)

    def test_phase_2_scenarios_are_tagged(self):
        text = SCENARIOS.read_text()
        line = [l for l in text.splitlines() if l.startswith("27. ")][0]
        self.assertIn("`phase 2`", line)

    def test_validation_record_covers_each_check(self):
        text = VALIDATION_RECORD.read_text()
        for fragment in ("git diff --check main...HEAD", "python3 -m json.tool", "python3 -m unittest discover -s tests",
                         "claude plugin validate .", "{{[A-Z_]*}}", "Open before building"):
            self.assertIn(fragment, text)

    def test_powertrain_example_makes_merge_to_done_conditional(self):
        text = (ROOT / "docs/examples/issue-tracker.powertrain.md").read_text()
        self.assertRegex(text, r"one-row path, the default merge-to-Done rule stays")
        self.assertNotIn("The default merge-to-Done rule stays for implementation issues.", text)

    def test_no_em_dash_in_new_files(self):
        for path in (SCENARIOS, VALIDATION_RECORD):
            self.assertNotIn("\u2014", path.read_text().replace("UNVERIFIED \u2014 manual verification required", ""))


if __name__ == "__main__":
    unittest.main()
