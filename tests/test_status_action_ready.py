"""Ready for Dev for the status Action (templates/status_action.py).

Everything here is pure: issues, dependencies, and the contract are built by hand.
"""

import dataclasses
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

MERGED = datetime(2026, 10, 20, 15, 0, tzinfo=timezone.utc)

BLOCK = """Some intro.

## Release evidence

- [ ] Ready for Dev: ENG-142, ENG-150
- [ ] Dev Acceptance: deployed <artifact> to dev
- [ ] Done: accepted by <name>

## Notes

- [ ] Ready for Dev: not the block's line
"""

CONTRACT = sa.Contract(
    team_key="ENG", team_id="team-1", project_id="proj-1", integration=True,
    steps=(sa.Step("staging", "In Staging"), sa.Step("main", "In Main"), sa.Step(None, "Done")),
    release=sa.ReleaseRecord("tags", "v*", "*-*", "Release"), driver="action",
    also_merged=frozenset(),
    roles={"todo": "Todo", "in_progress": "In Progress", "in_review": "In Review",
           "needs_human": "Needs Human"},
    stages={"Ready for Dev": "Ready for Dev"}, scope_label="scope:release", secret_store="repository")

DONE = sa.State("s-done", "Done", "completed")
CANCELED = sa.State("s-canceled", "Canceled", "canceled")
IN_STAGING = sa.State("s-staging", "In Staging", "started")
IN_PROGRESS = sa.State("s-progress", "In Progress", "started")
QA_HOLD = sa.State("s-qa", "QA Hold", "started")
BACKLOG = sa.State("s-backlog", "Backlog", "backlog")


def issue(identifier="ENG-9", state=BACKLOG, description=BLOCK):
    return sa.Issue(id=f"id-{identifier}", identifier=identifier, team_id="team-1", state=state,
                    labels=frozenset({"scope:release"}), description=description)


def pr(number, merged_at=MERGED):
    return sa.PR(number=number, title="t", body="", head_ref=f"f/{number}", base_ref="staging",
                 state="merged", created_at=merged_at - timedelta(days=1), merged_at=merged_at,
                 merge_commit_sha="m" * 40, head_sha="h" * 40)


def dep(identifier, state, *prs):
    return issue(identifier, state, ""), list(prs)


def report(reason):
    return (f"Ready for Dev not recorded: ENG-9 ({reason})",)


class TickTests(unittest.TestCase):
    def test_tick_rewrites_only_the_ready_line(self):
        refs = ["ENG-142 (PR #88, merged 2026-10-20)", "ENG-150 (canceled)"]
        got = sa.tick_ready_for_dev(BLOCK, refs)
        want = BLOCK.replace(
            "- [ ] Ready for Dev: ENG-142, ENG-150\n",
            "- [x] Ready for Dev: ENG-142 (PR #88, merged 2026-10-20), ENG-150 (canceled)\n", 1)
        self.assertEqual(got, want)
        self.assertIn("- [ ] Ready for Dev: not the block's line", got)

    def test_already_ticked_returns_none(self):
        ticked = BLOCK.replace("- [ ] Ready for Dev", "- [x] Ready for Dev", 1)
        self.assertIsNone(sa.tick_ready_for_dev(ticked, ["ENG-1 (merged)"]))

    def test_absent_line_or_block_returns_none(self):
        self.assertIsNone(sa.tick_ready_for_dev("no block here", ["ENG-1 (merged)"]))
        outside = "## Notes\n\n- [ ] Ready for Dev: x\n"
        self.assertIsNone(sa.tick_ready_for_dev(outside, ["ENG-1 (merged)"]))

    def test_crlf_lines_are_preserved(self):
        text = "## Release evidence\r\n\r\n- [ ] Ready for Dev: x\r\n- [ ] Done: y\r\n"
        self.assertEqual(sa.tick_ready_for_dev(text, ["ENG-1 (merged)"]),
                         "## Release evidence\r\n\r\n- [x] Ready for Dev: ENG-1 (merged)\r\n- [ ] Done: y\r\n")


class ReportTests(unittest.TestCase):
    def test_no_block_reports(self):
        got = sa.ready_for_dev(issue(description="nothing"), [dep("ENG-3", DONE)], CONTRACT)
        self.assertEqual(got, (None, None, report("no release evidence block")))

    def test_block_without_ready_line_reports_no_block(self):
        text = "## Release evidence\n\n- [ ] Done: y\n"
        got = sa.ready_for_dev(issue(description=text), [dep("ENG-3", DONE)], CONTRACT)
        self.assertEqual(got, (None, None, report("no release evidence block")))

    def test_unmapped_stage_reports(self):
        contract = dataclasses.replace(CONTRACT, stages={})
        got = sa.ready_for_dev(issue(), [dep("ENG-3", DONE)], contract)
        self.assertEqual(got, (None, None, report("Ready for Dev unmapped")))

    def test_stage_already_set_reports(self):
        got = sa.ready_for_dev(issue(state=sa.State("s-rfd", "Ready for Dev", "started")),
                               [dep("ENG-3", DONE)], CONTRACT)
        self.assertEqual(got, (None, None, report("stage already set")))

    def test_unknown_dependency_status_reports(self):
        got = sa.ready_for_dev(issue(), [dep("ENG-3", QA_HOLD)], CONTRACT)
        self.assertEqual(got, (None, None, report("ENG-3 at QA Hold")))

    def test_unknown_dependencies_report_each_in_numeric_order_and_beat_open(self):
        deps = [dep("ENG-142", QA_HOLD), dep("ENG-15", QA_HOLD), dep("ENG-7", IN_PROGRESS)]
        got = sa.ready_for_dev(issue(), deps, CONTRACT)
        self.assertEqual(got, (None, None, (
            "Ready for Dev not recorded: ENG-9 (ENG-15 at QA Hold)",
            "Ready for Dev not recorded: ENG-9 (ENG-142 at QA Hold)")))

    def test_checks_stop_at_the_first_failure(self):
        contract = dataclasses.replace(CONTRACT, stages={})
        got = sa.ready_for_dev(issue(description="nothing"), [dep("ENG-3", QA_HOLD)], contract)
        self.assertEqual(got, (None, None, report("no release evidence block")))


class WriteTests(unittest.TestCase):
    def test_all_dependencies_merged_or_canceled_ticks(self):
        deps = [dep("ENG-150", CANCELED), dep("ENG-142", DONE, pr(88))]
        new, status, reports = sa.ready_for_dev(issue(), deps, CONTRACT)
        self.assertEqual(status, "Ready for Dev")
        self.assertEqual(reports, ())
        self.assertIn("- [x] Ready for Dev: ENG-142 (PR #88, merged 2026-10-20), ENG-150 (canceled)\n", new)

    def test_open_dependency_is_silent(self):
        deps = [dep("ENG-142", DONE, pr(88)), dep("ENG-150", IN_PROGRESS)]
        self.assertEqual(sa.ready_for_dev(issue(), deps, CONTRACT), (None, None, ()))

    def test_no_dependencies_is_silent(self):
        self.assertEqual(sa.ready_for_dev(issue(), [], CONTRACT), (None, None, ()))

    def test_already_ticked_line_returns_the_status_only(self):
        ticked = BLOCK.replace("- [ ] Ready for Dev", "- [x] Ready for Dev", 1)
        got = sa.ready_for_dev(issue(description=ticked), [dep("ENG-142", DONE, pr(88))], CONTRACT)
        self.assertEqual(got, (None, "Ready for Dev", ()))

    def test_refs_are_in_numeric_identifier_order(self):
        deps = [dep("ENG-142", DONE, pr(88)), dep("ENG-15", DONE, pr(7))]
        new, _, _ = sa.ready_for_dev(issue(), deps, CONTRACT)
        self.assertIn("Ready for Dev: ENG-15 (PR #7, merged 2026-10-20), ENG-142 (PR #88, merged 2026-10-20)",
                      new)

    def test_cites_the_latest_merged_pr_and_ignores_unmerged(self):
        later = MERGED + timedelta(days=2)
        open_pr = dataclasses.replace(pr(99), state="open", merged_at=None)
        new, _, _ = sa.ready_for_dev(issue(), [dep("ENG-142", DONE, pr(88), pr(90, later), open_pr)], CONTRACT)
        self.assertIn("ENG-142 (PR #90, merged 2026-10-22)", new)

    def test_date_is_utc(self):
        late = datetime(2026, 10, 20, 23, 30, tzinfo=timezone(timedelta(hours=-5)))  # 2026-10-21 04:30 UTC
        new, _, _ = sa.ready_for_dev(issue(), [dep("ENG-142", DONE, pr(88, late))], CONTRACT)
        self.assertIn("ENG-142 (PR #88, merged 2026-10-21)", new)

    def test_merged_without_a_pr_reads_merged(self):
        new, _, _ = sa.ready_for_dev(issue(), [dep("ENG-142", IN_STAGING)], CONTRACT)
        self.assertIn("Ready for Dev: ENG-142 (merged)\n", new)


if __name__ == "__main__":
    unittest.main()
