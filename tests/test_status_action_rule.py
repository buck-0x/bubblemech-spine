"""The reconciliation rule for the status Action (templates/status_action.py): the team's order of
statuses, evidence across an issue's PRs, holds, and the decision for one issue.

The rule is pure, so every value is built by hand. The contract is built directly rather than parsed:
these tests cover the rule, and the parse tests cover reading the same fields from the template.
"""

import dataclasses
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

NOW = datetime(2026, 11, 2, 12, 0, tzinfo=timezone.utc)
MERGED = NOW - timedelta(days=10, hours=1)  # the latest evidence merge in most cases
SHA = "0123456789abcdef0123456789abcdef01234567"
SPEC_LINE = f"Spec: https://github.com/o/r/blob/{SHA}/docs/specs/2026-10-01-x.md"

# One team's states. Ready for Dev is a mapped release stage (unstarted, as setup creates it), In QA
# is another repository's path status listed under "Also merged on this team", and QA Hold and
# Released are a started and a completed state the contract does not name.
TEAM_TYPES = {
    "Backlog": "backlog", "Triage": "triage", "Todo": "unstarted", "Ready for Dev": "unstarted",
    "In Progress": "started", "In Review": "started", "Needs Human": "started", "QA Hold": "started",
    "In QA": "started", "In Staging": "started", "In Main": "started", "Done": "completed",
    "Released": "completed", "Canceled": "canceled",
}


def state(name, type=None):
    return sa.State(f"id-{name}", name, type or TEAM_TYPES[name])


S = {name: state(name) for name in TEAM_TYPES}


def team_states():
    return list(S.values())


def states_without(name):
    return [s for s in team_states() if s.name != name]


def states_with(name, type):
    return [state(s.name, type) if s.name == name else s for s in team_states()]


def contract3(**changes):
    """A three-row path (staging, main, release) on team-1; `changes` replaces Contract fields."""
    base = sa.Contract(
        team_key="ENG", team_id="team-1", project_id="proj-1", integration=True,
        steps=(sa.Step("staging", "In Staging"), sa.Step("main", "In Main"), sa.Step(None, "Done")),
        release=sa.ReleaseRecord("tags", "v*", "*-*", "Release"), driver="action",
        also_merged=frozenset({"In QA"}),
        roles={"todo": "Todo", "in_progress": "In Progress", "in_review": "In Review",
               "needs_human": "Needs Human"},
        stages={"Ready for Dev": "Ready for Dev"}, scope_label="scope:release", secret_store="repository")
    return dataclasses.replace(base, **changes)


def order(contract=None):
    return sa.Order(contract or contract3(), team_states())


def pr(number, base="staging", merged_at=MERGED):
    return sa.PR(number=number, title=f"Fixes ENG-1 ({number})", body="", head_ref=f"feature/{number}",
                 base_ref=base, state="merged", created_at=merged_at - timedelta(days=1),
                 merged_at=merged_at, merge_commit_sha="m" * 40, head_sha="h" * 40)


def open_pr(number, created_at):
    return sa.PR(number=number, title="Fixes ENG-1", body="", head_ref=f"feature/{number}",
                 base_ref="staging", state="open", created_at=created_at, merged_at=None,
                 merge_commit_sha=None, head_sha="h" * 40)


def issue(status="In Review", team_id="team-1", labels=("agent",), description="", identifier="ENG-1"):
    return sa.Issue(id=f"issue-{identifier}", identifier=identifier, team_id=team_id, state=S[status],
                    labels=frozenset(labels), description=description)


def evidence(index, latest_merge=MERGED, open_prs=(), off_path=()):
    return sa.Evidence(index, latest_merge, tuple(open_prs), tuple(off_path), ())


def change(days_after_merge, from_name, to_name):
    return sa.Change(MERGED + timedelta(days=days_after_merge), from_name and S[from_name], S[to_name])


class OrderTests(unittest.TestCase):
    def test_missing_status_fails(self):
        with self.assertRaisesRegex(sa.ContractError, "In Main"):
            sa.Order(contract3(), states_without("In Main"))

    def test_missing_role_status_points_at_the_role_statuses_line(self):
        for name in ("In Progress", "In Review"):
            with self.subTest(name), self.assertRaisesRegex(sa.ContractError, f"'{name}'.*Role statuses"):
                sa.Order(contract3(), states_without(name))

    def test_todo_and_needs_human_may_be_missing(self):
        o = sa.Order(contract3(), [s for s in team_states() if s.name not in ("Todo", "Needs Human")])
        self.assertEqual(o.rank(S["Backlog"]), 0)

    def test_path_status_types_enforced(self):
        with self.assertRaisesRegex(sa.ContractError, "In Staging"):
            sa.Order(contract3(), states_with("In Staging", type="completed"))
        with self.assertRaisesRegex(sa.ContractError, "Done"):
            sa.Order(contract3(), states_with("Done", type="started"))

    def test_branch_rows_name_distinct_branches(self):
        steps = (sa.Step("main", "In Staging"), sa.Step("main", "In Main"), sa.Step(None, "Done"))
        with self.assertRaisesRegex(sa.ContractError, "branch 'main'"):
            order(contract3(steps=steps))

    def test_path_rows_name_distinct_statuses(self):
        steps = (sa.Step("staging", "In Main"), sa.Step("main", "In Main"), sa.Step(None, "Done"))
        with self.assertRaisesRegex(sa.ContractError, "status 'In Main'"):
            order(contract3(steps=steps))

    def test_path_status_differs_from_every_role_status(self):
        for role, name in (("Todo", "Todo"), ("In Review", "In Review"), ("Needs Human", "Blocked")):
            roles = {**contract3().roles, "needs_human": "Blocked"}
            steps = (sa.Step("staging", name), sa.Step("main", "In Main"), sa.Step(None, "Done"))
            with self.subTest(role), self.assertRaisesRegex(sa.ContractError, f"'{name}'.*{role} role"):
                order(contract3(steps=steps, roles=roles))

    def test_path_status_differs_from_every_mapped_stage(self):
        steps = (sa.Step("staging", "Ready for Dev"), sa.Step("main", "In Main"), sa.Step(None, "Done"))
        with self.assertRaisesRegex(sa.ContractError, "'Ready for Dev'.*Ready for Dev stage"):
            order(contract3(steps=steps))

    def test_ranks(self):
        expected = {
            "Backlog": 0, "Triage": 0, "Todo": 0, "In Progress": 1, "In Review": 2,
            "In Staging": 3, "In Main": 4, "Done": 5,
            "Needs Human": None, "Ready for Dev": None, "In QA": None, "QA Hold": None,
            "Released": None, "Canceled": None,
        }
        o = order()
        self.assertEqual({name: o.rank(s) for name, s in S.items()}, expected)

    def test_also_merged_statuses_are_outside_the_order_whatever_their_type(self):
        queued = state("Queued", "unstarted")
        o = sa.Order(contract3(also_merged=frozenset({"In QA", "Queued"})), team_states() + [queued])
        self.assertIsNone(o.rank(queued))

    def test_role_statuses_rank_by_the_contract_names(self):
        roles = {**contract3().roles, "in_progress": "Doing", "needs_human": "Todo"}
        o = sa.Order(contract3(roles=roles), team_states() + [state("Doing", "started")])
        self.assertEqual(o.rank(state("Doing", "started")), 1)
        self.assertIsNone(o.rank(S["In Progress"]))
        self.assertIsNone(o.rank(S["Todo"]))  # Needs Human here, so outside the order despite its type

    def test_step_state_and_step_index(self):
        o = order()
        self.assertEqual([o.step_state(i) for i in range(3)], [S["In Staging"], S["In Main"], S["Done"]])
        self.assertEqual([o.step_index(S[n]) for n in ("In Staging", "In Main", "Done")], [0, 1, 2])
        for name in ("In Review", "Needs Human", "In QA", "Canceled"):
            self.assertIsNone(o.step_index(S[name]), name)

    def test_other_completed_state_is_last_step(self):
        self.assertEqual(order().step_index(S["Released"]), 2)

    def test_one_row_path(self):
        o = order(contract3(steps=(sa.Step("main", "Done"),), release=None))
        self.assertEqual((o.rank(S["Done"]), o.step_state(0), o.step_index(S["Released"])), (3, S["Done"], 0))
        self.assertIsNone(o.rank(S["In Staging"]))


class AggregateTests(unittest.TestCase):
    def test_aggregate_takes_lowest_and_blocks(self):
        a, b = pr(1), pr(2)
        reaches = {1: sa.Reach(1, "c1"), 2: sa.Reach(0, "c2")}
        self.assertEqual(sa.aggregate([a, b], reaches, []), sa.Evidence(0, MERGED, (), (), (a, b)))

        waiting = open_pr(12, NOW - timedelta(days=3))
        found = sa.aggregate([a, b], reaches, [waiting])
        self.assertEqual((found.index, found.open_prs, found.off_path), (None, (waiting,), ()))

        stray = pr(3, base="feature/x")
        found = sa.aggregate([a, b, stray], {**reaches, 3: sa.Reach(None, None)}, [])
        self.assertEqual((found.index, found.off_path, found.prs), (None, (stray,), (a, b, stray)))

    def test_latest_merge_is_the_last_evidence_merge(self):
        early, late = pr(1, merged_at=MERGED), pr(2, merged_at=MERGED + timedelta(days=2))
        found = sa.aggregate([late, early], {1: sa.Reach(0, "c1"), 2: sa.Reach(0, "c2")}, [])
        self.assertEqual(found.latest_merge, MERGED + timedelta(days=2))

    def test_no_evidence_prs(self):
        self.assertEqual(sa.aggregate([], {}, []), sa.Evidence(None, None, (), (), ()))
        waiting = open_pr(12, NOW)
        self.assertEqual(sa.aggregate([], {}, [waiting]), sa.Evidence(None, None, (waiting,), (), ()))


class ApprovalTests(unittest.TestCase):
    """`without_approval`: the first entry onto the path from outside the order reads as forward."""

    def read(self, *history):
        return sa.without_approval(list(history), order())

    def test_first_entry_from_outside_the_order_reads_forward(self):
        for approval in (change(1, "Needs Human", "In Main"), change(1, None, "In Staging")):
            (read,) = self.read(approval)
            self.assertEqual(order().rank(read.from_state), 0)
            self.assertEqual((read.at, read.to_state), (approval.at, approval.to_state))

    def test_ranked_and_later_entries_keep_their_direction(self):
        ranked = change(1, "In Review", "In Staging")
        self.assertEqual(self.read(ranked), [ranked])
        approval = change(1, "Needs Human", "In Main")
        out, back_in = change(2, "In Main", "Needs Human"), change(3, "Needs Human", "In Staging")
        self.assertEqual(self.read(approval, out, back_in)[1:], [out, back_in])
        unnamed = change(3, None, "In Staging")
        self.assertEqual(self.read(approval, unnamed)[1:], [unnamed])
        self.assertEqual(self.read(change(1, "Done", "Needs Human"), back_in)[1:], [back_in])

class HoldTests(unittest.TestCase):
    def hold(self, *history, evidenced_rank=4):  # 4 is In Main's rank
        return sa.find_hold(list(history), MERGED, evidenced_rank, order())

    def test_hold_by_direction(self):
        back = change(1, "In Staging", "In Progress")
        self.assertEqual(self.hold(back), back)
        self.assertIsNone(self.hold(change(1, "Todo", "In Progress")))
        self.assertIsNone(self.hold(back, change(2, "In Progress", "In Review")))
        self.assertIsNone(self.hold(change(-1, "In Staging", "In Progress")))
        self.assertIsNone(self.hold(change(0, "In Staging", "In Progress")))  # at the merge itself
        from_outside = change(1, "Needs Human", "In Progress")
        self.assertEqual(self.hold(from_outside), from_outside)

    def test_a_move_not_below_the_evidence_is_no_hold(self):
        self.assertIsNone(self.hold(change(1, "Needs Human", "In Main")))
        self.assertIsNone(self.hold(change(1, "In Main", "In Staging"), evidenced_rank=3))

    def test_the_latest_unended_backward_move_holds(self):
        first, second = change(1, "In Staging", "In Review"), change(2, "In Review", "Todo")
        self.assertEqual(self.hold(first, second), second)
        self.assertEqual(self.hold(second, first), second)  # history in any order
        back_and_forth = [
            first,                                   # back: holds
            change(3, "In Review", "In Main"),       # forward: ends it
            change(4, "In Main", "In Progress"),     # back: holds
            change(5, "In Progress", "In Review"),   # forward: ends it
            change(6, "In Review", "In Progress"),   # back: holds
        ]
        last = change(7, "In Progress", "Todo")      # back again: the latest hold
        self.assertEqual(self.hold(*back_and_forth, last), last)
        self.assertIsNone(self.hold(*back_and_forth, change(7, "In Progress", "In Review")))

    def test_a_merged_entry_that_ends_where_it_started_holds(self):
        # Linear merges same-actor changes: In Progress to In Review and back reads In Progress to In Progress.
        round_trip = change(1, "In Progress", "In Progress")
        self.assertEqual(self.hold(round_trip), round_trip)
        self.assertIsNone(self.hold(change(1, "In Main", "In Main")))  # not below the evidence
        self.assertIsNone(self.hold(round_trip, change(2, "In Progress", "In Review")))

    def test_moves_without_a_direction_leave_a_hold(self):
        back = change(1, "In Main", "Todo")
        self.assertEqual(self.hold(back, change(2, "Todo", "Backlog")), back)
        self.assertEqual(self.hold(back, change(2, "Todo", "Needs Human")), back)
        self.assertEqual(self.hold(back, change(2, "Todo", "QA Hold")), back)


class DecideTests(unittest.TestCase):
    def decide(self, status="In Review", found=None, history=(), **issue_fields):
        found = evidence(0) if found is None else found
        return sa.decide(issue(status, **issue_fields), found, list(history), contract3(), order(), NOW)

    def test_forward_to_the_evidenced_step(self):
        self.assertEqual(self.decide("In Review", evidence(0)), sa.Decision("ENG-1", S["In Staging"]))
        for name in ("Backlog", "Triage", "Todo", "In Progress", "In Review", "In Staging"):
            self.assertEqual(self.decide(name, evidence(1)), sa.Decision("ENG-1", S["In Main"]), name)
        self.assertEqual(self.decide("In Main", evidence(2)).target, S["Done"])

    def test_status_outside_the_allowed_sources_is_reported(self):
        for name in ("Needs Human", "QA Hold", "Ready for Dev", "In QA"):
            self.assertEqual(self.decide(name, evidence(0)),
                             sa.Decision("ENG-1", None, (f"path not advanced: ENG-1 (at {name})",)), name)

    def test_status_ahead_of_evidence_is_reported(self):
        self.assertEqual(self.decide("In Main", evidence(0)),
                         sa.Decision("ENG-1", None, ("path ahead of evidence: ENG-1",)))

    def test_hold_is_preserved_and_reported(self):
        history = [change(1, "In Staging", "In Progress")]
        self.assertEqual(self.decide("In Progress", evidence(1), history),
                         sa.Decision("ENG-1", None, ("path held: ENG-1 (moved back to In Progress)",)))
        later_merge = evidence(1, latest_merge=MERGED + timedelta(days=2))
        self.assertEqual(self.decide("In Progress", later_merge, history).target, S["In Main"])

    def test_open_pr_blocks_and_reports_age(self):
        found = sa.aggregate([pr(1)], {1: sa.Reach(0, "c1")},
                             [open_pr(12, NOW - timedelta(days=3, hours=23))])
        self.assertEqual(self.decide("In Review", found),
                         sa.Decision("ENG-1", None, ("path open PR: ENG-1 (PR #12, open 3 days)",)))

    def test_off_path_and_open_prs_are_both_reported_off_path_first(self):
        found = sa.aggregate([pr(9, base="feature/x", merged_at=NOW - timedelta(days=10, hours=2))],
                             {9: sa.Reach(None, None)}, [open_pr(12, NOW - timedelta(days=3))])
        self.assertEqual(self.decide("In Review", found).reports, (
            "path evidence off-path: ENG-1 (PR #9 into feature/x, merged 10 days ago)",
            "path open PR: ENG-1 (PR #12, open 3 days)",
        ))

    def test_pr_reports_in_number_order_beside_other_guards(self):
        found = evidence(0, open_prs=[open_pr(15, NOW), open_pr(12, NOW)],
                         off_path=[pr(9, base="feature/y"), pr(4, base="feature/x")])
        self.assertEqual(self.decide("Needs Human", found).reports, (
            "path evidence off-path: ENG-1 (PR #4 into feature/x, merged 10 days ago)",
            "path evidence off-path: ENG-1 (PR #9 into feature/y, merged 10 days ago)",
            "path open PR: ENG-1 (PR #12, open 0 days)",
            "path open PR: ENG-1 (PR #15, open 0 days)",
            "path not advanced: ENG-1 (at Needs Human)",
        ))

    def test_issues_out_of_scope_are_left_alone(self):
        found = evidence(0, open_prs=[open_pr(12, NOW)], off_path=[pr(9, base="feature/x")])
        cases = {
            "release scope": dict(labels=("agent", "scope:release")),
            "completed": dict(status="Done"),
            "other completed": dict(status="Released"),
            "canceled": dict(status="Canceled"),
            "another team": dict(team_id="team-2"),
        }
        for name, fields in cases.items():
            for found_here in (found, evidence(0)):
                self.assertEqual(self.decide(found=found_here, **fields), sa.Decision("ENG-1", None), name)

    def test_path_status_with_an_open_follow_up_pr_is_ahead_of_evidence(self):  # spec scenario 8
        expected = sa.Decision("ENG-1", None, (
            "path open PR: ENG-1 (PR #12, open 3 days)",
            "path ahead of evidence: ENG-1",
        ))
        waiting = open_pr(12, NOW - timedelta(days=3))
        self.assertEqual(self.decide("In Staging", sa.aggregate([pr(1)], {1: sa.Reach(0, "c1")}, [waiting])),
                         expected)
        self.assertEqual(self.decide("In Staging", sa.aggregate([], {}, [waiting])), expected)  # none merged yet

    def test_path_status_with_off_path_evidence_is_ahead_of_evidence(self):
        found = sa.aggregate([pr(1), pr(9, base="feature/x")], {1: sa.Reach(1, "c1"), 9: sa.Reach(None, None)}, [])
        self.assertEqual(self.decide("In Main", found), sa.Decision("ENG-1", None, (
            "path evidence off-path: ENG-1 (PR #9 into feature/x, merged 10 days ago)",
            "path ahead of evidence: ENG-1",
        )))

    def test_path_status_with_no_prs_here_is_left_alone(self):  # spec scenario 33
        self.assertEqual(self.decide("In Staging", sa.aggregate([], {}, [])), sa.Decision("ENG-1", None))

    def test_status_at_the_evidenced_step_changes_nothing(self):
        self.assertEqual(self.decide("In Staging", evidence(0)), sa.Decision("ENG-1", None))
        self.assertEqual(self.decide("In Main", evidence(1)), sa.Decision("ENG-1", None))

    def test_no_hold_report_at_the_evidenced_step(self):
        history = [change(1, "In Main", "In Progress"), change(2, "In Progress", "Needs Human"),
                   change(3, "Needs Human", "In Main")]
        self.assertEqual(self.decide("In Main", evidence(1), history), sa.Decision("ENG-1", None))

    def test_no_evidenced_step_changes_nothing(self):
        for name in ("In Review", "Needs Human", "In Main"):
            self.assertEqual(self.decide(name, evidence(None, latest_merge=None)), sa.Decision("ENG-1", None), name)


class ParentTests(unittest.TestCase):
    def test_parent_cap(self):
        self.assertIsNone(sa.parent_cap({"A": 1, "B": None}, set()))
        self.assertEqual(sa.parent_cap({"A": 1, "B": 0, "C": None}, {"C"}), 0)
        self.assertEqual(sa.parent_cap({"A": 2, "B": 1}, set()), 1)
        self.assertIsNone(sa.parent_cap({"A": 1, "B": 0}, {"A", "B"}))
        self.assertIsNone(sa.parent_cap({}, set()))

    def test_to_spec_parent(self):
        description = "Two to four sentences of summary.\n\n" + SPEC_LINE
        self.assertTrue(sa.is_to_spec_parent(issue(labels=("agent", "ready-for-agent"), description=description),
                                             "o/r"))
        self.assertTrue(sa.is_to_spec_parent(issue(description=SPEC_LINE.replace(SHA, SHA[:7])), "o/r"))
        self.assertTrue(sa.is_to_spec_parent(issue(description=SPEC_LINE), "O/R"))  # case-insensitive

    def test_any_spec_line_naming_this_repository_counts(self):
        other = SPEC_LINE.replace("/o/r/", "/x/y/")
        self.assertTrue(sa.is_to_spec_parent(issue(description=other + "\n" + SPEC_LINE), "o/r"))
        self.assertFalse(sa.is_to_spec_parent(issue(description=other), "o/r"))

    def test_spec_repository(self):
        self.assertEqual(sa.spec_repository(issue(description=SPEC_LINE)), "o/r")
        self.assertIsNone(sa.spec_repository(issue(description="A parent a human wrote.")))
        self.assertIsNone(sa.spec_repository(issue(labels=("ready-for-agent",), description=SPEC_LINE)))
        self.assertIsNone(sa.spec_repository(issue(description=SPEC_LINE + "\n\nMigrated from docs/plans/p.md")))

    def test_not_a_to_spec_parent(self):
        cases = {
            "no agent label": dict(labels=("ready-for-agent",), description=SPEC_LINE),
            "migrated": dict(description=SPEC_LINE + "\n\nMigrated from docs/plans/p.md @ abc1234"),
            "branch link": dict(description=SPEC_LINE.replace(SHA, "main")),
            "not under docs/specs": dict(description=SPEC_LINE.replace("docs/specs/", "docs/plans/")),
            "not at the line start": dict(description="See " + SPEC_LINE),
            "no spec line": dict(description="A parent a human wrote."),
            "another repository": dict(description=SPEC_LINE.replace("/o/r/", "/o/other/")),
            "another owner": dict(description=SPEC_LINE.replace("/o/r/", "/x/r/")),
        }
        for name, fields in cases.items():
            self.assertFalse(sa.is_to_spec_parent(issue(**fields), "o/r"), name)


class LinearMergeStateTests(unittest.TestCase):
    def test_linear_merge_state(self):
        expected = {
            "Done": "merged", "Released": "merged", "In Staging": "merged", "In Main": "merged",
            "In QA": "merged", "Canceled": "canceled",
            "Backlog": "open", "Triage": "open", "Todo": "open", "In Progress": "open",
            "In Review": "open", "Needs Human": "open",
            "QA Hold": "unknown", "Ready for Dev": "unknown",
        }
        self.assertEqual({name: sa.linear_merge_state(s, contract3()) for name, s in S.items()}, expected)


if __name__ == "__main__":
    unittest.main()
