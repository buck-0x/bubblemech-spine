"""The GitHub client of the status Action (templates/status_action.py).

A fake opener records every request and returns canned JSON; nothing touches the network.
"""

import io
import json
import pathlib
import sys
import unittest
import urllib.error
import urllib.parse
from datetime import datetime, timezone
from email.message import Message


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

TOKEN = "ghs_tok-abc-123"
REPO = "acme/widgets"
API = "https://api.github.com"


def headers(**fields):
    message = Message()
    for name, value in fields.items():
        message[name.replace("_", "-")] = value
    return message


class Response:
    def __init__(self, body, link=None):
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.headers = headers(Link=link) if link else headers()

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code, **fields):
    return urllib.error.HTTPError(f"{API}/x", code, "status", headers(**fields), io.BytesIO(b"{}"))


def next_link(url):
    return f'<{url}>; rel="next", <{API}/last>; rel="last"'


class Opener:
    """Replies in order; a reply that is an Exception is raised."""

    def __init__(self, *replies):
        self.replies = list(replies)
        self.requests = []

    def __call__(self, request, timeout=None):
        self.requests.append((request, timeout))
        if not self.replies:
            raise AssertionError(f"unexpected request to {request.full_url}")
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply if isinstance(reply, Response) else Response(reply)

    def urls(self):
        return [request.full_url for request, _ in self.requests]


def client(*replies):
    opener = Opener(*replies)
    return sa.GitHubClient(REPO, TOKEN, opener=opener), opener


def pr_json(number, *, merged_at=None, updated_at="2026-10-30T12:00:00Z", state="closed", title="T", body="B"):
    return {
        "number": number, "title": title, "body": body, "state": state,
        "created_at": "2026-10-01T08:30:00Z", "updated_at": updated_at, "merged_at": merged_at,
        "merge_commit_sha": f"m{number}",
        "head": {"sha": f"h{number}", "ref": f"feature/{number}"},
        "base": {"ref": "main"},
    }


def utc(*args):
    return datetime(*args, tzinfo=timezone.utc)


class MergedPRs(unittest.TestCase):
    def test_merged_prs_paginates_until_since(self):
        page2 = f"{API}/repos/{REPO}/pulls?page=2"
        page3 = f"{API}/repos/{REPO}/pulls?page=3"
        github, opener = client(
            Response([pr_json(1, merged_at="2026-10-30T11:00:00Z", updated_at="2026-10-30T11:00:00Z"),
                      pr_json(2, updated_at="2026-10-29T11:00:00Z")], link=next_link(page2)),
            Response([pr_json(3, merged_at="2026-10-20T11:00:00Z", updated_at="2026-10-28T11:00:00Z")],
                     link=next_link(page3)),
            Response([pr_json(4, merged_at="2026-10-10T11:00:00Z", updated_at="2026-10-09T11:00:00Z"),
                      pr_json(5, merged_at="2026-10-01T11:00:00Z", updated_at="2026-10-01T11:00:00Z")]),
        )
        prs = github.merged_prs(utc(2026, 10, 15))
        # PR 2 is closed unmerged: dropped. PR 3 merged before `since` but updated after it: kept.
        # PR 4 is older than since: the sweep stops there and never looks at PR 5.
        self.assertEqual([p.number for p in prs], [1, 3])
        self.assertTrue(all(p.state == "merged" for p in prs))
        self.assertEqual(opener.urls()[1:], [page2, page3])
        first = urllib.parse.urlparse(opener.urls()[0])
        self.assertEqual(first.path, f"/repos/{REPO}/pulls")
        self.assertEqual(urllib.parse.parse_qs(first.query),
                         {"state": ["closed"], "sort": ["updated"], "direction": ["desc"], "per_page": ["100"]})

    def test_merged_prs_stops_requesting_after_since(self):
        github, opener = client(
            Response([pr_json(1, merged_at="2026-10-01T00:00:00Z", updated_at="2026-10-01T00:00:00Z")],
                     link=next_link(f"{API}/repos/{REPO}/pulls?page=2")))
        self.assertEqual(github.merged_prs(utc(2026, 10, 15)), [])
        self.assertEqual(len(opener.requests), 1)


class OpenPRs(unittest.TestCase):
    def test_open_prs_paginates_fully(self):
        page2 = f"{API}/repos/{REPO}/pulls?page=2"
        github, opener = client(
            Response([pr_json(1, state="open")], link=next_link(page2)),
            Response([pr_json(2, state="open")]),
        )
        prs = github.open_prs()
        self.assertEqual([(p.number, p.state) for p in prs], [(1, "open"), (2, "open")])
        query = urllib.parse.parse_qs(urllib.parse.urlparse(opener.urls()[0]).query)
        self.assertEqual(query, {"state": ["open"], "per_page": ["100"]})
        self.assertEqual(opener.urls()[1], page2)


class PullRequest(unittest.TestCase):
    def test_pr_maps_fields(self):
        github, opener = client(pr_json(7, merged_at="2026-10-30T11:00:00Z"))
        pr = github.pr(7)
        self.assertEqual(opener.urls(), [f"{API}/repos/{REPO}/pulls/7"])
        self.assertEqual(pr, sa.PR(
            number=7, title="T", body="B", head_ref="feature/7", base_ref="main", state="merged",
            created_at=utc(2026, 10, 1, 8, 30), merged_at=utc(2026, 10, 30, 11),
            merge_commit_sha="m7", head_sha="h7"))

    def test_state_open_closed_merged(self):
        github, _ = client(pr_json(1, state="open"), pr_json(2, state="closed"),
                           pr_json(3, merged_at="2026-10-30T11:00:00Z"))
        self.assertEqual([github.pr(n).state for n in (1, 2, 3)], ["open", "closed", "merged"])

    def test_null_title_and_body_become_empty(self):
        github, _ = client(pr_json(1, title=None, body=None))
        pr = github.pr(1)
        self.assertEqual((pr.title, pr.body), ("", ""))

    def test_timestamps_are_timezone_aware_utc(self):
        github, _ = client(pr_json(1, merged_at="2026-10-30T11:00:00Z"))
        pr = github.pr(1)
        self.assertEqual(pr.created_at.utcoffset().total_seconds(), 0)
        self.assertEqual(pr.merged_at.utcoffset().total_seconds(), 0)

    def test_unmerged_pr_has_no_merged_at(self):
        github, _ = client(pr_json(1))
        self.assertIsNone(github.pr(1).merged_at)

    def test_malformed_pr_is_unavailable(self):
        github, _ = client({"number": 1})
        with self.assertRaises(sa.GitHubUnavailable):
            github.pr(1)


class DefaultBranch(unittest.TestCase):
    def test_default_branch_reads_repository(self):
        github, opener = client({"default_branch": "trunk", "name": "widgets"})
        self.assertEqual(github.default_branch(), "trunk")
        self.assertEqual(opener.urls(), [f"{API}/repos/{REPO}"])

    def test_missing_default_branch_is_unavailable(self):
        github, _ = client({"name": "widgets"})
        with self.assertRaises(sa.GitHubUnavailable):
            github.default_branch()


class ReleaseSurface(unittest.TestCase):
    def test_release_surface_fields(self):
        github, opener = client(
            [{"tag_name": "v1", "draft": False, "prerelease": False}],
            [{"id": 11, "sha": "abc"}],
            [{"state": "success", "log_url": f"https://github.com/{REPO}/actions/runs/99"}],
            {"id": 99, "name": "Deploy", "head_sha": "abc", "conclusion": "success"},
            {"total_count": 1, "workflow_runs": [{"id": 99, "name": "Deploy", "head_sha": "abc", "conclusion": "success"}]},
        )
        releases = github.releases()
        self.assertEqual({"tag_name", "draft", "prerelease"} - set(releases[0]), set())
        deployments = github.deployments("production")
        self.assertEqual({"id", "sha"} - set(deployments[0]), set())
        statuses = github.deployment_statuses(11)
        self.assertEqual({"state", "log_url"} - set(statuses[0]), set())
        run = github.run(99)
        self.assertEqual({"id", "name", "head_sha", "conclusion"} - set(run), set())
        runs = github.workflow_runs("Deploy", "abc")
        self.assertEqual({"id", "name", "head_sha", "conclusion"} - set(runs[0]), set())
        paths = [urllib.parse.urlparse(u).path for u in opener.urls()]
        self.assertEqual(paths, [f"/repos/{REPO}/releases", f"/repos/{REPO}/deployments",
                                 f"/repos/{REPO}/deployments/11/statuses", f"/repos/{REPO}/actions/runs/99",
                                 f"/repos/{REPO}/actions/runs"])

    def test_workflow_runs_filters_by_name(self):
        github, opener = client({"workflow_runs": [
            {"id": 1, "name": "CI", "head_sha": "abc", "conclusion": "success"},
            {"id": 2, "name": "Deploy", "head_sha": "abc", "conclusion": "failure"},
        ]})
        runs = github.workflow_runs("Deploy", "abc")
        self.assertEqual([r["id"] for r in runs], [2])
        query = urllib.parse.parse_qs(urllib.parse.urlparse(opener.urls()[0]).query)
        self.assertEqual(query["head_sha"], ["abc"])
        self.assertEqual(query["per_page"], ["100"])

    def test_workflow_runs_paginate(self):
        page2 = f"{API}/repos/{REPO}/actions/runs?page=2"
        github, _ = client(
            Response({"workflow_runs": [{"id": 1, "name": "CI"}]}, link=next_link(page2)),
            Response({"workflow_runs": [{"id": 2, "name": "Deploy"}]}),
        )
        self.assertEqual([r["id"] for r in github.workflow_runs("Deploy", "abc")], [2])

    def test_lists_paginate_fully(self):
        for call, first_url in (
            (lambda g: g.releases(), f"{API}/repos/{REPO}/releases"),
            (lambda g: g.deployments("production"), f"{API}/repos/{REPO}/deployments"),
            (lambda g: g.deployment_statuses(5), f"{API}/repos/{REPO}/deployments/5/statuses"),
        ):
            with self.subTest(first_url=first_url):
                page2 = f"{first_url}?page=2"
                github, opener = client(Response([{"id": 1}], link=next_link(page2)), Response([{"id": 2}]))
                self.assertEqual([x["id"] for x in call(github)], [1, 2])
                self.assertEqual(opener.urls()[1], page2)
                self.assertIn("per_page=100", opener.urls()[0])

    def test_environment_is_url_encoded(self):
        github, opener = client([])
        github.deployments("Production EU&x=1")
        url = opener.urls()[0]
        self.assertIn("environment=Production%20EU%26x%3D1", url)
        self.assertNotIn(" ", url)

    def test_missing_run_is_unavailable(self):
        github, _ = client(http_error(404))
        with self.assertRaises(sa.GitHubUnavailable):
            github.run(5)

    def test_wrong_shape_is_unavailable(self):
        github, _ = client({"message": "not a list"}, {"runs": []})
        with self.assertRaises(sa.GitHubUnavailable):
            github.releases()
        with self.assertRaises(sa.GitHubUnavailable):
            github.workflow_runs("Deploy", "abc")


class Transport(unittest.TestCase):
    def test_request_headers_and_timeout(self):
        github, opener = client({"default_branch": "main"})
        github.default_branch()
        request, timeout = opener.requests[0]
        self.assertEqual(request.get_header("Authorization"), f"Bearer {TOKEN}")
        self.assertEqual(request.get_header("Accept"), "application/vnd.github+json")
        self.assertEqual(request.get_header("X-github-api-version"), "2022-11-28")
        self.assertEqual(request.get_method(), "GET")
        self.assertIsNotNone(timeout)

    def test_rate_limit_raises_unavailable(self):
        for error in (http_error(403, X_RateLimit_Remaining="0"), http_error(429)):
            with self.subTest(code=error.code):
                github, _ = client(error)
                with self.assertRaisesRegex(sa.GitHubUnavailable, "rate limit"):
                    github.default_branch()

    def test_every_failure_raises_unavailable(self):
        failures = (http_error(500), http_error(503), http_error(403), http_error(401), http_error(404),
                    TimeoutError("slow"), urllib.error.URLError("down"), ConnectionResetError("reset"),
                    Response(b"not json"))
        for failure in failures:
            with self.subTest(failure=repr(failure)):
                github, _ = client(failure)
                with self.assertRaises(sa.GitHubUnavailable):
                    github.default_branch()

    def test_failure_mid_pagination_raises(self):
        github, _ = client(Response([pr_json(1, state="open")], link=next_link(f"{API}/repos/{REPO}/pulls?page=2")),
                           http_error(502))
        with self.assertRaises(sa.GitHubUnavailable):
            github.open_prs()

    def test_next_link_off_host_is_not_followed(self):
        github, opener = client(Response([pr_json(1, state="open")], link=next_link("https://evil.example/pulls?page=2")))
        with self.assertRaises(sa.GitHubUnavailable):
            github.open_prs()
        self.assertEqual(len(opener.requests), 1)

    def test_token_never_appears_in_errors_or_repr(self):
        github, _ = client(http_error(500), http_error(403, X_RateLimit_Remaining="0"),
                           urllib.error.URLError(f"cannot reach host with {TOKEN}"), Response(f"{TOKEN} oops".encode()))
        for _ in range(4):
            with self.assertRaises(sa.GitHubUnavailable) as caught:
                github.default_branch()
            self.assertNotIn(TOKEN, str(caught.exception))
            self.assertNotIn(TOKEN, repr(caught.exception))
        self.assertNotIn(TOKEN, repr(github))
        self.assertNotIn(TOKEN, str(github))


if __name__ == "__main__":
    unittest.main()
