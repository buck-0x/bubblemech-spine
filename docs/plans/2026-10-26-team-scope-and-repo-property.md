# Team scope and repository property implementation plan

**Goal:** Derive a repo's Linear team from its project, read an optional GitHub repository property as a default and cross-check, and let sessions work any issue in the configured team while everything they create stays in the home project.

**Spec:** `docs/specs/2026-10-26-team-scope-and-repo-property-design.md`

**Architecture:** A neutral commit that names every placeholder in setup and migration, then three separable commits (team derivation; repository property; work scope), each touching the template, setup, migration, validation, and fundamentals only for its own decision set, so any one can be reverted alone. The lifecycle skill changes only in step 3. No new skill; both manifests keep seven skills. Version bumps to 0.8.0 in a final packaging commit.

## Constraints

- The contract stays the single runtime source of truth; no skill reads GitHub or re-derives the team at session start.
- The property is optional: every absence degrades to the ordinary flow (find the project, derive the team, ask where needed), never a failure.
- `gh api` GET reads only; no GitHub writes, no token ladder.
- Every create path keeps targeting the home project.
- Historical specs and plans stay as written, except the require-project spec's Status annotation.
- No em dashes; imperative voice to the agent; "your human partner" for the user.

## Tasks

- [x] Dry-run `gh api repos/{owner}/{repo}`, `.../properties/values`, and `orgs/{org}/properties/schema` against readable repositories; record the exact output shapes. Validate new GraphQL documents against Linear's public schema.
- [x] Neutral first commit: setup step 6 lists each placeholder, the migrate skill names each, and the contract test checks both against the template. Commit.
- [x] Team derivation: setup step 2 project-first with team from `project.teams`; migration contract values and confirm gate; retrofit Inventory step 1 derivation, Team line rewrite, two-key candidate sweep; template derivation note; graphql project-teams lookup and workspace project search; settings `Team / project` row; fundamentals derivation sentence. Commit.
- [x] Repository property: template `Repository property` line and placeholders; setup step 1a property default and disagreement notice; setup step 6 placeholder list; migration and retrofit property handling and line proposal; settings `Team / repository property` row, "Repository property" section, report header; validate skill steps 1 and 4 and read-only boundary; fundamentals property clause and audit `gh` reads; README interface text with the administrator's two calls; placeholder test. Commit.
- [x] Work scope: lifecycle step 3; template `Also works issues from` line and home-project note; setup step 5b; migration and retrofit extras proposal; orient-spine extras line and `outside project` exception; graphql context note and extras recipe; settings `Extra work projects / team` row and header; fundamentals scope sentence; README Out of scope wording; require-project spec Status annotation; example excerpts. Commit.
- [x] Tests and docs: settings-validation scenarios (match, project drift, property drift, no schema, no `gh`, extras resolve, extra archived); lifecycle work-scope scenarios; README acceptance scenarios; validation result notes for what ran.
- [x] Packaging: bump every version field to 0.8.0 (main carries 0.7.0, PR #10 merged). Commit.
- [x] Verify: `git diff --check`; JSON manifests; placeholder grep (template vs setup step 6 vs migrate); scope-phrase grep classification; manifest skill lists and README counts; `python3 -m unittest discover -s tests`; GraphQL schema validation; scratch-repository walk of the new acceptance scenarios; revert each of the three feature commits alone on a scratch branch.
- [x] Record results in `tests/settings-validation-results.md` and `tests/lifecycle-validation.md`, and departures in the spec's Deviations section.
- [x] Open the PR against `main`; do not merge or tag.
