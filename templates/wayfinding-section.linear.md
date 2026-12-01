## Wayfinding operations

How `/wayfinder`'s map, tickets, blocking edges, and frontier queries are expressed in Linear. This section only binds the wayfinder skill's vocabulary to this tracker; the skill itself defines the workflow. It replaces the `WAYFINDING-SECTION` marker in `docs/agents/issue-tracker.md` and inherits that file's team, project, and access ladder.

### The map

- The map is one Linear issue on the configured team, labelled `wayfinder:map`, created in the project the rules under "Where issues live" give: a map names no paths, so with any folder file it takes one question unless your human partner has named the project. Its body carries the wayfinder skill's map sections (Destination, Notes, Decisions so far, Not yet specified, Out of scope).
- Find a live map by label: open issues labelled `wayfinder:map` in this repository's projects. More than one open map is legitimate (one per effort); ask which one when your human partner has not named it. A map found in a project shared with other repositories is confirmed with your human partner before it is worked, even when it is the only one.
- Updating the map body (appending to Decisions so far, editing the fog sections) is an issue description update. Re-read the map immediately before updating it; other sessions edit it concurrently.

### Tickets

- Each ticket is a sub-issue of the map (`parentId` = the map issue), created in the project the rules under "Where issues live" give for children. The Linear identifier is its identity; refer to it by title with the Linear URL wrapped in the name, never by a bare identifier.
- Each ticket carries exactly one `wayfinder:<type>` label: `wayfinder:research`, `wayfinder:prototype`, `wayfinder:grilling`, or `wayfinder:task`. Create these labels (and `wayfinder:map`) on the team on demand if missing; never rename existing wayfinder labels.
- The map and every ticket also carry the `agent` label, the provenance label this tracker contract requires on agent-created issues. It is this binding's one addition to the wayfinder skill's rule that `wayfinder:` labels are the only labels: never add a triage label such as `ready-for-agent`, since decision tickets are not implementation work.
- **Create map children unassigned.** The publishing convention above (self-assign at creation) does not apply to wayfinder tickets: the assignee is the claim, and pre-assigning would make every ticket read as claimed and empty the frontier.

### Blocking and the frontier

- Blocking uses Linear's native `blocks` relation: the blocker issue blocks the blocked issue. When the wayfinder skill says ticket A is "blocked by" ticket B, create the relation with B as the blocker. Wire edges in a second pass after the tickets exist, since relations need real ids. Write cross-references between tickets in that same pass, with real issue URLs, never placeholders.
- A ticket is closed when its state type is `completed` or `canceled`. A ticket is unblocked when every issue blocking it is merged or canceled, read per the contract's "Promotion path": a blocker is merged when its status is a completed state, a non-final status on that path, or a status listed under "Also merged on this team". A status the contract does not recognize counts as not merged and is reported. Wayfinding tickets close by comment, so they normally sit at a completed or canceled state; the rule matters when a ticket is blocked by implementation work. The **frontier** is the map's open, unblocked, unassigned children.
- Query the frontier with MCP tools by listing the map's sub-issues and filtering: state type not `completed`/`canceled`, no assignee, and every `blocks` relation pointing at the ticket resolved (blocker merged or canceled, as above). Without MCP, use the frontier recipes in `docs/agents/linear-graphql.md` (section: Wayfinding).
- The frontier renders visually in Linear: blocked sub-issues show the blocked-by icon on the map's sub-issue list, so the human sees what is takeable without opening the map.

### Claim, resolve, release

- **Claim:** assign the ticket to the authenticated Linear user before any work. An open, unassigned ticket is unclaimed; unassign to release a claim you will not finish.
- **Resolve:** post the answer as a comment on the ticket, set its state to Done, then append the context-pointer line to the map's Decisions so far. Assets (research notes, prototypes) are linked from the ticket, not pasted in.
- **Out of scope:** when a ticket is ruled past the destination, set it to Canceled (not Done) and add the one-line gist to the map's Out of scope section, linking the ticket. Both state types clear a blocker for the tickets it blocks (a canceled blocker counts as canceled; a completed one counts as merged).
- **Research branches:** a research ticket's findings go on a throwaway branch named `research/<ID>-<slug>`, carrying the ticket's identifier per the branch convention. Push it, open no PR, and never merge it; link the branch from the ticket as its asset, then resolve the ticket as above.
- Set these states manually even when the GitHub integration is installed: decision tickets resolve by comment and close, not by PR magic words.
- The Needs Human convention above applies unchanged: a claimed HITL ticket waiting on the human goes to Needs Human with a comment stating the exact question, and stays assigned (the claim holds).
