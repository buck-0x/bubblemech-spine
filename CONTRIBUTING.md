# Contributing

Thanks for helping. BubbleMech Spine is a set of Markdown skills, templates, and references; the text is the product. A changed sentence in a skill changes what agents do in every repository that uses it, so changes are reviewed as behavior changes.

## Before you start

- **Issues live on GitHub.** The plugin tracks work in Linear, but this project's own work is tracked in [GitHub Issues](https://github.com/buck-0x/bubblemech-spine/issues). A pull request closes its issue with `Fixes #123`.
- **Open an issue first** for anything beyond a typo or a broken link. Describe the problem you hit: the agent, the skill, what you expected, and what the agent did. A short excerpt of the session helps more than a proposed rewrite.
- **One problem per issue and per pull request.**
- **Check the scope.** The plugin targets Linear and GitHub, and it guides agents rather than enforcing rules. Support for another tracker is welcome as a design discussion in an issue before any code.

## How the repository fits together

| Path | Holds |
|---|---|
| `skills/` | The skills. Each `SKILL.md` is what the agent reads. |
| `references/` | Rules the skills share. `references/fundamentals.md` holds the invariants; read it before changing tracking behavior. |
| `templates/` | Files the skills render into consuming repositories, including the tracker contract and the GitHub workflows. `agent-lease.sh` there is harness-plugin's file, not this project's. |
| `scripts/` | Tools that run from the plugin and are never installed into a consuming repository. |
| `docs/guide.md` | How it works and the steps people take by hand. |
| `docs/specs/`, `docs/plans/`, `docs/superpowers/` | Design history. Don't rewrite old designs to match current behavior; add a new spec or a superseding note instead. |
| `tests/` | Contract tests that read the Markdown, unit tests for the shipped Python scripts, acceptance scenarios, and run records. |
| `.claude-plugin/`, `.codex-plugin/`, `.agents/plugins/` | Plugin and marketplace manifests for Claude Code and Codex. |

`AGENTS.md` holds the same rules in the form agents read; if you work on this repository with an agent, it will pick them up.

## Making a change

- **Keep the invariants and their implementation consistent.** A change to a rule in `references/` usually touches the skills and templates that apply it.
- **Trace both kinds of repository.** A template change only reaches newly configured repositories. If installed contracts need the change too, extend `migrate-linear-tracking` so it proposes it.
- **Never edit the lease script.** `templates/agent-lease.sh` is harness-plugin's file, copied by blob id and pinned by a test. A change to it is a new copy, taken by blob id from a named harness-plugin commit, never an edit. `references/coordination.md`, "The lease script", records the commit and blob id.
- **Keep both agents aligned.** Codex finds skills through `.codex-plugin/plugin.json`; Claude Code lists each skill in `.claude-plugin/plugin.json`. When adding or renaming a skill, update both, the README and guide examples, and `agents/openai.yaml` where present. Setup and migration stay explicit-only.
- **Don't rename the plugin or the installed markers.** The plugin name is how users install and invoke it. The `<!-- linear-tracking:begin -->` style markers already sit in other people's repositories, and the skills find them by those names.
- **Preserve history.** Files under `docs/specs/`, `docs/plans/`, and `docs/superpowers/`, and the run records `tests/*-validation.md` and `tests/*-results.md`, describe what was true when they were written.
- **Writing style.** Plain, direct sentences. Don't use em dashes; several tests check for them.

## Checks

Run these before opening a pull request. The unit tests need Python 3.10 or newer and Git, and nothing else.

```bash
python3 -m unittest discover -s tests
```

```bash
git diff --check
```

If you changed a manifest, check that it parses:

```bash
for f in .claude-plugin/plugin.json .claude-plugin/marketplace.json .codex-plugin/plugin.json .agents/plugins/marketplace.json; do python3 -m json.tool "$f" > /dev/null || echo "invalid: $f"; done
```

The unit tests check the text and the scripts; they don't show that an agent behaves correctly. For a behavior change, run the relevant acceptance scenarios in [tests/README.md](tests/README.md) in a scratch repository, with a scratch Linear team and project. Many need a live Linear workspace and some need a GitHub repository; say in the pull request which ones you ran, in which agent, and which you could not run.

## Releases

Maintainers cut releases. A release sets the same version in `.claude-plugin/plugin.json`, `.codex-plugin/plugin.json`, and both version fields in `.claude-plugin/marketplace.json`. The Codex marketplace file carries no version. Each release gets an entry in [CHANGELOG.md](CHANGELOG.md).

## Pull requests

Describe:

- the problem, with a link to the issue;
- what changed and why this approach;
- the checks you ran, and the acceptance scenarios with the agent (Claude Code, Codex, or both), its version, and the model;
- anything you could not verify.

Pull requests written with an agent are welcome. Say which agent and model you used, and read the whole diff yourself before you submit it: you are the author and the reviewer's first contact. Please don't submit a rewritten `SKILL.md` without a problem it solves.

## Security

Report vulnerabilities privately; see [SECURITY.md](SECURITY.md).

## License

By contributing, you agree that your contributions are licensed under the [MIT License](LICENSE).
