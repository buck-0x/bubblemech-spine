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
# From a line that opens a comment to its close, as a browser ends one; markers quoted in a statement open none.
COMMENT = re.compile(r"^[ \t]*<!--(?!-?>).*?--!?>", re.M | re.S)
RETIRED = ("(superseded by", "(withdrawn")  # a statement carrying either is no longer live


CONTRACT = "docs/agents/issue-tracker.md"
PATH_HEADING = re.compile(r"^## Promotion path\s*$", re.M)
SEPARATOR = re.compile(r"^\|[\s:|-]+\|?\s*$")
# Backticks optional, as the status Action reads it; the bare word `release` is the release row, not a branch.
BRANCH_CELL = re.compile(r"^\|\s*(?:`([^`|]+)`|(?!\s*release\s*\|)([^`|]+?))\s*\|", re.I)
USAGE = "usage: validate-spine.py BASE_SHA HEAD_SHA [--queue|--pull-request] [--base-ref REF --default-branch NAME]"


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


def spine_block(rev):
    """Every generated spine block in AGENTS.md at rev, begin marker through end marker."""
    if not has_file(rev, BLOCK):
        return None
    return re.findall(r"<!-- spine:begin.*?<!-- spine:end -->", file_at(rev, BLOCK), re.S)


def files_at(rev):
    return git("ls-tree", "-r", "--name-only", rev).splitlines()


def spine_files(rev):
    paths = files_at(rev)
    return [SPINE] + sorted(p for p in paths if p.startswith("docs/agents/spine/") and p.endswith(".md"))


def statement_lines(content):
    """(ID, text) per statement, its continuation lines joined on: the rest of its paragraph, then indented text."""
    found, is_open, after_blank = [], False, False
    for raw in content.splitlines():
        if match := LINE.match(raw) or ROW_ID.match(raw):
            found.append((match.group(1), raw.rstrip()))
            is_open = True
        elif raw.strip():
            is_open = is_open and not raw.startswith("#") and (raw[0].isspace() or not after_blank)
            if is_open:
                found[-1] = (found[-1][0], f"{found[-1][1].rstrip()} {raw.strip()}")
        after_blank = not raw.strip()
    return found


def statements(rev, fix="remove the comment"):
    result = {}
    for path in spine_files(rev):
        content = file_at(rev, path)
        # Rejected, not skipped: what a page shows of a comment varies, and agents read the raw file.
        if any(LINE.match(raw) or ROW_ID.match(raw) for comment in COMMENT.findall(content) for raw in comment.splitlines()):
            raise Invalid(f"{path} has statement lines inside an HTML comment; {fix}")
        for key, text in statement_lines(content):
            if key in result:
                raise Invalid(f"duplicate statement ID {key}")
            result[key] = (path, text)
    return result


def check_excerpt(rev, live_statements, expected_version):
    """The generated AGENTS.md block at rev carries the version and every live P and C statement."""
    block = file_at(rev, BLOCK)
    marker = MARKER.search(block)
    excerpt, end, _ = block[marker.end():].partition("<!-- spine:end -->") if marker else ("", "", "")
    if not end or marker.group(1) != expected_version:
        raise Invalid("AGENTS.md spine block version or markers mismatch")
    for prefix in ("P-", "C-"):
        live = {key: raw for key, (_, raw) in live_statements.items() if key.startswith(prefix) and not any(mark in raw for mark in RETIRED)}
        # Pairs, not a dict: an ID on two `- ` lines must not pass on its last line alone.
        found = sorted((key, LINE.match(raw).group(2).strip()) for key, raw in statement_lines(excerpt) if key.startswith(prefix))
        expected_lines = sorted((key, LINE.match(raw).group(2).strip()) for key, raw in live.items())  # bold ID or plain
        if found != expected_lines:
            raise Invalid(f"AGENTS.md {prefix} lines do not match live spine")


def retires(old_line, new_line, marker):
    """new_line is old_line with marker appended or, in a table row, put inside the last cell, where it renders."""
    row = re.fullmatch(r"(\|.*?)\s*\|", old_line)
    return new_line.startswith(old_line + marker) or bool(
        row and new_line.startswith(row.group(1) + marker) and new_line.endswith("|"))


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


def entry_branch(base, default_branch):
    """The first Promotion path row at base; else the default branch ("" when unknown)."""
    try:
        contract = file_at(base, CONTRACT)
    except Invalid:
        return default_branch
    heading = PATH_HEADING.search(contract)
    if heading:
        # Read the section as the status Action does: it ends at the next heading of level 1 or 2,
        # fenced code is skipped, and a table row may be indented.
        rows, fenced = [], False
        for line in contract[heading.end():].splitlines():
            if line.lstrip().startswith(("```", "~~~")):
                fenced = not fenced
                continue
            if fenced:
                continue
            if re.match(r"#{1,2}\s", line):
                break
            line = line.strip()
            if line.startswith("|") and not SEPARATOR.match(line):
                rows.append(line)
        # rows[0] is the header; rows[1] is the first data row.
        if len(rows) > 1 and (match := BRANCH_CELL.match(rows[1])):
            return match.group(1) or match.group(2)
    return default_branch


def parse_args(argv):
    positional, mode, options, i = [], "amendment", {}, 0
    while i < len(argv):
        arg = argv[i]
        if arg in ("--queue", "--pull-request"):
            mode = arg[2:]
        elif arg in ("--base-ref", "--default-branch"):
            if i + 1 >= len(argv):
                raise Invalid(USAGE)
            options[arg] = argv[i + 1]
            i += 1
        elif arg.startswith("--"):
            raise Invalid(USAGE)
        else:
            positional.append(arg)
        i += 1
    if len(positional) != 2 or ("--default-branch" in options and "--base-ref" not in options):
        raise Invalid(USAGE)
    return positional[0], positional[1], mode, options.get("--base-ref"), options.get("--default-branch", "")


def check(base, head, mode="amendment"):
    changed = git("diff", "--name-only", base, head).splitlines()
    allowed = {SPINE, LOG, BLOCK}
    # AGENTS.md counts only when its generated spine block changes; other guidance there is not an amendment.
    spine_changed = any((p in allowed and (p != BLOCK or spine_block(base) != spine_block(head)))
                        or p.startswith("docs/agents/spine/") for p in changed)
    if mode != "amendment" and not spine_changed:
        return
    if not has_file(base, SPINE):
        if mode == "amendment" or not all(has_file(head, path) for path in (SPINE, LOG, BLOCK)):
            raise Invalid("spine is missing from the base; only ratification may bootstrap it")
        ratified = statements(head)
        if version(file_at(head, SPINE)) != (1, 0, 0) or entries(file_at(head, LOG))[-1][0] != "1.0.0":
            raise Invalid("ratification must start at version 1.0.0")
        check_excerpt(head, ratified, "1.0.0")
        return
    if not changed or (mode != "queue" and any(p not in allowed and not re.fullmatch(r"docs/agents/spine/(purpose|constraints|architecture|vocabulary|working)\.md", p) for p in changed)):
        raise Invalid("amendment changes an unrelated path or changes nothing")

    before_spine = file_at(base, SPINE)
    after_spine = file_at(head, SPINE)
    before = statements(base, "it is on the base branch, so an administrator must merge its removal without this check")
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
        if f"- Edited {key}:" in new_entry and not any((mark in new_line) != (mark in old_line) for mark in RETIRED):
            continue  # Meaning preservation requires PR review; a retirement needs its own bullet and bump, and none is undone.
        if f"- Withdrew {key}:" in new_entry and retires(old_line, new_line, " (withdrawn "):
            continue
        if logged := re.findall(rf"^- Superseded {re.escape(key)} by ([PCAVW]-\d+):", new_entry, re.M):
            match = re.search(r"\(superseded by ([PCAVW]-\d+) on \d{4}-\d{2}-\d{2}\)(?:\s*\|)?$", new_line)
            # The statement and its one log bullet must name the same replacement.
            if match and retires(old_line, new_line, " (superseded by ") and match.group(1) in added and logged == [match.group(1)]:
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

    check_excerpt(head, after, new_version)


if __name__ == "__main__":
    try:
        base, head, mode, base_ref, default_branch = parse_args(sys.argv[1:])
        entry = entry_branch(base, default_branch) if base_ref else ""
        if base_ref and entry and base_ref != entry:
            print(f"skipped: base {base_ref} is not the entry branch {entry}")
        else:
            check(base, head, mode)
    except (Invalid, subprocess.CalledProcessError) as error:
        print(f"spine validation failed: {error}", file=sys.stderr)
        sys.exit(1)
