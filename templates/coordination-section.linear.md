## Coordination

Rules for sessions that work this repository at the same time, with or without a coordinator (`coordinate-sessions`). Procedures: the bubblemech-spine plugin's `references/coordination.md`.

- Max workers: `{{MAX_WORKERS}}`
- Lease script: `{{LEASE_SCRIPT}}`
- Coordinator seat: TTL `60m`, max `12h`
- Local resources: {{LOCAL_RESOURCES}}
- Always ask: {{ALWAYS_ASK}}

### Standing authority

{{STANDING_AUTHORITY}}

### Shared resources

| Name | Guards | Take before | Hold until | TTL | Max |
|---|---|---|---|---|---|
{{SHARED_RESOURCES}}
