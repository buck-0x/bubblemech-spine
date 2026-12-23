#!/usr/bin/env python3
"""Fail when a commit range edits the frozen region of an existing spec.

The frozen region is defined by the tracker contract's "Recording deviations"
section: the first `##` heading through the line before `## Deviations`.
"""

import re
import subprocess
import sys


SPEC = re.compile(r"^docs/(?:.+/)?specs/[^/]+\.md$")
FENCE = re.compile(r"^ *(`{3,}|~{3,})")
DEVIATIONS = re.compile(r"^## Deviations\s*$")


def git(*args):
    return subprocess.check_output(["git", *args], text=True)


def frozen(text):
    """Non-blank lines of the frozen region; headings inside code fences do not count."""
    lines, on, fence = [], False, None
    for line in text.splitlines():
        mark = FENCE.match(line)
        if mark:
            mark = mark.group(1)
            if fence is None:
                fence = mark
            elif mark[0] == fence[0] and len(mark) >= len(fence):
                fence = None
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
    # see the parent issue's creation time; new, deleted and renamed specs are not
    # checked. Upgrade if specs need revising on default before their parent exists.
    changed = git("diff", "--name-only", "--no-renames", "--diff-filter=M", base, head, "--", "docs").splitlines()
    edited = [path for path in changed if SPEC.match(path)
              and frozen(git("show", f"{base}:{path}")) != frozen(git("show", f"{head}:{path}"))]
    for path in edited:
        print(f"{path}: frozen region changed; record the departure under ## Deviations instead")
    return 1 if edited else 0


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit("usage: validate-spec-freeze.py BASE_SHA HEAD_SHA")
    sys.exit(main(*sys.argv[1:]))
