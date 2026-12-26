# Session Coordination. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the `coordinate-sessions` skill and the opt-in `## Coordination` contract section, with the lease script copied from harness-plugin, so several sessions can work one repository without colliding.

**Architecture:**

- One release, one pull request, one issue (`buck-0x/bubblemech-spine` issue 29), as settled question 8 decided. Ten tasks, one commit each, on branch `brad/29-coordinate-sessions`; the PR closes the issue with `Fixes #29`.
- The lease script arrives first and is pinned by a test before any prose depends on it (Task 1). Everything else is Markdown: one new reference that owns the rules (`references/coordination.md`), one section template, four conditional additions to the lifecycle skill, the coordinator skill, and the setup, migration, and validation steps that install and check the section.
- The contract upgrade script learns one new marker and nothing else. It never compares or writes inside an installed Coordination section, because every line of that section is a value your human partner gave (Task 6 says why this is the smallest fit to how issue 25 was resolved).
- Three contract rules apply to every session through `linear-tracking` whenever the section is present; only the dispatch loop lives in the new skill. A contract without the section behaves exactly as today.

**Tech Stack:** Markdown skills, templates, and references; one vendored bash 3.2 script (`templates/agent-lease.sh`); Python 3.10 standard-library `unittest` tests; `git` and `gh` in scratch repositories for the acceptance scenarios.

**Spec:** `docs/specs/2026-12-11-session-coordination-design.md`, approved 2026-12-23, on `main` at `55c33e1`. "Decision N" below is that spec's numbering. Read its "Terms", "Decisions", "Lease interface" (the table and "How this plugin uses the contract"), "File shapes", and "Error handling" before any task; this plan cites them and does not restate them.

**Out of this plan:** everything under the spec's "Out of scope" and "Left out, and why"; any change to `orient-spine`, `amend-spine`, the status Action, or the spine merge gate; any edit to `templates/agent-lease.sh` after it is copied; anything from a private repository.

## Global Constraints

- **Checked against** `origin/main` at `4ba88a3` (plugin 0.14.0). Line numbers below are from `55c33e1`; `4ba88a3` added the spec freeze check and shifted lines in the setup and migration skills, the guide, and `tests/README.md`, so find each cited place by its text and re-read it before editing.
- **The lease script is copied, never edited.** Source: `buck-0x/harness-plugin` at merge commit `d5a7e32`, path `skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh`, git blob `f625a90ebe88716e5e4321ff5bd9773906af589f`. The copy is `templates/agent-lease.sh`, mode 755. A test fails if its blob id differs.
- **Python 3.10 or later, standard library only.** CI runs the suite on 3.10 and 3.13 on Ubuntu; the lease tests must also pass under macOS `/bin/bash` 3.2.
- **No em dash** in any file this plan writes; use a colon or a semicolon. The `UNVERIFIED` and `N/A` literals that already carry one are not touched.
- **No private names.** No consuming project, organization, issue identifier, or local absolute path goes into this repository. Examples use `ENG-142`, `Dana`, `migrations`, `staging`.
- **Both agents.** Invocation examples follow the README convention: `$bubblemech-spine:coordinate-sessions` in Codex, `/coordinate-sessions` in Claude Code.
- **Exact strings.** Copy these character for character wherever they appear:
  - Skill and section: `coordinate-sessions`, `## Coordination`, `### Standing authority`, `### Shared resources`, `COORDINATION-SECTION`
  - The one-line stop: `No Coordination section in this repository's contract; run migrate-linear-tracking to add one.`
  - Lease names and holders: `resource:coordinator`, `resource:<name>`, `coordinator:<token>`
  - Result codes: `ok`, `already_applied`, `lease_held`, `lease_expired`, `not_a_repo`, `error`
  - Operations: `take`, `heartbeat`, `renew`, `release`, `list`
  - Outcome words: `done`, `done-with-concerns`, `blocked`, `needs-context`
  - Stop points: `PR ready`, `merged`
  - Brief fields, in order: `Task:`, `Repository:`, `Base:`, `Head:`, `Scope:`, `Depends on:`, `Shared resources:`, `Local resources:`, `Checks:`, `Authority:`, `Stop at:`, `Stop and return if:`, `Return:`
  - Result fields, in order: `Result:`, `Issue:`, `PR:`, `Stopped at:`, `Checks:`, `Leases:`, `Concerns:`, `Next:`
  - Section lines: `Max workers`, `Lease script`, `Coordinator seat`, `Local resources`, `Always ask`
  - Placeholders: `{{MAX_WORKERS}}`, `{{LEASE_SCRIPT}}`, `{{LOCAL_RESOURCES}}`, `{{ALWAYS_ASK}}`, `{{STANDING_AUTHORITY}}`, `{{SHARED_RESOURCES}}`
  - Empty renderings: `None granted.` for the authority list; `none` for local resources and always-ask
  - The grant line: `Authority: <grant> (<who>, <YYYY-MM-DD>)`
  - Defaults: `Max workers` 4; seat `--ttl 3600 --max 43200`; resource row TTL `30m`; installed path `scripts/agent-lease.sh`
- **Cell grammar** for a TTL or Max cell and the seat line: a whole number followed by `m` or `h` (`30m`, `4h`). A session converts `m` by 60 and `h` by 3600. A maximum over `24h`, a TTL over its maximum, or a cell in any other form is invalid.
- **Resource names:** `^[a-z0-9-]+$`, at most 191 characters, never `coordinator`.
- **Verification for every task:** `python3 -m unittest discover -s tests` and `git diff --check`. The suite takes one to three minutes; run it in the background.

## Review Focus

Each line names an input the spec implies but does not test, and the task whose tests now pin it.

1. **Two sessions take one name at the same instant.** Exactly one is granted. Task 1, `test_concurrent_takes_grant_one`.
2. **A hand-edited section with a cell nobody can convert** (`half an hour`, a maximum of `48h`, a TTL over its maximum, a name with a capital). A session treats the row as having no working lease (decision 16) and says which cell; validation reports `FAIL`. Task 2 pins the rule in the reference; Task 8 pins the validation row.
3. **A `meta` with a tab or a newline** (a PR title pasted in). The script answers `error`, exit 2, and grants nothing. Task 1 pins the script; Task 2 pins that a session passes the PR URL or a few plain words, never a title.
4. **A result block that is missing, cut short, or has an unknown outcome word.** The coordinator treats it as a worker that ended without a result (decision 8): not accepted, reported, and briefed again only if it started that worker in this run. Task 5.
5. **A `Lease script:` path that no longer exists, lost its execute bit, or contains a space.** A session quotes the path and, when it cannot run it, says which of the three it found (decision 16). Task 2 pins the command form; Task 1 pins exit behavior through a path with a space.

## Questions for your human partner

Each has a default the plan follows unless answered otherwise.

1. **A session with no issue that needs a declared resource.** The spec makes the holder the issue identifier and says nothing for work with no issue. Default: the session asks which issue applies, as `linear-tracking` already does for an ambiguous issue; with nobody to answer it does not touch the resource. It never invents a holder.
2. **Who runs the Codex checks.** "Open before building" items 2 (Codex half), 3, and 4 (Codex half) need a Codex session; item 5 needs a scratch repository with harness-plugin installed, and harness-plugin's gate is still changing in its draft PR 5. Default: the executor runs what a Claude Code session can, records the rest as not run in `tests/coordination-validation.md` and in the PR, and the skill keeps host-neutral wording (decision 5), so nothing in it depends on the unverified mechanisms.
3. **Version.** Default: 0.15.0, a minor release, since it adds a skill and an opt-in section and changes nothing for an installed contract.

## File Structure

| File | Responsibility |
|---|---|
| `templates/agent-lease.sh` (new, vendored) | The lease script, upstream's bytes. |
| `tests/test_agent_lease.py` (new) | The spec's interface table as a test of the copied script. |
| `references/coordination.md` (new) | The one copy of the rules: authority and always-ask, the lease procedure, local resources, the brief and the result, the section's line grammar, the script's source. |
| `templates/coordination-section.linear.md` (new) | The section, as the spec's "File shapes" gives it. |
| `skills/linear-tracking/SKILL.md` | Four conditional additions. |
| `references/fundamentals.md` | A short "Coordination" section. |
| `skills/coordinate-sessions/SKILL.md`, `skills/coordinate-sessions/agents/openai.yaml` (new) | The dispatch loop. |
| `templates/issue-tracker.linear.md`, `scripts/contract_upgrade.py`, `scripts/known-wordings.txt`, `references/contract-upgrade.md` | The new marker line, and the script and map that propose it to existing contracts. |
| `skills/setup-linear-tracking/SKILL.md` | Step 5f and step 6's rendering and copy. |
| `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md` | Four manifest items. |
| `skills/validate-linear-settings/SKILL.md`, `references/settings-validation.md` | Two local rows. |
| `tests/test_coordination_contract.py` (new) | Every fixed string above, spelled one way, where it must appear. |
| `tests/test_repo_consistency.py`, `tests/test_contract_upgrade.py` | Updated expectations: a fifth explicit-only skill, a second skill that disables model invocation, a third marker. |
| `tests/coordination-scenarios.md`, `tests/coordination-validation.md` (new), `tests/README.md` | Scenarios and what was actually run. |
| `README.md`, `docs/guide.md`, `CONTRIBUTING.md`, `CHANGELOG.md`, the three manifests | Docs and the release. |

---

### Task 1: The lease script and its test

**Files:**
- Create: `templates/agent-lease.sh`, `tests/test_agent_lease.py`

**Interfaces:**
- Produces: `templates/agent-lease.sh` with blob id `f625a90ebe88716e5e4321ff5bd9773906af589f`. Later tasks cite that id and the source commit `d5a7e32`.

- [ ] **Step 1: Write the test file with its harness and the blob test**

```python
"""The lease script (templates/agent-lease.sh) against the interface table of
docs/specs/2026-12-11-session-coordination-design.md, "Lease interface".
Every test builds a real repository with two linked worktrees in a temporary directory."""

SCRIPT = ROOT / "templates/agent-lease.sh"
BLOB = "f625a90ebe88716e5e4321ff5bd9773906af589f"

class LeaseCase(unittest.TestCase):
    def setUp(self):
        # self.repo, self.wt_a, self.wt_b: a repository with one commit and two `git worktree add` trees
        # self.bin: a directory first on PATH holding a `date` stub; self.clock: the file it prints for `+%s`
        # self.env: {"PATH": f"{self.bin}:{os.environ['PATH']}", "HOME": <the temporary directory>} and nothing else
    def tick(self, seconds): ...          # move the stub clock forward
    def lease(self, *args, cwd=None, env=None):
        """Run the script; return (exit code, the result line's fields as a list, or [] with no line)."""
    def listing(self, cwd=None, env=None):
        """Run `list`; return (exit code, a list of nine-field lists)."""

class CopyTest(unittest.TestCase):
    def test_the_copy_is_upstreams_bytes_and_is_executable(self):
        self.assertEqual(subprocess.run(["git", "hash-object", str(SCRIPT)], capture_output=True, text=True).stdout.strip(), BLOB)
        self.assertTrue(os.access(SCRIPT, os.X_OK))
```

The `date` stub prints the clock file for the argument `+%s` and exits 1 for anything else, so no test sleeps. The environment is minimal on purpose: the caller's shell must not leak variables into a test, and no captured environment value is ever printed.

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest tests.test_agent_lease -v`
Expected: `CopyTest` fails, the file does not exist.

- [ ] **Step 3: Copy the script by blob id**

In any clone of `buck-0x/harness-plugin` that has `d5a7e32` fetched (read only; change nothing there):

```bash
git -C <harness-plugin clone> cat-file blob f625a90ebe88716e5e4321ff5bd9773906af589f > templates/agent-lease.sh
```

```bash
chmod 755 templates/agent-lease.sh
```

```bash
git -C <harness-plugin clone> ls-tree d5a7e32 skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh
```

Expected: the `ls-tree` line shows blob `f625a90ebe88716e5e4321ff5bd9773906af589f`, and `CopyTest` passes. If the blob at `d5a7e32` differs, stop and report; do not copy another.

- [ ] **Step 4: Add the interface tests, one method per row below, then run them**

Seat values in these tests are `--ttl 60 --max 600` unless a row says otherwise; `A` and `B` are the holders `ENG-1` and `ENG-2`; the name is `resource:migrations`.

| Test | Calls | Asserts |
|---|---|---|
| `test_take_then_second_take_is_refused` | A takes; B takes from the other worktree | `ok` exit 0; then `lease_held` exit 1 with holder `ENG-1` and A's worktree in field 5 |
| `test_take_by_the_holder_renews_nothing` | A takes; tick 30; A takes; `list` | `already_applied` exit 0; heartbeat-at equals claimed-at |
| `test_heartbeat` | A takes; tick 30; A heartbeats; B heartbeats | `ok`, heartbeat-at moved by 30; B gets `lease_held` exit 1 |
| `test_expiry_and_takeover` | A takes; tick 61; A heartbeats; B takes; A heartbeats | `lease_expired` exit 1; `ok` with previous holder `ENG-1`; then `lease_held` |
| `test_renew_outlives_the_first_maximum` | A takes `--ttl 60 --max 100`; tick 50, heartbeat, tick 40, renew; tick 50, heartbeat, tick 40; heartbeat | every call `ok`, at 180 seconds after the take |
| `test_renew_is_refused_like_heartbeat` | A takes; B renews; tick 61; A renews | `lease_held`; `lease_expired` |
| `test_release` | A takes; B releases; A releases; A releases; a release on a name never taken | `lease_held` exit 1; `ok`; `already_applied`; `already_applied` |
| `test_list` | none; one live; one expired after tick 61; one released | exit 0 each time; zero lines; nine fields with `live`; `expired`; released not listed; lines sorted by name |
| `test_usage_errors_exit_2` | outside a repository; `--max 86401`; `--ttl 0`; `--ttl 601 --max 600`; a name `bad name` | exit 2 each; code `not_a_repo` for the first and `error` for the rest; the refused name is `-` in the line, never echoed |
| `test_meta_with_a_tab_or_newline_is_refused` (Review Focus 3) | A takes with `--meta "a\tb"`, then with a newline | exit 2 `error`; `list` is empty |
| `test_a_bad_current_record_is_an_error` | take, then rewrite the newest record file under `agent-leases/` three ways: `format=9`, a `name=` of another lease, the file renamed to number `0` | every operation exits 2 `error`; `list` prints nothing and exits 2 |
| `test_one_directory_for_every_worktree` | A takes in worktree a; `list` from worktree b, from the main tree, and with `-C <worktree a>` from outside | all three show the lease; the directory is `<git common dir>/agent-leases` |
| `test_the_callers_environment_does_not_change_an_answer` | A takes; B takes with `GIT_DIR` set to another repository; again with `CDPATH=/tmp`; again through `bash -c` with `date() { echo 0; }; export -f date`; again with `SHELLOPTS=noglob` in the environment, followed there by A's heartbeat and a `list` | `lease_held` every time; the other repository has no `agent-leases`; under `noglob` the heartbeat is `ok` and `list` shows the lease `live` |
| `test_names_differing_only_in_case_are_two_leases` | A takes `resource:Db`; B takes `resource:db`; `list` | both `ok`; two lines |
| `test_an_unreadable_lease_directory_is_an_error` (skip when `os.geteuid() == 0`) | A takes; `chmod 000` the directory; B takes; `list`; restore the mode | exit 2 `error`; `list` prints nothing and exits 2 |
| `test_a_failing_clock_grants_nothing` | A takes; replace the stub with one that exits 1; B takes, A heartbeats, A releases, `list`; restore; `list` | exit 2 `error` each; `list` prints nothing; afterwards the record is byte-identical and still `live` |
| `test_a_path_with_a_space` (Review Focus 5) | copy the script to `<tmp>/my scripts/agent-lease.sh`; take through it | `ok` |
| `test_concurrent_takes_grant_one` (Review Focus 1) | five rounds; in each, ten holders take one fresh name at once (`subprocess.Popen`) | exactly one `ok` and nine `lease_held` per round |
| `test_git_housekeeping_leaves_the_directory` ("Open before building" item 6) | A takes; `git gc --prune=now`; `git worktree prune` | `list` still shows the lease |

Run: `python3 -m unittest tests.test_agent_lease -v`
Expected: all pass. A failure here is a finding about the script, not a reason to change the script or weaken the row: stop, report the row and the script's output, and wait.

- [ ] **Step 5: Run the whole suite and the whitespace check, then commit**

```bash
git add templates/agent-lease.sh tests/test_agent_lease.py
git commit -m "Add the lease script from harness-plugin d5a7e32 and its interface test (#29)"
```

---

### Task 2: The reference and the section template

**Files:**
- Create: `references/coordination.md`, `templates/coordination-section.linear.md`, `tests/test_coordination_contract.py`

**Interfaces:**
- Produces: the section headings of `references/coordination.md`, which every later task cites by name: "Standing authority", "What always stops for a person", "Shared resources and the lease", "Local resources", "The task brief", "The result", "The section's lines", "The lease script".

- [ ] **Step 1: Write the failing contract test for this task's files**

```python
REFERENCE, SECTION = ROOT / "references/coordination.md", ROOT / "templates/coordination-section.linear.md"

def section_of(path, heading):
    """The text from the heading line titled `heading`, at any level, up to the next heading of the same or a higher level."""
BRIEF = ["Task:", "Repository:", "Base:", "Head:", "Scope:", "Depends on:", "Shared resources:",
         "Local resources:", "Checks:", "Authority:", "Stop at:", "Stop and return if:", "Return:"]
RESULT = ["Result:", "Issue:", "PR:", "Stopped at:", "Checks:", "Leases:", "Concerns:", "Next:"]
OUTCOMES = ["done", "done-with-concerns", "blocked", "needs-context"]
CODES = ["ok", "already_applied", "lease_held", "lease_expired", "not_a_repo", "error"]
PLACEHOLDERS = {"{{MAX_WORKERS}}", "{{LEASE_SCRIPT}}", "{{LOCAL_RESOURCES}}", "{{ALWAYS_ASK}}",
                "{{STANDING_AUTHORITY}}", "{{SHARED_RESOURCES}}"}

class ReferenceTest(unittest.TestCase):
    def test_the_brief_and_result_blocks_hold_their_fields_in_order(self):
        # the first fenced block under "The task brief" starts its lines with BRIEF, in order;
        # the first under "The result" with RESULT; "Result:" lists OUTCOMES joined by " | "
    def test_every_code_and_operation_is_named(self): ...          # CODES and the five operations, each in backticks
    def test_the_always_ask_list_has_the_specs_eight_items(self): ...   # eight list items under "What always stops for a person"
    def test_the_fixed_stop_list_has_five_items(self): ...
    def test_the_source_of_the_script_is_recorded(self):
        text = REFERENCE.read_text()
        for word in ("d5a7e32", "f625a90ebe88716e5e4321ff5bd9773906af589f",
                     "skills/harness-scaffold/assets/harness-skeleton/hooks/scripts/lease.sh"):
            self.assertIn(word, text)
    def test_a_cell_nobody_can_convert_is_no_working_lease(self):   # Review Focus 2
        self.assertRegex(REFERENCE.read_text(), r"whole number followed by `m` or `h`")
        self.assertIn("is treated as no working lease", REFERENCE.read_text())
    def test_meta_is_a_url_or_plain_words(self):                    # Review Focus 3
        self.assertIn("never a title", REFERENCE.read_text())
    def test_the_script_is_run_quoted_against_the_target(self):     # Review Focus 5
        self.assertIn('"<target root>/<lease script>" -C "<target root>"', REFERENCE.read_text())

class SectionTemplateTest(unittest.TestCase):
    def test_the_template_is_the_specs_shape(self):
        text = SECTION.read_text()
        self.assertEqual(set(re.findall(r"\{\{[A-Z_]+\}\}", text)), PLACEHOLDERS)
        self.assertIn("- Coordinator seat: TTL `60m`, max `12h`", text)
        self.assertIn("| Name | Guards | Take before | Hold until | TTL | Max |", text)

class NoEmDashTest(unittest.TestCase):
    def test_no_em_dash_in_the_new_files(self): ...   # every file this plan creates, as each comes to exist
```

- [ ] **Step 2: Run it and see it fail**

Run: `python3 -m unittest tests.test_coordination_contract -v`
Expected: every test errors on a missing file.

- [ ] **Step 3: Write `templates/coordination-section.linear.md`**

The fenced block under the spec's "File shapes", character for character, with nothing added.

- [ ] **Step 4: Write `references/coordination.md`**

Open with one paragraph: who reads it (`linear-tracking` whenever the contract has the section, `coordinate-sessions`, setup, migration, validation), and that a contract without `## Coordination` makes every rule here inert. Then these sections, each written from the spec decision named, in the spec's words where it gives them:

| Section | Source | Must contain |
|---|---|---|
| Standing authority | Decision 12 | the baseline list; the three places read narrowest first; the grant line `Authority: <grant> (<who>, <YYYY-MM-DD>)`; who may write each |
| What always stops for a person | Decision 13 | the eight items as one list; "A grant never widens itself"; that a host's permission prompt is outside all of it |
| Shared resources and the lease | Decisions 14 and 16, and "How this plugin uses the contract" | the command form `"<target root>/<lease script>" -C "<target root>" take resource:<name> <issue ID> --ttl <seconds> --max <seconds> --meta <PR URL or a few plain words, never a title>`; Take, Refused, Hold, Release, Take the slot late, Between number chosen and merged; that a session never calls `renew` on a resource lease; that a release is never retried; that a call with no result line is an error whatever it exits with; the three ways a script can be unavailable (missing, not executable, refused) and that the session says which; the default answer to question 1 above |
| Local resources | Decision 17 | derive from the issue number; a session without a brief derives the same way |
| The task brief | Decision 9 | the fenced block; the four bullets; the fixed stop list as five list items |
| The result | Decision 10 | the fenced block; the four outcome words; "A result is a report, not proof" |
| The section's lines | "File shapes", "Values" | each line's meaning and default; the cell grammar as "a whole number followed by `m` or `h`"; that an invalid cell, name, or seat line "is treated as no working lease" for that row or seat, and the session says which cell |
| The lease script | Decision 15, "Lease interface" | source repository, commit `d5a7e32`, upstream path, the full blob id; the result line's five fields and `list`'s nine; exit 0, 1, 2; that the file is never edited here and how to check a copy (`git hash-object`); the limits (one clone, one machine; hard links) |

Do not restate the spec's history of the script's fixes or its review status; those are the spec's. Cite setup as "setup" with no step number here: `SetupCitationTest` fails on a step that does not exist until Task 7.

- [ ] **Step 5: Run the tests, the suite, and the whitespace check**

`tests/test_repo_consistency.py` will fail `test_each_placeholder_is_named_where_its_template_is_rendered` until Task 7 names the placeholders in setup. Make it pass now, in the reference's "The section's lines", by naming `templates/coordination-section.linear.md` and each of the six placeholders with what renders it.

- [ ] **Step 6: Commit**

```bash
git add references/coordination.md templates/coordination-section.linear.md tests/test_coordination_contract.py
git commit -m "Add the coordination reference and section template (#29)"
```

The marker in the contract template waits for Task 6, where the upgrade script learns it in the same commit, so the suite passes after every task.

---

### Task 3: Fundamentals

**Files:**
- Modify: `references/fundamentals.md` (a new `## Coordination` section between "Project spine" and "Lifecycle skill and activation", line 89)
- Test: `tests/test_coordination_contract.py`

- [ ] **Step 1: Add the failing test**

```python
def test_fundamentals_states_the_three_rules_and_that_they_are_opt_in(self):
    text = section_of(ROOT / "references/fundamentals.md", "Coordination")
    for phrase in ("## Coordination", "standing authority", "shared resource", "local resource",
                   "references/coordination.md", "A contract without the section behaves as before"):
        self.assertIn(phrase, text)
    self.assertNotIn("\u2014", text)
```

- [ ] **Step 2: Run it and see it fail**

- [ ] **Step 3: Write the section**

At most eight lines: the section's presence in the contract turns three rules on for every session (standing authority read before any question, a lease on each declared shared resource, local resources derived per issue); `coordinate-sessions` adds one dispatcher on top and runs only on request; nothing is enforced by a hook, and a missing lease stops only the step that needs the resource; no new Linear state, label, or record. End with "A contract without the section behaves as before." Point at `references/coordination.md` for the procedures.

- [ ] **Step 4: Run the tests; commit**

```bash
git add references/fundamentals.md tests/test_coordination_contract.py
git commit -m "State the coordination rules in fundamentals (#29)"
```

---

### Task 4: The lifecycle skill's four additions

**Files:**
- Modify: `skills/linear-tracking/SKILL.md:16` (Establish context, item 3's end, or a new item 6), `:26` (Start work row), `:27` (Stop for input row), `:40` (Finish once)
- Test: `tests/test_coordination_contract.py`

**Interfaces:**
- Consumes: the section names of `references/coordination.md` from Task 2.

- [ ] **Step 1: Add the failing test**

```python
LIFECYCLE = ROOT / "skills/linear-tracking/SKILL.md"

def test_the_lifecycle_additions_are_each_conditional_on_the_section(self):
    text = LIFECYCLE.read_text()
    for sentence in ADDITIONS:          # the four texts of Step 3, exactly
        self.assertIn(sentence, text)
        self.assertIn("`## Coordination` section", sentence)
```

- [ ] **Step 2: Run it and see it fail**

- [ ] **Step 3: Insert the four additions, word for word**

1. A new item 6 under "Establish context":

    > 6. When the contract has a `## Coordination` section, read it and the plugin's `references/coordination.md` (two directories up from this skill), and apply that reference at the boundaries below. A contract without the section changes nothing here: no standing authority, no lease, no result block. A task brief from `coordinate-sessions` gives the issue, the exact base and head, the scope, and the stop point; re-read the issue as always, since the brief copies no acceptance criteria.

2. Appended to the "Start work" row:

    > When the contract has a `## Coordination` section, cut the branch from the brief's `Base` SHA when there is a brief, and before the step a "Shared resources" row names in its "Take before" cell, take that row's lease as `references/coordination.md`, "Shared resources and the lease", describes; a refused take or a script that cannot run stops only that step.

3. Prepended to the "Stop for input" row's Required action cell:

    > When the contract has a `## Coordination` section, first check standing authority (`references/coordination.md`, "Standing authority"): the baseline, the contract's list, an `Authority:` line on the issue or its parent, and an existing answer in the comments. Stop only for what none of them covers or for anything under "What always stops for a person". A held lease or a brief that is wrong is not a question for a person: it is `blocked` or `needs-context` in the result.

4. A new paragraph at the end of "Finish once":

    > When the contract has a `## Coordination` section, heartbeat each lease you hold immediately before the effect it guards (the merge, the deploy command) and do not perform the effect on a refusal; release each lease when its row's "Hold until" is true and anything still held at finish. Merge your own PR only when a standing grant covers merging; otherwise stop at `PR ready`. When you were started with a task brief, end your last message with the result block of `references/coordination.md`, "The result".

- [ ] **Step 4: Run the tests; commit**

`tests/test_contract_upgrade.py` checks the runtime-guard phrases still exist in this file; none of them is touched.

```bash
git add skills/linear-tracking/SKILL.md tests/test_coordination_contract.py
git commit -m "Apply the coordination rules at the lifecycle boundaries (#29)"
```

---

### Task 5: The coordinator skill

**Files:**
- Create: `skills/coordinate-sessions/SKILL.md`, `skills/coordinate-sessions/agents/openai.yaml`
- Modify: `.claude-plugin/plugin.json` (the `skills` array), `tests/test_repo_consistency.py:22-23,73-78`, `docs/guide.md:105`, `tests/README.md:9`, `tests/lifecycle-scenarios.md:87`
- Test: `tests/test_coordination_contract.py`, `tests/test_repo_consistency.py`

- [ ] **Step 1: Update the consistency tests and add the skill tests, failing**

In `tests/test_repo_consistency.py`:

```python
EXPLICIT_ONLY = {"setup-linear-tracking": "setup", "migrate-linear-tracking": "migration",
                 "setup-spine": "spine setup", "validate-linear-settings": "settings validation",
                 "coordinate-sessions": "session coordination"}
```

Rename `test_only_settings_validation_disables_model_invocation` to `test_two_skills_disable_model_invocation`; its set becomes `{"validate-linear-settings", "coordinate-sessions"}` and its guide sentence becomes `settings validation and session coordination additionally disable model invocation in Claude frontmatter`.

In `tests/test_coordination_contract.py`:

```python
SKILL = ROOT / "skills/coordinate-sessions/SKILL.md"
STOP = "No Coordination section in this repository's contract; run migrate-linear-tracking to add one."

class SkillTest(unittest.TestCase):
    def test_frontmatter(self):
        head = SKILL.read_text().split("\n---", 1)[0]
        self.assertRegex(head, r"(?m)^name: coordinate-sessions$")
        self.assertRegex(head, r"(?m)^disable-model-invocation: true$")
    def test_fixed_strings(self):
        text = SKILL.read_text()
        for word in (STOP, "resource:coordinator", "coordinator:<token>", "--ttl 3600 --max 43200",
                     "references/coordination.md", "references/target-repo.md", *OUTCOMES):
            self.assertIn(word, text)
    def test_the_loop_has_seven_steps_in_order(self): ...        # numbered 1 to 7 under "## The loop"
    def test_a_result_that_cannot_be_read_is_no_result(self):    # Review Focus 4
        self.assertIn("is treated as a worker that ended without a result", SKILL.read_text())
    def test_the_skill_names_no_host_tool(self):
        for word in ("Task tool", "subagent_type", "start_session"):
            self.assertNotIn(word, SKILL.read_text())
    def test_claude_lists_the_skill(self):
        self.assertIn("./skills/coordinate-sessions", json.loads((ROOT / ".claude-plugin/plugin.json").read_text())["skills"])
```

- [ ] **Step 2: Run them and see them fail**

- [ ] **Step 3: Write `skills/coordinate-sessions/agents/openai.yaml`**

```yaml
interface:
  display_name: "Coordinate Sessions"
  short_description: "Dispatch and check parallel agent sessions in one repository"

policy:
  allow_implicit_invocation: false
```

- [ ] **Step 4: Write `skills/coordinate-sessions/SKILL.md`**

Frontmatter: `name: coordinate-sessions`; a `description` that begins "Use when the user asks to coordinate, dispatch, or run several agent sessions on one repository's Linear issues"; `disable-model-invocation: true`. Then, in this order, each from the spec decision named, about 120 lines in all:

| Section | Source | Must contain |
|---|---|---|
| Opening and announce line | Decisions 2, 4 | "Run only when your human partner asks"; the announce line states the holder id; it writes no code |
| `## Before anything else` | Decisions 3, 4, 6, 16 | resolve the target by `references/target-repo.md`, "Each skill's opening step"; read the contract; the one-line stop, exactly; take `resource:coordinator` with `--ttl 3600 --max 43200` (or the section's seat line, converted) as `coordinator:<token>`; each of the three seat outcomes; any exit 2 dispatches nothing |
| `## The loop` | Decision 7 | its seven steps, numbered, with the dispatchable test of step 4 as one sentence and "a ceiling, not a target" |
| `## The brief` | Decision 9 | points at `references/coordination.md`, "The task brief", and says how each field is filled: `Base` from a fetch at dispatch, `Authority` copied with its source, `Stop at` following authority |
| `## Results` | Decision 10, Review Focus 4 | read the PR's head SHA and check state from GitHub and the issue from Linear before accepting; a mismatch is reported with both values; "A result block that is missing, cut short, or carries an outcome word outside the four is treated as a worker that ended without a result"; what the coordinator does for each of the four words |
| `## Starting a worker` | Decision 5 | the way the host offers, each worker in its own worktree under the repository's worktree rules; where the host offers nothing, print the brief; a task whose brief names a shared resource goes only to a worktree of this clone |
| `## What the coordinator never does` | Decision 8 | the list, and the one exception for a worker it started in this run |
| `## Report and end` | Decision 7 step 7, "Error handling" | PRs awaiting merge, issues blocked and on whom, mismatches, tickets that land elsewhere, live leases; release the seat; Linear unreachable dispatches nothing new |
| `## Common Mistakes` | the other skills' table form | waiting in a loop on a held seat; reclaiming a live lease; setting a worker's status; writing an `Authority:` line from anything but a person's words; accepting a result unread |

Write every command in the `-C <target root>` form and never as a `cd`.

- [ ] **Step 5: Register the skill and update the three sentences**

- `.claude-plugin/plugin.json`: append `"./skills/coordinate-sessions"` to `skills`.
- `docs/guide.md:105`: "Setup, migration, spine setup, settings validation, and session coordination are explicit-only in Codex through their `agents/openai.yaml` invocation policies. Their instructions also require a user request in both agents; settings validation and session coordination additionally disable model invocation in Claude frontmatter."
- `tests/README.md:9` and `tests/lifecycle-scenarios.md:87`: the same five names in the same order, in each sentence's own grammar ("Confirm setup, migration, spine setup, settings validation, and session coordination require explicit invocation"; "... remain explicit-only").

- [ ] **Step 6: Run the tests; commit**

```bash
git add skills/coordinate-sessions .claude-plugin/plugin.json tests/test_repo_consistency.py tests/test_coordination_contract.py docs/guide.md tests/README.md tests/lifecycle-scenarios.md
git commit -m "Add the coordinate-sessions skill (#29)"
```

---

### Task 6: The upgrade script learns the marker

**Files:**
- Modify: `templates/issue-tracker.linear.md:302` (insert after the `SPINE-SECTION` marker line and its blank line), `scripts/contract_upgrade.py:44,777-803`, `scripts/known-wordings.txt`, `references/contract-upgrade.md:84` (two new map rows after it), `tests/test_contract_upgrade.py:162,494-500` and every expectation over an older fixture
- Test: `tests/test_contract_upgrade.py`

**Why only the marker.** Issue 25 was resolved by the map in `references/contract-upgrade.md` and the default rule: an absent template unit is proposed without anyone listing it. The marker therefore reaches conformant contracts by that rule once the script knows it is a section marker. The section itself is different from Spine and Wayfinding operations: all five of its lines, its authority list, and its table are your human partner's answers, and its two placeholder-only blocks have no installed partner the comparison could pair. So the script treats an installed `## Coordination` section as standing for the marker and compares nothing inside it; the section template is not added to `TEMPLATE_FILES`.

- [ ] **Step 1: Write the failing tests**

```python
def test_the_marker_follows_the_spine_marker(self):
    markers = re.findall(r"(?m)^<!-- ([A-Z-]+-SECTION):", TEMPLATE.read_text())
    self.assertEqual(markers, ["WAYFINDING-SECTION", "SPINE-SECTION", "COORDINATION-SECTION"])

def test_the_coordination_marker(self):
    line = next(l for l in CURRENT.splitlines() if l.startswith("<!-- COORDINATION-SECTION"))
    bare = CURRENT.replace(line + "\n\n", "")
    self.assertEqual([(d.block, d.kind) for d in cu.differences(bare)], [("COORDINATION-SECTION", "absent")])
    section = "## Coordination\n\n- Max workers: `4`\n- Lease script: `scripts/agent-lease.sh`\n\n### Shared resources\n\n| Name | Guards | Take before | Hold until | TTL | Max |\n|---|---|---|---|---|---|\n"
    self.assertEqual(cu.differences(CURRENT.replace(line + "\n", section)), [])       # the section stands for the marker
    self.assertEqual(cu.differences(CURRENT.replace(line, line + "\n\n" + section)), [])  # marker and section: nothing either

def test_applying_the_marker_puts_it_after_the_spine_marker(self):
    # apply_ids(bare, [the id]) returns text whose "-SECTION" comment lines are, in order,
    # WAYFINDING-SECTION, SPINE-SECTION, COORDINATION-SECTION, and a second diff of it is empty
```

Change line 162's expected list to `["WAYFINDING-SECTION", "SPINE-SECTION", "COORDINATION-SECTION"]`, and `test_markers`'s regular expression to strip only the Spine and Wayfinding markers, as its name for them says.

- [ ] **Step 2: Run them and see them fail**

- [ ] **Step 3: Add the marker to `templates/issue-tracker.linear.md`**

One line after the `SPINE-SECTION` marker, followed by a blank line:

```markdown
<!-- COORDINATION-SECTION: repos where several agent sessions work at once replace this marker with the "Coordination" section. Fresh setup: setup-linear-tracking step 5f instantiates the bubblemech-spine plugin's templates/coordination-section.linear.md. Retrofit: migrate-linear-tracking offers it. -->
```

- [ ] **Step 4: Change the script**

- `SECTION_MARKERS` gains `"COORDINATION-SECTION": "Coordination"`.
- In `differences`, a marker in `SECTION_MARKERS` with no section template body (only this one) is handled beside the two that have one: the installed contract holds it when it has the marker or a `## Coordination` section; an installed section is never compared; a marker in other wording is `differs`; neither marker nor section, with the enclosing template section installed, is `absent`, as line 800 does for `SPINE-SECTION`.
- Nothing else changes: `Templates`, `TEMPLATE_FILES`, `template_sections`, and `_tree` keep two section templates.

- [ ] **Step 5: Add the map rows to `references/contract-upgrade.md`**

After line 84:

```markdown
| absence is valid | Retiring specs and plans | COORDINATION-SECTION | | | | | Absent when the Coordination section is installed; still proposed when the contract has neither the section nor the marker. |
| never rewrite | Coordination | | Always. | | | | Every line is a repository value or a grant your human partner gave. Migration's own coordination item writes the section (`references/migrate-retrofit.md`); the script compares and writes nothing in it. |
```

In "Blocks", line 14's last sentence gains: "The Coordination section has a marker and no block names: nothing inside it is compared."

- [ ] **Step 6: Record the wording**

Run: `python3 scripts/contract_upgrade.py record-wordings`
Expected: `scripts/known-wordings.txt` gains one hash, the marker's.

- [ ] **Step 7: Update expectations over older fixtures**

Every test that lists the exact differences of a fixture rendered before this release now sees one more: `("COORDINATION-SECTION", "absent")`, default add. Add it to each such list; change no fixture file. Run the suite to find them.

- [ ] **Step 8: Run the tests; commit**

```bash
git add templates/issue-tracker.linear.md scripts/contract_upgrade.py scripts/known-wordings.txt references/contract-upgrade.md tests/test_contract_upgrade.py
git commit -m "Propose the coordination marker to existing contracts (#29)"
```

---

### Task 7: Setup offers coordination

**Files:**
- Modify: `skills/setup-linear-tracking/SKILL.md` (a new `### 5f. Offer coordination` after line 87; step 6 items 1 and 5; "Common Mistakes")
- Test: `tests/test_coordination_contract.py`

- [ ] **Step 1: Add the failing test**

```python
SETUP = ROOT / "skills/setup-linear-tracking/SKILL.md"

class SetupTest(unittest.TestCase):
    def test_step_5f_asks_the_specs_questions_in_order(self):
        step = section_of(SETUP, "5f. Offer coordination")
        asked = ["merge your own PR", "automated reviewer", "approved parent", "always be asked",
                 "shared resources", "collides", "Max workers", "scripts/agent-lease.sh"]
        self.assertEqual(sorted(asked, key=step.index), asked)
        self.assertIn("Default no", step)
    def test_step_6_names_every_placeholder_and_installs_the_script(self):
        text = SETUP.read_text()
        for word in (*PLACEHOLDERS, "templates/coordination-section.linear.md", "COORDINATION-SECTION",
                     "templates/agent-lease.sh", "chmod +x", "None granted."):
            self.assertIn(word, text)
    def test_setup_refuses_an_invalid_row(self):
        for phrase in ("over 24 hours", "TTL over its maximum", "`coordinator` is reserved"):
            self.assertIn(phrase, section_of(SETUP, "5f. Offer coordination"))
```

- [ ] **Step 2: Run it and see it fail**

- [ ] **Step 3: Write step 5f**

Read `references/coordination.md` first. Ask whether several agent sessions work this repository at once. Default no: leave the marker, install nothing, ask nothing more. On yes, ask in this order and record each answer for step 6 (spec, "A newly configured repository"):

1. The three proposed grants, each a separate yes or no, and any other grant in your human partner's words. Assume none. Each accepted grant is recorded with who answered and today's date.
2. What must always be asked first in this repository, beyond the fixed list.
3. Which shared resources exist, one row each. Setup may point at candidates it sees (a migrations directory, a deploy workflow) and adds only what is confirmed. Refuse a row whose maximum is over 24 hours, whose TTL is over its maximum, whose cells are not a whole number followed by `m` or `h`, or whose name is not lowercase letters, digits, and hyphens; `coordinator` is reserved. Default TTL `30m`.
4. What collides locally between worktrees, suggesting values derived from the issue number.
5. The worker ceiling, `Max workers`, default 4.
6. The lease script's path, default `scripts/agent-lease.sh`.

- [ ] **Step 4: Extend step 6**

- Item 1 gains a paragraph beside the wayfinding one: if step 5f was yes, replace the `COORDINATION-SECTION` comment marker with the full body of `templates/coordination-section.linear.md`, substituting `{{MAX_WORKERS}}`, `{{LEASE_SCRIPT}}`, `{{LOCAL_RESOURCES}}` (the rule, or `none`), `{{ALWAYS_ASK}}` (the additions, or `none`), `{{STANDING_AUTHORITY}}` (one `- <grant> (<who>, <date>)` line per grant, or `None granted.`), and `{{SHARED_RESOURCES}}` (the rows, or no row); if no, leave the marker in place.
- A new item after the Action's: copy `<plugin>/templates/agent-lease.sh` to the recorded path under the target root, `chmod +x` it, and check `git hash-object` gives the id `references/coordination.md` records.
- Item 5's `git add` block gains `git add <lease script path> # only when step 5f was yes, with the contract`.
- Setup changes no CI and no repository setting for this.

- [ ] **Step 5: Add two rows to "Common Mistakes"**

"Deleting the COORDINATION-SECTION marker when coordination is declined | Leave the marker; a later opt-in and migration depend on it" and "Writing a grant nobody answered | The authority list holds only your human partner's answers, each with who and when".

- [ ] **Step 6: Run the tests; commit**

From here on a skill or reference may cite "setup step 5f"; Task 8 does.

```bash
git add skills/setup-linear-tracking/SKILL.md tests/test_coordination_contract.py
git commit -m "Setup offers the Coordination section and installs the lease script (#29)"
```

---

### Task 8: Migration and validation

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md` (Inventory, after line 74's list; Execute step 2 and its `git add` block at line 127), `references/migrate-retrofit.md` (Detection, after line 23; Merge rules, after line 55), `skills/validate-linear-settings/SKILL.md:20` (step 4's list of rows), `references/settings-validation.md` (two rows after line 23), `tests/settings-validation-scenarios.md`
- Test: `tests/test_coordination_contract.py`

- [ ] **Step 1: Add the failing tests**

```python
class MigrationTest(unittest.TestCase):
    def test_the_four_items(self):
        text = (ROOT / "references/migrate-retrofit.md").read_text()
        for phrase in ("COORDINATION-SECTION", "both or neither", "defaulting to no",
                       "ls-files 'SKILL.md' '*/SKILL.md'", "docs/agents/coordination-*.md",
                       "never rewrites or deletes", "adds no `SYNC-TODO`"):
            self.assertIn(phrase, text)
    def test_the_skill_carries_the_items_into_the_manifest(self):
        text = (ROOT / "skills/migrate-linear-tracking/SKILL.md").read_text()
        self.assertIn("**Coordination, every lane.**", text)
        self.assertIn("setup step 5f", text)

class ValidationTest(unittest.TestCase):
    def test_two_local_rows(self):
        text = (ROOT / "references/settings-validation.md").read_text()
        self.assertIn("| Coordination section / local |", text)
        self.assertIn("| Lease script / local |", text)
        for row in (r for r in text.splitlines() if r.startswith(("| Coordination section / local", "| Lease script / local"))):
            self.assertIn("`N/A`", row)
```

- [ ] **Step 2: Run them and see them fail**

- [ ] **Step 3: Write the retrofit reference's Detection bullet, "Coordination"**

Independently of every other lane, four items (spec, "A repository configured by an earlier release"):

- **The marker.** A conformant contract with neither the section nor the marker gets it through `diff`, as an ordinary absent unit (`references/contract-upgrade.md`). Nothing to add here.
- **The section and the lease script, one item, both or neither, defaulting to no.** Ask setup step 5f's questions at the gate. On yes, render the section at the marker and install the script as setup step 6 does.
- **An installed lease script that differs.** When the contract has the section, compare the copy on the entry branch as fetched (`git -C <target root> rev-parse <remote>/<entry branch>:<lease script path>`) with `git hash-object <plugin>/templates/agent-lease.sh`; a difference is one replacement proposal, landed by the Landing order item's rule. A missing file or one that is not executable is the same proposal.
- **A repository's own coordinator: a report, never a write.** List tracked skills whose directory name begins `coordinate` (`git -C <target root> ls-files 'SKILL.md' '*/SKILL.md'`, then the parent directory's name) and files matching `docs/agents/coordination-*.md`. The manifest names them, says the section would overlap them, and leaves the choice of which governs to your human partner. Migration never rewrites or deletes them; an approved section is written beside them.

A declined section leaves the contract as it was and adds no `SYNC-TODO`.

- [ ] **Step 4: Write the Merge rules bullet**

A hand-rolled adapter gets the `COORDINATION-SECTION` marker through the merge skeleton, at the template's position; a section it already has under the heading `## Coordination` is preserved verbatim and reported as the repository's own.

- [ ] **Step 5: Extend the migration skill**

- Inventory: a paragraph "**Coordination, every lane.**", beside the spec freeze check's, that reads the retrofit reference's Coordination item, adds its lines to the manifest, and says the opt-in asks the questions of setup step 5f.
- Execute step 2: the approved section and script are written with the adapter; the `git add` block gains `git add <lease script path> # only an approved or replaced lease script`.

- [ ] **Step 6: Add the validation rows and the scenario**

In `references/settings-validation.md`, after the `API key variable / local` row:

```markdown
| Coordination section / local | When the contract has a `## Coordination` section: the five lines are present; `Max workers` is a whole number of 1 or more; the seat line and every Shared resources row use a whole number followed by `m` or `h`, with no maximum over `24h` and no TTL over its maximum; every row has six cells; names are lowercase letters, digits, and hyphens, unique, and not `coordinator`; no `{{` remains | No section: `N/A`. Any violation: `FAIL`, naming the line or the row and the cell. An empty table and `None granted.` are valid. |
| Lease script / local | When the contract has the section: the file its `Lease script` line names exists, is executable, and `git hash-object` of it equals that of the plugin's `templates/agent-lease.sh` | No section: `N/A`. Missing or not executable: `FAIL`. A different id: `WARN`, with the next step "run migrate-linear-tracking, which proposes the replacement". |
```

`skills/validate-linear-settings/SKILL.md` step 4 names "the coordination rows" in its list. `tests/settings-validation-scenarios.md` gains one scenario in the file's own form: a section with a `48h` maximum and a script whose execute bit is removed gives one `FAIL` on each row, and a contract without the section gives `N/A` on both.

- [ ] **Step 7: Run the tests; commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md references/migrate-retrofit.md skills/validate-linear-settings/SKILL.md references/settings-validation.md tests/settings-validation-scenarios.md tests/test_coordination_contract.py
git commit -m "Migration offers coordination; validation checks the section and the script (#29)"
```

---

### Task 9: Documentation and scenarios

**Files:**
- Create: `tests/coordination-scenarios.md`
- Modify: `README.md` (Quick start table near line 59, Skills list near line 78, "What it changes" at line 80, the guide row at line 104), `docs/guide.md` (Repository layout at line 5; a new `## Coordinating sessions` before "Escalation path", line 187), `tests/README.md` (after the last scenario), `tests/test_target_repo_contract.py`, `CONTRIBUTING.md` (the table at line 16 and "Making a change"), the three manifests' description strings, `docs/specs/2026-12-11-session-coordination-design.md` ("Deviations" only)
- Test: `tests/test_coordination_contract.py`

- [ ] **Step 1: Add the failing test**

```python
class DocsTest(unittest.TestCase):
    def test_the_docs_name_the_skill_in_both_agents(self):
        for path in ("README.md", "tests/README.md"):
            text = (ROOT / path).read_text()
            self.assertIn("/coordinate-sessions", text, path)
            self.assertIn("$bubblemech-spine:coordinate-sessions", text, path)
    def test_the_guide_gives_the_steps_a_person_takes(self):
        text = section_of(ROOT / "docs/guide.md", "Coordinating sessions")
        for phrase in ("release resource:", "agent-leases", "cancel superseded runs", "harness-plugin", "one clone on one machine"):
            self.assertIn(phrase, text)
    def test_scenarios_45_to_55_are_listed(self):
        text = (ROOT / "tests/README.md").read_text()
        self.assertEqual(re.findall(r"(?m)^(4[5-9]|5[0-5])\. ", text), [str(n) for n in range(45, 56)])
    def test_fixed_strings_are_spelled_one_way_everywhere(self):
        # in every file this plan creates or modifies: no "lease-held", "needs context", "done with concerns",
        # "PR-ready", "coordinate-session " (singular), or "Co-ordination"
```

- [ ] **Step 2: Run it and see it fail**

- [ ] **Step 3: Write the docs**

- **README:** a Quick start row "Coordinate several sessions | `/coordinate-sessions` | `$bubblemech-spine:coordinate-sessions`"; a Skills bullet in the list's form; under "What it changes", that an opted-in repository gains the `## Coordination` section and `scripts/agent-lease.sh`, and nothing otherwise; "session coordination" in the guide row.
- **Guide, `## Coordinating sessions`:** what the section turns on and that it is opt-in; how to release a stuck lease by hand (`"<lease script>" list`, then `"<lease script>" release resource:<name> <holder>` with the holder `list` shows), and that the leases live in `agent-leases` under the git common directory; the two CI practices as advice the plugin installs nothing for (cancel superseded runs per PR; name databases and ports per run); repositories that also use harness-plugin (one lease directory, both see each other's leases, a harness role session goes through harness-plugin's own script); the limit: a lease covers one clone on one machine, so cloud sessions and other clones are not seen; what to do when a sandbox refuses the script (allow writes under the repository's git common directory, or tell the session it is the only one).
- **Guide, Repository layout:** the new files.
- **`tests/README.md`:** a heading "Session coordination acceptance:" and the spec's eleven scenarios, renumbered 45 to 55 in the spec's order, each tagged as the neighbouring lists are; the packaging sentence already updated in Task 5. `tests/test_target_repo_contract.py` asserts the scenario numbers are `range(1, 45)`: change it to `range(1, 56)`.
- **`tests/coordination-scenarios.md`:** the same eleven, expanded into steps and expected observations, tagged `unit`, `simulated`, or `live`, in the form of `tests/cross-repo-scenarios.md`.
- **CONTRIBUTING:** `templates/agent-lease.sh` is upstream's file, copied by blob id and pinned by a test; a change to it is a new copy from a named harness-plugin commit, never an edit.
- **Manifests:** "session coordination" added to each description's list of skills.
- **Spec, "Deviations":** replace "None recorded; implementation has not started." with two bullets: the acceptance scenarios are numbered 45 to 55, because 41 to 44 were taken on `main` after the draft; and migration proposes the marker through the contract upgrade map (issue 25's resolution), with the script comparing nothing inside an installed section. Touch nothing else in the spec.

- [ ] **Step 4: Run the tests; commit**

```bash
git add README.md docs/guide.md tests/README.md tests/test_target_repo_contract.py tests/coordination-scenarios.md CONTRIBUTING.md .claude-plugin .codex-plugin docs/specs/2026-12-11-session-coordination-design.md tests/test_coordination_contract.py
git commit -m "Document session coordination and list its scenarios (#29)"
```

---

### Task 10: Validation record and release

**Files:**
- Create: `tests/coordination-validation.md`
- Modify: `CHANGELOG.md`, `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`

- [ ] **Step 1: Run what this environment can and record it**

`tests/coordination-validation.md`, in the form of `tests/cross-repo-validation.md`: one row per "Open before building" item and per scenario 45 to 55, with the date, the agent and version, what was run, and the result. Record separately what was simulated and what was live. For this plan's executor in Claude Code:

| Item | Run here | How |
|---|---|---|
| 1, the interface table | yes | `python3 -m unittest tests.test_agent_lease -v`, on macOS bash 3.2 here and on Ubuntu in CI |
| 2, sandboxed writes, Claude Code half | yes | the same test file, run from a linked worktree in a sandboxed session; record the Claude Code version |
| 2, Codex half; 3; 4, Codex half | no | needs a Codex session; record as not run |
| 4, Claude Code half | yes | record which mechanisms started a worker in its own worktree and returned its last message |
| 5, the upstream gate | no | needs a scratch repository with harness-plugin; its gate is changing in its draft PR 5; record as not run and name the harness-plugin commit it should be run against |
| 6, git housekeeping | yes | `test_git_housekeeping_leaves_the_directory` |
| Scenarios 45, 48, 51, 53, 54 | simulated | a scratch repository and the scenario file's steps, without a live Linear project where the step allows it |
| Scenarios 46, 47, 49, 50, 52 | live only | need a scratch Linear project and several sessions; record what was and was not run |
| Scenario 55 | no | needs harness-plugin's leases installed in a scratch clone |

Never mark a row passed that was not run. A row not run says who can run it and what it needs.

- [ ] **Step 2: Bump the version and write the changelog entry**

`0.15.0` in the four version fields. The entry, in the changelog's voice, says: the new skill and that it runs only on request; the opt-in section and its three rules for every session; the lease script, where it comes from, and that it is installed only with the section; setup step 5f; what migration proposes; the two validation rows; and "An installed contract needs no change. A repository opts in through setup or migration."

- [ ] **Step 3: Run every check**

```bash
python3 -m unittest discover -s tests
```

```bash
git diff --check origin/main...HEAD
```

```bash
python3 -c "import json,sys; [json.load(open(p)) for p in ('.claude-plugin/plugin.json','.codex-plugin/plugin.json','.claude-plugin/marketplace.json','.agents/plugins/marketplace.json')]"
```

Expected: all tests pass; no whitespace error; the four manifests parse. Then read the diff once against the spec's "Architecture" table, row by row.

- [ ] **Step 4: Commit, and stop before pushing**

```bash
git add tests/coordination-validation.md CHANGELOG.md .claude-plugin .codex-plugin
git commit -m "Release 0.15.0: session coordination (#29)"
```

Pushing, opening the PR (`Fixes #29`), and merging are your human partner's call. The PR description lists which checks ran and which did not, from `tests/coordination-validation.md`.

---

## Spec coverage

| Spec section | Task |
|---|---|
| Decisions 1, 15; "Lease interface"; "Testing", `test_agent_lease.py` | 1 |
| Decisions 9, 10, 12, 13, 14, 16, 17 as rules; "File shapes", the section template | 2 |
| "Review against fundamentals"; Architecture row `references/fundamentals.md` | 3 |
| Decision 2's worker layer; decision 11; Architecture row `skills/linear-tracking/SKILL.md` | 4 |
| Decisions 3 to 8; "Error handling"; packaging | 5 |
| "File shapes", the marker; "Existing repositories", the marker; issue 25's resolution | 6 |
| "A newly configured repository" | 7 |
| "A repository configured by an earlier release"; Architecture row for validation | 8 |
| Architecture row for the docs; acceptance scenarios; "Testing", `coordination-scenarios.md` | 9 |
| "Open before building"; `coordination-validation.md`; the release | 10 |
| "Considered and rejected", "Left out, and why", "Out of scope" | none: nothing is built for them, and no task adds a run file, a hook, a worker skill, or a CI template |
