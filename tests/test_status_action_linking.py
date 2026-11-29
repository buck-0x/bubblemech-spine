"""PR linking for the status Action (templates/status_action.py): which PRs are evidence."""

import dataclasses
import pathlib
import sys
import time
import unittest
from datetime import datetime, timezone


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

# Linear's contributing and relation words (https://linear.app/docs/github, read 2026-11-02):
# they link a PR without closing, so they must never count as closing words.
NON_CLOSING_WORDS = ("ref", "refs", "references", "part of", "contributes to", "toward", "towards",
                     "relates to", "related to")


def pr(title="", body="", head="feature/x", base="main", state="merged", number=1,
       created_at=datetime(2026, 10, 1, tzinfo=timezone.utc),
       merged_at=datetime(2026, 10, 2, tzinfo=timezone.utc),
       merge_commit_sha="m" * 40, head_sha="h" * 40):
    return sa.PR(number=number, title=title, body=body, head_ref=head, base_ref=base, state=state,
                 created_at=created_at, merged_at=merged_at, merge_commit_sha=merge_commit_sha,
                 head_sha=head_sha)


class ClosingIdsTests(unittest.TestCase):
    def test_closing_word_variants(self):
        self.assertEqual(sa.closing_ids("Fixes ENG-1, ENG-2 and ENG-3", "ENG"), {"ENG-1", "ENG-2", "ENG-3"})
        self.assertEqual(sa.closing_ids("Closes: eng-4", "ENG"), {"ENG-4"})
        self.assertEqual(sa.closing_ids("Implements [ENG-5](https://linear.app/x/issue/ENG-5)", "ENG"),
                         {"ENG-5"})

    def test_spacing_and_colon_forms(self):
        for text in ("Fixes ENG-1", "Fixes: ENG-1", "Fixes : ENG-1", "Fixes:ENG-1", "Fixes\t ENG-1",
                     "Fixes:\tENG-1", "Done.\nFixes ENG-1\n"):
            self.assertEqual(sa.closing_ids(text, "ENG"), {"ENG-1"}, repr(text))
        for text in ("FixesENG-1", "Fixes :: ENG-1", "Fixes - ENG-1"):
            self.assertEqual(sa.closing_ids(text, "ENG"), set(), repr(text))

    def test_a_closing_word_does_not_reach_across_a_line_break(self):
        # Over-linking would move an issue past its real evidence, so a line break ends the run.
        for text in ("this fixes\n\nENG-12 remains open", "Fixes\nENG-12", "Fixes:\nENG-12",
                     "Fixes \r\nENG-12", "Fixes ENG-1,\n\nENG-12 is next", "Fixes ENG-1 and\nENG-12 is next"):
            self.assertEqual(sa.closing_ids(text, "ENG") - {"ENG-1"}, set(), repr(text))

    def test_a_url_stops_before_trailing_punctuation(self):
        for mark in (".", ";", ":", "!", "?", "..."):
            text = f"Fixes https://linear.app/x/issue/ENG-5/slug{mark} And ENG-6 is next"
            self.assertEqual(sa.closing_ids(text, "ENG"), {"ENG-5"}, text)
        self.assertEqual(sa.closing_ids("Fixes https://linear.app/x/issue/ENG-5. And ENG-6", "ENG"), {"ENG-5"})
        self.assertEqual(sa.closing_ids("Fixes https://linear.app/x/issue/ENG-5/; and ENG-6", "ENG"), {"ENG-5"})

    def test_single_line_forms_still_link(self):
        cases = {
            "Fixes https://linear.app/x/issue/ENG-5/slug.": {"ENG-5"},
            "Fixes https://linear.app/x/issue/ENG-5/slug and ENG-6": {"ENG-5", "ENG-6"},
            "Fixes https://linear.app/x/issue/ENG-5/a.b-c?x=1#y, ENG-6": {"ENG-5", "ENG-6"},
            "Fixes https://linear.app/x/issue/ENG-5/, and ENG-6.": {"ENG-5", "ENG-6"},
            "Closes: ENG-1, ENG-2, and ENG-3.": {"ENG-1", "ENG-2", "ENG-3"},
            "Fixes [ENG-1](https://linear.app/x/issue/ENG-1) and ENG-2;": {"ENG-1", "ENG-2"},
            "Line one.\nResolves ENG-7\nLine three mentions ENG-8.": {"ENG-7"},
        }
        for text, expected in cases.items():
            self.assertEqual(sa.closing_ids(text, "ENG"), expected, repr(text))


    def test_list_forms(self):
        self.assertEqual(sa.closing_ids("Resolves ENG-1,ENG-2", "ENG"), {"ENG-1", "ENG-2"})
        self.assertEqual(sa.closing_ids("Completes ENG-1, ENG-2, and ENG-3", "ENG"),
                         {"ENG-1", "ENG-2", "ENG-3"})
        self.assertEqual(
            sa.closing_ids("Fixes [ENG-1](https://linear.app/x/issue/ENG-1), [ENG-2](https://x/ENG-2)", "ENG"),
            {"ENG-1", "ENG-2"})

    def test_a_bare_linear_url_names_its_issue_by_its_path(self):
        self.assertEqual(sa.closing_ids("Fixes https://linear.app/ws/issue/ENG-5/slug", "ENG"), {"ENG-5"})
        self.assertEqual(sa.closing_ids("Closes: https://linear.app/ws/issue/eng-6", "ENG"), {"ENG-6"})
        self.assertEqual(sa.closing_ids("Resolves HTTPS://Linear.App/ws/issue/ENG-7/a-b?x=1#y", "ENG"), {"ENG-7"})

    def test_a_bare_linear_url_in_a_list(self):
        text = ("Fixes https://linear.app/ws/issue/ENG-1/one, https://linear.app/ws/issue/ENG-2/two "
                "and ENG-3, [ENG-4](https://linear.app/ws/issue/ENG-4)")
        self.assertEqual(sa.closing_ids(text, "ENG"), {"ENG-1", "ENG-2", "ENG-3", "ENG-4"})

    def test_a_bare_linear_url_must_name_this_teams_issue(self):
        self.assertEqual(sa.closing_ids("Fixes https://linear.app/ws/issue/OPS-5/eng-7-slug", "ENG"), set())
        self.assertEqual(sa.closing_ids("Fixes ENG-1, https://linear.app/ws/issue/OPS-2/eng-3-x", "ENG"), {"ENG-1"})
        self.assertEqual(sa.closing_ids("Fixes https://linear.app/ws/issue/ENGX-5/slug", "ENG"), set())

    def test_only_a_linear_issue_url_counts(self):
        self.assertEqual(sa.closing_ids("Fixes https://example.com/ws/issue/ENG-5", "ENG"), set())
        self.assertEqual(sa.closing_ids("Fixes https://linear.app/ws/project/ENG-5", "ENG"), set())

    def test_a_markdown_link_names_its_issue_by_its_text_not_its_url(self):
        self.assertEqual(sa.closing_ids("Fixes [ENG-1](https://linear.app/ws/issue/ENG-2/x)", "ENG"), {"ENG-1"})

    def test_every_closing_word_closes(self):
        for word in sa.CLOSING_WORDS:
            for text in (f"{word} ENG-9", f"{word.upper()}: ENG-9", f"Done.\n{word.capitalize()} ENG-9"):
                self.assertEqual(sa.closing_ids(text, "ENG"), {"ENG-9"}, text)

    def test_multi_word_entry_tolerates_extra_space(self):
        self.assertEqual(sa.closing_ids("Linear   issue ENG-3", "ENG"), {"ENG-3"})

    def test_non_closing_words(self):
        for text in ("Part of ENG-1", "Related to ENG-2", "Contributes to ENG-3", "ENG-4 only"):
            self.assertEqual(sa.closing_ids(text, "ENG"), set(), text)
        for word in NON_CLOSING_WORDS:
            self.assertEqual(sa.closing_ids(f"{word} ENG-1", "ENG"), set(), word)

    def test_a_list_ends_at_a_non_closing_word(self):
        self.assertEqual(sa.closing_ids("Fixes ENG-1 and part of ENG-2", "ENG"), {"ENG-1"})
        self.assertEqual(sa.closing_ids("Part of ENG-1, fixes ENG-2", "ENG"), {"ENG-2"})
        self.assertEqual(sa.closing_ids("Fixes ENG-1. ENG-2 is next", "ENG"), {"ENG-1"})

    def test_closing_word_must_be_a_whole_word(self):
        self.assertEqual(sa.closing_ids("Prefixes ENG-1", "ENG"), set())
        self.assertEqual(sa.closing_ids("Fixesd ENG-1", "ENG"), set())

    def test_whole_segment_and_team_only(self):
        self.assertEqual(sa.closing_ids("Fixes ENGX-1, PREENG-2", "ENG"), set())
        self.assertEqual(sa.closing_ids("Fixes ENG-1, OPS-2", "ENG"), {"ENG-1"})
        self.assertEqual(sa.closing_ids("Fixes ENG-12", "ENG"), {"ENG-12"})

    def test_team_key_is_matched_literally(self):
        self.assertEqual(sa.closing_ids("Fixes AB-1", "A.B"), set())
        self.assertEqual(sa.closing_ids("Fixes A.B-1", "A.B"), {"A.B-1"})

    def test_empty_text(self):
        self.assertEqual(sa.closing_ids("", "ENG"), set())


class BranchIdsTests(unittest.TestCase):
    def test_whole_segment_and_team_only(self):
        self.assertEqual(sa.branch_ids("btw/eng-142-retry-policy", "ENG"), {"ENG-142"})
        self.assertEqual(sa.branch_ids("eng-1420-x", "ENG"), {"ENG-1420"})
        self.assertEqual(sa.branch_ids("feature/engx-1", "ENG"), set())
        self.assertEqual(sa.branch_ids("feature/preeng-1", "ENG"), set())
        self.assertEqual(sa.branch_ids("ops-9-x", "ENG"), set())

    def test_several_ids_and_plain_branches(self):
        self.assertEqual(sa.branch_ids("eng-1-and-eng-2", "ENG"), {"ENG-1", "ENG-2"})
        self.assertEqual(sa.branch_ids("main", "ENG"), set())


class MentionedIdsTests(unittest.TestCase):
    def test_every_identifier_whatever_word_precedes_it(self):
        found = sa.mentioned_ids(
            pr(title="ENG-1 tweak", body="Part of ENG-2. Related to eng-3, fixes ENG-4. OPS-5.",
               head="btw/eng-6-x"),
            "ENG")
        self.assertEqual(found, {"ENG-1", "ENG-2", "ENG-3", "ENG-4", "ENG-6"})

    def test_team_only_and_whole_segment(self):
        self.assertEqual(sa.mentioned_ids(pr(body="ENGX-1 and PREENG-2 and OPS-3"), "ENG"), set())

    def test_not_suppressed_by_skip(self):
        self.assertEqual(sa.mentioned_ids(pr(body="skip ENG-7", head="ENG-7-x"), "ENG"), {"ENG-7"})


class EvidenceIdsTests(unittest.TestCase):
    def test_closing_ids_from_title_body_and_branch(self):
        found = sa.evidence_ids(pr(title="Fixes ENG-1", body="Closes ENG-2\n\nPart of ENG-3",
                                   head="btw/eng-4-x"), "ENG")
        self.assertEqual(found, {"ENG-1", "ENG-2", "ENG-4"})

    def test_a_contributing_pr_is_not_evidence(self):
        self.assertEqual(sa.evidence_ids(pr(body="Part of ENG-3. Related to ENG-4."), "ENG"), set())

    def test_skip_and_revert(self):
        self.assertEqual(sa.evidence_ids(pr(body="skip ENG-7", head="ENG-7-x"), "ENG"), set())
        self.assertTrue(sa.is_revert(pr(head="revert-88-btw/eng-1-x")))
        self.assertTrue(sa.is_revert(pr(title='Revert "Fix login"')))
        self.assertEqual(sa.evidence_ids(pr(title='Revert "x"', body="Fixes ENG-1"), "ENG"), set())

    def test_revert_by_branch_alone_is_not_evidence(self):
        self.assertEqual(sa.evidence_ids(pr(body="Fixes ENG-1", head="revert-88-btw/eng-1-x"), "ENG"), set())

    def test_non_reverts(self):
        self.assertFalse(sa.is_revert(pr(title="Fix login", head="btw/eng-1-revert-thing")))
        self.assertFalse(sa.is_revert(pr(title="Revert the retry policy change", head="revert-the-thing")))

    def test_skip_and_ignore_suppress_only_their_identifier(self):
        for word in ("skip", "Skip", "ignore", "IGNORE:"):
            found = sa.evidence_ids(pr(body=f"Fixes ENG-1, ENG-2\n{word} ENG-2"), "ENG")
            self.assertEqual(found, {"ENG-1"}, word)

    def test_skip_in_the_title_and_for_a_list_suppresses(self):
        self.assertEqual(sa.evidence_ids(pr(title="Ignore ENG-5", head="eng-5-x"), "ENG"), set())
        self.assertEqual(sa.evidence_ids(pr(body="Fixes ENG-1, ENG-2. skip ENG-1, ENG-2"), "ENG"), set())

    def test_skip_must_be_a_whole_word_before_the_identifier(self):
        self.assertEqual(sa.evidence_ids(pr(body="Skipped. Fixes ENG-1"), "ENG"), {"ENG-1"})
        self.assertEqual(sa.evidence_ids(pr(body="skip the tests. Fixes ENG-1"), "ENG"), {"ENG-1"})

    def test_skip_takes_a_bare_linear_url(self):
        body = "Fixes ENG-1, ENG-2. Skip https://linear.app/ws/issue/ENG-2/slug"
        self.assertEqual(sa.evidence_ids(pr(body=body), "ENG"), {"ENG-1"})

    def test_skip_still_reaches_across_a_line_break(self):
        # Suppressing more is the safe direction, so skip keeps its reach over line breaks.
        self.assertEqual(sa.evidence_ids(pr(body="skip\n\nENG-7", head="eng-7-x"), "ENG"), set())

    def test_a_skip_for_another_team_changes_nothing(self):
        self.assertEqual(sa.evidence_ids(pr(body="skip OPS-1. Fixes ENG-1"), "ENG"), {"ENG-1"})


class UntrustedTextTests(unittest.TestCase):
    """PR descriptions are untrusted: a long run of whitespace must not make matching slow."""

    SPACES = " " * 50_000

    def test_whitespace_after_a_word_or_list_item_is_linear_time(self):
        for lead in ("Fixes", "Fixes:", "Fixes ENG-1", "Fixes ENG-1,", "Fixes ENG-1 and", "skip", "ignore:",
                     "Linear", "Fixes [ENG-1](https://x)", "Fixes https://linear.app/ws/issue/ENG-1/x"):
            for tail in ("x", "", "\n"):
                body = lead + self.SPACES + tail
                with self.subTest(lead=lead, tail=tail):
                    started = time.perf_counter()
                    sa.evidence_ids(pr(title=body, body=body), "ENG")
                    self.assertLess(time.perf_counter() - started, 1.0)

    def test_a_long_punctuation_tail_on_a_url_is_linear_time(self):
        for tail in ("." * 50_000, ".;" * 25_000, "a." * 25_000):
            body = "Fixes https://linear.app/ws/issue/ENG-1/" + tail + " and ENG-2"
            with self.subTest(tail=tail[:4]):
                started = time.perf_counter()
                sa.evidence_ids(pr(title=body, body=body), "ENG")
                self.assertLess(time.perf_counter() - started, 1.0)


class ClosingWordListTests(unittest.TestCase):
    def test_closing_word_list_pinned(self):
        for word in ("fixes", "closes", "resolves", "completes", "implements"):
            self.assertIn(word, sa.CLOSING_WORDS)
        self.assertIn("linear issue", sa.CLOSING_WORDS)

    def test_contributing_words_are_not_closing_words(self):
        for word in NON_CLOSING_WORDS:
            self.assertNotIn(word, sa.CLOSING_WORDS)

    def test_closing_words_are_lowercase_and_unique(self):
        self.assertEqual(list(sa.CLOSING_WORDS), [w.lower() for w in sa.CLOSING_WORDS])
        self.assertEqual(len(set(sa.CLOSING_WORDS)), len(sa.CLOSING_WORDS))


class PRTests(unittest.TestCase):
    def test_pr_is_frozen_and_fields_keep_their_order(self):
        self.assertEqual(
            [f.name for f in dataclasses.fields(sa.PR)],
            ["number", "title", "body", "head_ref", "base_ref", "state", "created_at", "merged_at",
             "merge_commit_sha", "head_sha"])
        with self.assertRaises(dataclasses.FrozenInstanceError):
            pr().number = 2


if __name__ == "__main__":
    unittest.main()
