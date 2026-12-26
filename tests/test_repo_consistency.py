"""Checks that facts the repository states in more than one place still agree.

Each test reads the owner of a fact (a manifest, a skill's invocation policy, a template,
setup's step headings) and the prose that repeats or cites it. They catch a release that
misses a version field or the changelog, a policy list that drifts from the policies, a
template placeholder or marker its renderer no longer matches, and a cited setup step that
no longer exists. They do not read the instructions for meaning.
"""

import json
import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SETUP = ROOT / "skills/setup-linear-tracking/SKILL.md"
SKILLS = sorted(p.parent.name for p in (ROOT / "skills").glob("*/SKILL.md"))
# what agents read: every skill and reference
PROSE = sorted(p for d in ("skills", "references") for p in (ROOT / d).rglob("*.md"))
# how the docs name each skill that Codex runs only on request
EXPLICIT_ONLY = {"setup-linear-tracking": "setup", "migrate-linear-tracking": "migration",
                 "setup-spine": "spine setup", "validate-linear-settings": "settings validation",
                 "coordinate-sessions": "session coordination"}
PLACEHOLDER = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def read(path):
    return (ROOT / path).read_text()


def versions(node):
    """Every value under a "version" key, at any depth."""
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "version":
                yield value
            else:
                yield from versions(value)
    elif isinstance(node, list):
        for child in node:
            yield from versions(child)


def implicit(skill):
    """Whether Codex may start the skill unasked; None when the skill ships no policy."""
    path = ROOT / "skills" / skill / "agents/openai.yaml"
    if not path.exists():
        return None
    return re.search(r"(?m)^\s*allow_implicit_invocation:\s*(true|false)\s*$", path.read_text()).group(1) == "true"


class VersionTest(unittest.TestCase):
    def test_version_fields_equal_the_newest_changelog_entry(self):
        newest = re.search(r"(?m)^## (\S+)", read("CHANGELOG.md")).group(1)  # the first entry, whatever it is
        for name, fields in ((".claude-plugin/plugin.json", 1), (".codex-plugin/plugin.json", 1),
                             (".claude-plugin/marketplace.json", 2)):
            self.assertEqual(list(versions(json.loads(read(name)))), [newest] * fields, name)


class InvocationPolicyTest(unittest.TestCase):
    def test_docs_list_the_skills_codex_runs_only_on_request(self):
        self.assertEqual({s for s in SKILLS if implicit(s) is False}, set(EXPLICIT_ONLY))
        names = list(EXPLICIT_ONLY.values())
        listed = "(?<!, )" + re.escape(", ".join(names[:-1]) + ", and " + names[-1]) + r" \w+ explicit"
        for path in ("docs/guide.md", "tests/README.md", "tests/lifecycle-scenarios.md"):
            self.assertRegex(read(path).lower(), listed, path)

    def test_docs_say_the_lifecycle_skill_may_start_unasked(self):
        self.assertIs(implicit("linear-tracking"), True)
        for path in ("tests/README.md", "tests/lifecycle-scenarios.md"):
            self.assertRegex(read(path), r"lifecycle( skill)? permits implicit invocation", path)

    def test_two_skills_disable_model_invocation(self):
        disabled = {s for s in SKILLS if re.search(r"(?m)^disable-model-invocation:\s*true\s*$",
                                                   read(f"skills/{s}/SKILL.md").split("\n---", 1)[0])}
        self.assertEqual(disabled, {"validate-linear-settings", "coordinate-sessions"})
        self.assertIn("settings validation and session coordination additionally disable model invocation "
                      "in Claude frontmatter", read("docs/guide.md"))
        for path in PROSE:
            for line in path.read_text().splitlines():
                if re.search(r"not model[- ]invocable", line):
                    named = {s for s in SKILLS if re.search(rf"(?<![\w-]){s}(?![\w-])", line)}
                    self.assertTrue(named and named <= disabled, f"{path.relative_to(ROOT)}: {line[:100]}")


class TemplateTest(unittest.TestCase):
    def test_each_placeholder_is_named_where_its_template_is_rendered(self):
        defined = set()
        for template in sorted((ROOT / "templates").glob("*.md")):
            placeholders = set(PLACEHOLDER.findall(template.read_text()))
            defined |= placeholders
            named = {p for path in PROSE if f"templates/{template.name}" in path.read_text()
                     for p in PLACEHOLDER.findall(path.read_text())}
            self.assertEqual(placeholders - named, set(), template.name)
        self.assertTrue(defined)
        for path in PROSE:
            self.assertEqual(set(PLACEHOLDER.findall(path.read_text())) - defined, set(), path.relative_to(ROOT))

    def test_each_agents_block_has_one_marker_pair_that_agents_are_told_to_find(self):
        blocks = sorted((ROOT / "templates").glob("*.agents.md"))
        self.assertTrue(blocks)
        for template in blocks:
            markers = re.findall(r"<!-- ([\w-]+):(begin|end)\b", template.read_text())
            self.assertEqual([kind for _, kind in markers], ["begin", "end"], template.name)
            name = markers[0][0]
            self.assertEqual(name, markers[1][0], template.name)
            forms = (f"<!-- {name}:", f"`{name}` markers")
            self.assertTrue(any(form in path.read_text() for path in PROSE for form in forms), template.name)


class SetupCitationTest(unittest.TestCase):
    def test_cited_setup_steps_exist(self):
        steps = dict(re.findall(r"(?m)^### (\w+)\. (.+)$", SETUP.read_text()))
        numbers, titles = [], []
        for path in PROSE:
            text, where = path.read_text(), str(path.relative_to(ROOT))
            # setup cites its own steps as "step 5b"; everything else says "setup step 5b" or "setup's step 5b"
            cited = r"\bsteps? (\d+[a-z]?)" if path == SETUP else r"\bsetup(?:['\u2019]s)? steps? (\d+[a-z]?)"
            numbers += [(where, number) for number in re.findall(cited, text, re.I)]
            titles += [(where, title) for title in re.findall(r'\bsetup, "([^"]+)"', text)]
        self.assertTrue(numbers and titles)
        for where, number in numbers:
            self.assertIn(number, steps, f"{where} cites setup step {number}")
        for where, title in titles:
            self.assertIn(title, steps.values(), f'{where} cites setup, "{title}"')


if __name__ == "__main__":
    unittest.main()
