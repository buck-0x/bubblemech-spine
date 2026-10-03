#!/usr/bin/env python3
"""Validate one queued spine amendment against its immediate base commit."""

import re
import subprocess
import sys


SPINE = "docs/agents/spine.md"
LOG = "docs/agents/spine-log.md"
BLOCK = "AGENTS.md"
ID = re.compile(r"(?:\*\*)?\b([PCAVW]-\d+)\.")
ROW_ID = re.compile(r"^\|\s*(V-\d+)\s*\|")
VERSION = re.compile(r"^Version:\s*(\d+)\.(\d+)\.(\d+)\b", re.M)
ENTRY = re.compile(r"^## \d{4}-\d{2}-\d{2} · (\d+\.\d+\.\d+) · .+$", re.M)
MARKER = re.compile(r"<!-- spine:begin generated from docs/agents/spine\.md version (\d+\.\d+\.\d+) -->")
LINE = re.compile(r"^\s*-\s*(?:\*\*)?([PCAVW]-\d+)\.\s*(?:\*\*)?\s*(.*)$")


class Invalid(Exception):
    pass


def git(*args):
    return subprocess.check_output(["git", *args], text=True).rstrip("\n")


def file_at(rev, path):
    try:
        return git("show", f"{rev}:{path}") + "\n"
    except subprocess.CalledProcessError:
        raise Invalid(f"missing {path} at {rev}") from None


def has_file(rev, path):
    return subprocess.run(["git", "cat-file", "-e", f"{rev}:{path}"],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0


def files_at(rev):
    return git("ls-tree", "-r", "--name-only", rev).splitlines()


def spine_files(rev):
    paths = files_at(rev)
    return [SPINE] + sorted(p for p in paths if p.startswith("docs/agents/spine/") and p.endswith(".md"))


def statements(rev):
    result = {}
    for path in spine_files(rev):
        for raw in file_at(rev, path).splitlines():
            match = LINE.match(raw)
            row = ROW_ID.match(raw)
            key = match.group(1) if match else (row.group(1) if row else None)
            if key:
                if key in result:
                    raise Invalid(f"duplicate statement ID {key}")
                result[key] = (path, raw)
    return result


def version(content):
    match = VERSION.search(content)
    if not match:
        raise Invalid("missing spine version")
    return tuple(map(int, match.groups()))


def entries(content):
    starts = list(ENTRY.finditer(content))
    if not starts:
        raise Invalid("missing spine log entries")
    return [(m.group(1), content[m.start():starts[i + 1].start() if i + 1 < len(starts) else len(content)])
            for i, m in enumerate(starts)]


def check(base, head, mode="amendment"):
    changed = git("diff", "--name-only", base, head).splitlines()
    allowed = {SPINE, LOG, BLOCK}
    spine_changed = any(p in allowed or p.startswith("docs/agents/spine/") for p in changed)
    if mode != "amendment" and not spine_changed:
        return
    if not has_file(base, SPINE):
        if mode == "amendment" or not all(has_file(head, path) for path in (SPINE, LOG, BLOCK)):
            raise Invalid("spine is missing from the base; only ratification may bootstrap it")
        statements(head)
        if version(file_at(head, SPINE)) != (1, 0, 0) or entries(file_at(head, LOG))[-1][0] != "1.0.0":
            raise Invalid("ratification must start at version 1.0.0")
        if not MARKER.search(file_at(head, BLOCK)) or MARKER.search(file_at(head, BLOCK)).group(1) != "1.0.0":
            raise Invalid("ratification block version mismatch")
        return
    if not changed or (mode != "queue" and any(p not in allowed and not re.fullmatch(r"docs/agents/spine/(purpose|constraints|architecture|vocabulary|working)\.md", p) for p in changed)):
        raise Invalid("amendment changes an unrelated path or changes nothing")

    before_spine = file_at(base, SPINE)
    after_spine = file_at(head, SPINE)
    before = statements(base)
    after = statements(head)
    removed = set(before) - set(after)
    if removed:
        raise Invalid(f"old statement IDs removed: {', '.join(sorted(removed))}")

    old_log = file_at(base, LOG)
    new_log = file_at(head, LOG)
    old_entries = entries(old_log)
    new_entries = entries(new_log)
    if len(new_entries) != len(old_entries) + 1 or not new_log.startswith(old_log):
        raise Invalid("spine log must append exactly one entry without changing history")
    new_version, new_entry = new_entries[-1]
    old_version = version(before_spine)
    current_version = version(after_spine)
    if new_version != ".".join(map(str, current_version)):
        raise Invalid("log and spine versions differ")

    added = set(after) - set(before)
    for prefix in ("P", "C", "A", "V", "W"):
        old_numbers = [int(key.split("-")[1]) for key in before if key.startswith(prefix + "-")]
        new_numbers = sorted(int(key.split("-")[1]) for key in added if key.startswith(prefix + "-"))
        if new_numbers and new_numbers != list(range(max(old_numbers, default=0) + 1, max(old_numbers, default=0) + len(new_numbers) + 1)):
            raise Invalid(f"new {prefix} IDs do not follow the canonical sequence")
    changed_old = {key for key in before if before[key][1] != after[key][1]}
    for key in sorted(added):
        if f"- Added {key}:" not in new_entry and not re.search(rf"^- Superseded [PCAVW]-\d+ by {re.escape(key)}:", new_entry, re.M):
            raise Invalid(f"new {key} lacks log bullet")
    for key in sorted(changed_old):
        old_line = before[key][1]
        new_line = after[key][1]
        if f"- Edited {key}:" in new_entry:
            continue  # Meaning preservation requires PR review.
        if f"- Withdrew {key}:" in new_entry and new_line.startswith(old_line + " (withdrawn "):
            continue
        if re.search(rf"^- Superseded {re.escape(key)} by ([PCAVW]-\d+):", new_entry, re.M):
            match = re.search(r"\(superseded by ([PCAVW]-\d+) on \d{4}-\d{2}-\d{2}\)$", new_line)
            if match and new_line.startswith(old_line + " (superseded by ") and match.group(1) in added:
                continue
        raise Invalid(f"existing {key} changed without a valid edit, withdrawal, or supersession")

    for raw in new_entry.splitlines():
        if match := re.match(r"^- Added ([PCAVW]-\d+):", raw):
            if match.group(1) not in added:
                raise Invalid(f"log claims unchanged ID {match.group(1)} was added")
        elif match := re.match(r"^- (?:Edited|Withdrew) ([PCAVW]-\d+):", raw):
            if match.group(1) not in changed_old:
                raise Invalid(f"log claims unchanged ID {match.group(1)} was edited or withdrawn")
        elif match := re.match(r"^- Superseded ([PCAVW]-\d+) by ([PCAVW]-\d+):", raw):
            if match.group(1) not in changed_old or match.group(2) not in added:
                raise Invalid("log supersession does not match changed statements")

    major = any(key.startswith(("P-", "C-")) and (f"- Withdrew {key}:" in new_entry or f"- Superseded {key} by " in new_entry) for key in changed_old)
    minor = bool(added) or any(key.startswith(("A-", "V-", "W-")) and (f"- Withdrew {key}:" in new_entry or f"- Superseded {key} by " in new_entry) for key in changed_old)
    expected = ((old_version[0] + 1, 0, 0) if major else
                (old_version[0], old_version[1] + 1, 0) if minor else
                (old_version[0], old_version[1], old_version[2] + 1))
    if current_version != expected:
        raise Invalid(f"wrong version bump: expected {'.'.join(map(str, expected))}")

    block = file_at(head, BLOCK)
    marker = MARKER.search(block)
    if not marker or marker.group(1) != new_version or "<!-- spine:end -->" not in block:
        raise Invalid("AGENTS.md spine block version or markers mismatch")
    excerpt = block[marker.end():block.index("<!-- spine:end -->", marker.end())]
    for prefix in ("P-", "C-"):
        live = {key: raw for key, (_, raw) in after.items() if key.startswith(prefix) and "(superseded by" not in raw and "(withdrawn" not in raw}
        found = {m.group(1): m.group(2).strip() for line in excerpt.splitlines() if (m := LINE.match(line)) and m.group(1).startswith(prefix)}
        expected_lines = {key: re.sub(r"^-\s*\*\*" + re.escape(key) + r"\.\*\*\s*", "", raw).strip() for key, raw in live.items()}
        if found != expected_lines:
            raise Invalid(f"AGENTS.md {prefix} lines do not match live spine")


if __name__ == "__main__":
    try:
        if len(sys.argv) not in (3, 4) or (len(sys.argv) == 4 and sys.argv[3] not in ("--queue", "--pull-request")):
            raise Invalid("usage: validate-spine.py BASE_SHA HEAD_SHA [--queue|--pull-request]")
        check(sys.argv[1], sys.argv[2], sys.argv[3][2:] if len(sys.argv) == 4 else "amendment")
    except (Invalid, subprocess.CalledProcessError) as error:
        print(f"spine validation failed: {error}", file=sys.stderr)
        sys.exit(1)
