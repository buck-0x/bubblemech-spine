"""Path records and issues spanning repositories for the status Action (templates/status_action.py).

Everything here is pure, so records, linked PRs, and attachments are built by hand. Two repositories,
org/a and org/b, stand for the spec's scenario 19; org/c is a third repository.
"""

import dataclasses
import pathlib
import sys
import unittest
from datetime import datetime, timedelta, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

MERGED = datetime(2026, 11, 1, 12, 0, tzinfo=timezone.utc)
WRITTEN = MERGED + timedelta(hours=1)  # after every merge here, so a record is current
ID = "ENG-1"


def record(repository, status, last=False, no_part=False, written=WRITTEN):
    return sa.PathRecord(repository, status, last, no_part, written)


def pr(repository, number=1, state="merged", merged=MERGED):
    return sa.LinkedPR(repository, number, state, merged if state == "merged" else None)


def attachment(repository, number, **metadata):
    return {"url": f"https://github.com/{repository}/pull/{number}", "title": "PR", "metadata": metadata}


NO_RECORD = f"spans repositories: {ID} (no record from org/b)"
DISAGREE = f"spans repositories: paths disagree: {ID}"


class RecordTests(unittest.TestCase):
    def test_record_url(self):
        self.assertEqual(sa.record_url("org/a"),
                         "https://github.com/org/a/actions/workflows/status-action.yml")

    def test_encode_record(self):
        written = datetime(2026, 11, 2, 9, 30, 15, tzinfo=timezone.utc)
        self.assertEqual(sa.encode_record(record("org/a", "In Staging", written=written)), {
            "url": "https://github.com/org/a/actions/workflows/status-action.yml",
            "title": "Promotion path: org/a",
            "subtitle": "In Staging",
            "metadata": {"schema": 1, "status": "In Staging", "atLastStep": False, "noPart": False,
                         "writtenAt": "2026-11-02T09:30:15Z"},
        })

    def test_encode_no_part_and_no_step(self):
        no_part = sa.encode_record(record("org/a", None, no_part=True))
        self.assertEqual(no_part["subtitle"], "no part")
        self.assertEqual((no_part["metadata"]["status"], no_part["metadata"]["noPart"]), (None, True))
        self.assertEqual(sa.encode_record(record("org/a", None))["subtitle"], "no step reached")

    def test_encode_converts_to_utc_and_rejects_naive_times(self):
        east = timezone(timedelta(hours=2))
        written = datetime(2026, 11, 2, 11, 30, tzinfo=east)
        self.assertEqual(sa.encode_record(record("org/a", "Done", written=written))["metadata"]["writtenAt"],
                         "2026-11-02T09:30:00Z")
        with self.assertRaises(ValueError):
            sa.encode_record(record("org/a", "Done", written=datetime(2026, 11, 2, 9, 30)))

    def test_record_round_trip(self):
        records = [
            record("org/a", "In Staging", written=datetime(2026, 11, 2, 9, 30, 15, 123456, tzinfo=timezone.utc)),
            record("org/b", "Done", last=True),
            record("org/c", None, no_part=True),
            record("org/d", None),
        ]
        attachments = [{**sa.encode_record(rec), "id": "attachment-id", "updatedAt": "2020-01-01T00:00:00Z"}
                       for rec in records]
        self.assertEqual(sa.decode_records(attachments), records)

    def test_decode_ignores_other_attachments(self):
        good = sa.encode_record(record("org/a", "Done", last=True))
        other_workflow = {**good, "url": "https://github.com/org/a/actions/workflows/ci.yml"}
        pull_request = attachment("org/a", 3, status="merged")
        no_metadata = {"url": good["url"], "title": "x"}
        null_metadata = {"url": good["url"], "metadata": None}
        for wrong_schema in (2, True, "1", None):
            with self.subTest(schema=wrong_schema):
                bad = {**good, "metadata": {**good["metadata"], "schema": wrong_schema}}
                self.assertEqual(sa.decode_records([bad]), [])
        self.assertEqual(sa.decode_records([other_workflow, pull_request, no_metadata, null_metadata, good]),
                         [record("org/a", "Done", last=True)])

    def test_decode_ignores_malformed_metadata(self):
        good = sa.encode_record(record("org/a", "Done", last=True))
        for field, value in (("writtenAt", "yesterday"), ("writtenAt", None), ("writtenAt", "2026-11-02T09:30:00"),
                             ("atLastStep", "yes"), ("noPart", 0), ("status", 7)):
            with self.subTest(field=field, value=value):
                bad = {**good, "metadata": {**good["metadata"], field: value}}
                self.assertEqual(sa.decode_records([bad]), [])
        missing = {**good, "metadata": {key: v for key, v in good["metadata"].items() if key != "status"}}
        self.assertEqual(sa.decode_records([missing]), [])

    def test_decode_reads_zulu_and_offset_times_as_utc(self):
        base = sa.encode_record(record("org/a", "Done", last=True))
        for text in ("2026-11-01T13:00:00Z", "2026-11-01T13:00:00+00:00", "2026-11-01T15:00:00+02:00"):
            with self.subTest(text=text):
                attachment_ = {**base, "metadata": {**base["metadata"], "writtenAt": text}}
                [decoded] = sa.decode_records([attachment_])
                self.assertEqual(decoded.written_at, WRITTEN)
                self.assertEqual(decoded.written_at.utcoffset(), timedelta(0))


class LinkedPRTests(unittest.TestCase):
    def test_reads_repository_and_number_from_the_url(self):
        [linked] = sa.linked_prs([attachment("org/b", 42, **{sa.PR_ATTACHMENT_FIELDS["state"]: "open"})])
        self.assertEqual((linked.repository, linked.number), ("org/b", 42))

    def test_ignores_attachments_that_are_not_pull_requests(self):
        urls = ["https://github.com/org/a/issues/3", "https://github.com/org/a/pull/3/files",
                "https://github.com/org/a/actions/workflows/status-action.yml",
                "https://example.com/org/a/pull/3", "https://github.com/org/pull/3", None]
        self.assertEqual(sa.linked_prs([{"url": url, "metadata": {}} for url in urls] + [{"title": "x"}]), [])

    def test_state_and_merge_time_come_from_the_named_fields(self):
        state_key, merged_key = sa.PR_ATTACHMENT_FIELDS["state"], sa.PR_ATTACHMENT_FIELDS["merged_at"]
        merged = attachment("org/a", 1, **{state_key: "merged", merged_key: "2026-11-01T12:00:00Z"})
        closed = attachment("org/a", 2, **{state_key: "closed"})
        open_ = attachment("org/a", 3, **{state_key: "open"})
        self.assertEqual(sa.linked_prs([merged, closed, open_]), [
            sa.LinkedPR("org/a", 1, "merged", MERGED),
            sa.LinkedPR("org/a", 2, "closed", None),
            sa.LinkedPR("org/a", 3, "open", None),
        ])

    def test_state_names_map_to_open_merged_or_closed(self):
        state_key, merged_key = sa.PR_ATTACHMENT_FIELDS["state"], sa.PR_ATTACHMENT_FIELDS["merged_at"]
        cases = {"open": "open", "Open": "open", "draft": "open", "DRAFT": "open", "merged": "merged",
                 "MERGED": "merged", "closed": "closed", "Closed": "closed", "reopened": "open", "": "open",
                 None: "open", 7: "open"}
        for value, expected in cases.items():
            with self.subTest(state=value):
                metadata = {state_key: value}
                if expected == "merged":
                    metadata[merged_key] = "2026-11-01T12:00:00Z"
                [linked] = sa.linked_prs([attachment("org/a", 1, **metadata)])
                self.assertEqual(linked.state, expected)

    def test_merged_without_a_readable_merge_time_blocks_like_an_open_pr(self):
        state_key, merged_key = sa.PR_ATTACHMENT_FIELDS["state"], sa.PR_ATTACHMENT_FIELDS["merged_at"]
        for merged_at in (None, "soon", 5):
            with self.subTest(merged_at=merged_at):
                [linked] = sa.linked_prs([attachment("org/a", 1, **{state_key: "merged", merged_key: merged_at})])
                self.assertEqual((linked.state, linked.merged_at), ("open", None))

    def test_closed_with_a_merge_time_is_merged(self):
        state_key, merged_key = sa.PR_ATTACHMENT_FIELDS["state"], sa.PR_ATTACHMENT_FIELDS["merged_at"]
        [linked] = sa.linked_prs([attachment("org/a", 1, **{state_key: "closed", merged_key: "2026-11-01T12:00:00Z"})])
        self.assertEqual((linked.state, linked.merged_at), ("merged", MERGED))

    def test_missing_metadata_is_open(self):
        no_metadata = {"url": "https://github.com/org/a/pull/1", "title": "PR"}
        null_metadata = {"url": "https://github.com/org/a/pull/2", "title": "PR", "metadata": None}
        self.assertEqual([linked.state for linked in sa.linked_prs([no_metadata, null_metadata])], ["open", "open"])


class SpanningTargetTests(unittest.TestCase):
    def target(self, own, others, linked):
        return sa.spanning_target(ID, own, others, linked)

    def test_other_part_finished_sets_own_status(self):
        own = record("org/a", "In Staging")
        other = record("org/b", "Done", last=True)
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/b")]), ("In Staging", None))

    def test_open_pr_elsewhere_blocks(self):
        own = record("org/a", "In Staging")
        other = record("org/b", "Done", last=True)
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/b", 2, "open")]), (None, None))

    def test_open_pr_in_own_repository_blocks(self):
        own = record("org/a", "In Staging")
        self.assertEqual(self.target(own, [], [pr("org/a", 1), pr("org/a", 2, "open")]), (None, None))

    def test_missing_record_reports(self):
        own = record("org/a", "In Staging")
        self.assertEqual(self.target(own, [], [pr("org/a"), pr("org/b")]), (None, NO_RECORD))

    def test_stale_record_counts_as_missing(self):
        own = record("org/a", "In Staging")
        stale = record("org/b", "Done", last=True, written=MERGED - timedelta(seconds=1))
        self.assertEqual(self.target(own, [stale], [pr("org/a"), pr("org/b")]), (None, NO_RECORD))

    def test_record_written_at_the_merge_is_current(self):
        own = record("org/a", "In Staging")
        current = record("org/b", "Done", last=True, written=MERGED)
        self.assertEqual(self.target(own, [current], [pr("org/a"), pr("org/b")]), ("In Staging", None))

    def test_record_must_follow_the_latest_merge_in_its_repository(self):
        own = record("org/a", "In Staging")
        between = record("org/b", "Done", last=True, written=MERGED + timedelta(minutes=30))
        linked = [pr("org/b", 1), pr("org/b", 2, merged=MERGED + timedelta(hours=2))]
        self.assertEqual(self.target(own, [between], linked), (None, NO_RECORD))

    def test_repository_with_only_closed_unmerged_prs_is_ignored(self):
        own = record("org/a", "In Staging")
        linked = [pr("org/a"), pr("org/b", 1, "closed")]
        self.assertEqual(self.target(own, [], linked), ("In Staging", None))
        # Another repository's merged PR still needs its record, and the closed-only one is not named.
        linked = [pr("org/a"), pr("org/b", 1, "closed"), pr("org/c")]
        self.assertEqual(self.target(own, [], linked), (None, "spans repositories: ENG-1 (no record from org/c)"))

    def test_record_from_a_closed_only_repository_has_no_cutoff_but_still_counts(self):
        own = record("org/a", "In Staging")
        old_finished = record("org/b", "Done", last=True, written=MERGED - timedelta(days=30))
        old_unfinished = record("org/b", "In Main", written=MERGED - timedelta(days=30))
        linked = [pr("org/a"), pr("org/b", 1, "closed")]
        self.assertEqual(self.target(own, [old_finished], linked), ("In Staging", None))
        self.assertEqual(self.target(own, [old_unfinished], linked), (None, DISAGREE))

    def test_a_merged_pr_alongside_a_closed_one_needs_a_current_record(self):
        own = record("org/a", "In Staging")
        old = record("org/b", "Done", last=True, written=MERGED - timedelta(days=1))
        linked = [pr("org/a"), pr("org/b", 1, "closed"), pr("org/b", 2)]
        self.assertEqual(self.target(own, [old], linked), (None, NO_RECORD))

    def test_names_the_first_repository_without_a_record_in_sorted_order(self):
        own = record("org/a", "In Staging")
        linked = [pr("org/a"), pr("org/c"), pr("org/b")]
        self.assertEqual(self.target(own, [], linked), (None, NO_RECORD))
        self.assertEqual(self.target(own, [record("org/b", "Done", last=True)], linked),
                         (None, f"spans repositories: {ID} (no record from org/c)"))

    def test_own_repository_needs_no_record_and_its_stale_record_is_not_a_part(self):
        own = record("org/a", "In Staging")
        old_own = record("org/a", "Todo", written=MERGED - timedelta(days=9))
        self.assertEqual(self.target(own, [old_own], [pr("org/a")]), ("In Staging", None))

    def test_the_newest_record_from_a_repository_counts(self):
        own = record("org/a", "In Staging")
        old = record("org/b", "In Main", written=MERGED - timedelta(days=1))
        new = record("org/b", "Done", last=True)
        self.assertEqual(self.target(own, [old, new], [pr("org/b")]), ("In Staging", None))
        self.assertEqual(self.target(own, [new, old], [pr("org/b")]), ("In Staging", None))

    def test_record_from_a_repository_without_linked_prs_still_counts(self):
        own = record("org/a", "In Staging")
        other = record("org/b", "In Main")
        self.assertEqual(self.target(own, [other], [pr("org/a")]), (None, DISAGREE))

    def test_paths_disagree_reports(self):
        own = record("org/a", "In Main")
        other = record("org/c", "In Staging")
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/c")]),
                         (None, f"spans repositories: paths disagree: {ID}"))
        self.assertEqual(self.target(other, [own], [pr("org/a"), pr("org/c")]), (None, DISAGREE))

    def test_paths_disagree_even_when_a_third_part_is_finished(self):
        own = record("org/a", "In Main")
        parts = [record("org/b", "Done", last=True), record("org/c", "In Staging")]
        self.assertEqual(self.target(own, parts, [pr("org/a"), pr("org/b"), pr("org/c")]), (None, DISAGREE))

    def test_a_finished_part_waits_for_an_unfinished_one(self):
        own = record("org/a", "Released", last=True)
        other = record("org/c", "In Staging")
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/c")]), (None, DISAGREE))

    def test_a_part_that_reached_no_step_holds_the_issue(self):
        own = record("org/a", "In Staging")
        self.assertEqual(self.target(own, [record("org/b", None)], [pr("org/b")]), (None, DISAGREE))

    def test_same_status_sets(self):
        own = record("org/a", "In Staging")
        other = record("org/b", "In Staging")
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/b")]), ("In Staging", None))
        self.assertEqual(self.target(other, [own], [pr("org/a"), pr("org/b")]), ("In Staging", None))

    def test_no_part_ignored(self):
        own = record("org/a", "In Staging")
        contributes = record("org/b", None, no_part=True)
        self.assertEqual(self.target(own, [contributes], [pr("org/a"), pr("org/b")]), ("In Staging", None))
        # A record that says no part is ignored whatever else it carries.
        contributes = record("org/b", "Todo", no_part=True)
        self.assertEqual(self.target(own, [contributes], [pr("org/a"), pr("org/b")]), ("In Staging", None))

    def test_no_part_does_not_take_the_first_writer_place(self):
        own = record("org/b", "Done", last=True)
        contributes = record("org/a", None, no_part=True)
        self.assertEqual(self.target(own, [contributes], [pr("org/b")]), ("Done", None))

    def test_a_stale_no_part_record_still_counts_as_missing(self):
        own = record("org/a", "In Staging")
        stale = record("org/b", None, no_part=True, written=MERGED - timedelta(hours=1))
        self.assertEqual(self.target(own, [stale], [pr("org/a"), pr("org/b")]), (None, NO_RECORD))

    def test_all_finished_only_first_repository_writes(self):
        a = record("org/a", "Released", last=True)
        b = record("org/b", "Done", last=True)
        linked = [pr("org/a"), pr("org/b")]
        self.assertEqual(self.target(a, [b], linked), ("Released", None))
        self.assertEqual(self.target(b, [a], linked), (None, None))

    def test_all_finished_first_repository_writes_among_several(self):
        a, b, c = (record("org/a", "Released", True), record("org/b", "Done", True),
                   record("org/c", "Released", True))
        linked = [pr("org/a"), pr("org/b"), pr("org/c")]
        self.assertEqual(self.target(a, [b, c], linked), ("Released", None))
        self.assertEqual(self.target(b, [a, c], linked), (None, None))
        self.assertEqual(self.target(c, [a, b], linked), (None, None))

    def test_all_finished_with_one_shared_status_sets_it_from_every_repository(self):
        a, b = record("org/a", "Done", True), record("org/b", "Done", True)
        linked = [pr("org/a"), pr("org/b")]
        self.assertEqual(self.target(a, [b], linked), ("Done", None))
        self.assertEqual(self.target(b, [a], linked), ("Done", None))

    def test_own_part_that_reached_no_step_writes_nothing(self):
        own = record("org/a", None)
        other = record("org/b", "Done", last=True)
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/b")]), (None, None))
        self.assertEqual(self.target(own, [], [pr("org/a")]), (None, None))

    def test_own_part_that_only_contributes_writes_nothing(self):
        own = record("org/a", None, no_part=True)
        other = record("org/b", "Done", last=True)
        self.assertEqual(self.target(own, [other], [pr("org/a"), pr("org/b")]), (None, None))

    def test_a_lone_repository_sets_its_status(self):
        self.assertEqual(self.target(record("org/a", "In Main"), [], [pr("org/a")]), ("In Main", None))

    def test_inputs_are_not_changed(self):
        own = record("org/a", "In Staging")
        others = [record("org/b", "Done", last=True)]
        linked = [pr("org/a"), pr("org/b")]
        snapshot = (own, list(others), list(linked))
        self.target(own, others, linked)
        self.assertEqual((own, others, linked), snapshot)
        with self.assertRaises(dataclasses.FrozenInstanceError):
            own.status = "Done"


if __name__ == "__main__":
    unittest.main()
