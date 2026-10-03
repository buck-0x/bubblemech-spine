# Migration Lane: Hand-Rolled Linear Adapter (Retrofit)

Read when `/migrate-linear-tracking` detects a `docs/agents/issue-tracker.md` that already points at Linear but predates this plugin. The goal is threefold: upgrade the file to plugin conventions, provision the team, and backfill existing issues. Never break a workflow the file already carries; the wayfinder vocabulary in particular is live and load-bearing.

## Detection

- `docs/agents/issue-tracker.md` exists and names Linear as the tracker (case-insensitive match on "linear" in the first heading or opening paragraph).
- Also read `docs/agents/triage-labels.md` when present; hand-rolled repos keep their label vocabulary there, and the merge must fold it in.
- If the file names GitHub, GitLab, or local files instead, this lane does not apply; the import lanes may still apply, and re-pointing the file at Linear is a tracker switch that must be flagged at the confirm gate.
- An adapter that already carries this plugin's template structure (the `WAYFINDING-SECTION` marker or the template's section headings) is already conformant: skip the file merge and inventory only provisioning and backfill gaps, plus the spine marker and lifecycle-text checks below. A conformant adapter whose project line is missing or reads `none`, or whose named project fires the project trigger in Inventory step 1, gets its project line proposed as a one-line rewrite (an addition directly under the Team line, when the line is absent) carrying the provisioned project's real name and id.
- Spine marker: note whether the file carries a `## Spine` section or the `<!-- SPINE-SECTION` marker (the section's own text mentions the bare word, so match the comment opener). A conformant adapter that predates the marker gets the marker proposed as a one-line addition placed directly before the `## If this file is not enough` heading; a hand-rolled adapter gets it through the merge skeleton.

- Lifecycle text: for a conformant adapter, propose the current template's introductory lifecycle pointer, Needs Human working-convention bullet, and the body of `## If this file is not enough` as separate edits when different. Keep that heading as an insertion anchor. Show each exact diff at the gate; preserve custom wording if declined. Install the separate AGENTS.md pointer through the migration skill's every-lane manifest item, not through this merge.

## Inventory

All read-only, against both the repo and Linear.

1. **Validate the config against live Linear.** Confirm the named team exists and note whether every label, state, and project the file names still exists. Flag stale entries in the manifest instead of trusting them. This is a deliberate exception to the trust-the-config rule: migration is exactly the moment the config is suspect. **Project trigger:** when the file has no project line, its project line reads `none`, or it names a project that does not exist or is archived, list the team's projects and look for a live one (null `archivedAt`) named after the repo, never the archived one that fired the trigger. Exactly one match: the manifest proposes reusing it. No match: the manifest proposes creating `<repo name>`. More than one match: the manifest lists them and proposes neither. In every case the human may substitute any existing project id at the confirm gate. A project is required; the merged adapter never carries `none`.
2. **Build the candidate issue set, repo-reachable only.** Never sweep the team.
   - Issues labelled `wayfinder:map` in the configured team, plus all their sub-issues.
   - Issue identifiers referenced in repo files: match `<TEAM_KEY>-[0-9]+` across the repo, restricted to the configured team key.
3. **Propose one or two exact changes per candidate.** The default proposals are: add the `agent` label to issues the agent workflow created (heuristic: carries a `wayfinder:` label, or was created by the authenticated Linear user or app user); and set the project on every open candidate that has none, whoever created it, because repo-reachability is what makes it this repo's issue. Open candidates already sitting in an archived project (the sweep's `project { id archivedAt }` shows a non-null `archivedAt`) get no set-project proposal (the Backfill rule is additive); list them in the manifest under `in archived project, left in place` so the report can name them. When a candidate is a `wayfinder:map` issue, flag its set-project proposal at the confirm gate: declining it leaves the map unreachable to the project-scoped map lookup. On open tickets with an assignee, propose labels and project only; never assignees or states, because /wayfinder's frontier query filters on assignee and open blockers and neither a label nor a project affects it.
4. **Default-skip closed issues.** Done and Canceled candidates appear in the manifest as a count with an opt-in, not as individual proposals.
5. **Map near-misses instead of creating parallels.** An existing state such as `Blocked` or `Waiting` is proposed as the Needs Human mapping; a label differing only in case or spacing (`Needs Triage` vs `needs-triage`) is proposed for reuse. Accepted mappings are recorded as overrides in the merged adapter file, and provisioning honors them by creating nothing that has a mapping.
6. **Cross-team references stay text.** Writes only ever touch the configured team; identifiers from other teams remain plain text in descriptions.

## Merge rules

The upgraded `docs/agents/issue-tracker.md` is a merge, not a replacement:

- **Skeleton:** the plugin's `templates/issue-tracker.linear.md`, with real values filled in: team key and id; project name and id, always real values (the configured project, or the one approved at the confirm gate per Inventory step 1's project trigger); `{{GITHUB_INTEGRATION}}` per the human's answer; accepted label and state mappings listed as overrides in the Triage labels section.
- **Preserve verbatim** every repo-specific section that does not conflict with fundamentals. The Wayfinding operations section is a first-class binding: place it where the template's `WAYFINDING-SECTION` comment marker sits, replacing the marker, and never rewrite its labels, operations, or vocabulary.
- **No existing Wayfinding section, but the repo uses (or wants) `/wayfinder`:** offer the plugin's `templates/wayfinding-section.linear.md` at the marker instead. This is an addition, so it needs a yes at the confirm gate; a hand-rolled section, when present, always wins over the template.
- **Spine section:** if the hand-rolled file already has a section describing a project spine or orientation document, preserve it verbatim at the `SPINE-SECTION` marker's position and flag it at the confirm gate for a later reconciliation with `templates/spine-section.linear.md`; otherwise leave the marker in place. Migration never ratifies a spine; `setup-spine` does, on request, after the migration commit.
- **Fundamentals win on conflict.** The access ladder replaces any MCP-only rule; missing conventions are added: Needs Human plus exact-question comment, one completion comment per issue, self-assignment, the GitHub integration rule, trust Linear over memory.
- **Two merges are always flagged at the confirm gate, never automatic:**
  - Replacing an explicit "do not fall back" or MCP-only rule with the access ladder; the old rule may encode a deliberate no-API-keys policy.
  - Any tracker switch (Detection, third bullet).
- Copy the plugin's `references/graphql.md` to `docs/agents/linear-graphql.md` if that file is missing, so the merged file's access ladder resolves. If it exists but differs from the plugin copy (`diff -q`), propose overwriting it as a flagged item at the confirm gate: a stale copy keeps pre-project recipes (team-scoped reads, no `projectId` on `issueUpdate`), but a hand-rolled copy may carry deliberate edits, so never overwrite without a yes. Declined: add `SYNC-TODO: refresh docs/agents/linear-graphql.md from the plugin copy (pre-project recipes)` to the report.

## Backfill

- Re-read each issue immediately before writing to it; a human may have moved it between confirm and execute.
- Apply only the per-issue changes approved at the confirm gate; nothing else, however sensible it seems in the moment.
- Additive only: add labels, never remove or rename existing ones, and never touch wayfinder labels. Set the project (`issueUpdate` with `projectId`) only on an issue that has none; never change or clear one, so issues sitting in an archived project stay there and are named in the report from the manifest's `in archived project, left in place` list (Inventory step 3).
