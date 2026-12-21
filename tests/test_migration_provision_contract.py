"""Phrase-level checks on the migration skill's Provision step and the text that leans on it.

These catch a provisioning write that the manifest proposes and Execute never makes, a
setup citation that no longer resolves, and a missing failure rule. They do not read the
instructions for meaning or exercise Linear.
"""

import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
SKILL = (ROOT / "skills/migrate-linear-tracking/SKILL.md").read_text()
SETUP = (ROOT / "skills/setup-linear-tracking/SKILL.md").read_text()
RETRO = (ROOT / "references/migrate-retrofit.md").read_text()
MAP = (ROOT / "references/contract-upgrade.md").read_text()


def step(name):
    """One numbered Execute step: from its bold name to the next numbered step or section."""
    start = SKILL.index(f"**{name}**")
    return SKILL[start:re.compile(r"(?m)^(\d+\. \*\*|## )").search(SKILL, start).start()]


class ProvisionStepTest(unittest.TestCase):
    def setUp(self):
        self.step = step("Provision.")

    def test_lists_every_linear_write_projects_first(self):
        order = ("The home project", "each folder project", "Labels and the Needs Human state",
                 "Stage states and the scope label", "Promotion path statuses")
        for name in order:
            self.assertIn(name, self.step)
        at = [self.step.index(name) for name in order]
        self.assertEqual(at, sorted(at))
        self.assertIn("writes to Linear only what this list names", self.step)

    def test_cites_setup_by_heading_title(self):
        for title in ("Confirm team and project", "Offer folder projects",
                      "Provision labels and the Needs Human state", "Offer release tracking",
                      "Configure the promotion path"):
            self.assertIn(f'"{title}"', self.step)
            self.assertRegex(SETUP, rf"(?m)^### \w+\. {re.escape(title)}$")
        self.assertNotRegex(self.step, r"\b(steps?|setup) \d")
        self.assertIn("Every other setup step is answered by the approved manifest", self.step)

    def test_a_project_that_cannot_be_created_stops_the_run_before_a_file(self):
        self.assertIn("If a project, home or folder, cannot be confirmed or created, stop the run here: "
                      "write no file, import nothing, backfill nothing", self.step)
        self.assertIn("carries the name and id from Provision, and no project is created in this step",
                      step("Write the go-forward config."))
        report = SKILL[SKILL.index("## 5. Report"):]
        self.assertIn("A project, home or folder, that could not be confirmed or created is fatal", report)

    def test_folder_project_creation_is_proposed_at_inventory_and_made_in_provision(self):
        adding = RETRO[RETRO.index("**Adding or removing a folder project:**"):]
        adding = adding[:adding.index("\n")]
        self.assertNotIn("or create it with approval", adding)
        self.assertIn("propose creating it (Execute's Provision step creates it once approved)", adding)

    def test_stage_states_cover_a_remap_on_a_contract_already_on(self):
        self.assertIn("only when release tracking is on after this run", self.step)
        self.assertNotIn("was approved on", self.step)

    def test_the_gate_lists_what_provision_may_create(self):
        confirm = SKILL[SKILL.index("## 3. Confirm"):SKILL.index("## 4. Execute")]
        self.assertIn("with the creation of its project when it does not exist yet", confirm)
        self.assertIn("each path status to create", confirm)
        self.assertIn("declining one without mapping its step to an existing state declines the path", confirm)

    def test_a_path_status_that_cannot_be_created_is_a_declined_path(self):
        self.assertIn("create each path status the gate approved creating", self.step)
        self.assertIn("is a declined path", self.step)
        self.assertIn("no multi-row path section", self.step)
        self.assertIn("the one-row path stays", self.step)
        # the literal has one home, the upgrade map; the step points at it
        self.assertIn("the item's `SYNC-TODO` line (the promotion path row's literal in "
                      "`references/contract-upgrade.md`)", self.step)
        self.assertIn("unchanged, with the status that could not be created named beside it", self.step)
        self.assertIn("the entry branch is the default branch for the rest of the run", self.step)
        self.assertIn("| promotion path text |", MAP)
        self.assertIn("`SYNC-TODO: promotion path not configured`", MAP)


class SpinePointerTest(unittest.TestCase):
    def test_migration_asks_and_runs_the_sibling_skill_as_setup_does(self):
        pointer = step("Point at the spine.")
        self.assertNotIn("not model-invocable", SKILL)
        self.assertIn("ask your human partner whether this repo should have a project spine", pointer)
        self.assertIn("If yes, run the sibling `setup-spine` skill", pointer)
        self.assertIn("If yes, run the sibling `setup-spine` skill", SETUP)


if __name__ == "__main__":
    unittest.main()
