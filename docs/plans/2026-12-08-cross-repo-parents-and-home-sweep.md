# Cross-Repository Parents and the Home Sweep. Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Let one to-spec parent in a lead repository hold tickets that land in other repositories, each created by the rules of the repository it lands in; let a member session read the lead's spec and record a deviation there; let orientation show work across a repository's edge; and let `orient-spine` sweep the repositories a home repository points at. No skill is added and the status Action does not change.

**Architecture:**

- One new reference, `references/cross-repo.md`, holds the procedure (decisions 1 to 11 and 17), the placement steps, the recipe for listing another repository's status, and the list of the edit set's clauses with one fixed phrase each. Skills cite it; the contract template restates the parts that skills outside this plugin need.
- The contract template gains one group of bullets under "Publishing tickets (to-tickets)" that opens with fixed words, and one clause in each of the bullets decision 19 names. Installed contracts get the same text through one new migration edit set, "cross-repository text", which can be installed in part and reports what it left out.
- The lifecycle skill applies decisions 7 and 8 whatever the installed contract's version. `orient-spine` gains the tie rule of decision 11, three briefing sections, and a sweep procedure. The audit gains three rows and a glossary of the orientation warnings.
- `templates/status_action.py` and `templates/status-action.yml` are not edited. The design now relies on behavior the script already has, so that behavior gets tests.

**Tech Stack:** Markdown skills, templates, and references; Python 3 `unittest` phrase tests and status Action tests (`python3 -m unittest discover -s tests`); `git` and `gh` in scratch repositories for the behavior scenarios.

**Spec:** `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md`, approved for planning by your human partner on 2026-12-08. "Decision N" below is that spec's numbering, and "item N" is an item of its "Open before building" section.

**Out of this plan:** any change to the status Action or its workflow file; a new skill, a new setup question, or a new contract placeholder; a pointer format or a stored list of a home repository's repositories; reading or writing Linear initiatives; updating installed contracts other than through `migrate-linear-tracking`; rewriting earlier specs or plans beyond one Status annotation. The spec's "Out of scope" section is the full list.

## Global Constraints

- **No skill is added or renamed.** Both plugin manifests keep their skill lists, and the README's skill counts stay as they are.
- **The status Action does not change.** Task 5 adds tests only. A test there that fails means the spec's reading of the script is wrong: stop, record it under "Questions for your human partner", and do not edit `templates/status_action.py` to make it pass.
- **Exact strings from the spec.** Copy these character for character wherever a task names them:
  - The line and its suffix: `Lands in: https://<host>/<owner>/<name>` and `(awaiting placement)`.
  - The opening words of the contract bullets: `**Tickets that land in another repository.**`
  - Report lines from a creating or working session:
    - `SYNC-TODO: place <ID> in <repository>`
    - `SYNC-TODO: check the app grants and Also merged on this team in <lead> and <repository> when placing <ID>`
    - `SYNC-TODO: add <status> to Also merged on this team in <repository>`
    - `SYNC-TODO: add blocks <blocker ID> -> <blocked ID>`
    - `SYNC-TODO: grant the status Action's app in <repository> access to team <KEY>`
    - `SYNC-TODO: unlink <parent ID> from PR <number> in <lead>`
    - `SYNC-TODO: append deviation to <spec path> in <lead>`
    - `SYNC-TODO: merge deviation PR <number> in <lead>`
    - `SYNC-TODO: close deviation PR <number> in <lead>`
  - Report lines from migration:
    - `SYNC-TODO: cross-repository text not installed`
    - `SYNC-TODO: cross-repository text incomplete (<section> not installed)`
    - `SYNC-TODO: cross-repository text incomplete (<clause> not placed)`
  - Completion comment lines: `Deviation recorded in spec: <short name>` (existing) and `Deviation not yet in spec: <short name>`.
  - Orientation warnings: `lands-in line unreadable: <ID>`; `shared line may be wrong: <project>` (existing, with a second cause); `lands in <repository>, worked here: <ID>`; `ticket awaiting placement: <ID>`; `status not recognized: <ID> (at <status>)`; and, in a table cell, `(status not recognized)`.
  - Briefing headings: `## Led elsewhere`, `## Waiting on`, `## Others wait on`, `## Cross-repository features`, `## Blocked across repositories`, `## By repository`. Sweep words: `Untracked`, `Not read`, `no spine`, `repository not known`.
  - Audit row names: `Lands-in lines / project`, `Cross-repository text / contract`, `App reach / status Action`.
  - Status Action lines that gain a second meaning (the script already prints them): `spec in another repository: <ID>` and `path not advanced: <ID> (at <status>)`.
  - Commands: `git -C <lead> fetch`; `git -C <lead> show <remote>/<entry branch>:<spec path>`; `gh pr list --state open --limit <n> --json number,title,files`; `gh pr diff <number>`; `gh pr view <number> -R <owner>/<name>`.
- **Plan-chosen, since the spec names none.** Each is recorded under the spec's `## Deviations` in Task 17.
  - Release version: `0.10.0` to `0.11.0`.
  - The words that pin decision 13's two answers in `skills/orient-spine/SKILL.md` and `references/target-repo.md`: `name one repository, or sweep`.
  - The last line of `references/target-repo.md`: `Every skill that writes works on one target per run; \`orient-spine\`'s sweep reads several and writes to none.`
  - The glossary's place: a new section `## Orientation warnings` in `references/settings-validation.md`, directly after `## Status Action reports`.
  - The section of `references/cross-repo.md` that lists the clauses: `## The edit set's clauses`.
  - One fixed phrase per clause of decision 19's set. A "clause" is one placement: text that goes in one bullet or paragraph. The clause's sentence may be worded as the task sees fit; the phrase appears in it verbatim, and nowhere else in the file that holds it.

    | # | Where it goes | Fixed phrase |
    |---|---|---|
    | 1 | `templates/issue-tracker.linear.md`, "Children follow their parent" | `except a ticket that lands in another repository, which takes the project that repository's rules give` |
    | 2 | same file, the to-tickets bullet that begins "If the source is an existing Linear issue" | `a ticket that lands in another repository is still a sub-issue of this source and takes that repository's project` |
    | 3 | same bullet | ``a source whose `Spec:` permalink names another repository`` |
    | 4 | "Spine walk before publishing" | `walk those tickets' scope against that repository's spine` |
    | 5 | "Finding and reading a spec parent" | `read the spec on the lead's entry branch` |
    | 6 | same bullet | `works only the sub-issues that land in this repository` |
    | 7 | "Status flow" | `under a cross-repository parent a PR names its own issue and nothing else` |
    | 8 | "Completion" | `the PR of an issue under a cross-repository parent carries no word for the parent` |
    | 9 | "Closure route", the bullet that allows `Related to <ID>` | `Under a cross-repository parent it is not at all` |
    | 10 | "Branches carry the identifier" | `under a cross-repository parent it carries only the feature slug` |
    | 11 | "Closing the parent" | ``Under a cross-repository parent no PR switches to `Fixes <parent-ID>` `` |
    | 12 | "Completion", the clause for a parent that is not a to-spec parent | ``a parent whose `Spec:` permalink names another repository is left to its lead`` |
    | 13 | "Closure route", the bullet on the last implementation dependency | `only a session whose target is the lead records that stage` |
    | 14 | the paragraph under `**Also merged on this team**` (only where the contract has `## Promotion path`) | `repositories on another team whose issues block, or are sub-issues of, this repository's` |
    | 15 | "Recording deviations" | `a deviation found in a member repository lands in the lead's spec file` |
    | 16 | "Retiring specs and plans", the trigger paragraph | `wherever it lands` |
    | 17 | "Retiring specs and plans", step 1, the comment sweep | ``appends any `Deviation not yet in spec:` bullet that the section lacks`` |
    | 18 | step 1, the open-PR listing | `gh pr list --state open --limit <n> --json number,title,files` |
    | 19 | step 1, a member ticket's PR | `gh pr view <number> -R <owner>/<name>` |
    | 20 | `templates/spine-section.linear.md`, the plan-retirement bullet (only where the contract has a Spine section) | `leaves a member ticket's file list and its SPINE-TODO lines alone` |

  - Where each fixed string must appear (the "where the skills and the template name them" of the spec's Testing section). `references/cross-repo.md` carries all of them. The others:

    | String | Also in |
    |---|---|
    | the `place`, `check the app grants`, `add <status>`, `add blocks`, and `grant` lines | `templates/issue-tracker.linear.md` ("Publishing tickets (to-tickets)") |
    | the `unlink` line | `templates/issue-tracker.linear.md` ("Branches carry the identifier"), `skills/linear-tracking/SKILL.md` |
    | the `append deviation` and `merge deviation PR` lines, `Deviation not yet in spec: <short name>` | `templates/issue-tracker.linear.md` ("Recording deviations"), `skills/linear-tracking/SKILL.md` ("Finish once") |
    | the `close deviation PR` line | `templates/issue-tracker.linear.md` ("Retiring specs and plans") |
    | the three migration lines | `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md` |
    | the five orientation warnings and `(status not recognized)` | `skills/orient-spine/SKILL.md`, `references/settings-validation.md` (`## Orientation warnings`) |
    | the four tie-test warnings (all but `status not recognized`) | `references/folder-projects.md` ("Shared projects") |
    | the six briefing headings and the four sweep words | `skills/orient-spine/SKILL.md` |

- **Packages.** No skill changes, so `.claude-plugin/plugin.json` and `.codex-plugin/plugin.json` change only in their version field, with the two version fields of `.claude-plugin/marketplace.json`. `.agents/plugins/marketplace.json` carries no version and is parsed, not edited.
- **No placeholder is added.** The contract template keeps exactly these: `DEFAULT_BRANCH`, `EXTRA_PROJECTS`, `GITHUB_INTEGRATION`, `PROJECT_ID`, `PROJECT_NAME`, `PROJECT_PROPERTY`, `PROJECT_SHARED`, `RELEASE_TRACKING`, `TEAM_ID`, `TEAM_KEY`, `TEAM_PROPERTY`.
- **Fundamentals keeps ten invariants and eleven `## ` headings.** `tests/test_target_repo_contract.py::FundamentalsTest::test_counts_do_not_change` and `tests/test_completion_scope_contract.py` already pin this.
- **Prose rules.** No em dash and no en dash in any file this plan adds or edits; use a colon or a semicolon. "Your human partner", never "the user". Examples use `acme/protocol`, `acme/firmware`, `acme/console`, `acme/home-teleop`, team keys `PLAT` and `APP`, and identifiers such as `PLAT-210`, as the spec does; no real workspace, team, or issue is named in any file, commit message, or PR.
- **No `cd`.** Every command a task adds to a skill or reference uses `git -C`, an absolute path, or `gh -R`, as `references/target-repo.md` requires.
- **Earlier documents keep their history.** The only edit to an earlier spec is one sentence appended to the Status line of `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md`. The body of the 2026-12-05 spec is not edited; Task 17 appends a `## Deviations` section at its end.
- **Test command:** `python3 -m unittest discover -s tests`. Run it before the first edit and after every task.
- **Each task ends in one commit** that holds its tests and its text together, so the suite passes at every commit.

## Review Focus

1. **A PR under a cross-repository parent names its own ticket only.** The template's Status flow, Completion, Closing the parent, Branches, and Closure route bullets, the lifecycle skill, and fundamentals must all say it. One surface left on `Part of <parent-ID>` gives a release-scope parent pre-merge statuses, or lets the lead's last PR close a parent while a member's ticket is open. Tasks 7, 8, and 11 pin this.
2. **The awaiting-placement form ties a ticket to nothing.** It is left out of `shared line may be wrong` and of the `Lands-in lines / project` row, it stops Start work in any repository, and it still counts as naming a repository when deciding whether a parent is cross-repository. Tasks 6, 9, 11, 12, and 14 pin this.
3. **Five causes, one fallback.** No path, no contract, another tracker, ids Linear does not return, and a parent Linear refuses all end the same way when nobody answers: the ticket is created in the lead with the suffix and both report lines. No ticket is left parentless in a member, and no local fallback file is written for it. Tasks 6, 8, and 9 pin this.
4. **"Recognized" has one definition.** The reference, the template paragraph, orientation, and the glossary all point at the status Action's `linear_merge_state` order, and all name both causes of a status that is not recognized. No text tells anyone to list a pre-merge status. Tasks 6, 12, and 14 pin this.
5. **A sweep writes nothing.** No file, no Linear write, in the home repository or in any target; an unattended sweep starts only where the home block is present. Task 13 pins this.
6. **A set that installs in part says so.** Migration reports each clause it left out by its fixed phrase, the audit names the same phrase, and the `Also merged on this team` paragraph is never counted missing in a contract with no `## Promotion path`. Tasks 14 and 15 pin this.
7. **The lead retires; a member retires nothing.** Evidence for a member ticket is read in the repository its attachment URL names, an open deviation PR is named and never closed or merged by the retiring session, and the lead's spine pass leaves member tickets alone. Tasks 6 and 8 pin this.

## Questions for your human partner

Writing this plan found the gaps below. None contradicts a decision. Each has a default the tasks follow, so nothing here blocks the build except where it says so; say so before Task 5 if a default is wrong.

1. **Whether the build waits for Tasks 1 to 4.** They are the checks the spec lists as not run. Each needs a live Linear workspace, and some need a workspace admin, a private team, or a second agent. Default: the build does not wait. A check with no go-ahead or no environment is recorded as `unverified` with the exact check still to run, and the release notes list it. The spec's text holds under every result each item lists; a result outside those is brought back to you before any text departs from the spec.
2. **Where the live checks run.** Tasks 1 to 4 create scratch issues, and Task 1 and Task 2 need a Linear app that a workspace admin installs. Which workspace, which teams, and who installs the app are yours to name. No default: those tasks do not start without it.
3. **The release version.** The spec says "a minor bump" and names no number. Default: `0.11.0`.
4. **Files the spec's Architecture section does not list but the work must change.** Its Testing section, or an existing test, forces each: `tests/test_status_action_run.py`, `tests/test_status_action_linear.py`, `tests/lifecycle-scenarios.md`, `tests/lifecycle-validation.md`, `tests/settings-validation-scenarios.md`, `tests/settings-validation-results.md`, `tests/test_folder_project_contract.py` (pins the words decision 13 replaces), `tests/test_target_repo_contract.py` (pins the README's scenario numbers as 1 to 35), and `tests/test_promotion_path_contract.py` (pins the version). Default: change them as the tasks say.
5. **There is no glossary of orientation warnings today.** Architecture asks for "glossary lines for the new orientation warnings" in `references/settings-validation.md`; that file documents only status Action report lines. Default: a new section, `## Orientation warnings`, after `## Status Action reports`, holding the five warnings of this spec.
6. **The fixed phrase of each clause.** Decision 19 says `references/cross-repo.md` lists the clauses "with one fixed phrase each" and gives no phrases. It also leaves open whether "the PR-words clause" in three bullets is one clause or three. Default: one clause per placement, twenty in all, with the phrases in "Global Constraints".
7. **An installed GraphQL copy older than this release.** Setup copies `references/graphql.md` into each repository, and `skills/orient-spine/SKILL.md` and `skills/linear-tracking/SKILL.md` each list what an older copy lacks and take it from the plugin's file. The new recipes must join those lists or an existing repository gets none of decision 12. Architecture does not name this edit. Default: Tasks 11 and 12 extend both lists.
8. **Two README passages that the new design contradicts.** "Home repositories" has a paragraph that ends "No skill sweeps the repositories a home repository points at", and "Out of scope" lists "cross-repository parents and an orientation sweep across a home repository's pointers". Architecture names the sections and not these sentences. Default: Task 16 rewords both.
9. **The `orient-spine` description.** Its frontmatter description, which decides when the skill is offered, does not mention a sweep, and Architecture lists the skill's sections only. Default: leave the description as it is; the README and the skill body carry the sweep. Say so if a request such as "what is pending across my repositories" should be named there.
10. **Which test file holds which status Action case.** The spec says `tests/test_status_action_*.py`. Default: run-level cases in `tests/test_status_action_run.py`, client cases in `tests/test_status_action_linear.py`. The member's run with the same path is already covered by `ParentTests.test_approved_foreign_parent_follows_and_is_reported`, which also shows the member's run setting a status on the lead's parent; Task 5 adds the lead's side of the different-path case.
11. **A script installed from an earlier release.** "Existing repositories" says this was not checked. It needs no Linear access: Task 4 reads the script as first released and runs Task 5's parent cases against it. If that script counts sub-issues differently, the README's migration section must say that a lead updates its installed Action first; that sentence is not in the spec and would come back to you.
12. **Files this plan does not touch,** in case one was expected: `docs/examples/issue-tracker.simple.md` and `docs/examples/issue-tracker.powertrain.md` (they carry none of the changed bullets), `templates/wayfinding-section.linear.md`, `templates/folder-project.md`, `skills/setup-linear-tracking/SKILL.md`, `skills/setup-spine/SKILL.md`, `skills/amend-spine/SKILL.md`, and `references/pr-review.md`.

---

**Before Task 1:** the approved spec is already on `main` (`13e0210`). Start from a clean tree on a branch cut from fresh `origin/main`, and confirm `python3 -m unittest discover -s tests` passes before any edit. This plan was written without running any of Tasks 1 to 4, and without any read of or write to Linear.

### Task 1: Live check: what an app token reads on a team the app is not granted (item 8)

**Needs:** a live Linear workspace, a workspace admin to install a client-credentials app on one team only, and your human partner's explicit go-ahead for this task by name. Without all three, do Step 1 only, record the three reads as `unverified`, and go on.

**Files:**
- Create: `tests/cross-repo-validation.md` (first section `## Open before building`; Task 17 completes the file)

**Decisions that depend on the result:** decision 7 (the grant as a requirement, in both directions: the lead's app against a member's team, and a blocked repository's app against the blocker's team); decision 17 (its note that a ticket the session cannot read may be missing from the parent's sub-issues); decision 20 (the `App reach / status Action` row); open question 6; and the two "cannot read" rows of the spec's "Error handling" table. Task 5's `test_sub_issue_read_as_not_found_is_skipped` and `test_sub_issue_read_refused_fails_the_parent` show what the script does with each answer.

- [ ] **Step 1: Create the record.** `tests/cross-repo-validation.md` opens with one paragraph naming the spec and this plan, then `## Open before building` with one `###` heading per check of Tasks 1 to 4. Each heading gets: how the answer was established (a live read, a live write, documentation with the date read, a code read, or `unverified`), the answer, and the exact check still to run. No workspace, team, or issue is named: write "team A (granted)" and "team B (not granted)".

- [ ] **Step 2: Set up, with the go-ahead.** On team A: a scratch parent, and a second scratch issue. On team B: a scratch sub-issue of that parent, and a scratch issue that blocks the second issue on team A. Create all four at Canceled where the API allows it, so no automation acts on them.

- [ ] **Step 3: Make the three reads with the app's token,** using the queries the script sends (`references/graphql.md`, "Status Action", "Issue reads"):
  1. The parent's `children` list: is the team B sub-issue in it?
  2. The team B sub-issue by identifier: a null issue or `Entity not found`, or a refusal such as `FORBIDDEN`?
  3. The team A issue's `inverseRelations`: is the team B blocker's entry left out, returned with no issue, or is the nested read refused?

- [ ] **Step 4: Clean up and record.** Cancel the four issues and move them to the trash, as item 1's run did. Record each read's result and the response excerpt that shows it, with identifiers replaced.

- [ ] **Step 5: Apply the result.**
  - Read 1 missing, or read 2 answered as not found; read 3 left out or returned with no issue: the spec's text holds as written. A missing grant is silent, and the grant, the report line, and the audit row are the guard. No change.
  - Read 2 refused: the parent fails each run as `Linear unavailable: <ID>` and never moves early, which the spec names as the one visible case. The spec's text still holds. Tell your human partner: the `App reach / status Action` row and the `Linear unavailable` line in `references/settings-validation.md` could then name a missing grant as a cause, which is a sentence the spec does not have.
  - Read 3 refused: every issue so blocked fails its read. Same handling as the line above.
  - Any other result: stop and ask before Task 6.

- [ ] **Step 6: Commit**

```bash
git add tests/cross-repo-validation.md
git commit -m "docs(tests): record the app-reach check for cross-repository parents"
```

### Task 2: Live check: how a team is added to an installed app (item 9)

**Needs:** a live Linear workspace, a workspace admin, and your human partner's explicit go-ahead for this task by name. Without them, record the three questions as `unverified` and go on.

**Files:**
- Modify: `tests/cross-repo-validation.md`

**Decisions that depend on the result:** decision 7 (how the grant named by `SYNC-TODO: grant the status Action's app in <repository> access to team <KEY>` is made); decision 20 (the third row's next step, and why it reads `UNVERIFIED`); the README's "Linear OAuth app" text in Task 16; and the "Existing repositories" bullet on a lead whose app is granted only its own team.

- [ ] **Step 1: With the go-ahead, answer three questions** using the app from Task 1:
  1. Repeat the README's install step through the consent URL with team B selected and team A not selected. Afterwards, does the app's token read team A, team B, or both? This says whether a second install adds teams or replaces the selection.
  2. Does the app's token read a public team it was never given?
  3. Is there any Linear page, for an admin or for the app's owner, that lists the teams an installed app can read?

- [ ] **Step 2: Record each answer** with the steps taken and what was seen.

- [ ] **Step 3: Apply the result.**
  - A repeat adds, or replaces: the spec's step holds either way, because it selects the repository's own team again together with every named team. No change.
  - The app reads public teams it was not given: the grant matters only for private teams. That narrows decision 7 and the third audit row; stop and ask before Tasks 14 and 16.
  - A page lists an app's teams: the third row could be verified by a person where it now reads `UNVERIFIED`. That changes decision 20's row; stop and ask before Task 14.

- [ ] **Step 4: Commit**

```bash
git add tests/cross-repo-validation.md
git commit -m "docs(tests): record how a team is added to the status Action's app"
```

### Task 3: Live check: what moving an issue to another team does (item 10)

**Needs:** a live Linear workspace with two teams and your human partner's explicit go-ahead for this task by name. Without them, record the two questions as `unverified` and go on.

**Files:**
- Modify: `tests/cross-repo-validation.md`

**Decisions that depend on the result:** decision 5 (the placement steps: the project and labels are set after the move, the parent is confirmed and set again where the move dropped it, and the report's `<ID>` is the identifier from before the move); the placement steps of `references/cross-repo.md` in Task 6; decision 11 (a half-placed ticket queued in the member's briefing); and the scenario "a fallback ticket whose parent link is gone after the move".

- [ ] **Step 1: With the go-ahead, set up three scratch issues** on team A: a parent, a sub-issue of it whose description carries `Lands in: https://github.com/acme/console (awaiting placement)`, and a third issue that blocks the sub-issue.

- [ ] **Step 2: Move the sub-issue to team B** in the Linear app, as a person placing it would, then read it back by its old identifier and by its new one. Record:
  1. whether the parent link survived;
  2. what the `blocks` relation shows from each end, and which identifier the blocker's side shows;
  3. as a cross-check of the documentation the spec cites: the new identifier, the old one still resolving, team labels removed, the project removed, and the mapped status.

- [ ] **Step 3: Clean up and record.** Cancel the three issues and move them to the trash.

- [ ] **Step 4: Apply the result.**
  - The parent link survives, or does not: the placement steps confirm the parent either way. No change; the record says which.
  - The `blocks` relation is kept from both ends: no change.
  - The `blocks` relation is lost, or one end no longer resolves: the placement steps need one more line, "add the `blocks` relation again", and the fallback's second report line would need to say so. Neither is in the spec; stop and ask before Task 6.
  - A cross-check differs from the documentation: stop and ask before Task 6.

- [ ] **Step 5: Commit**

```bash
git add tests/cross-repo-validation.md
git commit -m "docs(tests): record what moving an issue between teams keeps"
```

### Task 4: The other parts the spec lists as not run

**Needs:** each step says what it needs. Steps 1 to 5 need a live Linear workspace and your human partner's explicit go-ahead, given for the step by name; some also need a live GitHub repository. Steps 6 and 7 need no Linear access. A step whose needs are not met is recorded as `unverified` with the exact check still to run.

**Files:**
- Modify: `tests/cross-repo-validation.md`

- [ ] **Step 1: A private team (item 1).** Needs: a private team and an account that is a member of it, and the go-ahead for live writes. Check that Linear accepts a `blocks` relation between an issue on a public team and one on the private team, and a sub-issue on the private team under a parent on the public one, through the MCP tools and through GraphQL. **Depends on it:** decision 5's fifth cause (a parent Linear refuses) and decision 6's `SYNC-TODO: add blocks <blocker ID> -> <blocked ID>`. Accepted or refused, both fallbacks stay as written; the record says which case is real.

- [ ] **Step 2: A private team the account is not in (item 7).** Needs: a private team the session's account does not belong to, and the go-ahead for live reads. Check what Linear returns for that team's id and a project id on it, and whether a parent's sub-issue list, read with that account, includes a sub-issue on that team. **Depends on it:** decision 5's fourth cause (ids Linear does not return), and decision 17's note that a ticket on a team the session cannot read may be missing from the parent's sub-issues with nothing to detect it. A sub-issue that is listed but unreadable would let the retirement trigger name it; that is a change to decision 17, so stop and ask.

- [ ] **Step 3: The status Action on a live repository (item 2, and decision 7's last bullets).** Needs: two scratch GitHub repositories with the status Action installed, a live Linear workspace, and the go-ahead. Run the lead's Action with a to-spec parent whose sub-issues sit in another project and on another team the app is granted, at a same-named path status, at a completed state, at a listed `Also merged on this team` status, and at a status that is not recognized. Then run a member's Action where the lead's parent sits in one of the member's own projects on one team, once with the same path and once with a different one. **Depends on it:** decision 7's account of how the parent moves, and the second meanings of `spec in another repository: <ID>` and `path not advanced: <ID> (at <status>)` in Task 14. Task 5 covers the same cases against stubs; a live result that differs from Task 5 stops the build.

- [ ] **Step 4: A large project (items 3 and 5).** Needs: read access to a project of thousands of issues and the go-ahead for live reads with a personal API key. Run the relations recipe of Task 10 and the description filter of Task 14 against it; record the reported complexity, the reply size with descriptions reduced, the time, and the pages read. **Depends on it:** decision 12's recipe (its page sizes and its client-side reduction) and the `Lands-in lines / project` row's paging in decision 20. A reply that exceeds Linear's limits changes the recipe's page sizes, which are plan-level detail; a recipe that cannot run at all goes back to your human partner.

- [ ] **Step 5: PR links Linear makes on its own (item 4, and decision 7's branch rule).** Needs: a scratch GitHub repository with the Linear integration, a scratch issue, and the go-ahead. Check two things. First, whether Linear attaches a PR whose title or body mentions an identifier with no magic or relation word. Second, whether renaming a branch whose name carried an identifier takes back the link Linear made from it, before a PR opens and after. **Depends on it:** decision 10 (the spec-only PR names no issue, so the first answer is avoided either way) and decision 7's integration-branch rule (the session renames the branch before its PR opens, and reports `SYNC-TODO: unlink <parent ID> from PR <number> in <lead>` when the PR is open). If a rename before the PR opens leaves the link in place, the rename does not do what decision 7 expects: stop and ask before Tasks 8 and 11.

- [ ] **Step 6: Codex and a home repository's instruction files (item 6).** Needs: a Codex session in a scratch home repository; no Linear access. Record which of `AGENTS.md`, `CLAUDE.md`, and an `@` import Codex loads from the root and from a subdirectory. **Depends on it:** decision 14, which reads the files from disk whatever the agent loaded, so no result changes the text; the record replaces "Codex was not run".

- [ ] **Step 7: A status Action script from an earlier release ("Existing repositories").** Needs: nothing live. Find the script as first released with `git log --oneline -- templates/status_action.py`, write that version to a scratch directory outside the repository with `git show <commit>:templates/status_action.py`, and run Task 5's `CrossRepositoryParentTests` against it by putting that directory first on `sys.path`. Do this after Task 5. **Depends on it:** the "Existing repositories" bullet that the installed Action does not change. If the earlier script passes, record it. If it fails a case, a lead on that script counts a member's tickets differently: record which, and bring question 11 to your human partner before Task 16.

- [ ] **Step 8: Commit**

```bash
git add tests/cross-repo-validation.md
git commit -m "docs(tests): record the remaining open-before-building checks"
```

### Task 5: Status Action: tests for the behavior the design relies on

**Files:**
- Modify: `tests/test_status_action_run.py`, `tests/test_status_action_linear.py`
- Not modified: `templates/status_action.py`, `templates/status-action.yml`

**Interfaces:**
- Produces: the test names that `tests/cross-repo-scenarios.md` (Task 16) cites with `unit:` tags.

These tests describe the script as it is. They were tried against the script at `13e0210` while this plan was written and pass with no code change, so Step 2 expects a pass, not a failure. A failure means the script or the spec's reading of it has changed: stop and record it under "Questions for your human partner".

- [ ] **Step 1: Add the tests.** In `tests/test_status_action_run.py`, after `ReadyForDevTests`:

```python
def elsewhere(identifier, name, kind="started", labels=()):
    """A ticket on another team, in no project of this repository: a same-named status has another id."""
    return sa.Issue(id=f"id-{identifier}", identifier=identifier, team_id="team-2",
                    state=sa.State(f"team-2-{name}", name, kind), labels=frozenset(labels), description="",
                    children=(), blockers=())


class CrossRepositoryParentTests(RunTestCase):
    """This repository leads: to-spec parent ENG-20, its own ticket ENG-21, and tickets that land elsewhere."""

    def lead(self, *others, at="In Review"):
        children = ("ENG-21", *(i.identifier for i in others))
        return FakeLinear(parent("ENG-20", "In Progress", children), issue("ENG-21", at), *others,
                          project=["ENG-20", "ENG-21"])

    def promoted(self):
        r = self.repo
        return [r.feature(21, "Fixes ENG-21", NOW - timedelta(hours=4)), r.promote(23, NOW - timedelta(hours=3))]

    def own_ticket(self):
        return applied("ENG-21", "In Review", "In Main", 21)

    def test_sub_issue_on_another_team_counts_by_status_name(self):
        result = self.sweep(self.lead(elsewhere("APP-5", "In Staging")), FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Staging", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_on_another_team_at_a_completed_state_is_at_the_last_step(self):
        result = self.sweep(self.lead(elsewhere("APP-5", "Shipped", "completed")), FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Main", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_at_an_also_merged_status_is_at_the_entry_step(self):
        listed = contract(THREE_ROWS.steps, release=THREE_ROWS.release, also_merged={"In QA"})
        result = self.sweep(self.lead(elsewhere("APP-5", "In QA")), FakeGitHub(self.promoted()), listed)
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Staging", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_at_an_unrecognized_status_holds_the_parent_and_prints_nothing(self):
        result = self.sweep(self.lead(elsewhere("APP-5", "Code Review")), FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([self.own_ticket()], [], []))

    def test_sub_issue_read_as_not_found_is_skipped(self):
        """What a missing app grant can look like: the parent moves with APP-5 open."""
        linear = FakeLinear(parent("ENG-20", "In Progress", ("ENG-21", "APP-5")), issue("ENG-21", "In Review"),
                            project=["ENG-20", "ENG-21"])
        result = self.sweep(linear, FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([applied("ENG-20", "In Progress", "In Main", 21),
                                               self.own_ticket()], [], []))

    def test_sub_issue_read_refused_fails_the_parent(self):
        class Refused(FakeLinear):
            def issue(self, identifier):
                if identifier == "APP-5":
                    raise sa.LinearUnavailable("Linear refused the read")
                return super().issue(identifier)

        linear = Refused(parent("ENG-20", "In Progress", ("ENG-21", "APP-5")), issue("ENG-21", "In Review"),
                         project=["ENG-20", "ENG-21"])
        result = self.sweep(linear, FakeGitHub(self.promoted()))
        self.assertEqual(result, sa.RunResult([self.own_ticket()], [], ["Linear unavailable: ENG-20"]))

    def test_branch_carrying_the_parents_identifier_is_evidence_for_the_parent(self):
        """The case decision 7's branch rule avoids: an integration branch named for the parent."""
        integration = dataclasses.replace(self.repo.feature(25, "Haptic channel", NOW - timedelta(hours=2)),
                                          head_ref="eng-20-haptic-channel")
        self.assertEqual(sa.evidence_ids(integration, "ENG"), {"ENG-20"})
        linear = self.lead(elsewhere("APP-5", "In Progress"), at="In Progress")
        result = self.sweep(linear, FakeGitHub([integration]))
        self.assertEqual(result, sa.RunResult([], ["parent ahead of sub-issues: ENG-20"], []))

    def test_leads_parent_at_a_members_status_is_reported_not_advanced(self):
        """The lead's side of two repositories with different paths (decision 7, last bullet)."""
        two_rows = contract((sa.Step("staging", "In Staging"), sa.Step("main", "Done")))
        feature = self.repo.feature(21, "Fixes ENG-21", NOW - timedelta(hours=4))
        linear = FakeLinear(parent("ENG-20", "In Main", ("ENG-21",)), issue("ENG-21", "In Staging"),
                            project=["ENG-20", "ENG-21"])
        result = self.sweep(linear, FakeGitHub([feature]), two_rows)
        self.assertEqual(result, sa.RunResult([], ["path not advanced: ENG-20 (at In Main)"], []))


class MemberTicketTests(RunTestCase):
    def test_pr_linked_from_the_lead_holds_the_ticket_as_spanning(self):
        """The case decision 10 avoids: a spec-only PR in the lead that names the member's ticket."""
        mine = self.repo.feature(41, "Fixes ENG-41", NOW - timedelta(hours=1))
        linear = FakeLinear(issue("ENG-41", "In Review"))
        linear.attached["ENG-41"] = [pr_attachment(41, merged_at=mine.merged_at),
                                     pr_attachment(57, "org/b", status="open")]
        first = self.sweep(linear, FakeGitHub([mine]))
        self.assertEqual(first, sa.RunResult([], [], []))
        self.assertEqual([w[:2] for w in linear.writes], [("record", "ENG-41")])
        linear.attached["ENG-41"][1] = pr_attachment(57, "org/b", merged_at=NOW)
        second = self.sweep(linear, FakeGitHub([mine]), now=NOW + timedelta(hours=1))
        self.assertEqual(second, sa.RunResult([], ["spans repositories: ENG-41 (no record from org/b)"], []))


class CrossTeamBlockerTests(RunTestCase):
    """A release-scope issue whose blocker sits on another team (decision 7, the grant the other way)."""

    def release(self):
        return issue("ENG-9", "Backlog", labels=("scope:release",), description=BLOCK, children=("ENG-1",),
                     blockers=("APP-7",))

    def dependency(self):
        return self.repo.feature(1, "Fixes ENG-1", datetime(2026, 11, 3, 9, 0, tzinfo=timezone.utc))

    def test_blocker_read_as_not_found_is_dropped_and_ready_for_dev_is_recorded(self):
        linear = FakeLinear(issue("ENG-1", "In Review"), self.release(), project=["ENG-9"])
        result = self.sweep(linear, FakeGitHub([self.dependency()]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "In Staging", 1),
                                               applied("ENG-9", "Backlog", "Ready for Dev")], [], []))

    def test_readable_open_blocker_on_another_team_holds_ready_for_dev(self):
        linear = FakeLinear(issue("ENG-1", "In Review"), self.release(), elsewhere("APP-7", "In Progress"),
                            project=["ENG-9"])
        result = self.sweep(linear, FakeGitHub([self.dependency()]))
        self.assertEqual(result, sa.RunResult([applied("ENG-1", "In Review", "In Staging", 1)], [], []))
```

  In `tests/test_status_action_linear.py`, in `ReadTests`:

```python
    def test_blocker_entry_with_no_issue_is_dropped(self):
        node = issue_node(inverseRelations=page([{"type": "blocks", "issue": None}, {"type": "blocks"},
                                                 {"type": "blocks", "issue": {"identifier": "ENG-9"}}]))
        linear, _ = client(data({"issue": node}))
        self.assertEqual(linear.issue("ENG-1").blockers, ("ENG-9",))

    def test_refused_issue_read_is_a_failure_not_a_missing_issue(self):
        linear, _ = client({"errors": [{"message": "Forbidden", "extensions": {"code": "FORBIDDEN"}}]})
        with self.assertRaises(sa.LinearUnavailable):
            linear.issue("APP-5")
```

  A sub-issue missing from the parent's list cannot be told from a parent that never had it, so no test covers that case; the grant guards it.

- [ ] **Step 2: Run:** `python3 -m unittest tests.test_status_action_run.CrossRepositoryParentTests tests.test_status_action_run.MemberTicketTests tests.test_status_action_run.CrossTeamBlockerTests tests.test_status_action_linear.ReadTests -v`. Expected: every test passes. Confirm `git diff --stat -- templates` prints nothing.

- [ ] **Step 3: Commit**

```bash
git add tests/test_status_action_run.py tests/test_status_action_linear.py
git commit -m "test: pin the status Action behavior that cross-repository parents rely on"
```

### Task 6: The cross-repository reference and its contract test

**Files:**
- Create: `references/cross-repo.md`, `tests/test_cross_repo_contract.py`

**Interfaces:**
- Produces: the section names and fixed phrases that Tasks 8, 9, 11, 12, 14, and 15 cite; the `CLAUSES`, `SYNC_TODOS`, and `WARNINGS` constants that later tasks' tests reuse.

- [ ] **Step 1: Write the failing tests.** Create `tests/test_cross_repo_contract.py`:

```python
"""Phrase-level consistency checks for the cross-repository surfaces.

These catch a renamed section, a dropped rule, or a report line spelled two ways. They do not read the
instructions for meaning, exercise Linear or GitHub, or run an agent.
"""

import pathlib
import re
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]
REFERENCE = "references/cross-repo.md"
TRACKER = "templates/issue-tracker.linear.md"
SPINE_SECTION = "templates/spine-section.linear.md"
DASHES = (chr(0x2014), chr(0x2013))
OPENING = "**Tickets that land in another repository.**"
LINE = "Lands in: https://<host>/<owner>/<name>"
SUFFIX = "(awaiting placement)"

SYNC_TODOS = {
    "place": "SYNC-TODO: place <ID> in <repository>",
    "check": "SYNC-TODO: check the app grants and Also merged on this team in <lead> and <repository> "
             "when placing <ID>",
    "status": "SYNC-TODO: add <status> to Also merged on this team in <repository>",
    "blocks": "SYNC-TODO: add blocks <blocker ID> -> <blocked ID>",
    "grant": "SYNC-TODO: grant the status Action's app in <repository> access to team <KEY>",
    "unlink": "SYNC-TODO: unlink <parent ID> from PR <number> in <lead>",
    "append": "SYNC-TODO: append deviation to <spec path> in <lead>",
    "merge": "SYNC-TODO: merge deviation PR <number> in <lead>",
    "close": "SYNC-TODO: close deviation PR <number> in <lead>",
    "declined": "SYNC-TODO: cross-repository text not installed",
    "section": "SYNC-TODO: cross-repository text incomplete (<section> not installed)",
    "clause": "SYNC-TODO: cross-repository text incomplete (<clause> not placed)",
}
WARNINGS = {
    "unreadable": "lands-in line unreadable: <ID>",
    "shared": "shared line may be wrong: <project>",
    "worked": "lands in <repository>, worked here: <ID>",
    "awaiting": "ticket awaiting placement: <ID>",
    "status": "status not recognized: <ID> (at <status>)",
}
NOT_YET = "Deviation not yet in spec: <short name>"
# (file, anchor that finds the one bullet or paragraph, fixed phrase). None as the anchor means "the whole file".
CLAUSES = (
    (TRACKER, "- **Children follow their parent:**",
     "except a ticket that lands in another repository, which takes the project that repository's rules give"),
    (TRACKER, "- If the source is an existing Linear issue",
     "a ticket that lands in another repository is still a sub-issue of this source and takes that "
     "repository's project"),
    (TRACKER, "- If the source is an existing Linear issue",
     "a source whose `Spec:` permalink names another repository"),
    (TRACKER, "- **Spine walk before publishing:**", "walk those tickets' scope against that repository's spine"),
    (TRACKER, "- **Finding and reading a spec parent:**", "read the spec on the lead's entry branch"),
    (TRACKER, "- **Finding and reading a spec parent:**", "works only the sub-issues that land in this repository"),
    (TRACKER, "- **Status flow:**", "under a cross-repository parent a PR names its own issue and nothing else"),
    (TRACKER, "- **Completion:**",
     "the PR of an issue under a cross-repository parent carries no word for the parent"),
    (TRACKER, "A PR references one with `Related to <ID>` or not at all",
     "Under a cross-repository parent it is not at all"),
    (TRACKER, "- **Branches carry the identifier:**",
     "under a cross-repository parent it carries only the feature slug"),
    (TRACKER, "- **Closing the parent:**", "Under a cross-repository parent no PR switches to `Fixes <parent-ID>`"),
    (TRACKER, "- **Completion:**", "a parent whose `Spec:` permalink names another repository is left to its lead"),
    (TRACKER, "The session finishing the last implementation dependency",
     "only a session whose target is the lead records that stage"),
    (TRACKER, "**Also merged on this team** names",
     "repositories on another team whose issues block, or are sub-issues of, this repository's"),
    (TRACKER, None, "a deviation found in a member repository lands in the lead's spec file"),
    (TRACKER, "retire its documents", "wherever it lands"),
    (TRACKER, None, "appends any `Deviation not yet in spec:` bullet that the section lacks"),
    (TRACKER, None, "gh pr list --state open --limit <n> --json number,title,files"),
    (TRACKER, None, "gh pr view <number> -R <owner>/<name>"),
    (SPINE_SECTION, "- **Plan retirement.**", "leaves a member ticket's file list and its SPINE-TODO lines alone"),
)


def read(path):
    return (ROOT / path).read_text()


def section(text, heading):
    """The body under one heading, up to the next heading of the same or a higher level."""
    depth = len(heading.split(" ", 1)[0])
    start = text.index(heading + "\n") + len(heading) + 1
    following = re.search(r"(?m)^#{1,%d} " % depth, text[start:])
    return text[start:start + following.start()] if following else text[start:]


def line_with(text, anchor):
    lines = [l for l in text.splitlines() if anchor in l]
    assert len(lines) == 1, (anchor, len(lines))
    return lines[0]


class ReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read(REFERENCE)

    def test_headings(self):
        headings = re.findall(r"(?m)^## (.+)$", self.text)
        self.assertEqual(headings, [
            "The lead repository and its parent", "The `Lands in:` line", "Creating a ticket for a member",
            "Order across repositories", "PR words and branches", "Starting work",
            "Reading the spec from a member", "Recording a deviation from a member", "Whose issue it is",
            "Retirement across repositories", "Placing a ticket", "Listing another repository's status",
            "The edit set's clauses"])

    def test_the_line_and_how_it_is_compared(self):
        body = section(self.text, "## The `Lands in:` line")
        for phrase in (LINE, SUFFIX, "on a line of its own", "by owner and name, without regard to case",
                       "The host is written and not compared", "read as no line", WARNINGS["unreadable"],
                       "renamed, transferred, or cloned from a fork", "never rewrites it on an inference"):
            self.assertIn(phrase, body)

    def test_five_causes_end_in_one_fallback(self):
        body = section(self.text, "## Creating a ticket for a member")
        for phrase in ("no path", "no contract", "another tracker", "Ids Linear does not return",
                       "refuses the ticket as a sub-issue", SYNC_TODOS["place"], SYNC_TODOS["check"],
                       "No local fallback file", "never created in the member without its parent",
                       "One ticket, one repository"):
            self.assertIn(phrase, body)

    def test_recognized_has_one_definition(self):
        body = section(self.text, "## Order across repositories")
        for phrase in ("linear_merge_state", "A pre-merge status is never added to the line",
                       SYNC_TODOS["status"], SYNC_TODOS["blocks"], "by repository and not by team"):
            self.assertIn(phrase, body)

    def test_pr_words_and_the_grant(self):
        body = section(self.text, "## PR words and branches")
        for phrase in ("`Fixes <ticket ID>`", "not `Part of`", "never `Fixes <parent ID>`", "No `Related to`",
                       "only the feature slug", SYNC_TODOS["unlink"], SYNC_TODOS["grant"],
                       "Only a session whose target is the lead"):
            self.assertIn(phrase, body)

    def test_start_work_names_three_readings(self):
        body = section(self.text, "## Starting work")
        for phrase in ("before the claim", SUFFIX, "three readings", "With nobody to answer",
                       "works only the sub-issues that land in this repository"):
            self.assertIn(phrase, body)

    def test_spec_and_deviation_commands(self):
        reading = section(self.text, "## Reading the spec from a member")
        self.assertIn("git -C <lead> fetch", reading)
        self.assertIn("git -C <lead> show <remote>/<entry branch>:<spec path>", reading)
        self.assertIn("never runs the spec-parent lookup", reading)
        deviation = section(self.text, "## Recording a deviation from a member")
        for phrase in ("names no issue", "Deviation recorded in spec: <short name>", NOT_YET,
                       SYNC_TODOS["append"], SYNC_TODOS["merge"]):
            self.assertIn(phrase, deviation)

    def test_tie_rule(self):
        body = section(self.text, "## Whose issue it is")
        for phrase in (WARNINGS["worked"], WARNINGS["shared"], WARNINGS["awaiting"],
                       "The status Action does not read the line"):
            self.assertIn(phrase, body)

    def test_retirement(self):
        body = section(self.text, "## Retirement across repositories")
        for phrase in ("gh pr list --state open --limit <n> --json number,title,files", "gh pr diff <number>",
                       "gh pr view <number> -R <owner>/<name>", SYNC_TODOS["close"], "It closes none",
                       "A member repository retires nothing"):
            self.assertIn(phrase, body)

    def test_placement_and_the_status_recipe(self):
        placing = section(self.text, "## Placing a ticket")
        for phrase in ("a person's step", "new identifier", "remove the suffix", "confirm the parent",
                       "both ways"):
            self.assertIn(phrase, placing)
        recipe = section(self.text, "## Listing another repository's status")
        for phrase in ("references/migrate-retrofit.md", "never from the template's literal defaults",
                       "`Role statuses`", "`Secret store`", "no `Status driver` line"):
            self.assertIn(phrase, recipe)

    def test_lists_every_clause_with_its_phrase(self):
        body = section(self.text, "## The edit set's clauses")
        self.assertIn(OPENING, body)
        for _, _, phrase in CLAUSES:
            self.assertIn(phrase, body)
        self.assertEqual(len({phrase for _, _, phrase in CLAUSES}), 20)

    def test_every_report_line_and_warning_is_here(self):
        for text in (*SYNC_TODOS.values(), *WARNINGS.values(), NOT_YET, "(status not recognized)"):
            self.assertIn(text, self.text)

    def test_no_cd_and_no_dashes(self):
        self.assertNotRegex(self.text, r"(?m)^\s*cd \S")
        for dash in DASHES:
            self.assertNotIn(dash, self.text)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract -v`. Expected: every test errors on the missing file.

- [ ] **Step 3: Write `references/cross-repo.md`** with the thirteen sections the test names, in that order. It opens with one paragraph: what the file is for, and that the terms lead repository, member repository, and cross-repository parent are the spec's. Content per section:
  - **The lead repository and its parent** (decisions 1 to 3): the lead is wherever `to-spec` runs and is recorded nowhere; the parent is the lead's ordinary to-spec parent and becomes cross-repository when a sub-issue's line names another repository; completion scope is the lead's.
  - **The `Lands in:` line** (decision 4): the form, who writes it and when (every ticket that lands outside the lead; the lead's own tickets from the first run that creates one elsewhere), that earlier tickets are listed in the report and not rewritten, how it is compared, what reads as no line, the suffix and what it ties, and that changing the line is half of a move.
  - **Creating a ticket for a member** (decision 5): target, project, team; the five causes and the one fallback with both report lines; a repository with no Linear contract; one ticket, one repository; the member's spine check of decision 18 before any ticket is created.
  - **Order across repositories** (decision 6): `blocks` across teams, the one definition of "recognized" in the script's order, both causes of a status that is not recognized, who reports a status a line lacks and for which pairs, and a refused relation.
  - **PR words and branches** (decision 7): every bullet of decision 7, including the grant in both directions and the hand rule.
  - **Starting work** (decision 8): the three stops, the three readings, the unattended rule, and `implement-spec`.
  - **Reading the spec from a member** (decision 9) and **Recording a deviation from a member** (decision 10).
  - **Whose issue it is** (decision 11).
  - **Retirement across repositories** (decision 17).
  - **Placing a ticket**: numbered steps for a ticket awaiting placement and for one whose work moves, with the checks placement owes in both directions (decisions 4 and 5). Where Task 3 was not run, the step that confirms the parent says so.
  - **Listing another repository's status**: the recipe of decision 19, citing the status Action item of `references/migrate-retrofit.md` for the one-row section.
  - **The edit set's clauses**: the opening words, then a table of the twenty clauses with the section each needs installed and its fixed phrase, copied from this plan's "Global Constraints".

- [ ] **Step 4: Run to verify pass:** `python3 -m unittest tests.test_cross_repo_contract -v`, then the full suite.

- [ ] **Step 5: Commit**

```bash
git add references/cross-repo.md tests/test_cross_repo_contract.py
git commit -m "feat: add the cross-repository reference"
```

### Task 7: Fundamentals

**Files:**
- Modify: `references/fundamentals.md`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class FundamentalsTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/fundamentals.md")

    def test_entity_mapping_rows(self):
        body = section(self.text, "## Entity mapping")
        unit = line_with(body, "| Unit of work")
        self.assertIn("one `Lands in:` line naming the repository its change lands in", unit)
        self.assertIn("created by that repository's contract", unit)
        document = line_with(body, "| In-flight long-form document")
        self.assertIn("a session in another repository records a deviation in the spec's own repository", document)

    def test_project_spine_allows_a_wider_read(self):
        body = section(self.text, "## Project spine")
        self.assertIn("an orientation run may read several repositories that a home repository points at", body)
        self.assertIn("derives the same picture for each and writes nothing", body)

    def test_integration_rule_exception(self):
        body = section(self.text, "## GitHub integration rule")
        container = "`Part of <parent-ID>` for an implementation-scope container"
        exception = "except under a parent with a sub-issue that lands in another repository"
        self.assertLess(body.index(container), body.index(exception))
        self.assertIn("a PR names its own issue only", body)
        self.assertIn("no `Related to` for a release-scope parent either", body)
        self.assertIn("the parent moves by its sub-issues", body)

    def test_counts_and_pointer(self):
        self.assertIn("ten invariants", self.text)
        self.assertEqual(len(re.findall(r"(?m)^## ", self.text)), 11)
        self.assertIn("references/cross-repo.md", self.text)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.FundamentalsTest -v`. Expected: the first three tests fail and the pointer assertion fails.

- [ ] **Step 3: Make decision 21's four changes,** each as an addition to an existing sentence or table cell, and add one pointer to `references/cross-repo.md` beside the Entity mapping change. Add no heading and no invariant.

- [ ] **Step 4: Run to verify pass,** then the full suite: `tests/test_target_repo_contract.py::FundamentalsTest` and `tests/test_completion_scope_contract.py` must still pass.

- [ ] **Step 5: Commit**

```bash
git add references/fundamentals.md tests/test_cross_repo_contract.py
git commit -m "feat: fundamentals name the lands-in line and the wider orientation read"
```

### Task 8: The contract template and the spine section

**Files:**
- Modify: `templates/issue-tracker.linear.md`, `templates/spine-section.linear.md`
- Test: `tests/test_cross_repo_contract.py`

**Interfaces:**
- Consumes: the clause table of Task 6.
- Produces: the installed-contract text that Tasks 14 and 15 detect.

- [ ] **Step 1: Write the failing tests**

```python
PLACEHOLDERS = {"DEFAULT_BRANCH", "EXTRA_PROJECTS", "GITHUB_INTEGRATION", "PROJECT_ID", "PROJECT_NAME",
                "PROJECT_PROPERTY", "PROJECT_SHARED", "RELEASE_TRACKING", "TEAM_ID", "TEAM_KEY", "TEAM_PROPERTY"}


class ContractTemplateTest(unittest.TestCase):
    def setUp(self):
        self.text = read(TRACKER)
        self.tickets = section(self.text, "## Publishing tickets (to-tickets)")

    def test_opening_words_start_one_bullet_of_the_tickets_section(self):
        self.assertEqual(self.text.count(OPENING), 1)
        self.assertIn("- " + OPENING, self.tickets)

    def test_ticket_bullets(self):
        added = self.tickets[self.tickets.index("- " + OPENING):]
        for phrase in ("Lands in: https://<host>/<owner>/<name>", SUFFIX, "references/cross-repo.md",
                       "created by the rules of the repository it lands in", "`Fixes <ticket ID>`",
                       SYNC_TODOS["place"], SYNC_TODOS["check"], SYNC_TODOS["status"], SYNC_TODOS["blocks"],
                       SYNC_TODOS["grant"]):
            self.assertIn(phrase, added)

    def test_every_clause_sits_in_its_bullet(self):
        for path, anchor, phrase in CLAUSES:
            text = read(path)
            self.assertEqual(text.count(phrase), 1, phrase)
            if anchor is not None:
                self.assertIn(phrase, line_with(text, anchor), phrase)

    def test_clauses_without_a_single_line_sit_in_their_section(self):
        deviations = section(self.text, "## Recording deviations")
        for phrase in ("a deviation found in a member repository lands in the lead's spec file", NOT_YET,
                       SYNC_TODOS["append"], SYNC_TODOS["merge"], "names no issue"):
            self.assertIn(phrase, deviations)
        retiring = section(self.text, "## Retiring specs and plans")
        first = retiring[retiring.index("1. **Reconcile the Deviations section**"):
                         retiring.index("2. **Amend the spine**")]
        for phrase in ("appends any `Deviation not yet in spec:` bullet that the section lacks",
                       "gh pr list --state open --limit <n> --json number,title,files", "gh pr diff <number>",
                       "gh pr view <number> -R <owner>/<name>", SYNC_TODOS["close"]):
            self.assertIn(phrase, first)

    def test_branches_bullet_names_the_unattended_report(self):
        self.assertIn(SYNC_TODOS["unlink"], line_with(self.text, "- **Branches carry the identifier:**"))

    def test_also_merged_paragraph_keeps_its_name(self):
        paragraph = line_with(self.text, "**Also merged on this team** names")
        self.assertTrue(paragraph.startswith("**Also merged on this team** names"))
        self.assertIn("`none` when there are none", paragraph)

    def test_placeholder_set_is_unchanged(self):
        self.assertEqual(set(re.findall(r"{{([A-Z_]+)}}", self.text)), PLACEHOLDERS)

    def test_no_dashes_added(self):
        for path in (TRACKER, SPINE_SECTION):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)
```

  If `test_no_dashes_added` fails before any edit because the files already hold a dash, narrow it to the lines this task adds (compare against `git show main:<path>`); do not edit unrelated lines.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.ContractTemplateTest -v`. Expected: every test but the placeholder test fails.

- [ ] **Step 3: Edit `templates/issue-tracker.linear.md`,** one clause per row of the table in "Global Constraints", each restating only what a skill outside this plugin needs and pointing at `references/cross-repo.md` for the rest:
  - "Publishing tickets (to-tickets)": new bullets after the "Spine walk before publishing" bullet, the first opening with the fixed words. They carry decision 4 (the line, who gets it, the suffix), decision 5 (created by the member's rules; the five causes; the fallback and its two report lines), decision 6 (`blocks` across repositories; the two report lines for a status and for a refused relation), and decision 7 (the PR names its own ticket; the grant line).
  - Clauses 1 to 6: "Children follow their parent", the source-issue bullet (both clauses), "Spine walk before publishing" (decision 18: the member's spine is walked before any ticket is created, a contradiction stops, nothing amends the member's spine, an unreadable member is not checked and the report says so), and "Finding and reading a spec parent" (decision 9's read, and decision 8's `implement-spec` rule).
  - Clauses 7 to 13: Status flow, Completion (both clauses), the two Closure route bullets, "Branches carry the identifier" (with the rename rule and the `unlink` line), and "Closing the parent".
  - Clause 14: the paragraph under `**Also merged on this team**`, reworded as decision 6 says. Its first words and its `none` sentence stay, because the status Action parses the line and `tests/test_promotion_path_contract.py` reads the paragraph.
  - Clause 15: "Recording deviations" gains the member rule of decision 10 with both fallbacks.
  - Clauses 16 to 19: "Retiring specs and plans": the trigger paragraph, and in step 1 the comment sweep, the open-PR listing with `gh pr diff <number>` and the `close` line, and the rule for reading a member ticket's PR; the lead's spine pass in step 2 points at the Spine section's bullet.

- [ ] **Step 4: Edit `templates/spine-section.linear.md`:** the plan-retirement bullet gains clause 20 (decision 17: the pass re-verifies no `A` pointer against a member ticket's file list, disposes of none of its `SPINE-TODO:` lines, and the report lists them per repository).

- [ ] **Step 5: Run to verify pass,** then the full suite. The existing template tests in `tests/test_promotion_path_contract.py`, `tests/test_folder_project_contract.py`, `tests/test_completion_scope_contract.py`, and `tests/test_status_action_parse.py` must pass unchanged; a failure there means an edit removed text another surface relies on.

- [ ] **Step 6: Check the rendering path.** Confirm that `skills/setup-linear-tracking/SKILL.md` and `skills/setup-spine/SKILL.md` render these two templates with no new placeholder and no new marker: `grep -n "{{[A-Z_]*}}" templates/issue-tracker.linear.md templates/spine-section.linear.md` lists only names that were there before.

- [ ] **Step 7: Commit**

```bash
git add templates/issue-tracker.linear.md templates/spine-section.linear.md tests/test_cross_repo_contract.py
git commit -m "feat: contract text for tickets that land in another repository"
```

### Task 9: The target-repository and folder-projects references

**Files:**
- Modify: `references/target-repo.md`, `references/folder-projects.md`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
TWO_ANSWERS = "name one repository, or sweep"


class TargetRepoReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/target-repo.md")

    def test_one_ticket_per_repository_and_the_question(self):
        body = section(self.text, "## One issue in several repositories")
        for phrase in ("Under a cross-repository parent a ticket never spans repositories",
                       "references/cross-repo.md", "three readings"):
            self.assertIn(phrase, body)

    def test_id_rule_exception(self):
        body = section(self.text, "## Ids Linear does not return")
        for phrase in ("a member's ticket under the lead's parent", "created in the lead", SUFFIX,
                       "No local fallback file is written for it"):
            self.assertIn(phrase, body)

    def test_opening_step(self):
        body = section(self.text, "## Each skill's opening step")
        self.assertTrue(body.lstrip().startswith("A skill that writes works on one target per run"))
        self.assertIn(TWO_ANSWERS, line_with(body, "- `orient-spine`"))
        self.assertIn("whether another repository was meant", body)

    def test_last_line(self):
        last = self.text.rstrip().splitlines()[-1]
        self.assertEqual(last, "Every skill that writes works on one target per run; `orient-spine`'s sweep "
                               "reads several and writes to none.")
        self.assertNotIn("no skill sweeps", self.text)


class FolderProjectsReferenceTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/folder-projects.md")
        self.shared = section(self.text, "## Shared projects")

    def test_line_decides_before_the_permalink(self):
        line, permalink = "a readable `Lands in:` line", "its parent's `Spec:` permalink ties it to nothing"
        self.assertIn(line, self.shared)
        self.assertIn(permalink, self.shared)
        for warning in ("unreadable", "shared", "worked", "awaiting"):
            self.assertIn(WARNINGS[warning], self.shared)
        self.assertIn(SUFFIX, self.shared)

    def test_children_rule_points_at_the_reference(self):
        body = section(self.text, "## Where a new item is created")
        self.assertIn("references/cross-repo.md", body)
        self.assertIn("a ticket that lands in another repository", body)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.TargetRepoReferenceTest tests.test_cross_repo_contract.FolderProjectsReferenceTest -v`.

- [ ] **Step 3: Edit `references/target-repo.md`.**
  - "One issue in several repositories": under a cross-repository parent a ticket never spans (decision 5); decision 8's question for an issue with no line under a parent led elsewhere, with spanning as its third answer, offered only where the parent is not cross-repository.
  - "Ids Linear does not return": the exception for a member's ticket under the lead's parent (decision 5's fourth cause). The rule still governs the member as a target; only its local fallback is not used for this ticket.
  - "Each skill's opening step": the first sentence becomes "A skill that writes works on one target per run", followed by one sentence that `orient-spine`'s sweep reads several and writes to none; the `orient-spine` bullet gains the two answers and when it sweeps unattended (decision 13); the other skills' bullets keep "whether another repository was meant", which `tests/test_target_repo_contract.py` pins.
  - The file's last line becomes the one in "Global Constraints".

- [ ] **Step 4: Edit `references/folder-projects.md`.**
  - "Shared projects": the tie test puts a readable `Lands in:` line first (decision 11); a PR attachment or a path record of this repository still ties, with the `worked here` warning; the awaiting-placement form ties to nothing and is queued in two repositories; `shared line may be wrong` gains its second cause; the briefing bullet names the three new sections and points at `skills/orient-spine/SKILL.md`.
  - "Where a new item is created": the children rule points at `references/cross-repo.md` for a ticket that lands in another repository.

- [ ] **Step 5: Run to verify pass,** then the full suite.

- [ ] **Step 6: Commit**

```bash
git add references/target-repo.md references/folder-projects.md tests/test_cross_repo_contract.py
git commit -m "feat: target and folder-project rules for tickets that land elsewhere"
```

### Task 10: GraphQL recipes

**Files:**
- Modify: `references/graphql.md`
- Test: `tests/test_cross_repo_contract.py`

**Interfaces:**
- Produces: the recipe names that Tasks 11, 12, 13, and 14 cite. Plan-chosen: the relations recipe is headed `### Relations and ties` under `## Spine`.

- [ ] **Step 1: Write the failing tests**

```python
class GraphqlTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/graphql.md")
        self.spine = section(self.text, "## Spine")

    def test_relations_recipe(self):
        body = section(self.text, "### Relations and ties")
        for field in ("relations", "inverseRelations", "relatedIssue", "state", "team", "project",
                      "description", "parent", "attachments", "url"):
            self.assertIn(field, body)
        self.assertIn("keep only the `Lands in:` and `Spec:` lines", body)
        self.assertIn("one single-issue read per open issue", body)

    def test_open_parents_recipe_reads_what_decision_12_needs(self):
        for phrase in ("each sub-issue's state name and labels", "reduced to its `Lands in:` line",
                       "a parent reached from a member"):
            self.assertIn(phrase, self.spine)

    def test_create_and_filter_notes(self):
        mutations = section(self.text, "## Mutations")
        self.assertIn("`parentId` may name an issue on another team", mutations)
        self.assertIn("that repository's rules give", mutations)
        self.assertIn('description: { containsIgnoreCase: "Lands in: " }', self.text)

    def test_every_query_block_is_balanced(self):
        fence = "`" * 3
        for block in re.findall(fence + r"graphql\n(.*?)" + fence, self.text, re.S):
            self.assertEqual(block.count("{"), block.count("}"), block[:60])
            self.assertEqual(block.count("("), block.count(")"), block[:60])
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.GraphqlTest -v`.

- [ ] **Step 3: Edit `references/graphql.md`.**
  - `## Spine`, new `### Relations and ties`: one request for the open issues of this repository's projects, each with its own description, its parent's identifier and description, its attachments' URLs under the existing paging rule, and both relation directions with each related issue's identifier, state name and type, team key, project name, and description. One paragraph on the client-side reduction, and one on the MCP route (a single-issue read per open issue and one more per related issue). Start from the draft measured in item 3; relation pages of 20.
  - The open-parents recipe: add each sub-issue's state name, labels, and description (reduced to its line); one sentence that the same read serves a parent reached from a member.
  - `## Mutations`: the create-issue note on `parentId` across teams and on the project of a ticket that lands in another repository.
  - `## Notes`, or beside the spec-parent lookup: the description filter the audit's first row uses, with its paging.
  - Check each new field name against Linear's public schema by introspection without a token, as the earlier validation records did, and record the date in `tests/cross-repo-validation.md`. That is a read of a public endpoint and creates nothing; if the endpoint needs a token, mark the fields `unverified` and name the check.

- [ ] **Step 4: Run to verify pass,** then the full suite.

- [ ] **Step 5: Commit**

```bash
git add references/graphql.md tests/test_cross_repo_contract.py tests/cross-repo-validation.md
git commit -m "feat: GraphQL recipes for relations, ties, and lands-in lines"
```

### Task 11: The lifecycle skill

**Files:**
- Modify: `skills/linear-tracking/SKILL.md`, `tests/lifecycle-scenarios.md`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class LifecycleSkillTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/linear-tracking/SKILL.md")

    def test_cites_the_reference(self):
        self.assertIn("references/cross-repo.md", self.text)

    def test_start_work_checks_the_line(self):
        context = section(self.text, "## Establish context")
        for phrase in ("`Lands in:` line", SUFFIX, "before the claim", "three readings",
                       "With nobody to answer"):
            self.assertIn(phrase, context)

    def test_pr_words_hold_whatever_the_contract_says(self):
        paragraph = line_with(self.text, "Whatever the contract's version")
        for phrase in ("cross-repository parent", "no word for the parent", "`Related to`"):
            self.assertIn(phrase, paragraph)

    def test_finish_rows(self):
        boundary = section(self.text, "## At each boundary")
        for phrase in ("Only a session whose target is the lead", "records no stage",
                       "only the feature slug", SYNC_TODOS["unlink"]):
            self.assertIn(phrase, boundary)

    def test_finish_once_routes_a_member_deviation(self):
        body = section(self.text, "## Finish once")
        for phrase in ("names no issue", NOT_YET, SYNC_TODOS["append"], SYNC_TODOS["merge"]):
            self.assertIn(phrase, body)

    def test_an_older_graphql_copy_is_covered(self):
        self.assertIn("relations recipe", line_with(self.text, "supplies what an older copy lacks"))

    def test_scenarios(self):
        scenarios = read("tests/lifecycle-scenarios.md")
        for phrase in ("Lands in:", SUFFIX, "cross-repository parent", "three readings",
                       SYNC_TODOS["unlink"].split(" <")[0]):
            self.assertIn(phrase, scenarios)
```

  If "Whatever the contract's version" or "supplies what an older copy lacks" is on more than one line of the skill, change `line_with` here to the section that holds it.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.LifecycleSkillTest -v`.

- [ ] **Step 3: Edit `skills/linear-tracking/SKILL.md`,** one edit per item of the spec's Architecture entry for this file, each short and pointing at `references/cross-repo.md`:
  - step 3 of "Establish context": decision 8, beside the sentence that an issue in another project of the team is in scope;
  - step 5: the list of what the plugin's `references/graphql.md` supplies when the installed copy is older gains the relations recipe;
  - the PR-words guidance, its `Related to <ID>` sentence, and the "Whatever the contract's version" paragraph: decision 7, for a parent whose permalink names another repository and for this repository's own to-spec parent when it is cross-repository;
  - the Finish implementation row: the hand rule belongs to a session whose target is the lead, and a member session records no first mapped stage for a parent led elsewhere; both name the parent and the lead in the report;
  - the `implement-spec` integration branch row: only the feature slug under a cross-repository parent, the rename before the PR opens, and the `unlink` line when the PR is already open and nobody answers;
  - "Finish once": the deviation routes of decision 10;
  - the closing sentence on creating issues: a ticket is created by the rules of the repository it lands in.

- [ ] **Step 4: Add the lifecycle cases** to `tests/lifecycle-scenarios.md`, in its `| Case | Given / trigger | Expected outcome |` table, continuing its numbering: Start work with a matching line, a differing line, a line in the awaiting-placement form, and no line under a parent led elsewhere (attended with each of the three answers, unattended under a parent that is and is not cross-repository); a PR under a cross-repository parent in the lead and in a member, for an implementation-scope and a release-scope parent; the last merge in a member (no status set on the parent, no stage recorded); an integration branch renamed before its PR opens, and the unattended report when the PR is open; a member deviation with the lead writable, not writable, and with its PR unmerged at session end.

- [ ] **Step 5: Run to verify pass,** then the full suite (`tests/test_target_repo_contract.py::LifecycleSkillTest` must still pass).

- [ ] **Step 6: Commit**

```bash
git add skills/linear-tracking/SKILL.md tests/lifecycle-scenarios.md tests/test_cross_repo_contract.py
git commit -m "feat: lifecycle rules under a cross-repository parent"
```

### Task 12: Orientation for one repository

**Files:**
- Modify: `skills/orient-spine/SKILL.md`, `tests/test_folder_project_contract.py`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests.** In `tests/test_folder_project_contract.py`, `OrientationTest.test_opening_step_and_question`: replace the assertion on "whether another repository was meant" with `self.assertIn("name one repository, or sweep", self.text)`. In `tests/test_cross_repo_contract.py`:

```python
class OrientationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/orient-spine/SKILL.md")

    def test_two_answers(self):
        stable = section(self.text, "### 1. Stable read")
        self.assertIn(TWO_ANSWERS, stable)
        self.assertIn("home block", stable)
        self.assertNotIn("whether another repository was meant", self.text)

    def test_work_map_reads_relations(self):
        work_map = section(self.text, "### 2. Work map from Linear")
        for phrase in ("Relations and ties", "references/cross-repo.md", "This repository's",
                       "one single-issue read per open issue"):
            self.assertIn(phrase, work_map)
        self.assertIn("relations recipe", line_with(self.text, "an older"))

    def test_claim_check_ties_and_warns(self):
        claims = section(self.text, "### 3. Claim check")
        for warning in WARNINGS.values():
            self.assertIn(warning, claims)
        self.assertIn("(status not recognized)", self.text)
        self.assertIn("A sub-issue carrying the scope label is left out", claims)

    def test_three_sections_print_only_with_a_row(self):
        briefing = section(self.text, "### 5. Print the briefing")
        for heading, columns in (("## Led elsewhere", "Issue, Title, State, Parent, Lead"),
                                 ("## Waiting on", "Issue, Blocked by, Blocker's state, Where"),
                                 ("## Others wait on", "Issue, State, Blocks, Where")):
            self.assertIn(heading, self.text)
            self.assertIn(columns, briefing)
        self.assertIn("only when it has a row", briefing)

    def test_common_mistakes(self):
        mistakes = section(self.text, "## Common Mistakes")
        self.assertIn("pre-merge status", mistakes)
        self.assertIn("`Lands in:`", mistakes)
```

  The briefing template inside the skill uses `## ` lines of its own, so `section` on `### 5. Print the briefing` may stop early. If it does, read from that heading to `### 6.` by index, as `tests/test_folder_project_contract.py` does for this skill.

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.OrientationTest tests.test_folder_project_contract.OrientationTest -v`.

- [ ] **Step 3: Edit `skills/orient-spine/SKILL.md`.**
  - Section 1 step 1: the two answers, and that it sweeps unattended only where the repository carries the home block; the sweep's procedure is the new section of Task 13.
  - Section 2: the relations read, by GraphQL or by the MCP route, with what "this repository's" means (decision 12), and the three views it feeds; the line that lists what an older installed GraphQL copy lacks gains the relations recipe and the open-parents fields.
  - Section 3: the tie test of decision 11 and its three warnings, decision 4's unreadable line, and decision 12's `status not recognized` line for an implementation-scope sub-issue of an open to-spec parent, with the scope-label exclusion.
  - Section 5: the three sections with their columns, each printed only when it has a row, placed after In flight; `(status not recognized)` in the Blocker's state cell.
  - Common Mistakes: listing a pre-merge status to quiet a warning; reading an issue in no project of this repository because its line names it; treating the awaiting-placement form as a tie.

- [ ] **Step 4: Run to verify pass,** then the full suite.

- [ ] **Step 5: Commit**

```bash
git add skills/orient-spine/SKILL.md tests/test_folder_project_contract.py tests/test_cross_repo_contract.py
git commit -m "feat: orientation shows work led elsewhere and blocked across repositories"
```

### Task 13: The sweep

**Files:**
- Modify: `skills/orient-spine/SKILL.md`
- Test: `tests/test_cross_repo_contract.py`

Plan-chosen: the new section is headed `## Sweep` and sits between "### 6. Offers, after the briefing" and "## Common Mistakes".

- [ ] **Step 1: Write the failing tests**

```python
class SweepTest(unittest.TestCase):
    def setUp(self):
        self.text = read("skills/orient-spine/SKILL.md")
        self.sweep = section(self.text, "## Sweep")

    def test_scope_is_read_from_disk(self):
        for phrase in ("`AGENTS.md`", "`CLAUDE.md`", "imports with `@`", "linear-tracking-home",
                       "resolves outside the repository's root", "prints the list it resolved",
                       "never matched by similarity", "confirms the list"):
            self.assertIn(phrase, self.sweep)

    def test_each_repository_is_its_own_target(self):
        for word in ("Untracked", "Not read", "no spine", "repository not known"):
            self.assertIn(f"`{word}`", self.sweep)
        self.assertIn("git -C", self.sweep)
        self.assertIn("read once", self.sweep)

    def test_merged_briefing(self):
        for heading in ("## Cross-repository features", "## Blocked across repositories", "## By repository"):
            self.assertIn(heading, self.text)
        for phrase in ("Parent, Title, Lead, State", "In flight, Claims to check, Release obligations, Warnings",
                       "`setup-spine`"):
            self.assertIn(phrase, self.sweep)

    def test_writes_nothing(self):
        self.assertIn("writes no file and makes no Linear write", self.sweep)
        offers = self.text[self.text.index("### 6. Offers, after the briefing"):self.text.index("## Sweep")]
        self.assertIn("after a sweep", offers)
        self.assertIn("never a write", offers)

    def test_a_tracked_repository_sweeps_only_when_asked(self):
        self.assertIn("the repositories this one points at", self.sweep)
        self.assertIn("single-repository orientation, as today", self.sweep)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.SweepTest -v`.

- [ ] **Step 3: Write the `## Sweep` section** (decisions 13 to 16): how a sweep starts; the scope read from disk, including a second imported file and excluding an import outside the root; the list printed before anything else is read, confirmed when someone is there; each repository read as its own target with the same fetch; the four outcomes per repository; a shared project read once and attributed by the tie test; the merged briefing's header and three sections, with merged read by the lead's contract when the lead is swept; and the sentence that a sweep writes nothing. Section 5 gains one sentence that a sweep prints the merged briefing in place of the single-repository one, and section 6 gains the rule that offers after a sweep name a repository and never a write.

- [ ] **Step 4: Run to verify pass,** then the full suite.

- [ ] **Step 5: Commit**

```bash
git add skills/orient-spine/SKILL.md tests/test_cross_repo_contract.py
git commit -m "feat: orient-spine can sweep the repositories a home repository points at"
```

### Task 14: Validation rows and the warning glossary

**Files:**
- Modify: `references/settings-validation.md`, `skills/validate-linear-settings/SKILL.md`, `tests/settings-validation-scenarios.md`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
ROWS = ("| Lands-in lines / project |", "| Cross-repository text / contract |", "| App reach / status Action |")


class ValidationTest(unittest.TestCase):
    def setUp(self):
        self.text = read("references/settings-validation.md")

    def row(self, lead):
        return line_with(self.text, lead)

    def test_three_rows_under_the_existing_columns(self):
        table = section(self.text, "## Expectations and results")
        for lead in ROWS:
            self.assertIn(lead, table)
            self.assertEqual(self.row(lead).count("|"), 4, lead)

    def test_lands_in_row(self):
        row = self.row(ROWS[0])
        for phrase in ("`WARN`", "`N/A`", "Open issues only", SUFFIX, "set the shared line to `yes`",
                       "move the ticket"):
            self.assertIn(phrase, row)

    def test_text_row_names_a_missing_clause(self):
        row = self.row(ROWS[1])
        for phrase in ("`FAIL`", "`WARN`", "`N/A`", "naming the clause", "## Led elsewhere", "as a lead",
                       "## Promotion path", "references/cross-repo.md"):
            self.assertIn(phrase, row)
        self.assertIn(OPENING, self.text)

    def test_app_reach_row_is_unverified(self):
        row = self.row(ROWS[2])
        for phrase in ("`UNVERIFIED`", "naming each team key", "`N/A`", "blocked by an issue on another team"):
            self.assertIn(phrase, row)

    def test_glossary(self):
        self.assertLess(self.text.index("## Status Action reports"), self.text.index("## Orientation warnings"))
        glossary = section(self.text, "## Orientation warnings")
        for warning in WARNINGS.values():
            self.assertIn(warning, glossary)
        recognized = glossary[glossary.index(WARNINGS["status"]):]
        self.assertIn("linear_merge_state", recognized)
        self.assertIn("pre-merge status", recognized)
        self.assertIn("never added to the line", recognized)

    def test_second_meanings_of_two_action_lines(self):
        reports = section(self.text, "## Status Action reports")
        self.assertIn("led from the repository its permalink names, and nothing needs fixing", reports)
        self.assertIn("two repositories that list one project have different paths", reports)

    def test_queries(self):
        requests = section(self.text, "## GraphQL requests")
        self.assertIn("### Cross-repository rows", requests)
        self.assertIn("containsIgnoreCase", section(self.text, "### Cross-repository rows"))

    def test_skill_collects_the_rows(self):
        skill = read("skills/validate-linear-settings/SKILL.md")
        for name in ("Lands-in lines", "Cross-repository text", "App reach"):
            self.assertIn(name, skill)
        self.assertIn("whether another repository was meant", skill)

    def test_scenarios(self):
        scenarios = read("tests/settings-validation-scenarios.md")
        for name in ("Lands-in lines / project", "Cross-repository text / contract", "App reach / status Action"):
            self.assertIn(name, scenarios)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.ValidationTest -v`.

- [ ] **Step 3: Edit `references/settings-validation.md`.**
  - `## Expectations and results`: the three rows of decision 20, copied from the spec's table and adjusted only where Task 1 or Task 2 changed a row with your human partner's yes.
  - `## Status Action reports`: under `spec in another repository: <ID>`, its second meaning; under `path not advanced: <ID> (at <status>)`, the cross-repository cause (decision 7, last bullet).
  - New `## Orientation warnings`: one entry per warning with its cause or causes and the next step. `shared line may be wrong: <project>` names both causes (decision 11). `status not recognized: <ID> (at <status>)` gives the script's order, both causes, and that a pre-merge status is never added to the line (decision 6).
  - `## GraphQL requests`, new `### Cross-repository rows`: the description-filter query for the first row; that the member test of the second row reads the relations recipe of `references/graphql.md` and the lead test reads the open-parents recipe; that the third row reads each sub-issue's and each blocker's team key and cannot read the app's teams.

- [ ] **Step 4: Edit `skills/validate-linear-settings/SKILL.md`:** step 4 names the three rows beside the folder-project and shared-line rows, and says how "takes part" is decided for the second row; the read-only boundary is unchanged.

- [ ] **Step 5: Add the audit cases** to `tests/settings-validation-scenarios.md`, continuing its numbering, in its `| Case | Fixture change | Required outcome |` table: a repository that shares a project with a cross-repository feature and takes no part (`N/A` in all three rows); the opening words with one clause missing (`WARN`, naming the clause by its phrase); a contract with no `## Promotion path` and no `Also merged` paragraph (not counted missing); a member that never installed the set (`FAIL`), and the same member while its ticket with no line sits untied in a shared project (`N/A`); a lead that never installed the set (`N/A` while no ticket under its parents carries a line; `FAIL` once a migrated member's run has written one); the first row with a line naming another repository in a project marked `no`, with the awaiting-placement form, with a closed ticket, and in a project marked `yes`; the third row with a sub-issue on another team, with a blocker on another team, and with no status Action installed.

- [ ] **Step 6: Run to verify pass,** then the full suite (`tests/test_folder_project_contract.py` and `tests/test_promotion_path_contract.py` read this reference and its scenarios).

- [ ] **Step 7: Commit**

```bash
git add references/settings-validation.md skills/validate-linear-settings/SKILL.md tests/settings-validation-scenarios.md tests/test_cross_repo_contract.py
git commit -m "feat: audit rows and a warning glossary for cross-repository work"
```

### Task 15: Migration

**Files:**
- Modify: `skills/migrate-linear-tracking/SKILL.md`, `references/migrate-retrofit.md`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests**

```python
class MigrationTest(unittest.TestCase):
    def setUp(self):
        self.skill = read("skills/migrate-linear-tracking/SKILL.md")
        self.retrofit = read("references/migrate-retrofit.md")

    def test_named_set_and_detection(self):
        detection = section(self.retrofit, "## Detection")
        item = line_with(detection, "- **Cross-repository text.**")
        for phrase in (OPENING, "one approved edit set", "references/cross-repo.md", "conformant adapters included"):
            self.assertIn(phrase, item)

    def test_three_report_lines_in_both_files(self):
        for key in ("declined", "section", "clause"):
            self.assertIn(SYNC_TODOS[key], self.skill)
            self.assertIn(SYNC_TODOS[key], self.retrofit)

    def test_prerequisites_older_wording_and_overlap(self):
        for phrase in ("framework bindings", "to-spec binding", "Completion scope",
                       "proposed against the installed wording as its own diff", "can be installed in part",
                       "naming the clause by its fixed phrase"):
            self.assertIn(phrase, self.retrofit)
        merge = section(self.retrofit, "## Merge rules")
        self.assertIn("cross-repository text", merge)
        self.assertIn("proposed once", merge)

    def test_promotion_path_is_not_added_by_the_set(self):
        self.assertIn("leaves that paragraph out and reports nothing for it", self.retrofit)
        self.assertIn("not a migration item", self.retrofit)

    def test_confirm_and_report(self):
        confirm = section(self.skill, "## 3. Confirm")
        self.assertIn("Cross-repository text", confirm)
        report = section(self.skill, "## 5. Report")
        self.assertIn("cross-repository text", report)

    def test_setup_asks_nothing_new(self):
        setup = read("skills/setup-linear-tracking/SKILL.md")
        self.assertNotIn("Lands in:", setup)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.MigrationTest -v`.

- [ ] **Step 3: Edit `references/migrate-retrofit.md`.**
  - `## Detection`: a new item, **Cross-repository text.**, beside the target-repository and folder-project items: one approved set, detected by the opening words and then clause by clause against the table in `references/cross-repo.md`; proposed for conformant adapters too.
  - The rules of decision 19: prerequisites, with the `(<section> not installed)` line; a bullet in older wording, with the `(<clause> not placed)` line and the sentence that this set, unlike the two before it, can be installed in part; a contract without `## Promotion path`, where the paragraph is left out and nothing is reported; and that listing another repository's status is not a migration item, with a pointer to the recipe.
  - `## Merge rules`: the overlap rule extended to this set (a bullet two sets change is proposed once, each set's clauses under its own approval).
  - The Spine section's clause is proposed only where the contract has a Spine section.

- [ ] **Step 4: Edit `skills/migrate-linear-tracking/SKILL.md`:** an inventory item for the set in section 2; its line in section 3's confirm list (approved or declined as a set, with what a decline leaves); section 4 applies each clause as its own diff; section 5 prints the three report lines; Common Mistakes gains "adding a `## Promotion path` section to carry the paragraph".

- [ ] **Step 5: Trace both paths by hand and note the result for Task 17.** A newly configured repository gets the text from the template with no question (Task 8). An existing repository is traced through each bullet of the spec's "Existing repositories" section: a conformant contract, one from 0.6.0 or earlier, one with the to-spec binding declined, one with Status flow in older wording, and one with no `## Promotion path`.

- [ ] **Step 6: Run to verify pass,** then the full suite.

- [ ] **Step 7: Commit**

```bash
git add skills/migrate-linear-tracking/SKILL.md references/migrate-retrofit.md tests/test_cross_repo_contract.py
git commit -m "feat: migration proposes the cross-repository edit set"
```

### Task 16: README, scenarios, and the earlier spec's annotation

**Files:**
- Create: `tests/cross-repo-scenarios.md`
- Modify: `README.md`, `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` (its Status line only), `tests/test_target_repo_contract.py`
- Test: `tests/test_cross_repo_contract.py`

- [ ] **Step 1: Write the failing tests.** In `tests/test_target_repo_contract.py`, `PackagingTest.test_readme`: `list(range(1, 36))` becomes `list(range(1, 41))`. In `tests/test_cross_repo_contract.py`:

```python
EARLIER_SPEC = "docs/specs/2026-11-28-target-repo-and-folder-projects-design.md"
THIS_SPEC = "2026-12-05-cross-repo-parents-and-home-sweep-design.md"


class PackagingTest(unittest.TestCase):
    def setUp(self):
        self.readme = read("README.md")

    def test_file_table_and_sections(self):
        self.assertIn("`references/cross-repo.md`", self.readme)
        app = section(self.readme, "### Linear OAuth app")
        self.assertIn("every team a cross-repository parent's tickets sit on", app)
        self.assertIn("every team a blocker of this repository's issues sits on", app)
        home = section(self.readme, "### Home repositories")
        for phrase in ("lead repository", "sweep", "Linear initiative", "neither reads nor writes"):
            self.assertIn(phrase, home)
        self.assertNotIn("No skill sweeps", self.readme)
        migrating = section(self.readme, "## Migrating existing work")
        self.assertIn("before it leads a cross-repository spec", migrating)

    def test_scenarios_36_to_40_and_scenario_32(self):
        acceptance = section(self.readme, "## Acceptance test")
        for number in range(36, 41):
            self.assertRegex(acceptance, r"(?m)^%d\. " % number)
        thirty_two = line_with(acceptance, "32. ")
        self.assertIn(TWO_ANSWERS, thirty_two)
        self.assertNotIn("asks whether another repository was meant", thirty_two)
        self.assertIn("tests/cross-repo-scenarios.md", acceptance)

    def test_out_of_scope_no_longer_lists_this_work(self):
        out = section(self.readme, "## Out of scope")
        self.assertNotIn("cross-repository parents and an orientation sweep", out)
        self.assertIn(THIS_SPEC, out)

    def test_scenario_file_is_tagged(self):
        text = read("tests/cross-repo-scenarios.md")
        rows = re.findall(r"(?m)^(\d+)\. (.+)$", text)
        self.assertGreaterEqual(len(rows), 80)
        self.assertEqual([int(n) for n, _ in rows], list(range(1, len(rows) + 1)))
        defined = set()
        for path in ROOT.glob("tests/test_*.py"):
            defined.update(re.findall(r"def (test_\w+)", path.read_text()))
        for number, row in rows:
            tags = re.findall(r"`(unit: test_\w+|simulated|live)`", row)
            self.assertTrue(tags, number)
            for tag in tags:
                if tag.startswith("unit: "):
                    self.assertIn(tag[6:], defined, number)

    def test_earlier_spec_is_annotated_not_rewritten(self):
        status = line_with(read(EARLIER_SPEC), "**Status:**")
        self.assertIn(THIS_SPEC, status)
        for phrase in ("description line", "decision 12", "decision 19", "decision 25"):
            self.assertIn(phrase, status)

    def test_no_dashes_in_new_files(self):
        for path in ("tests/cross-repo-scenarios.md", "tests/cross-repo-validation.md"):
            for dash in DASHES:
                self.assertNotIn(dash, read(path), path)
```

- [ ] **Step 2: Run to verify failure:** `python3 -m unittest tests.test_cross_repo_contract.PackagingTest tests.test_target_repo_contract.PackagingTest -v`.

- [ ] **Step 3: Edit `README.md`.**
  - The file table: a row for `references/cross-repo.md`, and the `orient-spine` and migration rows reworded where they describe what changed.
  - "Linear OAuth app": the app must read every team a cross-repository parent's tickets sit on and every team a blocker of this repository's issues sits on; the install step is repeated by a workspace admin with this repository's own team and those teams selected; what a repeat does to the first selection, as Task 2 recorded it or as not run.
  - "Home repositories": shared home repositories; the rule of thumb for picking a lead (decision 1); the sweep, how it starts, and that it writes nothing; one note that a Linear initiative over the same projects gives people in Linear the roll-up, which the plugin neither reads nor writes. The "One target per run" paragraph is reworded: skills that write work on one target per run, and `orient-spine` can sweep.
  - "Migrating existing work": a repository runs migration before it leads a cross-repository spec, with the reason from "Existing repositories".
  - "Acceptance test": scenario 32 reworded to the two answers; a new group "Cross-repository parent and home sweep acceptance:" with scenarios 36 to 40, then one paragraph naming `tests/cross-repo-scenarios.md` and `tests/cross-repo-validation.md`. Use the spec's example (`acme/protocol`, `acme/firmware`, `acme/console`, `acme/home-teleop`):
    - 36: publishing a cross-repository spec from a home session: three tickets, each by its repository's rules with its line, the `blocks` edges, and the three report lines of the spec's "Publishing" paragraph; then the same with `console` not cloned, unattended.
    - 37: a member session working and deviating: the claim with a matching line, the stop with a differing one, the PR that names only its ticket, and the deviation's three routes.
    - 38: orientation in a member: `## Led elsewhere` before the ticket is In Progress, `## Waiting on` until the blocker merges, and no tie in another repository that shares the project.
    - 39: the sweep: the resolved pointers first, each repository as its own target, the three merged sections, a `no spine` row, and nothing written.
    - 40: retirement in the lead: the parent closed by the lead's status Action, a comment-only deviation appended, an open deviation PR named as superseded, and nothing retired in a member.
  - "Out of scope": drop the sentence that lists this work as out of scope; add the limits that remain from the spec's "Out of scope" (a system repository, a cross-repository spine, a sweep that writes), citing the new spec.

- [ ] **Step 4: Write `tests/cross-repo-scenarios.md`** in the form of `tests/target-repo-scenarios.md`: an opening paragraph naming the spec, the setup paragraph with the spec's example repositories, the three tags, then numbered scenarios in one sequence. One scenario per case of the first bullet of the spec's "Testing" section, in the spec's order, each with its setup, the action, and the expected result. Group them under these headings, and do not merge two cases to shorten the list:
  - **Creating tickets:** a member on the same team, on another team, and on a sub-team with inherited statuses; a member that is not cloned, attended and unattended; a member ticket that contradicts the member's spine, one that does not, and a member with no spine; a refused cross-team relation; a refused cross-team parent, attended and unattended, with none left parentless in the member; a member on a team the session cannot read; a member whose ids Linear does not return, attended and unattended, with no local file; a ticket added for another repository after the lead's tickets exist; a later run that creates one ticket for another repository; a `to-tickets` run in a member under the lead's parent.
  - **Report lines:** the app grant; a status missing from the lead's line; a `blocks` edge across teams where the blocked repository's line lacks the blocker's status; the same edge into a repository that runs the status Action, with its grant line; a one-row lead and a multi-row member on one team; the fallback's two lines, the second naming both repositories.
  - **Placement:** a fallback ticket placed on another team; one whose parent link is gone after the move; one for a repository with no Linear contract; one moved to the member's project with the suffix left on, queued in the member's briefing and in no third repository's; a ticket whose line was changed and which was not moved.
  - **Start work:** a matching, a differing, a repeated, an unparsable, and an absent line; a line that differs only by a rename, a transfer, or a fork; a ticket awaiting placement; in a member, a lead ticket with no line and the member's own ticket that lacks its line; an issue with no line under another repository's parent that is not cross-repository, attended with each of the three answers and unattended; the same under a cross-repository parent, where the third answer is not offered.
  - **Reading the spec and deviating:** a member reading the spec and its Deviations with and without the lead's work tree; a spec not yet on the lead's default branch with no lead contract readable; a deviation with the lead writable and not; its spec-only PR merged, and still open at session end; no attachment left on the member's ticket by that PR.
  - **PR words and branches:** PR words in the lead and in a member, for a release-scope and an implementation-scope parent; no `Related to` for a release-scope cross-repository parent; an integration branch named without the parent's identifier; one that carried it before the parent became cross-repository; an integration PR already open at that point, attended and unattended; a run that learns of the change at a re-read; `implement-spec` in the lead leaving the tickets that land elsewhere; `implement-spec` in a member handed the lead's parent.
  - **Order and the parent:** a blocker in another repository at a completed state, at a listed status, and at an unrecognized one; a `## Promotion path` section that leaves the `Also merged on this team` line out; the parent closed by the Action and by the hand rule in the lead; the last ticket merging in a member whose lead has no status Action; the last implementation dependency of a release-scope cross-repository parent merging in a member, with no stage recorded there.
  - **Orientation:** the tie test in a shared project with the line naming this repository, another, and none, each with and without a PR here; `lands-in line unreadable`; `shared line may be wrong` in a project marked `no`, including a member's ticket in a project the lead and the member both own; `ticket awaiting placement` in a project marked `no` and in one marked `yes`; a sub-issue at an unrecognized status under the lead's open parent; a release-scope sub-issue at a mapped release stage, with no `status not recognized` line; the three sections present and absent.
  - **The sweep:** a tracked repository with and without a spine; a lead with no spine; an untracked repository; an unresolved pointer; ids Linear does not return; a project two swept repositories share; a sweep asked for from a tracked repository; `orient-spine` started in a home repository with and without the home block, attended and unattended; pointers in the file with the markers and in a second imported file; an instruction file that imports a file outside the repository.
  - **Retirement:** every ticket merged; one at an unrecognized status; a comment-only deviation; a deviation PR still open; an open deviation PR whose bullet is in no comment; a superseded deviation PR named with its `close` line; more than 30 open PRs; a member ticket's PR read in the member; a member ticket's `SPINE-TODO:` line.
  - **Migration:** the set approved, declined, and incomplete, on a contract with and without `## Promotion path`; a Status flow bullet in older wording with a clause that cannot be placed; a one-row repository gaining the section with its first listed status, on a team whose completed state is not named `Done` and on one with a renamed role status.

  Tag each scenario: `unit: <test name>` where a test of Tasks 5 to 15 covers it in whole or in part, `simulated` where a session in scratch repositories with supplied Linear responses checks it, and `live` where it rests on a live workspace, a live repository, or the other agent.

- [ ] **Step 5: Annotate the earlier spec.** Append one sentence to the `**Status:**` line of `docs/specs/2026-11-28-target-repo-and-folder-projects-design.md` and change nothing else in the file: `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md` supersedes four points: the "description line" under "Out of scope", the sentence of decision 12 that no skill sweeps a home repository's pointers, the children rule of decision 19 for a ticket that lands in another repository, and the tie test of decision 25. Then confirm `git diff --stat -- docs/specs` shows one file with one line changed.

- [ ] **Step 6: Run to verify pass,** then the full suite.

- [ ] **Step 7: Commit**

```bash
git add README.md docs/specs/2026-11-28-target-repo-and-folder-projects-design.md tests/cross-repo-scenarios.md tests/test_target_repo_contract.py tests/test_cross_repo_contract.py
git commit -m "docs: README, scenarios, and the earlier spec's status for cross-repository parents"
```

### Task 17: Release, verification, and the validation records

**Files:**
- Modify: `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `tests/test_promotion_path_contract.py` (`test_manifests_parse_and_read_the_release_version`), `tests/cross-repo-validation.md`, `tests/settings-validation-results.md`, `tests/lifecycle-validation.md`, `docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md` (a `## Deviations` section appended at its end, and nothing else)

- [ ] **Step 1: Bump the version.** Change the expected version in `test_manifests_parse_and_read_the_release_version` to `0.11.0`, run it to see it fail, then set `0.11.0` in the three manifests (four fields). Confirm both plugin manifests list the same skills as before: `git diff main -- .claude-plugin/plugin.json .codex-plugin/plugin.json` shows only version lines.

- [ ] **Step 2: Run the static checks and record each command with its result.**

```bash
git diff --check main...HEAD
```

```bash
python3 -m json.tool .claude-plugin/plugin.json
```

```bash
python3 -m json.tool .codex-plugin/plugin.json
```

```bash
python3 -m json.tool .claude-plugin/marketplace.json
```

```bash
python3 -m json.tool .agents/plugins/marketplace.json
```

```bash
python3 -m unittest discover -s tests
```

```bash
claude plugin validate .
```

```bash
grep -rn "{{[A-Z_]*}}" templates skills references docs/examples
```

```bash
git diff --stat main...HEAD -- templates/status_action.py templates/status-action.yml
```

  The placeholder search must list only names that were there before this plan. The last command must print nothing. Also check that every path a changed file references exists, that the tracking, home, wayfinding, and spine markers are intact, and that no file added or edited holds an em dash or an en dash.

- [ ] **Step 3: Run the behavior scenarios in scratch repositories.** Run the README's scenarios 36 to 40 and the reworded scenario 32, then the `simulated` rows of `tests/cross-repo-scenarios.md`, the new rows of `tests/lifecycle-scenarios.md`, and the new rows of `tests/settings-validation-scenarios.md`. For migration, trace a newly configured repository and each existing-repository case of Task 15 Step 5. Label each result `unit`, `simulated`, or `live`. A `live` row is run only with your human partner's go-ahead for that row; otherwise it is recorded as not run.

- [ ] **Step 4: Complete the validation records.** `tests/cross-repo-validation.md` lists: the commands of Step 2 with results; each scenario's outcome; the answers of Tasks 1 to 4; and, explicitly, what still needs a live Linear workspace, the status Action on a real repository, a workspace admin, or the other agent's environment. Add the new rows' results to `tests/settings-validation-results.md` and the new lifecycle cases to `tests/lifecycle-validation.md`.

- [ ] **Step 5: Record deviations.** Append `## Deviations` at the end of the spec with one bullet for each plan-chosen item of "Global Constraints" (the version, the twenty fixed phrases, the glossary's place, the two pinned sentences, the section names), one for each file of question 4, and one for anything built differently from the spec, each with its reason. No other part of the spec is edited.

- [ ] **Step 6: Commit**

```bash
git add .claude-plugin .codex-plugin tests docs/specs/2026-12-05-cross-repo-parents-and-home-sweep-design.md
git commit -m "chore: release 0.11.0 with cross-repository parents and the home sweep"
```

- [ ] **Step 7: Push and open the PR against `main` when your human partner approves.** Do not merge or tag. The PR body lists which checks ran, which scenarios were simulated, and which checks of Tasks 1 to 4 remain unverified, and names no workspace, team, or issue.
