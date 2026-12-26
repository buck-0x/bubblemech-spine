"""The lease script (templates/agent-lease.sh) against the interface table of
docs/specs/2026-12-11-session-coordination-design.md, "Lease interface".

Every test builds a real repository with two linked worktrees in a temporary directory.
"""

import os
import pathlib
import shutil
import subprocess
import tempfile
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "templates/agent-lease.sh"
BLOB = "f625a90ebe88716e5e4321ff5bd9773906af589f"
A, B, NAME = "ENG-1", "ENG-2", "resource:migrations"
SEAT = ("--ttl", "60", "--max", "600")


class LeaseCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        # resolved, because git reports worktree paths with symlinks followed
        self.tmp = pathlib.Path(tmp.name).resolve()
        self.bin = self.tmp / "bin"
        self.bin.mkdir()
        self.clock = self.tmp / "clock"
        self.now = 1_000_000
        self.tick(0)
        self.stub_date(f"[ \"$1\" = +%s ] && exec cat '{self.clock}'\nexit 1")
        # nothing from the caller's shell but PATH: it must not leak variables into a test
        self.env = {"PATH": f"{self.bin}:{os.environ['PATH']}", "HOME": str(self.tmp)}
        self.repo = self.tmp / "repo"
        self.wt_a = self.tmp / "a"
        self.wt_b = self.tmp / "b"
        self.git(self.tmp, "init", "-q", "-b", "main", str(self.repo))
        self.git(self.repo, "-c", "user.name=Test", "-c", "user.email=test@example.com",
                 "-c", "commit.gpgsign=false", "commit", "-q", "--allow-empty", "-m", "base")
        for tree in (self.wt_a, self.wt_b):
            self.git(self.repo, "worktree", "add", "-q", "--detach", str(tree))
        self.leases = self.repo / ".git/agent-leases"

    def git(self, cwd, *args):
        subprocess.run(["git", *args], cwd=cwd, env=self.env, check=True, capture_output=True)

    def stub_date(self, body):
        stub = self.bin / "date"
        stub.write_text(f"#!/bin/sh\n{body}\n")
        stub.chmod(0o755)

    def tick(self, seconds):
        self.now += seconds
        self.clock.write_text(f"{self.now}\n")

    def run_script(self, args, cwd=None, env=None, command=(str(SCRIPT),)):
        return subprocess.run([*command, *args], cwd=cwd or self.wt_a,
                              env={**self.env, **(env or {})}, capture_output=True, text=True)

    def lease(self, *args, **kwargs):
        """Run the script; return (exit code, the result line's fields, or [] with no line)."""
        done = self.run_script(args, **kwargs)
        lines = done.stdout.splitlines()
        self.assertLessEqual(len(lines), 1, done.stdout)
        fields = lines[0].split("\t") if lines else []
        self.assertIn(len(fields), (0, 5), done.stdout)
        return done.returncode, fields

    def listing(self, *args, **kwargs):
        """Run `list`; return (exit code, a list of nine-field lists)."""
        done = self.run_script([*args, "list"], **kwargs)
        rows = [line.split("\t") for line in done.stdout.splitlines()]
        for row in rows:
            self.assertEqual(len(row), 9, done.stdout)
        return done.returncode, rows

    def check(self, result, exit_code, code):
        self.assertEqual((result[0], result[1][:1]), (exit_code, [code]), result)
        return result[1]

    def take(self, holder, *args, name=NAME, **kwargs):
        return self.lease("take", name, holder, *(args or SEAT), **kwargs)

    def records(self):
        return {path: path.read_bytes() for path in self.leases.rglob("*") if path.is_file()}


class CopyTest(unittest.TestCase):
    def test_the_copy_is_upstreams_bytes_and_is_executable(self):
        done = subprocess.run(["git", "hash-object", str(SCRIPT)], capture_output=True, text=True)
        self.assertEqual(done.stdout.strip(), BLOB)
        self.assertTrue(os.access(SCRIPT, os.X_OK))


class InterfaceTest(LeaseCase):
    def test_take_then_second_take_is_refused(self):
        self.check(self.take(A), 0, "ok")
        line = self.check(self.take(B, cwd=self.wt_b), 1, "lease_held")
        self.assertEqual((line[2], line[4]), (A, str(self.wt_a)))

    def test_take_by_the_holder_renews_nothing(self):
        self.take(A)
        self.tick(30)
        self.check(self.take(A), 0, "already_applied")
        row = self.listing()[1][0]
        self.assertEqual(row[4], row[3])

    def test_heartbeat(self):
        self.take(A)
        self.tick(30)
        self.check(self.lease("heartbeat", NAME, A), 0, "ok")
        row = self.listing()[1][0]
        self.assertEqual(int(row[4]) - int(row[3]), 30)
        self.check(self.lease("heartbeat", NAME, B), 1, "lease_held")

    def test_expiry_and_takeover(self):
        self.take(A)
        self.tick(61)
        self.check(self.lease("heartbeat", NAME, A), 1, "lease_expired")
        self.assertEqual(self.check(self.take(B), 0, "ok")[3], A)
        self.check(self.lease("heartbeat", NAME, A), 1, "lease_held")

    def test_renew_outlives_the_first_maximum(self):
        self.check(self.take(A, "--ttl", "60", "--max", "100"), 0, "ok")
        for seconds, op in ((50, "heartbeat"), (40, "renew"), (50, "heartbeat"), (40, "heartbeat")):
            self.tick(seconds)
            self.check(self.lease(op, NAME, A), 0, "ok")

    def test_renew_is_refused_like_heartbeat(self):
        self.take(A)
        self.check(self.lease("renew", NAME, B), 1, "lease_held")
        self.tick(61)
        self.check(self.lease("renew", NAME, A), 1, "lease_expired")

    def test_release(self):
        self.take(A)
        self.check(self.lease("release", NAME, B), 1, "lease_held")
        self.check(self.lease("release", NAME, A), 0, "ok")
        self.check(self.lease("release", NAME, A), 0, "already_applied")
        self.check(self.lease("release", "resource:never", A), 0, "already_applied")

    def test_list(self):
        self.assertEqual(self.listing(), (0, []))
        self.take(A)
        code, rows = self.listing()
        self.assertEqual((code, [row[:3] for row in rows]), (0, [[NAME, A, "live"]]))
        self.tick(61)
        code, rows = self.listing()
        self.assertEqual((code, [row[:3] for row in rows]), (0, [[NAME, A, "expired"]]))
        self.take(B, name="resource:db")
        code, rows = self.listing()
        self.assertEqual((code, [row[0] for row in rows]), (0, ["resource:db", NAME]))
        self.lease("release", NAME, A)
        code, rows = self.listing()
        self.assertEqual((code, [row[0] for row in rows]), (0, ["resource:db"]))

    def test_usage_errors_exit_2(self):
        outside = self.tmp / "outside"
        outside.mkdir()
        self.check(self.take(A, cwd=outside), 2, "not_a_repo")
        for limits in (("--max", "86401"), ("--ttl", "0"), ("--ttl", "601", "--max", "600")):
            with self.subTest(limits=limits):
                self.check(self.take(A, *limits), 2, "error")
        line = self.check(self.take(A, name="bad name"), 2, "error")
        self.assertEqual(line[1], "-")
        self.assertNotIn("bad name", line)

    def test_meta_with_a_tab_or_newline_is_refused(self):
        for meta in ("a\tb", "a\nb"):
            with self.subTest(meta=meta):
                self.check(self.take(A, *SEAT, "--meta", meta), 2, "error")
        self.assertEqual(self.listing(), (0, []))

    def test_a_bad_current_record_is_an_error(self):
        self.take(A)
        record = max((self.leases / "resource~migrations").iterdir(), key=lambda p: int(p.name))
        good = record.read_text()

        def refused(listed=True):
            for args in (("take", NAME, B), ("heartbeat", NAME, A),
                         ("renew", NAME, A), ("release", NAME, A)):
                self.check(self.lease(*args), 2, "error")
            if listed:
                self.assertEqual(self.listing(), (2, []))

        for old, new in (("format=1", "format=9"), (f"name={NAME}", "name=resource:other")):
            with self.subTest(new=new):
                self.assertIn(old, good)
                record.write_text(good.replace(old, new))
                # `list` for another name has its own expected failure below
                refused(listed=new != "name=resource:other")
        with self.subTest("number 0"):
            record.write_text(good)
            record.rename(record.with_name("0"))
            refused()

    # upstream gap at blob f625a90: list prints the record under the name it carries and exits 0; the spec's "Exit codes" sentence wants an error; remove the decorator when a fixed blob is pinned.
    @unittest.expectedFailure
    def test_list_refuses_a_record_that_names_another_lease(self):
        self.take(A)
        record = max((self.leases / "resource~migrations").iterdir(), key=lambda p: int(p.name))
        record.write_text(record.read_text().replace(f"name={NAME}", "name=resource:other"))
        self.assertEqual(self.listing(), (2, []))

    def test_one_directory_for_every_worktree(self):
        self.take(A)
        outside = self.tmp / "outside"
        outside.mkdir()
        for args, cwd in (((), self.wt_b), ((), self.repo), (("-C", str(self.wt_a)), outside)):
            with self.subTest(cwd=cwd.name):
                code, rows = self.listing(*args, cwd=cwd)
                self.assertEqual((code, [row[:2] for row in rows]), (0, [[NAME, A]]))
        self.assertTrue((self.leases / "resource~migrations").is_dir())

    def test_the_callers_environment_does_not_change_an_answer(self):
        self.take(A)
        other = self.tmp / "other"
        self.git(self.tmp, "init", "-q", str(other))
        noglob = {"SHELLOPTS": "noglob"}
        exported = ("bash", "-c", 'date() { echo 0; }; export -f date; exec "$0" "$@"', str(SCRIPT))
        for label, kwargs in (("GIT_DIR", {"env": {"GIT_DIR": str(other / ".git")}}),
                              ("CDPATH", {"env": {"CDPATH": "/tmp"}}),
                              ("exported date", {"command": exported}),
                              ("noglob", {"env": noglob})):
            with self.subTest(label):
                self.check(self.take(B, cwd=self.wt_b, **kwargs), 1, "lease_held")
        self.assertFalse((other / ".git/agent-leases").exists())
        self.check(self.lease("heartbeat", NAME, A, env=noglob), 0, "ok")
        code, rows = self.listing(env=noglob)
        self.assertEqual((code, [row[:3] for row in rows]), (0, [[NAME, A, "live"]]))

    def test_names_differing_only_in_case_are_two_leases(self):
        self.check(self.take(A, name="resource:Db"), 0, "ok")
        self.check(self.take(B, name="resource:db"), 0, "ok")
        self.assertEqual(len(self.listing()[1]), 2)

    @unittest.skipIf(os.geteuid() == 0, "root reads a directory of any mode")
    def test_an_unreadable_lease_directory_is_an_error(self):
        self.take(A)
        mode = self.leases.stat().st_mode
        self.leases.chmod(0)
        try:
            self.check(self.take(B), 2, "error")
            self.assertEqual(self.listing(), (2, []))
        finally:
            self.leases.chmod(mode)

    def test_a_failing_clock_grants_nothing(self):
        self.take(A)
        before = self.records()
        stub = (self.bin / "date").read_text()
        self.stub_date("exit 1")
        self.check(self.take(B), 2, "error")
        self.check(self.lease("heartbeat", NAME, A), 2, "error")
        self.check(self.lease("release", NAME, A), 2, "error")
        self.assertEqual(self.listing(), (2, []))
        (self.bin / "date").write_text(stub)
        code, rows = self.listing()
        self.assertEqual((code, [row[:3] for row in rows]), (0, [[NAME, A, "live"]]))
        self.assertEqual(self.records(), before)

    def test_a_path_with_a_space(self):
        copy = self.tmp / "my scripts/agent-lease.sh"
        copy.parent.mkdir()
        shutil.copy(SCRIPT, copy)
        self.check(self.take(A, command=(str(copy),)), 0, "ok")

    def test_concurrent_takes_grant_one(self):
        for round_ in range(5):
            with self.subTest(round=round_):
                calls = [subprocess.Popen([str(SCRIPT), "take", f"resource:round{round_}", f"ENG-{n}", *SEAT],
                                          cwd=self.wt_a, env=self.env, text=True,
                                          stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                         for n in range(10)]
                codes = sorted(call.communicate()[0].split("\t")[0] for call in calls)
                self.assertEqual(codes, ["lease_held"] * 9 + ["ok"])

    def test_git_housekeeping_leaves_the_directory(self):
        self.take(A)
        self.git(self.repo, "gc", "-q", "--prune=now")
        self.git(self.repo, "worktree", "prune")
        code, rows = self.listing()
        self.assertEqual((code, [row[:2] for row in rows]), (0, [[NAME, A]]))


if __name__ == "__main__":
    unittest.main()
