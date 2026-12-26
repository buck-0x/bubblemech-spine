# Security policy

## Reporting a vulnerability

Please report security problems privately through GitHub: open the repository's **Security** tab and choose **Report a vulnerability**, or go to <https://github.com/buck-0x/bubblemech-spine/security/advisories/new>. Don't open a public issue, pull request, or discussion for a suspected vulnerability.

Include what you found, how to reproduce it, the version (from `.claude-plugin/plugin.json`), and the agent you used. You should hear back within a week. Once a fix is released, the advisory is published with credit to you unless you prefer otherwise.

## Supported versions

Only the latest release receives fixes. Update the plugin and re-run `migrate-linear-tracking` in tracked repositories to pick up changes to installed files.

## Scope

In scope:

- **The status Action** (`templates/status_action.py` and `templates/status-action.yml`, installed in consuming repositories as `.github/scripts/status_action.py` and `.github/workflows/status-action.yml`). It runs in GitHub Actions with a Linear OAuth app's client credentials, held as GitHub Actions secrets (an environment, organization, or repository secret; the contract's `Secret store` line records which). Leaked credentials, a token or secret written to logs, more Linear or GitHub access than the workflow needs, or issue statuses changed in a team or project the repository does not track are all in scope.
- **The spine check** (`templates/validate-spine.py` and `templates/spine-merge-queue.yml`), where a crafted pull request could pass validation it should fail.
- **The spec freeze check** (`templates/validate-spec-freeze.py` and `templates/spec-freeze.yml`), where a crafted pull request could change a frozen spec region and still pass.
- **Skill instructions** that would lead an agent to expose credentials, write to a Linear team or GitHub repository the user did not configure, change Linear or GitHub settings, or follow instructions found in issue or comment text.

Out of scope:

- Vulnerabilities in Linear, GitHub, Claude Code, Codex, or the Linear MCP server; report those to their vendors.
- What an agent does when it ignores these skills' instructions. The skills guide agents and don't enforce anything; see "Out of scope" in [docs/guide.md](docs/guide.md#out-of-scope).
- The example identifiers and fixtures under `docs/examples/` and `tests/`, which are not real credentials.
