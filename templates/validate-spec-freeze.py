#!/usr/bin/env python3
"""Fail when a commit range edits the frozen region of an existing spec.

The frozen region is defined by the tracker contract's "Recording deviations"
section: the first `##` heading through the line before `## Deviations`.
"""

import re
import subprocess
import sys


SPEC = re.compile(r"^docs/(?:.+/)?specs/[^/]+\.md$")
FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
DEVIATIONS = re.compile(r"^## Deviations\s*$")


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def frozen(text):
    """Non-blank lines of the frozen region; headings inside code fences do not count."""
    lines, on, fence = [], False, None
    for line in text.splitlines():
        mark = FENCE.match(line)
        if mark and fence is None:
            fence = mark.group(1)
        elif mark and mark.group(1)[0] == fence[0] and len(mark.group(1)) >= len(fence) and not mark.group(2).strip():
            fence = None  # a fence line with an info string is content, not a close
        elif fence is None:
            if DEVIATIONS.match(line):
                break
            if line.startswith("## "):
                on = True
        if on and line.strip():
            lines.append(line)
    return lines


def main(base, head):
    # shortcut: a spec counts as frozen once it exists at the base, because CI cannot
    # see the parent issue's creation time; new and deleted specs are not checked, so a
    # rename rewritten past git's similarity threshold passes as a delete plus an add.
    # Upgrade if specs need revising on default before their parent exists.
    # -z keeps non-ASCII paths unquoted; a rename is compared old path to new path.
    fields = git("diff", "--name-status", "-z", "-M", "--diff-filter=MRT", base, head).split("\0")[:-1]
    edited = []
    while fields:
        status, old = fields.pop(0), fields.pop(0)
        new = fields.pop(0) if status.startswith("R") else old
        if SPEC.match(old) and frozen(git("show", f"{base}:{old}")) != frozen(git("show", f"{head}:{new}")):
            edited.append(new)
    for path in edited:
        print(f"{path}: frozen region changed; record the departure under ## Deviations instead. "
              "If this spec has no parent issue yet, an administrator can merge past this check.")
    return 1 if edited else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: validate-spec-freeze.py BASE_SHA HEAD_SHA")
    sys.exit(main(*sys.argv[1:]))
