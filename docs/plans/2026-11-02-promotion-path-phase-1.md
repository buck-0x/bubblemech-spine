# Promotion path, phase 1: statuses without people. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Ship the status Action and the contract, lifecycle, setup, migration, and validation changes that keep every merge, promotion, and release status in Linear correct without a person, per the spec's phase 1.

**Architecture:**
- **The script.** A single standard-library Python script, `templates/status_action.py`, holds the whole reconciliation rule. It is copied into consuming repositories next to a rendered workflow, `templates/status-action.yml`, as `validate-spine.py` is today.
- **Text changes.** Markdown edits to the contract template, references, and skills key existing rules to "merged" and "closed", move entry-branch rules off the default branch, and teach setup, migration, and validation about the path and the Action.
- **Contract tests.** Phrase-level tests in `tests/test_promotion_path_contract.py` pin the text changes, in the style of `tests/test_completion_scope_contract.py`.

**Tech Stack:** Python 3.10+ standard library (`unittest`, `urllib`, `subprocess`, `dataclasses`, `fnmatch`, `re`, `json`); git; GitHub Actions; Linear GraphQL API with OAuth client credentials; Markdown.

**Spec:** `docs/specs/2026-10-27-promotion-path-design.md` (approved 2026-11-02). Background: `docs/research/2026-10-30-linear-ai-tools.md`.

**Out of this plan (phase 2, its own plan and PR):**
- session-side reconciliation before decisions (spec section 6, "Before a decision");
- orientation's "Awaiting promotion" list and its path warnings;
- the optional link check.

## Global Constraints

- **Script:**
  - standard library only;
  - one file, `templates/status_action.py`, installed as `.github/scripts/status_action.py`;
  - the workflow template is `templates/status-action.yml`, installed as `.github/workflows/status-action.yml`.
- **Linear access:**
  - OAuth client credentials with scope exactly `read,issues:create`;
  - a token requested at the start of each run, and requested again once on a 401;
  - the configured team granted to the app explicitly, public or private.
- **GitHub access:**
  - the token is read-only for contents, pull requests, deployments, and actions;
  - checkout uses `persist-credentials: false`;
  - third-party actions are pinned by commit SHA.
- **Workflow behavior:**
  - schedule every 6 hours;
  - default lookback 30 days;
  - one concurrency group that never cancels a run in progress;
  - every run is a full sweep, reading the script and contract from the entry branch's tip.
- **What the Action writes:**
  - forward only, never past the evidence;
  - only statuses, path records, and the Ready for Dev line;
  - never assignments, comments, Needs Human, or release stages beyond Ready for Dev;
  - never touches release-scope issues (except Ready for Dev), completed issues, or canceled issues.
- **Job summary:** names issues by identifier and status only, never by title or person.
- **Report strings** (exact). One issue can carry several reports in a run. `<days>` is whole days before the run's `now`, rounded down.
  - From the spec:
    - `path evidence unavailable: <ID>`
    - `path held: <ID> (moved back to <status>)`
    - `path ahead of evidence: <ID>`
    - `path evidence off-path: <ID> (PR #<number> into <branch>, merged <days> days ago)`: the spec's string, with the age it asks for inside the parentheses
    - `spans repositories: paths disagree: <ID>`
    - `spans repositories: <ID> (no record from <repository>)`
    - `parent ahead of sub-issues: <ID>`
    - the session repair line `Status repaired to <status>: <cause>`
  - Plan-chosen, since the spec names no string:
    - `path not advanced: <ID> (at <status>)`, for an issue at a status the guards will not move from (Needs Human, another `started` state, a release stage)
    - `path open PR: <ID> (PR #<number>, open <days> days)`, for an open closing-linked PR that holds an issue back
    - `parent sub-issues all canceled: <ID>`
    - `Ready for Dev not recorded: <ID> (<reason>)`, where `<reason>` is `no release evidence block`, `Ready for Dev unmapped`, `stage already set`, or `<dependency ID> at <status>`
    - `status changed during write: <ID> (now <status>)`, when the read-back after a write differs from the target
- **Causes** (plan-chosen), set only when the driver is `linear` and the Action set the entry status that Linear should have set:
  - `no PR attachment in Linear`, when Linear holds no attachment for any of the issue's evidence PRs (repository not covered, or integration off);
  - `Linear did not apply its merge rule`, otherwise.
- **Job summary change line** (plan-chosen): `<ID>: <from status> -> <to status> (PR #<number>[, cause: <cause>])`, citing the issue's latest-merged evidence PR.
- **Contract section format** (Task 1 parses it; Task 14 writes it into the template):

  ```markdown
  ## Promotion path

  | Step | Reached when | This team's status |
  |---|---|---|
  | `staging` | the change has reached `staging` | `In Staging` |
  | `main` | the change has reached `main` | `In Main` |
  | release | a release record contains the change | `Done` |

  - Release record: `tags matching v* except *-* via Release`
  - Status driver: `action`
  - Also merged on this team: `none`
  - Role statuses: Todo `Todo`, In Progress `In Progress`, In Review `In Review`, Needs Human `Needs Human`
  - Secret store: `repository`
  ```

  Release record grammar:
  - `tags matching <glob> [except <glob>] [via <workflow name>]`
  - `GitHub Releases [via <workflow name>]`
  - `deploy workflow <workflow name> to <environment>`

  `<workflow name>` is a workflow's display `name:`, the value GitHub's `workflow_run` filter and the runs API use.

  Secret store: `environment <name>`, `organization`, or `repository`.

  The Role statuses line repeats the "Triage labels" overrides in a fixed form the script can read. Setup writes both (Task 19), migration adds the line when an override renames a role status (Task 20), and validation WARNs when they disagree (Task 18). Without the line the roles take their canonical names, and a name the team lacks fails the run through `Order` (Task 5).
- **Packages:**
  - no new skill;
  - bump the version from `0.7.0` to `0.8.0` in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and both version fields of `.claude-plugin/marketplace.json`.
- **Prose:**
  - no em dashes in new text, except the existing literal `UNVERIFIED — manual verification required`;
  - "merged" means reached the entry step, and "closed" means reached the last step or canceled; neither is a status name.
- **Test command:** `python3 -m unittest discover -s tests`. Script tests import the module with `sys.path.insert(0, str(ROOT / "templates")); import status_action as sa`.

## Review Focus

1. **Magic-word text variants:** `Fixes ENG-1, ENG-2`, `Closes: ENG-3`, `fixes eng-4`, and `Fixes [ENG-5](https://linear.app/...)` each link every identifier, as Linear does. Task 2 pins these.
2. **Identifier collisions:**
   - only the configured team key counts, and only as a whole segment: `ENGX-1`, `PREENG-2`, and `eng-1420` never match `ENG-142`;
   - lowercase branch names such as `btw/eng-142-retry` do match.

   Task 2 pins these.
3. **Shallow or partial clones:** ancestry in a shallow clone can be falsely negative. The run must fail, not report evidence as off-path. Task 3 pins this.
4. **A contract status missing from the team** (renamed in Linear): the run fails, names the status, and writes nothing. Task 5 pins this.
5. **GitHub pagination and rate limits:**
   - more than 100 PRs in the window are all listed;
   - a 403 or 429 rate-limit response fails the run, leaving unevaluated issues untouched.

   Task 9 pins this.

---

**Before Task 1:**
- Commit the approved spec and the research note alone: `git add docs/specs/2026-10-27-promotion-path-design.md docs/research/2026-10-30-linear-ai-tools.md && git commit -m "docs: approve promotion path spec"`.
- Leave `docs/handoffs/` untracked; it is a working note, not part of the PR.

### Task 1: Contract parsing

**Files:**
- Create: `templates/status_action.py` (contract section)
- Test: `tests/test_status_action_parse.py`

**Interfaces:**
- Produces:
  - `class ContractError(Exception)`
  - `@dataclass(frozen=True) class Step: branch: str | None; status: str` with property `is_release -> bool` (`branch is None`)
  - `@dataclass(frozen=True) class ReleaseRecord: kind: str; pattern: str | None = None; exclude: str | None = None; workflow: str | None = None; environment: str | None = None`, where `kind` is one of `"tags"`, `"github-releases"`, `"deploy"`
  - `@dataclass(frozen=True) class Contract`, with fields:
    - `team_key: str; team_id: str; project_id: str; integration: bool`
    - `steps: tuple[Step, ...]; release: ReleaseRecord | None; driver: str`
    - `also_merged: frozenset[str]; roles: dict[str, str]`, with keys `todo`, `in_progress`, `in_review`, `needs_human`
    - `stages: dict[str, str]`, stage name to status, with `none` rows and the Done row omitted
    - `scope_label: str; secret_store: str`
  - `Contract` properties: `entry_branch -> str`, `branch_steps -> tuple[Step, ...]`, `last_status -> str`, `is_multi_row -> bool`, `stage_statuses -> frozenset[str]` (the values of `stages`)
  - `parse_release_record(text: str) -> ReleaseRecord`, which splits a deploy record on the last ` to `, so a workflow name may contain " to "
  - `parse_contract(text: str, default_branch: str) -> Contract`

- [ ] **Step 1: Write the failing tests**

```python
class ParseContractTest(unittest.TestCase):
    def test_absent_section_is_one_row_default(self):
        c = sa.parse_contract(contract_text(path=None), "trunk")
        self.assertEqual(c.steps, (sa.Step("trunk", "Done"),))
        self.assertEqual((c.driver, c.release, c.entry_branch), ("linear", None, "trunk"))

    def test_three_row_path(self):
        c = sa.parse_contract(contract_text(path=THREE_ROWS), "main")
        self.assertEqual([s.status for s in c.steps], ["In Staging", "In Main", "Done"])
        self.assertEqual(c.release, sa.ReleaseRecord("tags", "v*", "*-*", "Release"))
        self.assertEqual((c.entry_branch, c.driver), ("staging", "action"))

    def test_driver_defaults_by_row_count(self):
        self.assertEqual(sa.parse_contract(contract_text(path=THREE_ROWS_NO_DRIVER), "main").driver, "action")

    def test_release_record_kinds(self):
        self.assertEqual(sa.parse_release_record("tags matching v* except *-* via Release"),
                         sa.ReleaseRecord("tags", "v*", "*-*", "Release"))
        self.assertEqual(sa.parse_release_record("GitHub Releases"), sa.ReleaseRecord("github-releases"))
        self.assertEqual(sa.parse_release_record("deploy workflow Deploy to production"),
                         sa.ReleaseRecord("deploy", workflow="Deploy", environment="production"))
        self.assertEqual(sa.parse_release_record("deploy workflow Ship to prod to production"),
                         sa.ReleaseRecord("deploy", workflow="Ship to prod", environment="production"))

    def test_rejects_invalid_paths(self):
        for rows in (RELEASE_FIRST, TWO_RELEASE_ROWS, RELEASE_WITHOUT_RECORD, NO_BRANCH_ROW):
            with self.assertRaises(sa.ContractError):
                sa.parse_contract(contract_text(path=rows), "main")

    def test_roles_also_merged_stages_scope(self):
        c = sa.parse_contract(contract_text(path=THREE_ROWS_WITH_ROLES, release_tracking=True), "main")
        self.assertEqual(c.roles["needs_human"], "Blocked")
        self.assertEqual(c.also_merged, frozenset({"In QA"}))
        self.assertEqual(c.stages, {"Ready for Dev": "Ready for Dev"})
        self.assertIn("Ready for Dev", c.stage_statuses)
        self.assertEqual(c.scope_label, "scope:release")

    def test_where_issues_live(self):
        c = sa.parse_contract(contract_text(path=None), "main")
        self.assertEqual((c.team_key, c.team_id, c.integration), ("ENG", "team-1", True))
```

`contract_text(path, release_tracking=False)` builds a rendered contract from `templates/issue-tracker.linear.md`, filling the placeholders with `ENG`, `team-1`, `Proj`, `proj-1`, `true`, and `on` or `off`.
- With `release_tracking=True` it also maps the Ready for Dev stage row to `` `Ready for Dev` ``, because the template's stage rows read `none`.
- It replaces the template's `## Promotion path` section when there is one, and removes it for `path=None`. When the template has none, it inserts the section before `## Completion scope and release stages`. That way the helper keeps working once Task 14 adds the section.

The row constants are small Markdown strings in the test file.

- [ ] **Step 2: Run to verify failure.** Run `python3 -m unittest tests.test_status_action_parse -v`. Expected: an import error or AttributeError (`parse_contract` is missing).

- [ ] **Step 3: Implement `parse_contract` in `templates/status_action.py`.** Read:
  - team, project, and integration from "Where issues live";
  - `stages` from the stage table (rows other than `none`, excluding the Done row) and the scope label from "Completion scope and release stages";
  - the path table and its bullet lines from "Promotion path".

  Table cells strip backticks. Defaults when lines are absent:
  - driver `linear` for one row and `action` for more;
  - also-merged empty;
  - roles at their canonical names;
  - secret store `repository`.

  An absent section gives one row: the default branch, with the stage table's Done status. Raise `ContractError` with a message naming the broken rule.

- [ ] **Step 4: Run to verify pass.** Same command; expected: all pass.

- [ ] **Step 5: Commit.** `git add templates/status_action.py tests/test_status_action_parse.py && git commit -m "feat(status-action): parse the promotion path contract"`

### Task 2: PR linking

**Files:**
- Modify: `templates/status_action.py` (linking section)
- Test: `tests/test_status_action_linking.py`

**Interfaces:**
- Produces:
  - `@dataclass(frozen=True) class PR`, with fields:
    - `number: int; title: str; body: str; head_ref: str; base_ref: str`
    - `state: str`, one of `"open"`, `"closed"`, `"merged"`
    - `created_at: datetime; merged_at: datetime | None; merge_commit_sha: str | None; head_sha: str`
  - `CLOSING_WORDS: tuple[str, ...]`
  - `closing_ids(text: str, team_key: str) -> set[str]`
  - `branch_ids(head_ref: str, team_key: str) -> set[str]`
  - `mentioned_ids(pr: PR, team_key: str) -> set[str]`: every identifier in the title, body, or branch, contributing words included
  - `is_revert(pr: PR) -> bool`
  - `evidence_ids(pr: PR, team_key: str) -> set[str]`

- [ ] **Step 1: Write the failing tests**

```python
def test_closing_word_variants(self):
    self.assertEqual(sa.closing_ids("Fixes ENG-1, ENG-2 and ENG-3", "ENG"), {"ENG-1", "ENG-2", "ENG-3"})
    self.assertEqual(sa.closing_ids("Closes: eng-4", "ENG"), {"ENG-4"})
    self.assertEqual(sa.closing_ids("Implements [ENG-5](https://linear.app/x/issue/ENG-5)", "ENG"), {"ENG-5"})
def test_non_closing_words(self):
    for text in ("Part of ENG-1", "Related to ENG-2", "Contributes to ENG-3", "ENG-4 only"):
        self.assertEqual(sa.closing_ids(text, "ENG"), set(), text)
def test_whole_segment_and_team_only(self):
    self.assertEqual(sa.closing_ids("Fixes ENGX-1, PREENG-2", "ENG"), set())
    self.assertEqual(sa.branch_ids("btw/eng-142-retry-policy", "ENG"), {"ENG-142"})
    self.assertEqual(sa.branch_ids("eng-1420-x", "ENG"), {"ENG-1420"})
    self.assertEqual(sa.branch_ids("feature/engx-1", "ENG"), set())
def test_skip_and_revert(self):
    self.assertEqual(sa.evidence_ids(pr(body="skip ENG-7", head="ENG-7-x"), "ENG"), set())
    self.assertTrue(sa.is_revert(pr(head="revert-88-btw/eng-1-x")))
    self.assertTrue(sa.is_revert(pr(title='Revert "Fix login"')))
    self.assertEqual(sa.evidence_ids(pr(title='Revert "x"', body="Fixes ENG-1"), "ENG"), set())
def test_closing_word_list_pinned(self):
    for word in ("fixes", "closes", "resolves", "completes", "implements"):
        self.assertIn(word, sa.CLOSING_WORDS)
```

- [ ] **Step 2: Run to verify failure.** Run `python3 -m unittest tests.test_status_action_linking -v`. Expected: AttributeError.
- [ ] **Step 3: Implement the linking functions.**
  - Copy `CLOSING_WORDS` from <https://linear.app/docs/github> at build time, with a comment naming the page and the date read. Include the multi-word entries the page lists, such as `linear issue`.
  - Match identifiers case-insensitively as `(?<![A-Za-z0-9])KEY-\d+(?![0-9])`.
  - A closing word applies to every identifier in the comma-separated or `and`-joined list that follows it, through a markdown link's text.
- [ ] **Step 4: Run to verify pass.** Same command; expected: pass.
- [ ] **Step 5: Commit.** `git commit -am "feat(status-action): detect evidence PRs from closing words and branches"` (add the new test file first).

### Task 3: Carrier chain through Git

**Files:**
- Modify: `templates/status_action.py` (git section)
- Test: `tests/test_status_action_git.py` (temporary-repository fixtures in the style of `tests/test_validate_spine.py`)

**Interfaces:**
- Consumes: `Step`, `PR`
- Produces:
  - `class GitHistoryError(Exception)`
  - `class Git`, with `__init__(self, cwd: pathlib.Path, token: str | None = None)` and methods:
    - `is_shallow() -> bool`
    - `fetch(branches: Sequence[str]) -> None`: fetches the path branches and tags from `origin`
    - `is_ancestor(ancestor: str, descendant: str) -> bool`
    - `has_commit(sha: str) -> bool`
    - `fetch_pr_head(number: int) -> None`
    - `tip(branch: str) -> str`
    - `tags_containing(sha: str) -> list[str]`
  - `@dataclass(frozen=True) class Reach: index: int | None; carrier: str | None`
  - `chain_reach(pr: PR, steps: Sequence[Step], merged_by_base: Mapping[str, Sequence[PR]], git: Git) -> Reach`. Callers pass `contract.branch_steps`, not `contract.steps`, since the release row is Task 4's. `index` is the highest branch step reached.

- [ ] **Step 1: Write the failing tests.**
  - Each fixture builds a bare `origin` repository and a working clone, so `origin/<branch>` resolves.
  - The branches are `staging` and `main` (and `dev` where needed), with real commits.
  - PR objects carry the real merge and head SHAs.

```python
def test_merge_commit_promotion_reaches_main(self):      # assert Reach.index == 1
def test_squash_promotions_over_two_hops(self):          # dev, staging, main all squash: index == 2, carrier == main PR's merge commit
def test_rebase_promotion(self):                         # index == 1
def test_hotfix_into_main_enters_later(self):            # PR based on main only: index == 1
def test_stacked_pr_then_squash_into_staging(self):      # PR into feature/x, then x squash-merged into staging: index == 0
def test_earliest_promotion_pr_wins(self):               # two promotion PRs contain the carrier: carrier == earlier merge_commit_sha
def test_unreached_is_off_path(self):                    # Reach(None, None)
def test_shallow_clone_raises(self):                     # clone --depth 1 file://<origin> (a plain local path ignores --depth): chain_reach raises GitHistoryError
def test_missing_head_fetches_pull_ref(self):            # head commit absent locally: fetch_pr_head(number) is called once
```

- [ ] **Step 2: Run to verify failure.** Run `python3 -m unittest tests.test_status_action_git -v`. Expected: AttributeError.
- [ ] **Step 3: Implement `Git` and `chain_reach`.**
  - `Git` runs `git` with `-c http.https://github.com/.extraheader=AUTHORIZATION: basic <base64 x-access-token:token>` when a token is set. `fetch_pr_head` fetches `refs/pull/<n>/head`.
  - `chain_reach` walks the branch steps in order with the current carrier:
    - a step is reached when `is_ancestor(carrier, origin/<branch>)`;
    - otherwise it is reached when the carrier is an ancestor of the head of a PR merged into that branch; the earliest by `merged_at` wins, and its `merge_commit_sha` becomes the carrier;
    - an unreached step does not stop the walk, so a later step can still be reached.
  - Raise `GitHistoryError` first if `is_shallow()`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): follow the carrier chain across squash and rebase hops`

### Task 4: Release record

**Files:**
- Modify: `templates/status_action.py` (release section)
- Test: `tests/test_status_action_release.py`

**Interfaces:**
- Consumes: `ReleaseRecord`, `Git`, `Reach`, and this GitHub surface. Task 9 implements it; these tests pass a fake. Each dict carries at least the REST fields named:
  - `releases() -> list[dict]`: `tag_name`, `draft`, `prerelease`
  - `deployments(environment: str) -> list[dict]`: `id`, `sha`
  - `deployment_statuses(deployment_id: int) -> list[dict]`: `state`, `log_url`
  - `run(run_id: int) -> dict`: `id`, `name`, `head_sha`, `conclusion`
  - `workflow_runs(name: str, head_sha: str) -> list[dict]`: runs shaped as `run()` returns them, for the workflow whose display name is `name`
- Produces:
  - `tag_matches(tag: str, record: ReleaseRecord) -> bool`
  - `release_reached(carrier: str, record: ReleaseRecord, git: Git, github) -> bool`

- [ ] **Step 1: Write the failing tests**

```python
def test_tag_glob_and_except(self):
    rec = sa.ReleaseRecord("tags", "v*", "*-*")
    self.assertTrue(sa.tag_matches("v1.3.0", rec))
    self.assertFalse(sa.tag_matches("v1.3.0-rc.1", rec))
    self.assertTrue(sa.tag_matches("v1.3.0-rc.1", sa.ReleaseRecord("tags", "v*")))
def test_tag_must_contain_carrier(self):           # git fixture: tag on an older commit -> False; on a descendant -> True
def test_github_release_skips_draft_and_prerelease(self):   # fake releases: only a published, non-prerelease tag counts
def test_deploy_needs_named_workflow(self):
    # fake deployment to production whose sha descends from the carrier, status success,
    # log_url .../actions/runs/77/job/1, run 77 named "Deploy" -> True; run named "Preview" -> False
def test_deploy_sha_must_descend_from_carrier(self):   # unrelated sha -> False
```

- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement.**
  - `tag_matches` uses `fnmatch.fnmatchcase` against the whole tag name.
  - `deploy`: list the environment's deployments, keep those whose `sha` descends from the carrier and that have a `success` status, then resolve the run id from the status's `log_url`. Fall back to the named workflow's successful runs whose `head_sha` equals the deployment `sha`. Compare the run's `name` to `record.workflow`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): evaluate tag, release, and deployment records`

### Task 5: Order, holds, evidence, and the reconciliation decision

**Files:**
- Modify: `templates/status_action.py` (rule section)
- Test: `tests/test_status_action_rule.py`

**Interfaces:**
- Consumes: `Contract`, `PR`, `Reach`
- Produces:
  - `@dataclass(frozen=True) class State: id: str; name: str; type: str`
  - `@dataclass(frozen=True) class Issue`, with fields:
    - `id: str; identifier: str; team_id: str; state: State`
    - `labels: frozenset[str]; description: str`
    - `children: tuple[str, ...] = (); blockers: tuple[str, ...] = ()`
  - `@dataclass(frozen=True) class Change: at: datetime; from_state: State | None; to_state: State`
  - `class Order`, with `__init__(self, contract: Contract, states: Sequence[State])`, which raises `ContractError` naming any contract status missing on the team, a last path status whose type is not `completed`, or an earlier path status whose type is not `started`. Its methods:
    - `rank(state: State) -> int | None`: backlog, triage, and unstarted are 0; In Progress is 1; In Review is 2; path statuses are 3 and up; anything else is `None`
    - `step_state(index: int) -> State`
    - `step_index(state: State) -> int | None`: a path status's index; any `completed` state is the last index
  - `@dataclass(frozen=True) class Evidence: index: int | None; latest_merge: datetime | None; open_prs: tuple[PR, ...]; off_path: tuple[PR, ...]; prs: tuple[PR, ...]`
  - `aggregate(evidence_prs: Sequence[PR], reaches: Mapping[int, Reach], open_closing_prs: Sequence[PR]) -> Evidence`. `reaches` is keyed by PR number. The caller has already raised a PR whose reach is the last branch step, and whose carrier is in the release record, to the release row's index.
  - `find_hold(history: Sequence[Change], since: datetime, evidenced_rank: int, order: Order) -> Change | None`
  - `@dataclass(frozen=True) class Decision: identifier: str; target: State | None; reports: tuple[str, ...] = (); cause: str | None = None`. `run` (Task 10) fills `cause`.
  - `decide(issue: Issue, evidence: Evidence, history: Sequence[Change], contract: Contract, order: Order, now: datetime) -> Decision`. `now` dates the open-PR and off-path reports.
  - `is_to_spec_parent(issue: Issue) -> bool`
  - `parent_cap(child_indexes: Mapping[str, int | None], canceled: set[str]) -> int | None`. The caller fills a child that has no evidence PR in the listing from `order.step_index(child.state)`, so a child completed before the lookback counts as the last step.
  - `linear_merge_state(state: State, contract: Contract) -> str`, returning `"merged"`, `"canceled"`, `"open"`, or `"unknown"`

- [ ] **Step 1: Write the failing tests**

```python
def test_missing_status_fails(self):
    with self.assertRaisesRegex(sa.ContractError, "In Main"):
        sa.Order(contract3(), states_without("In Main"))
def test_path_status_types_enforced(self):
    with self.assertRaisesRegex(sa.ContractError, "In Staging"):
        sa.Order(contract3(), states_with("In Staging", type="completed"))
    with self.assertRaisesRegex(sa.ContractError, "Done"):
        sa.Order(contract3(), states_with("Done", type="started"))
def test_ranks(self):                     # Backlog/Triage/Todo 0, In Progress 1, In Review 2, In Staging 3, In Main 4, Done 5, Needs Human None
def test_other_completed_state_is_last_step(self):   # a second completed state on the team: step_index == 2 on the three-row path
def test_aggregate_takes_lowest_and_blocks(self):
    # reaches {1: index 1, 2: index 0} -> index 0; an open closing PR -> index None, open_prs set;
    # an off-path PR -> index None, off_path set
def test_hold_by_direction(self):
    # after since: In Staging -> In Progress is a hold; Todo -> In Progress is not;
    # backward then forward is not; a backward change before since is ignored;
    # Needs Human -> In Progress below the evidenced rank is a hold
def test_decide(self):
    # In Review + evidence index 0 -> target In Staging, reports ()
    # Needs Human + evidence -> no target, reports ("path not advanced: ENG-1 (at Needs Human)",)
    # status In Main + evidence index 0 -> reports ("path ahead of evidence: ENG-1",)
    # held -> reports ("path held: ENG-1 (moved back to In Progress)",)
    # open closing PR #12 created 3 days before now -> no target, reports ("path open PR: ENG-1 (PR #12, open 3 days)",)
    # off-path PR #9 into feature/x merged 10 days ago, plus open PR #12 -> no target, both reports, off-path first:
    #   "path evidence off-path: ENG-1 (PR #9 into feature/x, merged 10 days ago)"
    # release-scope label, completed, canceled, or another team -> no target and no reports
    # status equal to the evidenced step -> no target and no reports
def test_parent_cap(self):
    self.assertIsNone(sa.parent_cap({"A": 1, "B": None}, set()))
    self.assertEqual(sa.parent_cap({"A": 1, "B": 0, "C": None}, {"C"}), 0)
def test_to_spec_parent(self):            # agent label + "Spec: https://github.com/o/r/blob/<sha>/docs/specs/x.md", no "Migrated from"
def test_linear_merge_state(self):        # completed, non-final path status, also-merged -> merged; canceled; In Review -> open; unknown started -> unknown
```

- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement.**
  - `decide` applies spec section 4's guards in this order: team, scope, completed or canceled, allowed source, ahead of evidence, hold, then forward to `order.step_state(evidence.index)`.
  - After the scope guards pass, `decide` adds one report per off-path PR and then one per open PR in `evidence`, each in PR-number order, whether or not another guard also reports.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): reconciliation rule, guards, and holds`

### Task 6: Path records and issues spanning repositories

**Files:**
- Modify: `templates/status_action.py` (spanning section)
- Test: `tests/test_status_action_spanning.py`

**Interfaces:**
- Consumes: `State`, `Decision`
- Produces:
  - `@dataclass(frozen=True) class PathRecord: repository: str; status: str | None; at_last_step: bool; no_part: bool; written_at: datetime`. `written_at` comes from the record's `metadata.writtenAt`, which the writer sets from the run's `now`; the attachment's own `updatedAt` is not used.
  - `@dataclass(frozen=True) class LinkedPR: repository: str; number: int; state: str; merged_at: datetime | None`
  - `record_url(repository: str) -> str`, returning `https://github.com/<repository>/actions/workflows/status-action.yml`
  - `encode_record(record: PathRecord) -> dict`, an `attachmentCreate` input: `url`, `title` `Promotion path: <repository>`, `subtitle` (status or `no part`), and `metadata` `{"schema": 1, "status", "atLastStep", "noPart", "writtenAt"}` (`writtenAt` in ISO 8601 UTC)
  - `decode_records(attachments: Sequence[dict]) -> list[PathRecord]`
  - `linked_prs(attachments: Sequence[dict]) -> list[LinkedPR]`: reads GitHub PR attachments, taking the repository and number from the URL and the state from `metadata`. The metadata field names are an open item in the spec, so confirm them against a live attachment, keep them in one constant, and have the scenarios file mark this `live`.
  - `spanning_target(identifier: str, own: PathRecord, others: Sequence[PathRecord], linked: Sequence[LinkedPR]) -> tuple[str | None, str | None]`, returning (the status to set, the report)

- [ ] **Step 1: Write the failing tests**, from spec scenario 19:
  - `test_other_part_finished_sets_own_status`
  - `test_open_pr_elsewhere_blocks`
  - `test_missing_record_reports` (`spans repositories: ENG-1 (no record from org/b)`)
  - `test_stale_record_counts_as_missing` (written before the other repository's last merge)
  - `test_paths_disagree_reports`
  - `test_same_status_sets`
  - `test_no_part_ignored`
  - `test_all_finished_only_first_repository_writes` (`org/a` writes, `org/b` does not)
  - `test_record_round_trip`
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement `record_url`, `encode_record`, `decode_records`, and `spanning_target`** per spec section 3, "Spanning repositories".
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): share spanning-issue progress through path records`

### Task 7: Ready for Dev

**Files:**
- Modify: `templates/status_action.py`
- Test: `tests/test_status_action_ready.py`

**Interfaces:**
- Consumes: `Issue`, `PR`, `Contract` (`stages`), `linear_merge_state`
- Produces:
  - `tick_ready_for_dev(description: str, refs: Sequence[str]) -> str | None`
  - `ready_for_dev(issue: Issue, dependencies: Sequence[tuple[Issue, Sequence[PR]]], contract: Contract) -> tuple[str | None, str | None, tuple[str, ...]]`, returning (the new description, the status to set, the reports). The status is `contract.stages["Ready for Dev"]`.

- [ ] **Step 1: Write the failing tests**
  - `test_tick_rewrites_only_the_ready_line`: `- [ ] Ready for Dev: ...` becomes `- [x] Ready for Dev: ENG-142 (PR #88, merged 2026-10-20), ENG-150 (canceled)`. Other lines are unchanged, and an already-ticked block returns `None`.
  - Each of these returns `(None, None, (<report>,))` with the exact report:
    - `test_no_block_reports`: `Ready for Dev not recorded: ENG-9 (no release evidence block)`
    - `test_unmapped_stage_reports`: `Ready for Dev not recorded: ENG-9 (Ready for Dev unmapped)`
    - `test_stage_already_set_reports`: `Ready for Dev not recorded: ENG-9 (stage already set)`
    - `test_unknown_dependency_status_reports`: `Ready for Dev not recorded: ENG-9 (ENG-3 at QA Hold)`
  - `test_all_dependencies_merged_or_canceled_ticks`: returns the ticked description, `"Ready for Dev"`, and `()`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement.**
  - The block format is `templates/issue-tracker.linear.md`, "Entry evidence".
  - Refs are joined by `, `, in dependency identifier order:
    - a merged dependency reads `<ID> (PR #<n>, merged <YYYY-MM-DD>)`, citing its latest-merged evidence PR, or `<ID> (merged)` when no PR is known;
    - a canceled dependency reads `<ID> (canceled)`, because the template names a canceled dependency "as dropped on that line".
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): record Ready for Dev from merged dependencies`

### Task 8: Linear client

**Files:**
- Modify: `templates/status_action.py` (Linear section)
- Test: `tests/test_status_action_linear.py` (a fake `opener` records requests and returns canned JSON)

**Interfaces:**
- Consumes: `State`, `Issue`, `Change`
- Produces:
  - `class LinearUnavailable(Exception)`, `class LinearAuthError(Exception)`
  - `class LinearClient`, with `__init__(self, client_id: str, client_secret: str, opener=urllib.request.urlopen)`, `SCOPES = "read,issues:create"`, and methods:
    - `graphql(query: str, variables: dict) -> dict`
    - `can_read_team(team_id: str) -> bool`
    - `team_states(team_id: str) -> list[State]`
    - `issue(identifier: str) -> Issue | None`
    - `issues_in_states(team_id: str, state_ids: Sequence[str]) -> list[Issue]`
    - `issues_with_attachment(url: str) -> list[Issue]`, through Linear's `attachmentsForURL(url:)` query
    - `project_issues(project_id: str) -> list[Issue]`
    - `history(issue_id: str) -> list[Change]`
    - `attachments(issue_id: str) -> list[dict]`, each with `url`, `title`, `subtitle`, and `metadata`
    - `set_state(issue_id: str, state_id: str) -> State`: writes, then returns the read-back state
    - `set_description(issue_id: str, text: str) -> str`
    - `upsert_attachment(issue_id: str, payload: dict) -> None`
    - `revoke() -> bool`

- [ ] **Step 1: Write the failing tests**
  - `test_token_uses_client_credentials_and_fixed_scopes`: POST to `https://api.linear.app/oauth/token` with `grant_type=client_credentials` and `scope=read,issues:create`.
  - `test_401_requests_one_new_token`: a second 401 raises `LinearAuthError`.
  - `test_history_maps_states_and_time`: from `history { nodes { createdAt fromState { id name type } toState { id name type } } }`.
  - `test_set_state_reads_back`.
  - `test_upsert_attachment_uses_attachment_create`.
  - `test_issues_with_attachment_uses_attachments_for_url`: the query text contains `attachmentsForURL`.
  - `test_revoke_failure_is_not_fatal`: returns `False`.
  - `test_network_error_raises_unavailable`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement** against `https://api.linear.app/graphql` with `Authorization: Bearer <token>`. Paginate every connection with `pageInfo { hasNextPage endCursor }`. The query text stays inline; Task 16 copies each query into `references/graphql.md`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): Linear client with per-run client-credentials token`

### Task 9: GitHub client

**Files:**
- Modify: `templates/status_action.py` (GitHub section)
- Test: `tests/test_status_action_github.py`

**Interfaces:**
- Consumes: `PR`; Task 4's GitHub surface, whose method names and dict fields this task implements exactly
- Produces:
  - `class GitHubUnavailable(Exception)`
  - `class GitHubClient`, with `__init__(self, repository: str, token: str, opener=urllib.request.urlopen, api: str = "https://api.github.com")` and methods:
    - `merged_prs(since: datetime) -> list[PR]`
    - `open_prs() -> list[PR]`
    - `pr(number: int) -> PR`
    - `default_branch() -> str`, from `GET /repos/{repository}`
    - Task 4's five methods: `releases`, `deployments`, `deployment_statuses`, `run`, and `workflow_runs`

- [ ] **Step 1: Write the failing tests**
  - `test_merged_prs_paginates_until_since`: three pages via `Link: rel="next"`, sorted by `updated` descending; stop when `updated_at < since`; unmerged closed PRs dropped.
  - `test_rate_limit_raises_unavailable`: 403 with `x-ratelimit-remaining: 0`, and 429, raise `GitHubUnavailable`.
  - `test_pr_maps_fields`: `created_at`, `merge_commit_sha`, `head.sha`, `head.ref`, `base.ref`, `merged_at`.
  - `test_default_branch_reads_repository`.
  - `test_workflow_runs_filters_by_name`: of two runs on one `head_sha`, only the one whose `name` matches is returned.
  - `test_release_surface_fields`: each Task 4 method returns dicts carrying the fields Task 4 names.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement** with `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, and `per_page=100`. `workflow_runs` lists `GET /repos/{repository}/actions/runs?head_sha=<sha>` and keeps the runs whose `name` equals `name`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): GitHub client with pagination and rate-limit failure`

### Task 10: The run

**Files:**
- Modify: `templates/status_action.py` (run section)
- Test: `tests/test_status_action_run.py` (fakes for Linear and GitHub, plus a real git fixture)

**Interfaces:**
- Consumes: everything above
- Produces:
  - `@dataclass(frozen=True) class Applied: identifier: str; from_status: str; to_status: str; pr: int | None; cause: str | None`, one per status written (in a dry run, one per status that would be written); `pr` is the issue's latest-merged evidence PR
  - `@dataclass class RunResult: changes: list[Applied]; reports: list[str]; failures: list[str]`
  - `run(contract: Contract, linear: LinearClient, github: GitHubClient, git: Git, repository: str, now: datetime, lookback_days: int = 30, dry_run: bool = False) -> RunResult`

- [ ] **Step 1: Write the failing tests**, one per scenario:
  - `test_simple_merge_linear_closed_changes_nothing` (scenario 1)
  - `test_missed_merge_sets_done_with_cause` (scenario 2): the change's cause is `no PR attachment in Linear`; `Part of` alone is not evidence
  - `test_three_steps_advance_on_each_event` (scenario 3)
  - `test_open_second_pr_blocks_and_reports_age` (scenario 6): reports contain `path open PR: ENG-1 (PR #12, open 3 days)`
  - `test_person_moved_back_is_held_own_repair_is_not` (scenario 7)
  - `test_team_unreadable_fails_before_any_write` (scenario 26): zero writes, and one failure line naming the grant
  - `test_linear_down_fails_then_next_run_completes_once` (scenario 20)
  - `test_dry_run_writes_nothing` (scenario 24)
  - `test_old_issue_extends_lookback` (scenario 33): the listing starts at the history time the issue entered a path status; another repository's issue with no PR here is not a failure
  - `test_parent_waits_for_unmerged_sibling` (scenario 30)
  - `test_parent_with_old_completed_child_moves`: one child completed 60 days ago with no PR in the listing, and its sibling merged within the window; the parent gets the entry status
  - `test_all_canceled_parent_reported` (scenario 16): reports contain `parent sub-issues all canceled: ENG-1`, and nothing is written
  - `test_spanning_issue_writes_record_and_waits` (scenario 19): the issue has an open PR in `org/b` (from its PR attachments); `upsert_attachment` writes this repository's record with `record_url("org/a")`; the status is unchanged; the next run finds the issue through `issues_with_attachment`
  - `test_read_back_mismatch_reports`: the fake's read-back returns In Progress; reports contain `status changed during write: ENG-1 (now In Progress)`
  - `test_attachment_pr_outside_lookback_counts`: a PR found only through Linear's PR attachment is fetched with `pr(number)` and counted as evidence
  - `test_release_record_raises_last_branch_reach`: a tag containing the `main` carrier moves the issue to the release row's status
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Implement `run`** in spec section 5's order:
  1. Check team access with `can_read_team`. On failure, record one failure naming the grant and return before any other read.
  2. Load states into `Order`.
  3. Collect issues in scope: lookback, non-final path statuses, this repository's path records, to-spec parents, and Ready for Dev candidates.
  4. For each issue, decide:
     1. Compute this repository's `Evidence`. Pass `contract.branch_steps` to `chain_reach`, then raise a last-branch reach whose carrier is in the release record.
     2. Build this repository's own `PathRecord`.
     3. When the issue spans repositories (a PR attachment from another repository, or another repository's path record), replace `evidence.index` with the step of `spanning_target`'s status, or `None` when it returns none, and keep its report.
     4. Cap a to-spec parent's index with `parent_cap`.
     5. Call `decide`.
     6. Set `cause` when the driver is `linear`.
  5. Write, unless `dry_run`, in this order:
     1. the path record on every spanning issue, whether or not its status changes;
     2. statuses;
     3. Ready for Dev (the description, then the status).

     Each write follows a fresh read. When the fresh status differs from the one decided on, decide again. Each write is read back, and a mismatch is reported.

  A per-issue `GitHistoryError`, `GitHubUnavailable`, `LinearUnavailable`, or unreadable history becomes a failure line, and the run continues.
- [ ] **Step 4: Run to verify pass.** Also run the full suite: `python3 -m unittest discover -s tests`.
- [ ] **Step 5: Commit.** `feat(status-action): full-sweep run`

### Task 11: Job summary and command line

**Files:**
- Modify: `templates/status_action.py` (summary and CLI sections)
- Test: `tests/test_status_action_cli.py`

**Interfaces:**
- Consumes: `RunResult`, `Applied`, `run`, `parse_contract`, `LinearClient`, `GitHubClient` (`default_branch`), `Git`
- Produces:
  - `render_summary(result: RunResult) -> str`, with `### Changes`, `### Reports`, and `### Failures` sections, each omitted when empty; a change is the Global Constraints change line
  - `main(argv: list[str]) -> int`, with these modes:
    - `--contract PATH` (default `docs/agents/issue-tracker.md`), `--default-branch NAME`, `--dry-run`, and `--lookback-days N`;
    - `--render-workflow TEMPLATE` (Task 12).

    It reads `LINEAR_CLIENT_ID`, `LINEAR_CLIENT_SECRET`, `GITHUB_TOKEN`, and `GITHUB_REPOSITORY`. It prints the summary, and appends it to `$GITHUB_STEP_SUMMARY` when that is set. When `--default-branch` is empty, it asks `GitHubClient.default_branch()`, because `github.event.repository.default_branch` is not guaranteed on every event.

- [ ] **Step 1: Write the failing tests:**
  - `test_summary_has_identifiers_and_statuses_only`: issue titles and assignee names never appear in `render_summary`
  - `test_summary_change_line`: `ENG-1: In Review -> Done (PR #88, cause: no PR attachment in Linear)`
  - `test_summary_sections`: reports and failures appear under their headings, and empty sections are omitted
  - `test_exit_code_one_on_failure` (scenario 26): an unreadable team gives exit code 1
  - `test_summary_appended_to_step_summary_file`
  - `test_empty_default_branch_asks_github`
  - `test_revoke_attempted_after_run`: `revoke` is called even when `run` raises, and its `False` does not change the exit code
  - `test_contract_error_exits_one`: a `ContractError` prints one line naming the rule and returns 1
- [ ] **Step 2: Run to verify failure.** Run `python3 -m unittest tests.test_status_action_cli -v`.
- [ ] **Step 3: Implement `render_summary` and `main`.**
  - `main` parses the contract, builds the clients, calls `run`, and revokes the token in a `finally`.
  - It returns 1 when `failures` is non-empty, or on a `ContractError` or a missing environment variable.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): job summary and CLI`

### Task 12: Workflow template and rendering

**Files:**
- Create: `templates/status-action.yml`
- Modify: `templates/status_action.py` (`render_workflow`)
- Test: `tests/test_status_action_workflow.py`

**Interfaces:**
- Consumes: `Contract`, `main` (Task 11)
- Produces: `render_workflow(template: str, contract: Contract) -> str`, and the CLI `python3 <plugin>/templates/status_action.py --render-workflow <plugin>/templates/status-action.yml --contract docs/agents/issue-tracker.md --default-branch main`, which prints the rendered YAML to stdout. Setup, migration, and validation run it with the plugin's own copies and compare the output with, or write it to, `.github/workflows/status-action.yml`.

- [ ] **Step 1: Write the failing tests**, on the rendered text for the three-row contract with `via Release`:
  - push branches are exactly `staging` and `main`;
  - tags are `v*`;
  - `workflow_run` has `workflows: ["Release"]` and `types: [completed]`;
  - schedule is `17 */6 * * *`;
  - `workflow_dispatch` has the inputs `dry_run` and `lookback_days`;
  - `concurrency` has `cancel-in-progress: false`;
  - permissions are `contents`, `pull-requests`, `deployments`, and `actions`, all `read`;
  - checkout has `ref: staging`, `fetch-depth: 0`, and `persist-credentials: false`;
  - every `uses:` is pinned to 40 hex characters;
  - secrets `LINEAR_CLIENT_ID` and `LINEAR_CLIENT_SECRET`;
  - an `environment:` line only for `Secret store: environment <name>`;
  - the one-row default renders push on the default branch only, with no tag or `workflow_run` trigger.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Create the template** with marker lines that `render_workflow` replaces:
  - `# PATH-BRANCHES`
  - `# RELEASE-TRIGGERS`
  - `# ENTRY-BRANCH`
  - `# ENVIRONMENT`

  Pin `actions/checkout` to the commit of its latest release tag, looked up with `git ls-remote --tags https://github.com/actions/checkout` (v5 exists, so do not assume v4), and keep the tag in a trailing comment. Use the runner's `python3`, as `spine-merge-queue.yml` does. Pass `--default-branch "${{ github.event.repository.default_branch }}"`, which may be empty (the script then asks GitHub; Task 11), and the dispatch inputs.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `feat(status-action): workflow template rendered from the contract`

### Task 13: Spine gate checks the entry branch at run time

**Files:**
- Modify: `templates/validate-spine.py`, `templates/spine-merge-queue.yml`
- Test: `tests/test_validate_spine.py`

**Interfaces:**
- Produces: `validate-spine.py BASE_SHA HEAD_SHA [--queue|--pull-request] [--base-ref REF --default-branch NAME]`.
  - When `--base-ref` is given and is not the entry branch, it prints `skipped: base <ref> is not the entry branch <entry>` and exits 0.
  - The entry branch is the first `## Promotion path` row in `docs/agents/issue-tracker.md` at `BASE_SHA`, or `--default-branch` when the section is absent there. It reads the base, not the head, so a PR cannot redefine its own entry branch.
  - Without `--base-ref`, the validator behaves exactly as today.
- On adoption: until the default branch's contract carries the section, a promotion into it is validated as an entry PR. That fails closed, never open. So setup and migration land the section on the entry branch first, then on the default branch through a contract-only PR before the first promotion (Tasks 19 and 20). The reverse order would let PRs into the entry branch skip the gate until it carried the section.

- [ ] **Step 1: Write the failing tests** in `tests/test_validate_spine.py`:
  - `test_promotion_into_non_entry_base_skips`: the base's contract path is `staging` then `main`. A PR with spine and other files, run with `--pull-request --base-ref main`, exits 0.
  - `test_entry_base_still_validated`: `--base-ref staging` fails as before.
  - `test_head_cannot_redefine_entry_branch`: the base has no section, and the head adds one naming `staging` first. A PR with spine and other files, run with `--base-ref main --default-branch main`, still fails.
  - `test_no_section_uses_default_branch`.
  - `test_queue_mode_skips_non_entry_base`.
  - `test_workflow_passes_base_ref`: the YAML passes `--base-ref` from `github.base_ref` and `merge_group.base_ref` (with `refs/heads/` stripped), plus `--default-branch`.
- [ ] **Step 2: Run to verify failure.** Run `python3 -m unittest tests.test_validate_spine -v`.
- [ ] **Step 3: Implement** a small first-row parser in `validate-spine.py`. It cannot import `status_action.py`, since the gate can be installed without the Action. Update both workflow steps.
- [ ] **Step 4: Run to verify pass**, including the existing spine tests.
- [ ] **Step 5: Commit.** `feat(spine): skip the gate for promotions into non-entry branches`

### Task 14: Contract template

**Files:**
- Modify:
  - `templates/issue-tracker.linear.md`
  - `tests/test_completion_scope_contract.py` (`test_placeholders` gains `DEFAULT_BRANCH`)
  - `tests/test_status_action_parse.py` (`contract_text` fills `{{DEFAULT_BRANCH}}` with its `default_branch` argument's value, `main` unless a test says otherwise)
- Create: `tests/test_promotion_path_contract.py`

**Interfaces:**
- Consumes: the section format in Global Constraints and `parse_contract` (Task 1)
- Produces: a new placeholder, `{{DEFAULT_BRANCH}}`, which Task 19 adds to setup's substitution list

- [ ] **Step 1: Write the failing tests** (`TemplateTest` in `tests/test_promotion_path_contract.py`):
  - `## Promotion path` comes before `## Completion scope and release stages`, with one row `` `{{DEFAULT_BRANCH}}` `` to `` `Done` ``, and the driver, also-merged, role-statuses, and secret-store lines.
  - The rendered template parses with `sa.parse_contract` to one `main` row.
  - The Status flow says "never set a status ahead of its evidence" and "set the entry step's status".
  - "Closing the parent" says "last unmerged sub-issue".
  - Ready for Dev evidence says "has merged (reached the entry step) or was canceled"; the feature pattern says "has not merged".
  - The retirement trigger says "has merged".
  - The Branches bullet says "counts as merged".
  - Promotion PRs "carry no magic words", and multi-row paths keep magic words out of commit messages.
  - to-spec step 3 and the repo-links bullet say "entry branch".
- [ ] **Step 2: Run to verify failure.** Run `python3 -m unittest tests.test_promotion_path_contract tests.test_completion_scope_contract tests.test_status_action_parse -v`.
- [ ] **Step 3: Edit the template.**
  - Add the section and the sentence set from spec sections 1, 2, 8, and 9, plus the integration-off qualification from section 2.
  - The to-spec landing, repo links, and retirement use the entry branch, with the default branch when there is no section.
  - The completion-scope "default merge-to-Done rule" sentence becomes conditional on a one-row path.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(template): promotion path section and merged/closed keying`

### Task 15: Fundamentals, lifecycle skill, and PR review

**Files:**
- Modify: `references/fundamentals.md`, `skills/linear-tracking/SKILL.md`, `references/pr-review.md`
- Test: `tests/test_promotion_path_contract.py` (`LifecycleTest`)

- [ ] **Step 1: Write the failing tests:**
  - fundamentals:
    - "GitHub integration rule" contains "never set a status ahead of its evidence" and "status Action";
    - "Completion scope" defines `**Merged**` and `**Closed**`;
    - the release-scope sentence contains "never by Linear's Git automation";
    - "Escalation criteria" names the status Action.
  - SKILL.md:
    - the Start work row no longer contains "closed when completed or canceled" and reads blockers as merged or canceled;
    - the Resume or recover context row's blocker recheck contains "merged";
    - Finish contains `Status repaired to <status>: <cause>`;
    - Finish's route without the integration sets "only the entry status", replacing "manual transitions without it";
    - the Advance a release stage row no longer contains "closed implementation dependencies";
    - the to-spec paragraph says "last unmerged sub-issue";
    - the `implement-spec` row says "counts as merged";
    - "Report pending review as pending" is qualified with "entry step".
  - pr-review.md: the integration-off line names the Action's merge statuses.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit the three files** per spec sections 1, 2, 6 (Finish only), 8, 9, and 11. Keep the fundamentals section count unchanged.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(lifecycle): repair rule, merged and closed, integration-off route`

### Task 16: Merged reads and GraphQL recipes

**Files:**
- Modify: `templates/wayfinding-section.linear.md`, `references/graphql.md`, `skills/orient-spine/SKILL.md` (open-blocker read only)
- Test: `tests/test_promotion_path_contract.py` (`MergedReadTest`)

- [ ] **Step 1: Write the failing tests:**
  - The wayfinding blocker rule reads merged per the contract's Promotion path, not `state.type` alone.
  - `references/graphql.md` frontier and open-blocker recipes name the path statuses and "Also merged on this team".
  - New headings in `references/graphql.md`:
    - `### Issue history`
    - `### PR attachments`
    - `### Client-credentials token`
    - `### Path record`
    - `### Status Action writes`
    - `### Loops`
  - `### Path record` names `attachmentsForURL`.
  - orient-spine's open blockers read merged.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit.** Copy each recipe from the Task 8 client queries so the reference and the script agree.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(graphql): merged reads and status Action recipes`

### Task 17: Entry-branch rules for the spine and links

**Files:**
- Modify:
  - `references/fundamentals.md` ("Project spine", "Spine merge gate", "Source-of-truth principle")
  - `skills/setup-spine/SKILL.md`, `skills/amend-spine/SKILL.md`, `skills/orient-spine/SKILL.md`
  - `skills/migrate-linear-tracking/SKILL.md` (gate check)
  - `templates/spine-section.linear.md`
  - `references/graphql.md` (spine link recipe)
  - `README.md` (gate paragraph)
- Test: `tests/test_promotion_path_contract.py` (`EntryBranchTest`)

- [ ] **Step 1: Write the failing tests.**
  - Each listed section says "entry branch", resolved from the contract's first path row, with the remote default (`git ls-remote --symref <remote> HEAD`) when there is no section.
  - `setup-spine` still copies the gate files "without rewriting their contents".
  - `amend-spine` reads the contract from the fetched remote default branch, then fetches the entry branch that contract names and verifies its tip the same way. The amendment branch and the PR base are the entry branch.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit** per the spec's "Entry branch and the default branch" table. In `amend-spine`, keep the existing default-branch fetch, since the contract is read from there, and add the entry-branch fetch after it.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(spine): integrate on the entry branch`

### Task 18: Validation rows

**Files:**
- Modify: `references/settings-validation.md`, `skills/validate-linear-settings/SKILL.md`, `tests/settings-validation-scenarios.md`
- Test: `tests/test_promotion_path_contract.py` (`ValidationTest`)

**Interfaces:**
- Consumes: `--render-workflow` (Task 12) for the Status Action row's comparison

- [ ] **Step 1: Write the failing tests:**
  - These rows exist:
    - `Promotion path / local`
    - `Path states / team`
    - `Status driver / local`
    - `Status Action / repository`
    - `Path automation / team and path branches`
    - `Default merge rule / team`
    - `Commit-message linking / team and repository`
    - `Path branches / repository`
    - `Spine gate / entry branch`
    - `Shared team / team`
    - `Loops / team and workspace`
  - `Release automations / team` contains "path status".
  - `Path states / team` compares the `Role statuses` line with the "Triage labels" overrides, and WARNs when they disagree.
  - The old merge-to-Done PR automation expectation now reads as the one-row `linear` case.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit** per spec section 10, including the Status Action row's rendered-template comparison and the "Default merge rule" FAIL for any rule other than no action on a multi-row path. Add one scenario per new row to `tests/settings-validation-scenarios.md`.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(validation): promotion path and status Action checks`

### Task 19: Setup

**Files:**
- Modify: `skills/setup-linear-tracking/SKILL.md`, `README.md` (new sections: Status Action, Linear OAuth app, secret)
- Test: `tests/test_promotion_path_contract.py` (`SetupTest`)

- [ ] **Step 1: Write the failing tests:**
  - setup substitutes `{{DEFAULT_BRANCH}}` and lists seven placeholders;
  - it asks the more-than-one-branch question;
  - it writes each role-status override to both the "Triage labels" list and the `Role statuses` line;
  - it lands the contract on the entry branch first, then on the default branch through a contract-only PR before the first promotion (Task 13);
  - it walks through the OAuth app with "client credentials", `read,issues:create`, and "grant the configured team", public or private;
  - it names the secret-store ladder (environment, organization, repository);
  - it installs with `--render-workflow`;
  - it notes CODEOWNERS for the workflow and script;
  - it counts repositories sharing one app against the 1,000-token cap;
  - the README has headings for the status Action and the Linear OAuth app.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit** per spec section 10 "Setup" and section 5 "Identity and access". A multi-row path installs the Action with the path or writes neither.
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(setup): configure the promotion path and install the status Action`

### Task 20: Migration

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md`
- Test: `tests/test_promotion_path_contract.py` (`MigrationTest`)

- [ ] **Step 1: Write the failing tests.** These manifest items exist:
  - the Action, defaulting to yes. When a "Triage labels" override renames a role status, the item adds the one-row section carrying the `Role statuses` line. Without that line the run would fail on the canonical name.
  - the same landing order as setup for a new multi-row section: the entry branch first, then the default branch;
  - the path section plus its sentence set when a branch-specific merge rule lands in a non-completed state;
  - the spine gate on the entry branch;
  - the Status flow repair sentence;
  - the status Action file comparison against `--render-workflow` output;
  - a flag for a hand-rolled Wayfinding section that reads closed-ness from the state type.

  Retrofit's skeleton names `{{DEFAULT_BRANCH}}`.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit** per spec section 10 "Migration".
- [ ] **Step 4: Run to verify pass.**
- [ ] **Step 5: Commit.** `docs(migration): propose the status Action and promotion path`

### Task 21: Examples, scenarios, version, and verification

**Files:**
- Modify:
  - `docs/examples/issue-tracker.powertrain.md` and any other example stating the merge-to-Done rule
  - `README.md` (releases non-goal sentence, the templates table, acceptance pointer)
  - `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`
- Create: `tests/promotion-path-scenarios.md`, `tests/promotion-path-validation.md`
- Test: `tests/test_promotion_path_contract.py` (`PackagingTest`)

- [ ] **Step 1: Write the failing tests:**
  - all three manifests read `0.8.0` and parse as JSON;
  - the README says "writes no releases";
  - the scenarios file lists 39 numbered scenarios, each tagged `unit: <test name>`, `live`, or `phase 2` (scenario 27 and any other scenario that rests on phase 2 behavior);
  - the powertrain example makes the merge-to-Done sentence conditional.
- [ ] **Step 2: Run to verify failure.**
- [ ] **Step 3: Edit, and write the scenarios file.** It maps spec acceptance scenarios 1 to 39 to the unit tests from Tasks 1 to 13, or marks them `live` or `phase 2`.
- [ ] **Step 4: Verify everything:**
  - `git diff --check main...HEAD`
  - `for f in .claude-plugin/plugin.json .codex-plugin/plugin.json .claude-plugin/marketplace.json .agents/plugins/marketplace.json; do python3 -m json.tool "$f" >/dev/null && echo "ok $f"; done`
  - `python3 -m unittest discover -s tests`, where all tests pass
  - `claude plugin validate .` when the CLI is available
  - `grep -rn '{{[A-Z_]*}}' templates/ | sort` matched against setup's substitution list

  Record each command and its result in `tests/promotion-path-validation.md`, including which checks need a live Linear workspace, a live repository with the Action installed, or Codex. Spec "Open before building" lists them: token revocation, the issue-history fields, attachment scope and replacement, and the PR attachment fields.
- [ ] **Step 5: Commit**, then push and open the PR when your human partner approves. Use `chore: release 0.8.0 with the status Action`.
