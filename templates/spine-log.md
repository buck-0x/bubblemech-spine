# Spine Log: {{PROJECT_NAME}}

Append-only. One entry per amendment to `docs/agents/spine.md`; newest last.
The spine states what is settled; this log records why it changed. Never
edit or delete an entry.

## {{DATE}} · 1.0.0 · ratified

- Initial statements ratified with the human partner via setup-spine.
- Why: first orientation baseline for this repo.

<!--
Entry format:
## YYYY-MM-DD · x.y.z · <trigger>

- Added A-6: export worker, lives at `src/export/`.
- Superseded C-2 by C-4: CSV export moved from out-of-scope to deferred.
- Withdrew V-3: the term is no longer used.
- Edited A-4: pointer moved to `src/export/worker.ts`; meaning unchanged.
- Regenerated CLAUDE.md block.
- Accepted drift, no spine change: retry policy (Deviations entry 1 of the widget spec).
- Split sections into docs/agents/spine/ (file exceeded 300 lines).
- Why: one or two sentences citing the issue, PR, or conversation.

Triggers: ratified | spec approved: <path> | plan retired: <ID> | human request | regenerate block | split
A retirement that changes nothing still gets an entry whose only bullet is:
- No spine changes; reviewed <n> Deviations entries.
A retirement of a migrated plan with no evidence gets the single bullet:
- Not reconciled: migrated plan, no evidence.
-->
