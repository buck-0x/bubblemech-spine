#!/usr/bin/env python3
"""Compare an installed tracker contract with the current templates, block by block.

This file runs from the plugin, as <plugin>/scripts/contract_upgrade.py; it is never
installed into a consuming repository. Standard library only; Python 3.10 or newer.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Iterator

ITEM = re.compile(r"([-*+]|\d+[.)])[ \t]+")
BOLD_LEAD = re.compile(r"\*\*(.+?)\*\*")
VALUE_LEAD = re.compile(r"([A-Z][^:`*.\r\n]{0,39}):")
MARKER = re.compile(r"<!--\s*([A-Z][A-Z0-9_-]*-SECTION)\b")
FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})")
DELIMITER = re.compile(r":?-+:?")


@dataclass
class Block:
    kind: str            # "item" | "para" | "table" | "code" | "marker"; a Section's head is "heading"
    label: str | None
    text: str
    sep: str

    @property
    def raw(self) -> str:
        return self.text + self.sep


@dataclass
class Section:
    name: str
    head: Block | None
    items: list[Block | Section] = field(default_factory=list)

    @property
    def raw(self) -> str:
        return (self.head.raw if self.head else "") + "".join(i.raw for i in self.items)


def _blank(line: str) -> bool:
    return not line.strip()


def _fence(line: str) -> str | None:
    match = FENCE.match(line)
    return match[1] if match else None


def _closes(line: str, fence: str) -> bool:
    return re.fullmatch(re.escape(fence[0]) + "{%d,}" % len(fence), line.strip()) is not None


def _heading(line: str) -> int:
    """2 for a "## " heading, 3 for "### ", else 0."""
    return 2 if line.startswith("## ") else 3 if line.startswith("### ") else 0


def _opens_block(line: str) -> bool:
    """A column-0 line that starts a heading or another block, ending a paragraph."""
    return bool(_heading(line) or ITEM.match(line) or line.startswith(("|", "<!--", "```", "~~~")))


def _label(kind: str, first: str) -> str | None:
    if kind == "marker":
        match = MARKER.match(first)
        return match[1] if match else None
    if kind != "item":
        return None
    rest = first[ITEM.match(first).end():]
    bold = BOLD_LEAD.match(rest)
    if bold:
        return bold[1].rstrip(":.")
    value = VALUE_LEAD.match(rest)
    return value[1] if value else None


def parse(text: str) -> list[Section]:
    lines = re.findall(r"[^\n]*\n|[^\n]+\Z", text)
    sections = [Section("(intro)", None)]
    target = sections[0]
    i = 0

    def blanks() -> str:
        nonlocal i
        start = i
        while i < len(lines) and _blank(lines[i]):
            i += 1
        return "".join(lines[start:i])

    while i < len(lines):
        line = lines[i]
        if _blank(line):   # only before the first block of the file
            target.items.append(Block("para", None, "", blanks()))
            continue
        level = _heading(line)
        if level:
            i += 1
            head = Block("heading", None, line, blanks())
            target = Section(line[level + 1:].strip(), head)
            (sections if level == 2 else sections[-1].items).append(target)
            continue
        start = i
        i += 1
        fence = _fence(line) if line[0] not in " \t" else None
        if fence:
            kind = "code"
            while i < len(lines) and not _closes(lines[i], fence):
                i += 1
            i = min(i + 1, len(lines))
        elif line.startswith("<!--"):
            kind = "marker"
            while i < len(lines) and "-->" not in lines[i - 1]:
                i += 1
        elif line.startswith("|"):
            kind = "table"
            while i < len(lines) and lines[i].startswith("|"):
                i += 1
        elif ITEM.match(line):
            kind = "item"
            inner = None   # the fence an indented line opened inside the item
            while i < len(lines):
                nxt = lines[i]
                if inner:
                    inner = None if _closes(nxt, inner) else inner
                elif _blank(nxt):
                    j = i
                    while j < len(lines) and _blank(lines[j]):
                        j += 1
                    if j == len(lines) or lines[j][0] not in " \t":
                        break
                elif nxt[0] not in " \t":
                    break
                else:
                    inner = _fence(nxt)
                i += 1
        else:
            kind = "para"
            inner = _fence(line)   # an indented fence stays in the paragraph, closed to sections and blocks
            while i < len(lines):
                nxt = lines[i]
                if inner:
                    inner = None if _closes(nxt, inner) else inner
                elif _blank(nxt) or _opens_block(nxt):
                    break
                else:
                    inner = _fence(nxt)
                i += 1
        body = "".join(lines[start:i])
        target.items.append(Block(kind, _label(kind, line), body, blanks()))
    return sections


def walk(sections: list[Section]) -> Iterator[tuple[str, Block]]:
    for top in sections:
        for item in top.items:
            if isinstance(item, Section):
                for block in item.items:
                    yield f"{top.name} > {item.name}", block
            else:
                yield top.name, item


def name_of(block: Block) -> str:
    if block.label:
        return block.label
    text = block.text[ITEM.match(block.text).end():] if block.kind == "item" else block.text
    return '"' + " ".join(text.split()[:6]) + '"'


def normalise(text: str) -> str:
    out = []
    fence = None
    for line in text.replace("\r\n", "\n").split("\n"):
        line = line.rstrip()
        if fence:
            fence = None if _closes(line, fence) else fence
        elif _fence(line):
            fence = _fence(line)
        elif line.lstrip().startswith("|"):
            cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip())]
            line = "|".join("---" if DELIMITER.fullmatch(c) else c for c in cells)
        else:
            indent = line[:len(line) - len(line.lstrip())]
            marker = ITEM.match(line.lstrip())
            if marker:
                line = indent + "- " + line.lstrip()[marker.end():]
        out.append(line)
    return re.sub(r"\s+", " ", "\n".join(out)).strip()


def wording_hash(text: str) -> str:
    return hashlib.sha256(normalise(text).encode()).hexdigest()
