#!/usr/bin/env python3
"""Compare an installed tracker contract with the current templates, block by block.

This file runs from the plugin, as <plugin>/scripts/contract_upgrade.py; it is never
installed into a consuming repository. Standard library only; Python 3.10 or newer.
"""
from __future__ import annotations

import argparse
import collections
import difflib
import functools
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass, field
from typing import Iterator, Sequence

ITEM = re.compile(r"([-*+]|\d+[.)])[ \t]+")
BOLD_LEAD = re.compile(r"\*\*(.+?)\*\*")
VALUE_LEAD = re.compile(r"([A-Z][^:`*.\r\n]{0,39}):")
MARKER = re.compile(r"<!--\s*([A-Z][A-Z0-9_-]*-SECTION)\b")
FENCE = re.compile(r"[ \t]*(`{3,}|~{3,})")
DELIMITER = re.compile(r":?-+:?")
CODE = re.compile(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)")

PLUGIN = pathlib.Path(__file__).resolve().parents[1]
REFERENCE = PLUGIN / "references/contract-upgrade.md"
CLAUSES = PLUGIN / "references/cross-repo.md"
KNOWN = PLUGIN / "scripts/known-wordings.txt"
GRAPHQL = PLUGIN / "references/graphql.md"   # copied unchanged into a repository as docs/agents/linear-graphql.md
GRAPHQL_KNOWN = PLUGIN / "scripts/known-graphql.txt"
TEMPLATE_FILES = ("issue-tracker.linear.md", "spine-section.linear.md", "wayfinding-section.linear.md")
MAP_HEADER = "| Kind | Section | Block | Condition | Decline literal | Phrase | Vocabulary | Note |"
KINDS = ("feature set", "decline literal", "value line", "configured block", "absence is valid",
         "never rewrite", "flagged", "runtime guard")
CHECKED = ("decline literal", "value line", "configured block", "absence is valid")
CROSS = "cross-repository text"
SECTION_MARKERS = {"WAYFINDING-SECTION": "Wayfinding operations", "SPINE-SECTION": "Spine",
                   "COORDINATION-SECTION": "Coordination"}
THRESHOLD = 0.4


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


class MapError(Exception):
    """The map in references/contract-upgrade.md cannot be read, or names nothing the templates hold."""


@dataclass(frozen=True)
class Row:
    kind: str
    section: str
    block: str
    condition: str
    literal: str
    phrase: str
    vocabulary: str
    note: str


@dataclass(frozen=True)
class FeatureSet:
    name: str
    literal: str
    vocabulary: tuple[str, ...]          # terms; for cross-repository text, the twenty fixed phrases
    members: tuple[str, ...]             # block names as the reference writes them
    exempt: tuple[str, ...]
    section: str                         # the set's own section, "" when it has none


@dataclass(frozen=True)
class Map:
    rows: tuple[Row, ...]
    sets: tuple[FeatureSet, ...]

    def is_value_line(self, section: str, label: str | None) -> bool:
        return label is not None and any(
            r.kind == "value line" and r.section == section and r.block == label for r in self.rows)

    def is_configured(self, section: str, block: Block) -> bool:
        return any(r.kind == "configured block" and r.section == section
                   and block.kind == ("table" if r.block.startswith('"|') else "item") for r in self.rows)

    def rows_for(self, section: str, name: str) -> list[str]:
        """The map rows that cover a block, or with name "" a whole section."""
        out = [f"set: {s.name}" for s in self.sets if _lists(s, section, name)]
        for r in self.rows:
            if r.kind in CHECKED and _covers(r, section, name):
                out.append(f"literal: {r.literal}" if r.kind == "decline literal" else r.kind)
        return out

    def phrases_for(self, section: str, name: str) -> list[str]:
        """A decline row's phrase, then the cross-repository clause phrases the template block holds."""
        phrases = [r.phrase for r in self.rows
                   if r.kind == "decline literal" and r.phrase and _covers(r, section, name)]
        block = _template_index()[0].get((section, name))
        text = " ".join(block.text.split()) if block else ""
        for s in self.sets:
            if s.name == CROSS:
                phrases += [p for p in s.vocabulary if text and " ".join(p.split()) in text]
        return phrases


@dataclass(frozen=True)
class Templates:
    contract: str
    spine: str
    wayfinding: str

    @classmethod
    def current(cls) -> Templates:
        return cls(*((PLUGIN / "templates" / name).read_text() for name in TEMPLATE_FILES))


def template_sections(templates: Templates | None = None) -> list[Section]:
    """The contract template with each section template standing in for its marker."""
    t = templates or Templates.current()
    bodies = {"WAYFINDING-SECTION": t.wayfinding, "SPINE-SECTION": t.spine}
    text = t.contract
    for _, block in walk(parse(text)):
        if block.kind == "marker" and block.label in bodies:
            text = text.replace(block.text, bodies[block.label].rstrip("\n") + "\n", 1)
    return parse(text)


def _bare(text: str, item: bool = False) -> str:
    text = normalise(text)
    return (text[2:] if item and text.startswith("- ") else text).replace("**", "")


def _locate(sections: list[Section], name: str) -> tuple[str, Block | Section] | None:
    if name.startswith("## "):
        found = next((s for s in sections if s.name == name[3:]), None)
        return (found.name, found) if found else None
    where, _, what = name.partition(" / ")
    quoted = len(what) > 1 and what[0] == what[-1] == '"'
    words = _bare(what[1:-1]) if quoted else ""
    for path, block in walk(sections):
        if path != where or not block.text:
            continue
        if (_bare(block.text, block.kind == "item").startswith(words) if quoted else block.label == what):
            return path, block
    return None


def find(sections: list[Section], name: str) -> Block | Section | None:
    found = _locate(sections, name)
    return found[1] if found else None


@functools.lru_cache(maxsize=None)
def _template_index() -> tuple[dict[tuple[str, str], Block], list[Section]]:
    sections = template_sections()
    return {(path, name_of(b)): b for path, b in walk(sections) if b.text}, sections


@functools.lru_cache(maxsize=None)
def _key(name: str) -> tuple[str, str] | None:
    """A block name as (section path, name_of) in the current templates; ("## x", "") for a section."""
    found = _locate(_template_index()[1], name)
    if not found:
        return None
    path, item = found
    return (path, "") if isinstance(item, Section) else (path, name_of(item))


def _lists(s: FeatureSet, section: str, name: str) -> bool:
    if name:
        return any(_key(m) == (section, name) for m in s.members)
    return s.section == section or any((_key(m) or ("",))[0].split(" > ")[0] == section for m in s.members)


def _covers(r: Row, section: str, name: str) -> bool:
    if r.section != section:
        return False
    if not r.block:
        return not name or r.kind == "decline literal"
    return r.block == name or _key(f"{r.section} / {r.block}") == (section, name)


def _span(cell: str) -> str:
    """A cell written as one code span, without its delimiters and one space of padding."""
    match = CODE.fullmatch(cell)
    if not match:
        return cell
    inner = match[2]
    return inner[1:-1] if len(inner) > 2 and inner[0] == inner[-1] == " " and inner.strip() else inner


def _spans(text: str) -> list[str]:
    return [_span(m[0]) for m in CODE.finditer(text)]


def _cells(line: str) -> list[str]:
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", line.strip())[1:-1]]


def _section(sections: list[Section], name: str, where: pathlib.Path) -> Section:
    found = next((s for s in sections if s.name == name), None)
    if found is None:
        raise MapError(f"{where}: no section '## {name}'")
    return found


def _table(section: Section, where: pathlib.Path) -> list[list[str]]:
    table = next((b for b in section.items if isinstance(b, Block) and b.kind == "table"), None)
    if table is None:
        raise MapError(f"{where}: no table under '## {section.name}'")
    return [_cells(line) for line in table.text.splitlines()]


def _clauses(path: pathlib.Path) -> list[tuple[str, str]]:
    """(block name, fixed phrase) for each row of "The edit set's clauses"."""
    rows = _table(_section(parse(path.read_text()), "The edit set's clauses", path), path)[2:]
    if any(len(r) != 4 for r in rows):
        raise MapError(f"{path}: a clause row does not have four cells")
    return [(_span(r[1]), _span(r[3])) for r in rows]


def _members(section: Section) -> tuple[tuple[str, ...], tuple[str, ...]]:
    lists: dict[str, list[str]] = {"Members:": [], "Exempt:": []}
    current = None
    started = False
    for block in section.items:
        if not isinstance(block, Block) or not block.text:
            continue
        if block.kind == "para":
            if block.text.strip() in lists:
                current, started = lists[block.text.strip()], True
            elif current is not None and not current:   # between a list label and its bullets
                raise MapError(f"set '{section.name}': unreadable member list at: {block.text.strip()}")
            else:
                current = None   # prose may trail a list, but no bullet may follow it
        elif block.kind == "item" and (current is not None or started):
            marker = ITEM.match(block.text)
            body = block.text[marker.end():].strip() if marker else ""
            names = _spans(body)
            # A member bullet is one line naming exactly one block; anything else is a list cut short.
            if current is None or len(names) != 1 or "\n" in body:
                raise MapError(f"set '{section.name}': unreadable member bullet: {block.text.strip()}")
            current.append(names[0])
    if not lists["Members:"]:
        raise MapError(f"set '{section.name}': no 'Members:' list, or the list is empty")
    return tuple(lists["Members:"]), tuple(lists["Exempt:"])


def load_map(reference: pathlib.Path = REFERENCE, clauses: pathlib.Path = CLAUSES) -> Map:
    try:
        doc = parse(reference.read_text())
        clause_rows = _clauses(clauses)
    except OSError as error:
        raise MapError(str(error)) from error
    table = _table(_section(doc, "The map", reference), reference)
    if not table or "|".join(table[0]) != "|".join(_cells(MAP_HEADER)):
        raise MapError(f"{reference}: the map's header is not {MAP_HEADER}")
    rows = []
    for cells in table[2:]:
        if len(cells) != 8 or cells[0] not in KINDS:
            raise MapError(f"{reference}: unreadable map row: {' | '.join(cells)}")
        kind, section, block, condition, literal, phrase, vocabulary, note = cells
        rows.append(Row(kind, section, block, condition, _span(literal), _span(phrase), vocabulary, note))

    headed = {s.name: s for s in _section(doc, "Feature sets", reference).items if isinstance(s, Section)}
    sets = []
    for r in rows:
        if r.kind != "feature set":
            continue
        if r.block not in headed:
            raise MapError(f"{reference}: no '### {r.block}' under '## Feature sets'")
        terms = (tuple(p for _, p in clause_rows) if "references/cross-repo.md" in r.vocabulary
                 else tuple(_spans(r.vocabulary)))
        sets.append(FeatureSet(r.block, r.literal, terms, *_members(headed[r.block]), r.section))
    extra = set(headed) - {s.name for s in sets}
    if extra:
        raise MapError(f"{reference}: '### {sorted(extra)[0]}' has no feature-set row")

    template = template_sections()
    plain = parse(Templates.current().contract)
    for r in rows:
        if r.kind not in CHECKED:
            continue
        name = f"{r.section} / {r.block}" if r.block else f"## {r.section}"
        if find(template, name) or find(plain, name):
            continue
        holder = find(template, f"## {r.section}")
        if r.kind == "value line" and holder and re.search(rf"(?m)^- {re.escape(r.block)}:", holder.raw):
            continue   # a value line shown only inside a fenced example
        raise MapError(f"{reference}: the {r.kind} row '{name}' names nothing in the templates")
    for s in sets:
        for name in s.members + s.exempt:
            if find(template, name) is None:
                raise MapError(f"{reference}: set '{s.name}' lists '{name}', which names nothing in the templates")
    cross = next((s for s in sets if s.name == CROSS), None)
    for name, _ in clause_rows:
        if cross is None or name not in cross.members:
            raise MapError(f"{clauses}: clause block '{name}' is not a member of {CROSS}")
    return Map(tuple(rows), tuple(sets))


def load_known(path: pathlib.Path = KNOWN) -> frozenset[str]:
    if not path.exists():   # without the list every older wording would read as a local customization
        raise MapError(f"{path} is missing; restore it from the plugin")
    return frozenset(path.read_text().split())


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=PLUGIN, capture_output=True, text=True, check=True).stdout


def _revisions(name: str) -> list[str]:
    """Every committed text of templates/<name>, oldest first."""
    path = f"templates/{name}"
    return [_git("show", f"{rev}:{path}") for rev in _git("log", "--reverse", "--format=%H", "--", path).split()]


def record_wordings(path: pathlib.Path = KNOWN, history: bool = False) -> int:
    """Append the hash of every template block wording not yet listed; return how many were appended."""
    if history and _git("rev-parse", "--is-shallow-repository").strip() == "true":
        raise RuntimeError("a shallow clone lacks template history; run `git fetch --unshallow` first")
    upgrade_map = load_map()
    known = set(load_known(path)) if path.exists() else set()
    new: list[str] = []
    for name in TEMPLATE_FILES:
        texts = (_revisions(name) if history else []) + [(PLUGIN / "templates" / name).read_text()]
        for text in texts:
            for where, block in walk(parse(text)):
                digest = wording_hash(block.text)
                if digest not in known and not upgrade_map.is_value_line(where, block.label):
                    known.add(digest)
                    new.append(digest)
    return _append(path, new)


def _append(path: pathlib.Path, new: list[str]) -> int:
    if new:
        old = path.read_bytes() if path.exists() else b""
        with path.open("a") as out:
            out.write(("\n" if old and not old.endswith(b"\n") else "") + "".join(d + "\n" for d in new))
    return len(new)


def record_graphql(path: pathlib.Path = GRAPHQL_KNOWN, history: bool = False) -> int:
    """Append the whole-file hash of the GraphQL reference when it is not yet listed; return how many were appended."""
    name = GRAPHQL.relative_to(PLUGIN).as_posix()
    texts = [GRAPHQL.read_bytes()]
    if history:
        if _git("rev-parse", "--is-shallow-repository").strip() == "true":
            raise RuntimeError("a shallow clone lacks the reference's history; run `git fetch --unshallow` first")
        texts = [subprocess.run(["git", "show", f"{rev}:{name}"], cwd=PLUGIN, capture_output=True, check=True).stdout
                 for rev in _git("log", "--reverse", "--format=%H", "--", name).split()] + texts
    known = load_known(path) if path.exists() else frozenset()
    return _append(path, [d for d in dict.fromkeys(hashlib.sha256(t).hexdigest() for t in texts) if d not in known])


def copy_state(installed: pathlib.Path, reference: pathlib.Path = GRAPHQL, known: pathlib.Path = GRAPHQL_KNOWN) -> str:
    """How an installed copy of the GraphQL reference stands. `older` is an earlier revision nobody edited."""
    listed = load_known(known)
    if installed.is_symlink():
        return "unrecognised"   # a copy would write through the link, wherever it points
    if not installed.exists():
        return "missing"
    data = installed.read_bytes()   # compared byte for byte: a copy with converted line endings reads as unrecognised
    if data == reference.read_bytes():
        return "current"
    return "older" if hashlib.sha256(data).hexdigest() in listed else "unrecognised"

class NotAContract(Exception):
    """The text carries none of the contract template's structure."""


@dataclass
class Difference:
    id: str
    section: str                 # "Working conventions (every session)", "A > B" for a "###" section
    block: str | None            # name_of the template block (the installed one when dropped); None for a whole section
    kind: str                    # absent | differs | replaced-run | dropped
    wording: str | None          # known | unknown for the installed text; None when absent
    rows: list[str]
    added: int                   # words
    removed: int
    installed: str | None
    template: str | None         # None for a value line or a configured block
    lacks: list[str]


def _blocks(section: Section) -> list[Block]:
    """A section's own blocks with text, the section markers left out (they are matched anywhere)."""
    return [b for b in section.items if isinstance(b, Block) and b.text
            and not (b.kind == "marker" and b.label in SECTION_MARKERS)]


def _words(block: Block) -> list[str]:
    return (block.text[ITEM.match(block.text).end():] if block.kind == "item" else block.text).split()


def _align(a: list[Block], b: list[Block]) -> list[tuple[int, int]]:
    """The order-keeping pairs of a and b with the greatest total similarity, each at THRESHOLD or above."""
    sim = [[difflib.SequenceMatcher(None, _words(x), _words(y), autojunk=False).ratio() for y in b] for x in a]
    best = [[0.0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in reversed(range(len(a))):
        for j in reversed(range(len(b))):
            pair = best[i + 1][j + 1] + sim[i][j] if sim[i][j] >= THRESHOLD else -1.0
            best[i][j] = max(pair, best[i + 1][j], best[i][j + 1])
    pairs, i, j = [], 0, 0
    while i < len(a) and j < len(b):
        if sim[i][j] >= THRESHOLD and best[i][j] == best[i + 1][j + 1] + sim[i][j]:
            pairs.append((i, j))
            i, j = i + 1, j + 1
        elif best[i][j] == best[i + 1][j]:
            i += 1
        else:
            j += 1
    return pairs


def _difference(m: Map, section: str, block: str | None, kind: str, wording: str | None,
                installed: str | None, template: str | None, names: list[str], shown: bool = True) -> Difference:
    """names are the block names whose rows and phrases apply; shown is False for a value line or configured block."""
    a, b = normalise(installed or "").split(), normalise(template or "").split()
    same = sum(size for *_, size in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks())
    rows = list(dict.fromkeys(r for n in names for r in m.rows_for(section, n)))
    lacks = []
    if installed is not None:
        flat = " ".join(installed.split())
        phrases = dict.fromkeys(p for n in names for p in m.phrases_for(section, n))
        lacks = [p for p in phrases if " ".join(p.split()) not in flat]
    return Difference("", section, block, kind, wording, rows, len(b) - same, len(a) - same,
                      installed, template if shown else None, lacks)


def _placed(d: Difference, ks: list[int]) -> Difference:
    """Note which of the installed section's blocks the unit is, for apply; not a field, so not in the JSON."""
    d.placed = ks   # type: ignore[attr-defined]
    return d


def _set_rows(m: Map, path: str, section: Section) -> list[str]:
    """Every set that lists a block inside a section, its subsections included."""
    out = []
    for item in section.items:
        if isinstance(item, Section):
            out += _set_rows(m, f"{path} > {item.name}", item)
        elif item.text:
            out += [r for r in m.rows_for(path, name_of(item)) if r.startswith("set: ")]
    return out


def _absent_section(m: Map, path: str, section: Section, leave: frozenset[str] = frozenset()) -> Difference:
    """leave: section markers the contract already holds, or holds the section of; left out of the text."""
    text = (section.head.raw if section.head else "") + "".join(
        i.raw for i in section.items if not (isinstance(i, Block) and i.kind == "marker" and i.label in leave))
    found = _difference(m, path, None, "absent", None, None, text, [""])
    found.rows = list(dict.fromkeys(found.rows + _set_rows(m, path, section)))
    return found


def _fixed(m: Map, path: str, b: Block) -> tuple[str, str | None] | None:
    """A value line's or configured block's kind; these never pair by text."""
    if m.is_value_line(path, b.label):
        return "value line", b.label
    return ("configured block", b.kind) if m.is_configured(path, b) else None


def _copies(ib: list[Block]) -> set[int]:
    """Installed blocks whose label an earlier block of the section has: local additions (decision 37)."""
    return {k for k, b in enumerate(ib) if b.label and any(x.label == b.label for x in ib[:k])}


def _partners(m: Map, path: str, tb: list[Block], ib: list[Block]) -> dict[int, int]:
    """installed index -> template index for the blocks of one section."""
    def fixed(b: Block) -> tuple[str, str | None] | None:
        return _fixed(m, path, b)

    partner: dict[int, int] = {}   # installed index -> template index
    for j, t in enumerate(tb):     # a fixed block pairs with its like; a labelled one by label
        key = fixed(t) or (t.label and ("label", t.label))
        k = next((k for k, b in enumerate(ib) if key and k not in partner
                  and (fixed(b) or (b.label and ("label", b.label))) == key), None)
        if k is not None:
            partner[k] = j
    paired = set(partner.values())
    copies = _copies(ib)
    rest_i = [k for k, b in enumerate(ib) if k not in partner and k not in copies and not fixed(b)]
    rest_t = [j for j, t in enumerate(tb) if j not in paired and not fixed(t)]
    for x, y in _align([ib[k] for k in rest_i], [tb[j] for j in rest_t]):
        partner[rest_i[x]] = rest_t[y]
    return partner


def _compare(m: Map, known: frozenset[str], path: str, tsec: Section, isec: Section) -> list[Difference]:
    """The differences between a template section and the installed section of the same name."""
    tb, ib = _blocks(tsec), _blocks(isec)

    def fixed(b: Block) -> tuple[str, str | None] | None:
        return _fixed(m, path, b)

    partner = _partners(m, path, tb, ib)
    paired = set(partner.values())

    found: list[tuple[tuple[int, int, int], Difference]] = []
    for k, j in partner.items():
        b, t = ib[k], tb[j]
        if not fixed(t) and normalise(b.text) != normalise(t.text):
            wording = "known" if wording_hash(b.text) in known else "unknown"
            found.append(((j, 0, 0), _placed(_difference(m, path, name_of(t), "differs", wording, b.raw, t.raw,
                                                         [name_of(t)]), [k])))

    at = {id(b): n for n, b in enumerate(isec.items)}

    def apart(k: int) -> bool:   # a section marker stands between installed blocks k - 1 and k
        return any(isinstance(x, Block) and x.kind == "marker" and x.label in SECTION_MARKERS
                   for x in isec.items[at[id(ib[k - 1])] + 1:at[id(ib[k])]])

    def runs(indices: list[int], marked: bool = False) -> list[list[int]]:
        out: list[list[int]] = []
        for n in indices:
            if out and out[-1][-1] == n - 1 and not (marked and apart(n)):
                out[-1].append(n)
            else:
                out.append([n])
        return out

    absent = {run[0] - 1: run for run in runs([j for j in range(len(tb)) if j not in paired and not fixed(tb[j])])}
    copies = _copies(ib)
    dropped = [k for k in range(len(ib)) if k not in partner and k not in copies and not fixed(ib[k])
               and wording_hash(ib[k].text) in known]
    for run in runs(dropped, marked=True):
        before = partner.get(run[0] - 1, -1 if run[0] == 0 else None)
        if before in absent:   # the template replaced this run with another at the same place
            trun = absent.pop(before)
            t = tb[trun[0]]
            found.append(((trun[0], 0, 0), _placed(_difference(
                m, path, name_of(t), "replaced-run", "known", "".join(ib[k].raw for k in run),
                "".join(tb[j].raw for j in trun), [name_of(tb[j]) for j in trun]), run)))
            continue
        for k in run:   # after the template partner of the nearest paired block before it
            after = next((partner[p] for p in reversed(range(k)) if p in partner), -1)
            found.append(((after, 1, k), _placed(_difference(m, path, name_of(ib[k]), "dropped", "known", ib[k].raw,
                                                             None, [name_of(ib[k])]), [k])))
    for j in [j for run in absent.values() for j in run] + [j for j in range(len(tb)) if j not in paired and fixed(tb[j])]:
        t = tb[j]
        found.append(((j, 0, 0), _difference(m, path, name_of(t), "absent", None, None, t.raw, [name_of(t)],
                                             shown=not fixed(t))))
    out = [d for _, d in sorted(found, key=lambda pair: pair[0])]

    for child in (s for s in tsec.items if isinstance(s, Section)):
        mine = next((s for s in isec.items if isinstance(s, Section) and s.name == child.name), None)
        where = f"{path} > {child.name}"
        out += _compare(m, known, where, child, mine) if mine else [_absent_section(m, where, child)]
    return out


def _template_origin(isec: Section, tsec: Section, known: frozenset[str]) -> bool:
    """The installed section's opening block is a known wording, or begins with the template's first sentence."""
    opening = next((b for b in isec.items if isinstance(b, Block) and b.text), None)
    if opening is None:
        return False
    first = re.match(r".+?\.(?=\s|$)", normalise(_blocks(tsec)[0].text))
    return wording_hash(opening.text) in known or bool(first and normalise(opening.text).startswith(first[0]))


def _ids(found: list[Difference]) -> None:
    def initials(name: str) -> str:
        return "".join(w[0] for w in re.sub(r"\([^)]*\)", " ", name).lower().split() if w[0].isalnum())

    bases, digests = [], []
    seen: collections.Counter[tuple[str, ...]] = collections.Counter()
    for d in found:
        path = d.section.split(" > ")
        head = "intro" if d.section == "(intro)" else "-".join(initials(p) for p in path)
        words = [re.sub(r"[^a-z0-9]", "", w.lower()) for w in (d.block or "").split()[:2]]
        middle = "-".join(w for w in words if w) if d.block is not None else ""
        bases.append(f"{head}-{middle or 'section'}-")
        inputs = (d.section, d.block or "", d.installed or "", d.template or "")
        seen[inputs] += 1   # a later difference with the same inputs adds its occurrence number
        joined = "\0".join(inputs + ((str(seen[inputs]),) if seen[inputs] > 1 else ()))
        digests.append(hashlib.sha256(joined.encode()).hexdigest())
    ids = [b + h[:4] for b, h in zip(bases, digests)]
    size = 4
    while len(set(ids)) < len(ids):   # lengthen only the ids that clash
        size += 1
        clashes = collections.Counter(ids)
        ids = [b + h[:size] if clashes[i] > 1 else i for i, b, h in zip(ids, bases, digests)]
    for d, i in zip(found, ids):
        d.id = i


def differences(installed: str, *, templates: Templates | None = None,
                upgrade_map: Map | None = None, known: frozenset[str] | None = None) -> list[Difference]:
    """Every difference between an installed contract and the templates, in the template's order."""
    t = templates or Templates.current()
    m = upgrade_map or load_map()
    known = load_known() if known is None else known
    mine, theirs = parse(installed), parse(t.contract)
    markers = {b.label: b for _, b in walk(mine) if b.kind == "marker" and b.label in SECTION_MARKERS}
    if not ({s.name for s in mine[1:]} & {s.name for s in theirs[1:]} or "WAYFINDING-SECTION" in markers):
        raise NotAContract("neither the WAYFINDING-SECTION marker nor any '##' heading of the contract template")
    bodies = {"WAYFINDING-SECTION": t.wayfinding, "SPINE-SECTION": t.spine}
    found: list[Difference] = []
    for tsec in theirs:
        isec = next((s for s in mine if s.name == tsec.name), None)
        held: set[str] = set()   # markers the contract holds, or holds the section of
        marked: list[Difference] = []
        for marker in (b for b in tsec.items if isinstance(b, Block) and b.kind == "marker" and b.label in SECTION_MARKERS):
            name = SECTION_MARKERS[marker.label]
            installed_section = next((s for s in mine if s.name == name), None)
            old = markers.get(marker.label)
            if installed_section is not None or old is not None:
                held.add(marker.label)
            if installed_section is not None:   # the section stands for the marker; a hand-rolled one is left alone
                if marker.label not in bodies:   # Coordination: every line is the repository's own, so none is compared
                    continue
                body = next(s for s in parse(bodies[marker.label]) if s.name == name)
                if _template_origin(installed_section, body, known):
                    marked += _compare(m, known, name, body, installed_section)
                continue
            if old is not None and normalise(old.text) != normalise(marker.text):
                wording = "known" if wording_hash(old.text) in known else "unknown"
                marked.append(_difference(m, tsec.name, marker.label, "differs", wording, old.raw, marker.raw,
                                          [marker.label]))
            elif old is None and marker.label != "WAYFINDING-SECTION" and isec is not None:   # else the section brings it
                marked.append(_difference(m, tsec.name, marker.label, "absent", None, None, marker.raw, [marker.label]))
        if isec is None:
            found.append(_absent_section(m, tsec.name, tsec, frozenset(held)))
        else:
            found += _compare(m, known, tsec.name, tsec, isec)
        found += marked
    _ids(found)
    return found


class Overlap(Exception):
    """Two approved units would rewrite the same text."""


class StaleIds(Exception):
    """Approved ids that no longer resolve: the contract or the templates changed since diff ran."""

    def __init__(self, ids: list[str]):
        super().__init__("ids no longer resolve: " + ", ".join(ids))
        self.ids = ids


@dataclass
class Applied:
    text: str
    written: list[str]           # ids written, in the order given
    agent: list[str]             # approved ids the agent writes (value lines, configured blocks), in the order given
    placeholders: list[str]      # names of every {{PLACEHOLDER}} in what was written, sorted, no repeats


def _text(raw: str) -> str:
    """A block's raw text without its separator, the trailing blank lines."""
    lines = re.findall(r"[^\n]*\n|[^\n]+\Z", raw)
    while lines and _blank(lines[-1]):
        lines.pop()
    return "".join(lines)


def _gap(text: str) -> int:
    """How many blank lines end text, which ends with a line break."""
    lines = re.findall(r"[^\n]*\n", text)
    n = 0
    while n < len(lines) and _blank(lines[-1 - n]):
        n += 1
    return n


def _offsets(sections: list[Section]) -> dict[int, int]:
    """id() of every section and block -> where its raw text starts."""
    at: dict[int, int] = {}
    pos = 0

    def visit(item: Block | Section) -> None:
        nonlocal pos
        at[id(item)] = pos
        if isinstance(item, Section):
            pos += len(item.head.raw) if item.head else 0
            for child in item.items:
                visit(child)
        else:
            pos += len(item.raw)

    for s in sections:
        visit(s)
    return at


def _tree(t: Templates, top: str) -> list[Section]:
    """The template sections a path starting at top is compared against, as differences reads them."""
    marker = next((k for k, v in SECTION_MARKERS.items() if v == top), None)
    bodies = {"WAYFINDING-SECTION": t.wayfinding, "SPINE-SECTION": t.spine}
    if marker and marker not in bodies:   # Coordination: every line is the repository's own, so nothing inside it is compared
        raise ValueError(f"no template is compared inside the {top!r} section")
    return parse(bodies[marker] if marker else t.contract)


def _end(at: dict[int, int], section: Section) -> int:
    """Where a section's own text ends: before the section markers that trail it, which the parser files under it."""
    last = section
    while last.items and isinstance(last.items[-1], Section):
        last = last.items[-1]
    where = at[id(section)] + len(section.raw)
    for item in reversed(last.items):
        if not (item.kind == "marker" and item.label in SECTION_MARKERS):
            break
        where = at[id(item)]
    return where


def _at(sections: list[Section], names: list[str]) -> tuple[list[Section], Section | None]:
    """The sibling sections of the last name, and its section if there is one."""
    siblings, found = sections, None
    for name in names:
        if found is not None:
            siblings = [s for s in found.items if isinstance(s, Section)]
        found = next((s for s in siblings if s.name == name), None)
        if found is None:
            break
    return siblings, found


def _disjoint(edits: list[tuple[int, int, int, int, str]], found: list[Difference]) -> None:
    """Refuse two edits that would rewrite the same text, before anything is written."""
    ordered = sorted(edits)
    for a, b in zip(ordered, ordered[1:]):
        if b[0] < a[1]:
            raise Overlap(f"approved units {found[a[3]].id} and {found[b[3]].id} overlap; nothing written")


def apply_ids(installed: str, ids: Sequence[str], **kwargs) -> Applied:
    """Write the approved units into an installed contract; every other byte stays as it is."""
    t = kwargs.get("templates") or Templates.current()
    m = kwargs["upgrade_map"] = kwargs.get("upgrade_map") or load_map()
    found = differences(installed, **kwargs)
    by_id = {d.id: d for d in found}
    wanted = list(dict.fromkeys(ids))
    stale = [i for i in wanted if i not in by_id]
    if stale:
        raise StaleIds(stale)
    mine = parse(installed)
    at = _offsets(mine)
    nl = "\r\n" if "\r\n" in installed else "\n"
    markers = {b.label: b for _, b in walk(mine) if b.kind == "marker" and b.label in SECTION_MARKERS}
    edits: list[tuple[int, int, int, int, str]] = []   # start, end, insertions first, the diff's order, replacement
    inserts: dict[int, list[tuple[int, str, int]]] = {}   # where -> (the diff's order, unit text, template gap before it)
    written, agent = [], []
    for i in wanted:
        d = by_id[i]
        order = found.index(d)
        if d.template is None and d.kind != "dropped":
            agent.append(i)
            continue
        written.append(i)
        new = (d.template or "").replace("\n", nl)
        names = d.section.split(" > ")
        if d.installed is not None:   # differs, replaced-run, dropped: the installed blocks the pairing named
            placed = getattr(d, "placed", None)   # None only for a section marker, which differences matches by label
            units = [markers[d.block]] if placed is None else [_blocks(_at(mine, names)[1])[k] for k in placed]
            start, last = at[id(units[0])], at[id(units[-1])]
            if d.kind == "dropped":
                edits.append((start, last + len(units[-1].raw), 1, order, ""))
                continue
            old, new = installed[start:last + len(units[-1].text)], _text(new)
            if not old.endswith("\n") and new.endswith(nl):   # the file's missing final newline stays missing
                new = new[:-len(nl)]
            edits.append((start, start + len(old), 1, order, new))
            continue
        template = _tree(t, names[0])
        tparents, tsec = _at(template, names)
        iparents, isec = _at(mine, names)
        if d.block is None:   # an absent section: before the next template section the contract has
            later = tparents[[s.name for s in tparents].index(names[-1]) + 1:]
            nxt = next((s for n in later for s in iparents if s.name == n.name), None)
            unit: Block | Section = tsec
            if nxt is not None:
                where = at[id(nxt)]
            else:   # else at the end of its parent: the file, or the "##" section of a "###"
                parent = _at(mine, names[:-1])[1] if len(names) > 1 else None
                where = _end(at, parent) if parent else len(installed)
                if where < len(installed):   # a marker follows: the template's last subsection ends without a blank line
                    new = _text(new) + nl
        else:   # an absent block: after the installed partner of the nearest earlier template block that has one,
            # or after the installed section that stands for an earlier marker
            items = [b for b in tsec.items if isinstance(b, Block) and b.text]
            tb, ib = _blocks(tsec), _blocks(isec)
            partner = {j: ib[k] for k, j in _partners(m, d.section, tb, ib).items()}
            where = at[id(isec)] + (len(isec.head.raw) if isec.head else 0)
            unit = items[next(n for n, b in enumerate(items) if b.raw == d.template)]
            for b in reversed(items[:items.index(unit)]):
                if b.kind == "marker" and b.label in SECTION_MARKERS:
                    anchor = markers.get(b.label)
                    stands = next((s for s in mine if s.name == SECTION_MARKERS[b.label]), None)
                    if anchor is None and stands is not None and at[id(stands)] > at[id(isec)]:   # one kept earlier draws nothing
                        where = _end(at, stands)
                        break
                else:
                    anchor = partner.get(next(n for n, x in enumerate(tb) if x is b))
                if anchor is not None:
                    where = at[id(anchor)] + len(anchor.raw)
                    break
        wanted_gap = _gap("".join(s.raw for s in template)[:_offsets(template)[id(unit)]])
        inserts.setdefault(where, []).append((order, new, wanted_gap))

    for where, units in inserts.items():   # the units inserted at one point are written as one run, in the diff's order
        run = ""
        units.sort()
        for n, (order, new, wanted_gap) in enumerate(units):
            if where == len(installed) and n == len(units) - 1:   # the end of the file gains no blank line
                new = _text(new)
                if not installed.endswith("\n"):
                    new = new[:-len(nl)]
            before = installed[:where] + run
            if before:   # never a smaller gap before a unit than the template has before it
                gap = _gap(before) if before.endswith("\n") else -1   # -1: the last line has no line break
                new = nl * max(0, wanted_gap - gap) + new
            run += new
        edits.append((where, where, 0, units[0][0], run))

    _disjoint(edits, found)
    out, pos = [], 0
    for start, end, *_, new in sorted(edits):
        out += [installed[pos:start], new]
        pos = end
    out.append(installed[pos:])
    placeholders = sorted({p for e in edits for p in re.findall(r"\{\{([A-Z_]+)\}\}", e[-1])})
    return Applied("".join(out), written, agent, placeholders)


def _replace(path: pathlib.Path, data: bytes) -> None:
    """Write beside the real file, then swap it in, so a failed write leaves the contract as it was."""
    real = path.resolve()
    if not os.access(real, os.W_OK):
        raise PermissionError(f"{real} is not writable")
    fd, tmp = tempfile.mkstemp(dir=real.parent, prefix=f".{real.name}.")
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(data)
        os.chmod(tmp, real.stat().st_mode & 0o7777)
        os.replace(tmp, real)
    except BaseException:
        os.unlink(tmp)
        raise


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    record = commands.add_parser("record-wordings", help="list every current template wording in " + KNOWN.name)
    record.add_argument("--history", action="store_true", help="also list every committed revision's wordings")
    diff = commands.add_parser("diff", help="print as JSON how a contract differs from the templates; writes nothing")
    diff.add_argument("contract", type=pathlib.Path)
    apply = commands.add_parser("apply", help="write the approved differences into a contract, or nothing if any id is stale")
    apply.add_argument("contract", type=pathlib.Path)
    apply.add_argument("--ids", nargs="*", default=[], help="approved ids, separated by spaces or commas")
    copy = commands.add_parser("graphql-copy", help="print how an installed copy of references/graphql.md stands: "
                               "missing, current, older or unrecognised; writes nothing")
    copy.add_argument("installed", type=pathlib.Path)
    listed = commands.add_parser("record-graphql", help="list the current references/graphql.md in " + GRAPHQL_KNOWN.name)
    listed.add_argument("--history", action="store_true", help="also list every committed revision")
    args = parser.parse_args(argv)
    if args.command == "apply":
        ids = [i for arg in args.ids for i in re.split(r"[\s,]+", arg) if i]
        try:
            text = args.contract.read_bytes().decode("utf-8")
            applied = apply_ids(text, ids)
            if applied.text != text:
                _replace(args.contract, applied.text.encode("utf-8"))
        except StaleIds as error:
            print(f"apply: {args.contract}: {error}; nothing written, run diff again", file=sys.stderr)
            return 3
        except (OSError, UnicodeDecodeError, NotAContract, MapError, Overlap) as error:
            print(f"apply: {args.contract}: {error}", file=sys.stderr)
            return 2
        print(json.dumps({"written": applied.written, "agent": applied.agent, "placeholders": applied.placeholders}))
    if args.command == "diff":
        try:
            found = differences(args.contract.read_bytes().decode("utf-8"))
        except (OSError, UnicodeDecodeError, NotAContract, MapError) as error:
            print(f"diff: {args.contract}: {error}", file=sys.stderr)
            return 2
        print(json.dumps([asdict(d) for d in found], indent=2))
    if args.command == "record-wordings":
        try:
            added = record_wordings(history=args.history)
        except (RuntimeError, MapError, subprocess.CalledProcessError) as error:
            print(f"record-wordings: {error}", file=sys.stderr)
            return 1
        print(f"{added} new wordings recorded in {KNOWN.relative_to(PLUGIN)}")
    if args.command == "graphql-copy":
        try:
            print(copy_state(args.installed))
        except (OSError, MapError) as error:
            print(f"graphql-copy: {error}", file=sys.stderr)
            return 2
    if args.command == "record-graphql":
        try:
            added = record_graphql(history=args.history)
        except (RuntimeError, MapError, subprocess.CalledProcessError) as error:
            print(f"record-graphql: {error}", file=sys.stderr)
            return 1
        print(f"{added} new revisions recorded in {GRAPHQL_KNOWN.relative_to(PLUGIN)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
