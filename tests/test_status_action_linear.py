"""The Linear client of the status Action (templates/status_action.py).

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


ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "templates"))

import status_action as sa  # noqa: E402

SECRET = "s3cr3t-value-xyz"
TOKEN = "tok-abc-123"
URL = "https://api.linear.app/graphql"
TOKEN_URL = "https://api.linear.app/oauth/token"
REVOKE_URL = "https://api.linear.app/oauth/revoke"


class Response:
    def __init__(self, body):
        self.body = body if isinstance(body, bytes) else json.dumps(body).encode()

    def read(self):
        return self.body

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def http_error(code, body=b"{}", url=URL):
    return urllib.error.HTTPError(url, code, "status", {}, io.BytesIO(body))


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
        return Response(reply)

    def body(self, index):
        data = self.requests[index][0].data
        return json.loads(data) if data and data.startswith(b"{") else urllib.parse.parse_qs(data.decode())


def token_reply(token=TOKEN):
    return {"access_token": token, "token_type": "Bearer", "expires_in": 2592000}


def data(payload):
    return {"data": payload}


def page(nodes, end=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": end is not None, "endCursor": end}}


def issue_node(identifier="ENG-1", **overrides):
    node = {"id": "id-" + identifier, "identifier": identifier, "description": "text", "team": {"id": "team-1"},
            "state": {"id": "s1", "name": "In Progress", "type": "started"},
            "labels": page([{"name": "scope:release"}]), "children": page([{"identifier": "ENG-2"}]),
            "inverseRelations": page([{"type": "blocks", "issue": {"identifier": "ENG-9"}},
                                      {"type": "related", "issue": {"identifier": "ENG-8"}}])}
    node.update(overrides)
    return node


def client(*replies):
    opener = Opener(token_reply(), *replies)
    return sa.LinearClient("client-id", SECRET, opener), opener


class TokenTests(unittest.TestCase):
    def test_token_uses_client_credentials_and_fixed_scopes(self):
        linear, opener = client(data({"team": {"id": "t"}}))
        linear.can_read_team("t")
        request, timeout = opener.requests[0]
        self.assertEqual(request.full_url, TOKEN_URL)
        self.assertEqual(request.get_method(), "POST")
        self.assertIsNotNone(timeout)
        form = opener.body(0)
        self.assertEqual(form["grant_type"], ["client_credentials"])
        self.assertEqual(form["scope"], ["read,issues:create"])
        self.assertEqual(sa.LinearClient.SCOPES, "read,issues:create")
        graphql_request = opener.requests[1][0]
        self.assertEqual(graphql_request.full_url, URL)
        self.assertEqual(graphql_request.get_header("Authorization"), f"Bearer {TOKEN}")

    def test_one_token_per_client(self):
        linear, opener = client(data({"team": {"id": "t"}}), data({"team": {"id": "t"}}))
        linear.can_read_team("t")
        linear.can_read_team("t")
        self.assertEqual(sum(r[0].full_url == TOKEN_URL for r in opener.requests), 1)

    def test_401_requests_one_new_token(self):
        opener = Opener(token_reply("old"), http_error(401), token_reply("new"), data({"team": {"id": "t"}}))
        linear = sa.LinearClient("client-id", SECRET, opener)
        self.assertTrue(linear.can_read_team("t"))
        self.assertEqual(opener.requests[3][0].get_header("Authorization"), "Bearer new")

    def test_second_401_raises_auth_error(self):
        opener = Opener(token_reply("old"), http_error(401), token_reply("new"), http_error(401))
        linear = sa.LinearClient("client-id", SECRET, opener)
        with self.assertRaises(sa.LinearAuthError):
            linear.can_read_team("t")

    def test_failed_token_request_raises_auth_error(self):
        for failure in (http_error(400, url=TOKEN_URL), http_error(401, url=TOKEN_URL),
                        urllib.error.URLError("down"), {"error": "x"}):
            linear = sa.LinearClient("client-id", SECRET, Opener(failure))
            with self.assertRaises(sa.LinearAuthError):
                linear.can_read_team("t")


class FailureTests(unittest.TestCase):
    def test_network_error_raises_unavailable(self):
        for failure in (urllib.error.URLError("down"), TimeoutError("slow"), OSError("reset")):
            linear, _ = client(failure)
            with self.assertRaises(sa.LinearUnavailable):
                linear.graphql("query { viewer { id } }", {})

    def test_http_5xx_and_rate_limit_raise_unavailable(self):
        limited = json.dumps({"errors": [{"message": "slow down", "extensions": {"code": "RATELIMITED"}}]}).encode()
        for failure in (http_error(503), http_error(502), http_error(429), http_error(400, limited)):
            linear, _ = client(failure)
            with self.assertRaises(sa.LinearUnavailable):
                linear.issue("ENG-1")

    def test_other_graphql_error_raises_unavailable(self):
        linear, _ = client({"errors": [{"message": "boom"}], "data": None})
        with self.assertRaises(sa.LinearUnavailable):
            linear.team_states("t")

    def test_invalid_json_raises_unavailable(self):
        linear, _ = client(b"<html>")
        with self.assertRaises(sa.LinearUnavailable):
            linear.team_states("t")

    def test_reply_missing_an_expected_key_raises_unavailable(self):
        def without(key, node=None):
            return {k: v for k, v in (node or issue_node()).items() if k != key}

        cases = {
            "team without states": ("team_states", ("t",), data({"team": {"id": "t"}})),
            "connection without pageInfo": ("team_states", ("t",), data({"team": {"states": {"nodes": []}}})),
            "connection without nodes": ("issues_in_states", ("t", ["s1"]),
                                         data({"issues": {"pageInfo": {"hasNextPage": False}}})),
            "issue without team": ("issue", ("ENG-1",), data({"issue": without("team")})),
            "issue without state": ("issue", ("ENG-1",), data({"issue": without("state")})),
            "label without name": ("issue", ("ENG-1",), data({"issue": issue_node(labels=page([{}]))})),
            "null nested connection": ("project_issues", ("p",),
                                       data({"project": {"issues": page([issue_node(children=None)])}})),
            "history state without name": ("history", ("id-1",), data({"issue": {"history": page([
                {"createdAt": "2026-11-01T10:00:00Z", "fromState": None,
                 "toState": {"id": "s", "type": "started"}}])}})),
            "read-back without state": ("set_state", ("id-1", "s2"), data({"issueUpdate": {"success": True}}),
                                        data({"issue": {}})),
        }
        for name, (method, args, *replies) in cases.items():
            with self.subTest(name):
                linear, _ = client(*replies)
                with self.assertRaises(sa.LinearUnavailable):
                    getattr(linear, method)(*args)

    def test_errors_never_contain_secret_or_token(self):
        leaky = {"errors": [{"message": f"bad {SECRET} and {TOKEN}"}]}
        for failure in (leaky, urllib.error.URLError(f"{SECRET} {TOKEN}"), http_error(500, f"{SECRET}".encode())):
            linear, _ = client(failure)
            with self.assertRaises(sa.LinearUnavailable) as caught:
                linear.graphql("query { viewer { id } }", {})
            text = str(caught.exception) + repr(caught.exception)
            self.assertNotIn(SECRET, text)
            self.assertNotIn(TOKEN, text)
        auth = sa.LinearClient("client-id", SECRET, Opener(urllib.error.URLError(SECRET)))
        with self.assertRaises(sa.LinearAuthError) as caught:
            auth.can_read_team("t")
        self.assertNotIn(SECRET, str(caught.exception) + repr(caught.exception))
        linear, _ = client()
        linear.graphql  # token not requested yet
        self.assertNotIn(SECRET, repr(linear))


class ReadTests(unittest.TestCase):
    def test_can_read_team(self):
        linear, _ = client(data({"team": {"id": "t"}}))
        self.assertTrue(linear.can_read_team("t"))
        for reply in (data({"team": None}),
                      {"errors": [{"message": "Entity not found: Team", "extensions": {"type": "invalid input"}}]},
                      {"errors": [{"message": "Forbidden", "extensions": {"code": "FORBIDDEN"}}]}):
            linear, _ = client(reply)
            self.assertFalse(linear.can_read_team("t"))

    def test_team_states_paginates(self):
        s = lambda n: {"id": n, "name": n, "type": "started"}
        linear, opener = client(data({"team": {"states": page([s("a")], "c1")}}),
                                data({"team": {"states": page([s("b")])}}))
        self.assertEqual(linear.team_states("t"), [sa.State("a", "a", "started"), sa.State("b", "b", "started")])
        self.assertEqual(opener.body(2)["variables"]["after"], "c1")

    def test_issue_maps_fields(self):
        linear, opener = client(data({"issue": issue_node()}))
        issue = linear.issue("ENG-1")
        self.assertEqual(issue, sa.Issue("id-ENG-1", "ENG-1", "team-1", sa.State("s1", "In Progress", "started"),
                                         frozenset({"scope:release"}), "text", ("ENG-2",), ("ENG-9",)))
        self.assertEqual(opener.body(1)["variables"], {"id": "ENG-1"})

    def test_issue_missing_is_none(self):
        linear, _ = client(data({"issue": None}))
        self.assertIsNone(linear.issue("ENG-1"))
        linear, _ = client({"errors": [{"message": "Entity not found: Issue - Could not find referenced Issue."}]})
        self.assertIsNone(linear.issue("ENG-1"))

    def test_null_description_is_empty(self):
        linear, _ = client(data({"issue": issue_node(description=None)}))
        self.assertEqual(linear.issue("ENG-1").description, "")

    def test_nested_connections_finish_with_per_issue_queries(self):
        node = issue_node(labels=page([{"name": "a"}], "l1"), children=page([{"identifier": "ENG-2"}], "c1"),
                          inverseRelations=page([{"type": "blocks", "issue": {"identifier": "ENG-9"}}], "r1"))
        linear, opener = client(
            data({"issue": node}),
            data({"issue": {"labels": page([{"name": "b"}], "l2")}}),
            data({"issue": {"labels": page([{"name": "c"}])}}),
            data({"issue": {"children": page([{"identifier": "ENG-3"}])}}),
            data({"issue": {"inverseRelations": page([{"type": "blocks", "issue": {"identifier": "ENG-7"}}])}}))
        issue = linear.issue("ENG-1")
        self.assertEqual(issue.labels, frozenset({"a", "b", "c"}))
        self.assertEqual(issue.children, ("ENG-2", "ENG-3"))
        self.assertEqual(issue.blockers, ("ENG-9", "ENG-7"))
        self.assertEqual(opener.body(2)["variables"], {"id": "id-ENG-1", "after": "l1"})
        self.assertEqual(opener.body(3)["variables"], {"id": "id-ENG-1", "after": "l2"})

    def test_issues_in_states_paginates_and_filters(self):
        linear, opener = client(
            data({"issues": page([issue_node("ENG-1")], "p1")}), data({"issues": page([issue_node("ENG-2")])}))
        issues = linear.issues_in_states("team-1", ["s1", "s2"])
        self.assertEqual([i.identifier for i in issues], ["ENG-1", "ENG-2"])
        variables = opener.body(1)["variables"]
        self.assertEqual((variables["team"], variables["states"]), ("team-1", ["s1", "s2"]))
        self.assertEqual(opener.body(2)["variables"]["after"], "p1")

    def test_issues_in_no_states_asks_nothing(self):
        linear, opener = client()
        self.assertEqual(linear.issues_in_states("team-1", []), [])
        self.assertEqual(opener.requests, [])

    def test_issues_with_attachment_uses_attachments_for_url(self):
        reply = data({"attachmentsForURL": page([{"issue": issue_node("ENG-1")}, {"issue": issue_node("ENG-1")},
                                                 {"issue": issue_node("ENG-2")}])})
        linear, opener = client(reply)
        issues = linear.issues_with_attachment("https://github.com/o/r/pull/1")
        self.assertIn("attachmentsForURL", opener.body(1)["query"])
        self.assertEqual(opener.body(1)["variables"]["url"], "https://github.com/o/r/pull/1")
        self.assertEqual([i.identifier for i in issues], ["ENG-1", "ENG-2"])

    def test_project_issues_paginates(self):
        linear, _ = client(data({"project": {"issues": page([issue_node("ENG-1")], "p")}}),
                           data({"project": {"issues": page([issue_node("ENG-2")])}}))
        self.assertEqual([i.identifier for i in linear.project_issues("proj")], ["ENG-1", "ENG-2"])

    def test_project_issues_tells_a_missing_project_from_an_outage(self):
        for reply in (data({"project": None}), {"errors": [{"message": "Entity not found: Project"}]},
                      data({"project": {"trashed": True, "issues": page([issue_node("ENG-1")])}})):
            linear, _ = client(reply)
            with self.assertRaises(sa.ProjectNotFound):
                linear.project_issues("gone")
        linear, _ = client({"errors": [{"message": "Internal server error"}]})
        with self.assertRaises(sa.LinearUnavailable) as caught:
            linear.project_issues("proj")
        self.assertNotIsInstance(caught.exception, sa.ProjectNotFound)

    def test_project_issues_lists_a_project_that_is_not_trashed(self):
        linear, opener = client(data({"project": {"trashed": False, "issues": page([issue_node("ENG-1")])}}))
        self.assertEqual([i.identifier for i in linear.project_issues("proj")], ["ENG-1"])
        self.assertIn("project(id: $id) { trashed issues(", opener.body(1)["query"])

    def test_a_project_trashed_between_pages_is_not_found(self):
        linear, _ = client(data({"project": {"trashed": False, "issues": page([issue_node("ENG-1")], "p")}}),
                           data({"project": {"trashed": True, "issues": page([issue_node("ENG-2")])}}))
        with self.assertRaises(sa.ProjectNotFound):
            linear.project_issues("proj")

    def test_project_not_found_is_still_a_linear_failure(self):
        self.assertTrue(issubclass(sa.ProjectNotFound, sa.LinearUnavailable))

    def test_spec_parents_filters_by_team_id_open_state_and_permalink_prefix(self):
        linear, opener = client(data({"issues": page([issue_node("ENG-1")], "p1")}),
                                data({"issues": page([issue_node("ENG-2")])}))
        self.assertEqual([i.identifier for i in linear.spec_parents("team-1", "Org/A")], ["ENG-1", "ENG-2"])
        body = opener.body(1)
        for fragment in ("containsIgnoreCase", "nin", "team"):
            self.assertIn(fragment, body["query"])
        self.assertEqual(body["variables"]["team"], "team-1")
        self.assertEqual(body["variables"]["needle"], "Spec: https://github.com/Org/A/blob/")
        self.assertEqual(opener.body(2)["variables"]["after"], "p1")

    def test_history_maps_states_and_time(self):
        a = {"id": "a", "name": "Todo", "type": "unstarted"}
        b = {"id": "b", "name": "In Progress", "type": "started"}
        nodes = [{"createdAt": "2026-10-21T10:00:00.000Z", "fromState": b, "toState": a},
                 {"createdAt": "2026-10-20T10:00:00.000Z", "fromState": None, "toState": b},
                 {"createdAt": "2026-10-20T09:00:00.000Z", "fromState": None, "toState": None}]
        linear, _ = client(data({"issue": {"history": page(nodes)}}))
        changes = linear.history("id-1")
        self.assertEqual(changes, [
            sa.Change(datetime(2026, 10, 20, 10, tzinfo=timezone.utc), None, sa.State("b", "In Progress", "started")),
            sa.Change(datetime(2026, 10, 21, 10, tzinfo=timezone.utc), sa.State("b", "In Progress", "started"),
                      sa.State("a", "Todo", "unstarted"))])

    def test_a_merged_history_entry_is_dated_by_its_last_change(self):
        a = {"id": "a", "name": "In Progress", "type": "started"}
        b = {"id": "b", "name": "In Main", "type": "started"}
        nodes = [{"createdAt": "2026-11-17T04:47:27.555Z", "updatedAt": "2026-11-17T04:48:55.445Z",
                  "fromState": a, "toState": b},
                 {"createdAt": "2026-11-18T10:00:00.000Z", "updatedAt": "2026-11-18T10:00:00.000Z",
                  "fromState": b, "toState": a}]
        linear, _ = client(data({"issue": {"history": page(nodes)}}))
        merged, single = linear.history("id-1")
        self.assertEqual(merged.at, datetime(2026, 11, 17, 4, 48, 55, 445000, tzinfo=timezone.utc))
        self.assertEqual(merged.first_at, datetime(2026, 11, 17, 4, 47, 27, 555000, tzinfo=timezone.utc))
        self.assertEqual((single.at, single.first_at), (datetime(2026, 11, 18, 10, tzinfo=timezone.utc), None))
        linear, _ = client(data({"issue": {"history": page([dict(nodes[0], updatedAt="soon")])}}))
        with self.assertRaises(sa.LinearUnavailable):
            linear.history("id-1")

    def test_attachments_paginate(self):
        one = {"url": "u1", "title": "t", "subtitle": "s", "metadata": {"a": 1}}
        two = {"url": "u2", "title": None, "subtitle": None, "metadata": {}}
        linear, _ = client(data({"issue": {"attachments": page([one], "c")}}),
                           data({"issue": {"attachments": page([two])}}))
        self.assertEqual(linear.attachments("id-1"), [one, two])

    def test_blocker_entry_with_no_issue_is_dropped(self):
        node = issue_node(inverseRelations=page([{"type": "blocks", "issue": None}, {"type": "blocks"},
                                                 {"type": "blocks", "issue": {"identifier": "ENG-9"}}]))
        linear, _ = client(data({"issue": node}))
        self.assertEqual(linear.issue("ENG-1").blockers, ("ENG-9",))

    def test_refused_issue_read_is_a_failure_not_a_missing_issue(self):
        linear, _ = client({"errors": [{"message": "Forbidden", "extensions": {"code": "FORBIDDEN"}}]})
        with self.assertRaises(sa.LinearUnavailable):
            linear.issue("APP-5")


class WriteTests(unittest.TestCase):
    def test_set_state_reads_back(self):
        linear, opener = client(
            data({"issueUpdate": {"success": True}}),
            data({"issue": {"state": {"id": "s2", "name": "In Review", "type": "started"}}}))
        self.assertEqual(linear.set_state("id-1", "s2"), sa.State("s2", "In Review", "started"))
        write = opener.body(1)
        self.assertIn("issueUpdate", write["query"])
        self.assertEqual(write["variables"], {"id": "id-1", "state": "s2"})
        self.assertNotIn("issueUpdate", opener.body(2)["query"])

    def test_set_state_unsuccessful_raises(self):
        linear, _ = client(data({"issueUpdate": {"success": False}}))
        with self.assertRaises(sa.LinearUnavailable):
            linear.set_state("id-1", "s2")

    def test_set_description_returns_read_back(self):
        linear, opener = client(data({"issueUpdate": {"success": True}}),
                                data({"issue": {"description": "stored text"}}))
        self.assertEqual(linear.set_description("id-1", "sent text"), "stored text")
        self.assertEqual(opener.body(1)["variables"], {"id": "id-1", "description": "sent text"})

    def test_upsert_attachment_uses_attachment_create(self):
        linear, opener = client(data({"attachmentCreate": {"success": True}}))
        payload = {"url": "u", "title": "t", "subtitle": "s", "metadata": {"schema": 1}}
        self.assertIsNone(linear.upsert_attachment("id-1", payload))
        body = opener.body(1)
        self.assertIn("attachmentCreate", body["query"])
        self.assertEqual(body["variables"], {"input": {"issueId": "id-1", **payload}})


class RevokeTests(unittest.TestCase):
    def test_revoke_posts_token(self):
        linear, opener = client(data({"team": {"id": "t"}}), {})
        linear.can_read_team("t")
        self.assertTrue(linear.revoke())
        request = opener.requests[2][0]
        self.assertEqual(request.full_url, REVOKE_URL)
        self.assertEqual(opener.body(2)["token"], [TOKEN])

    def test_revoke_accepts_an_empty_reply(self):
        linear, _ = client(data({"team": {"id": "t"}}), b"")
        linear.can_read_team("t")
        self.assertTrue(linear.revoke())

    def test_revoke_failure_is_not_fatal(self):
        for failure in (http_error(400, url=REVOKE_URL), urllib.error.URLError("down"), TimeoutError()):
            linear, _ = client(data({"team": {"id": "t"}}), failure)
            linear.can_read_team("t")
            self.assertFalse(linear.revoke())

    def test_revoke_without_token_does_nothing(self):
        opener = Opener()
        self.assertFalse(sa.LinearClient("client-id", SECRET, opener).revoke())
        self.assertEqual(opener.requests, [])


if __name__ == "__main__":
    unittest.main()
