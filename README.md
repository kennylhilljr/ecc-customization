![ECC Customization: configure, scaffold, redeploy](docs/assets/readme-header.svg)

# ECC Customization

[![License: MIT](https://img.shields.io/badge/License-MIT-34d399)](LICENSE)
[![Python: 3.9+](https://img.shields.io/badge/Python-3.9%2B-60a5fa)](lib/ecctools.py)
[![Bootstrap: macOS](https://img.shields.io/badge/Bootstrap-macOS-a78bfa)](bootstrap.sh)

This repository sets up a Mac for agent-driven development and gives every new project the same starting files. One command (`./bootstrap.sh`) installs the toolchain, the agent command line tools (Claude Code, Codex, Gemini and OpenClaw) and the ECC plugin, all pinned in [stack.conf](stack.conf). A second command (`bin/ecc-kit`) creates project instructions, build and review skills and orchestration config from templates, and keeps them in step as the templates improve. A third (`bin/ecc-snapshot`) captures selected user settings so a new machine can get them back.

It is written for the owner and operators of the platform. It is not an application and has no server.

[Quick start](#quick-start) · [Configuration](#configuration) · [Commands](#commands-and-examples) · [Testing](#testing) · [Security](#security-boundaries) · [Redeployment guide](docs/REDEPLOY.md)

## Where it fits

| Repository | Role |
| --- | --- |
| [openclaw-ecc-orchestrator](https://github.com/kennylhilljr/openclaw-ecc-orchestrator) | The agent runtime. `bin/ecc` finds a project's config and hands off to it. |
| [agent-control-plane-infra](https://github.com/kennylhilljr/agent-control-plane-infra) | Migration spec, inventory and the OpenClaw backup tool that `bin/ecc-snapshot --openclaw` calls. |
| [skills-catalog](https://github.com/kennylhilljr/skills-catalog) | Shared agent skills, mounted here as a submodule. |
| This repository | Local setup, project templates, settings capture and the ops agent helpers. |

`PROJECT_REPOS` in `stack.conf` lists the projects that bootstrap clones when they are missing (`research-mcp` and `ctxd` today).

## Status

- The `ops` step, the verified GitHub command drain, the kit, the plan JSON generator, drift reporting and spec lint are implemented and covered by tests that use fakes.
- `.github/workflows/check.yml` runs the checks on every pull request and push to `main`.
- Not verified on the real machine: `openclaw` calls made by the drain from launchd, and the sandboxed `git commit` by the ops agent. See [docs/command-drain.md](docs/command-drain.md).
- `machine/` holds no captured snapshot yet, so `./bootstrap.sh --only machine` has nothing to restore until `bin/ecc-snapshot` is run on a source machine.

## Architecture and layout

```mermaid
flowchart LR
    Config[stack.conf] --> Boot[bootstrap.sh]
    Boot --> Tools[Toolchain and agent CLIs]
    Boot --> Runtime[External orchestrator runtime]
    Boot --> Links[User skill links]
    Skills[skills/] --> Links
    Machine[machine/ snapshot] --> Boot
    Kit[kit/ templates] --> Helper[bin/ecc-kit + lib/ecctools.py]
    Helper --> Project[Project instructions and orchestration config]
    Project --> Wrapper[bin/ecc]
    Wrapper --> Runtime
```

| Path | Responsibility |
| --- | --- |
| [bootstrap.sh](bootstrap.sh) | Ordered macOS installation, restoration and verification steps |
| [stack.conf](stack.conf) | Tool versions, repository names, paths and Keychain item names |
| [bin/ecc](bin/ecc) | Finds a project's configuration and delegates to the external orchestrator |
| [bin/ecc-kit](bin/ecc-kit) | Creates, compares and syncs project templates, and generates milestone plan JSON |
| [bin/ecc-snapshot](bin/ecc-snapshot) | Captures selected user settings; optionally invokes the external OpenClaw backup tool |
| [bin/openclaw-gh-app-token](bin/openclaw-gh-app-token) | Prints a GitHub installation token for the `openclaw-ops-assist` App (bash) |
| [bin/openclaw-gh-command-drain](bin/openclaw-gh-command-drain) | Verifies queued `@openclaw` GitHub commands with the GitHub API and wakes the ops agent ([lib/gh_command_drain.py](lib/gh_command_drain.py)) |
| [openclaw-plugins/github-event-router/](openclaw-plugins/github-event-router/README.md) | OpenClaw plugin that queues GitHub Slack app posts for issue-worker-bots and pr-review-bots; installed by hand, not by `bootstrap.sh` |
| [lib/ecctools.py](lib/ecctools.py) | Python helpers for templates, snapshots, restores, plugin registration and secret scanning |
| [kit/](kit/) | Agent instructions, build and review skills, lessons ledger and orchestration templates |
| [skills/](skills/README.md) | User-level skills not in the shared catalog (none today) |
| `.agents/skills/shared` | The shared skills catalog as a submodule pinned to a release tag; `.claude/skills/<name>` links each shared skill for Claude Code ([docs/ci.md](docs/ci.md#shared-skills)) |
| [machine/](machine/README.md) | Snapshot destination, plus the hand-maintained `machine/ops/` settings and `machine/launchd/` job |
| [tests/](tests/) | `unittest` tests, described in [docs/testing.md](docs/testing.md) |
| [.githooks/pre-commit](.githooks/pre-commit) | Scans staged file contents for secret-shaped strings |
| [docs/](docs/) | [REDEPLOY.md](docs/REDEPLOY.md), [ci.md](docs/ci.md), [command-drain.md](docs/command-drain.md), [plan-json.md](docs/plan-json.md), [testing.md](docs/testing.md) |
| [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md) | Instructions for coding agents working on this repository |

`kit/AGENTS.md` is a template for generated projects. Its branch policy and example gates describe those projects and do not establish tests or CI for this repository. The root `AGENTS.md` is the guidance for this one. The file named `kit/.orchestration/config.yaml` currently contains JSON syntax.

## Dependencies and installation

The full bootstrap targets macOS, with Xcode command line tools and an interactive owner available for sign-ins, trust prompts and Keychain entry. Git is needed to clone this repository. Bootstrap installs Homebrew if needed, then the formulas and Node toolchain below. It needs network access to the configured repositories and package registries.

The Python helper needs Python 3.9 or newer and the standard library only. There is no package manifest and nothing to `pip install`. Its help and scan commands run without the macOS stack; that does not make the rest cross-platform.

### Safe evaluation outside macOS

On Linux or in Codex Cloud, stay with these syntax, help and scan commands, which change nothing:

```sh
bash -n bootstrap.sh stack.conf
sh -n bin/ecc bin/ecc-kit bin/ecc-snapshot .githooks/pre-commit
python3 lib/ecctools.py --help
python3 lib/ecctools.py kit-new --help
bin/ecc-kit new --help
./bootstrap.sh --help
python3 lib/ecctools.py scan README.md stack.conf docs
```

Do not run the bootstrap there. `ECC_BOOTSTRAP_ANY_OS=1` bypasses only the operating-system guard. It does not make Homebrew, Keychain, launchd or any other macOS step portable.

Current values in `stack.conf`:

| Component | Configuration |
| --- | --- |
| Homebrew formulas | `git gh uv jq python@3.13 ruff` |
| Node and nvm | Node `24`, nvm `v0.40.3` |
| Agent CLIs | `@anthropic-ai/claude-code@2.1.331`, `@openai/codex@0.172.0`, `@google/gemini-cli@0.71.1` |
| OpenClaw | `openclaw@2026.9.6` |
| ECC plugin | Marketplace `affaan-m/ECC`, plugin `ecc@ecc`, release `2.2.2`; Claude user scope and Codex installation |
| Certification runners | `claude,codex,gemini` |

The stack is partly pinned. The npm CLIs, OpenClaw and nvm are exact versions. The Homebrew installer comes from its `HEAD`, Homebrew formulas and Node `24` resolve to their current releases, Claude Code may update itself after install, and plugin and repository updates are not locked to commit SHAs. Gemini uses repository skills rather than an ECC plugin installation.

## Quick start

Clone and inspect before installing anything:

```sh
git clone https://github.com/kennylhilljr/ecc-customization.git
cd ecc-customization
./bootstrap.sh --help
python3 lib/ecctools.py --help
```

On the target Mac, review `stack.conf`, preview, then run:

```sh
./bootstrap.sh --dry-run
./bootstrap.sh
```

The steps run in this order: `prereqs`, `brew`, `node`, `clis`, `repos`, `runtime`, `ecc`, `skills`, `shell`, `machine`, `openclaw`, `ops`, `secrets`, `launchd`, `verify`. Together they install the toolchain and CLIs, clone the configured repositories, create a detached runtime worktree outside Documents, link skills (and remove dangling links to skills that left `skills/`), add `bin/` to the zsh PATH, restore any snapshot, configure OpenClaw, set up the OpenClaw ops agent, offer Keychain entry, install background agents and check the configured projects.

Finish the owner tasks in the summary and rerun the relevant steps. Sign-ins include `gh auth login`, `claude auth login`, `codex login` and Gemini's interactive sign-in. OpenClaw may need onboarding or `openclaw doctor` after a restore. [docs/REDEPLOY.md](docs/REDEPLOY.md) has the full procedure.

A dry run previews actions but still reads configuration and probes local tools. A real run can update packages, runtime worktrees, symlinks and launchd agents, and it is not transactional. Read the warnings in the summary even when the script exits 0.

## Configuration

`bootstrap.sh`, `bin/ecc` and `bin/ecc-snapshot` source [stack.conf](stack.conf) as shell code. Keep it trusted, use Bash 3.2 compatible `KEY="value"` lines, and store no credential values in it.

| Setting | Default and use |
| --- | --- |
| `GITHUB_DIR`, `GITHUB_OWNER` | `~/Documents/GitHub`, `kennylhilljr`; clone location and owner |
| `ORCH_REPO`, `INFRA_REPO` | `openclaw-ecc-orchestrator`, `agent-control-plane-infra` |
| `PROJECT_REPOS` | Space-separated `research-mcp ctxd` |
| `ECC_RUNTIME_DIR` | `~/.local/share/openclaw-ecc-orchestrator/runtime`; detached runtime worktree |
| `ECC_STATE_DIR` | `~/.local/state/openclaw-ecc-orchestrator`; logs, catalog and plugin state |
| `OPENCLAW_OPS_APP_ID`, `OPENCLAW_OPS_INSTALLATION_ID` | The `openclaw-ops-assist` GitHub App used by `openclaw-gh-app-token` |
| `ECC_VERSION` | `2.2.2`; the ECC plugin release this stack was validated on. The `ecc` step and `ecctools.py drift` warn, and never fail, when an install reports a different version |
| `KEYCHAIN_SECRETS` | Keychain service names only, with the current user as account; values are typed locally |
| `BACKUP_DIR` | `~/AgentPlatformBackups`; credential-bearing OpenClaw backups outside Git |

`NVM_DIR` overrides the nvm location. Bootstrap uses `OPENCLAW_STATE_DIR` when it is set and `~/.openclaw` otherwise.

The `repos` step fast-forwards only clean `main` checkouts, for the platform repositories and for `PROJECT_REPOS` alike (the comment in `stack.conf` says projects are never changed; the code does update them). Dirty or non-`main` checkouts are left alone.

## Commands and examples

### Select bootstrap steps

```sh
./bootstrap.sh --only skills,shell --dry-run
./bootstrap.sh --only machine --overwrite-config
./bootstrap.sh --skip secrets --no-launchd --no-certify
```

| Option | Effect |
| --- | --- |
| `--only a,b` / `--skip a,b` | Include or exclude named steps; dependencies are not run for you |
| `--yes` | Accept confirmation prompts; credential values still need owner entry |
| `--dry-run` | Preview installation commands |
| `--no-launchd` | Skip background agent installation |
| `--no-certify` | Skip the first certification run in `verify` |
| `--overwrite-config` | Replace differing snapshot-managed configs, keeping `.ecc-backup` copies |
| `--openclaw-archive PATH` | Restore OpenClaw when its destination does not exist |

### OpenClaw ops agent settings and GitHub App token

The ops agent is Claude Code running in `~/.openclaw/workspace-ops` (under `OPENCLAW_STATE_DIR` when that is set). The `ops` step does three things:

1. Installs `bin/openclaw-gh-app-token` as `~/.local/bin/openclaw-gh-app-token` with the two App ids from `stack.conf` written in. If a different file is already there, it asks first (or replaces it under `--yes`) and keeps the old one as `.ecc-backup`.
2. Merges [machine/ops/workspace-ops.settings.json](machine/ops/workspace-ops.settings.json) into `~/.openclaw/workspace-ops/.claude/settings.json`. The file sets `GATEGUARD_BASH_ROUTINE_DISABLED=1`, exempts first edits of `docs/**`, `**/*.md` and `tests/**` from GateGuard, and lets sandboxed commands write the `.git` folders of the repositories under `GITHUB_DIR`, with `.git/hooks` still write-denied. GateGuard's destructive-command checks stay on. The merge owns only the keys in that file. Every other key is left alone, a second run writes nothing, and a target that is not a JSON object is reported and left unchanged.
3. Checks the Keychain for `openclaw-ops-assist/private-key` and, when it is missing, prints how to store it. The value is the base64-encoded PEM that GitHub issued; no key file is kept:

```sh
base64 -i ~/Downloads/openclaw-ops-assist.private-key.pem | pbcopy
security add-generic-password -a "$USER" -s openclaw-ops-assist/private-key -U -w
# paste at the hidden prompt, then delete the .pem file
```

Preview the merge without writing, or run the step alone:

```sh
./bootstrap.sh --only ops --dry-run
./bootstrap.sh --only ops
openclaw-gh-app-token --print-config     # ids only, no network
```

### Verified GitHub commands for the ops agent

A GitHub comment body is written by whoever can comment, so a post that mentions `@openclaw` never reaches the ops agent directly. The `github-event-router` plugin writes a `command` event file into `~/.local/state/github-events/ops/`. `bin/openclaw-gh-command-drain` then checks the comment on GitHub, accepts it only from the owner login, and wakes the ops agent once per comment. Failures are deferred and retried, and after 24 attempts they go to a dead letter folder. Always try it with `--dry-run` first:

```sh
bin/openclaw-gh-command-drain --dry-run
```

A dry run still calls the token command and the GitHub API, but moves and writes nothing. The queue rules, state file, retry and alert behavior, and the launchd job (installed by hand, not by `bootstrap.sh`) are in [docs/command-drain.md](docs/command-drain.md), including the install and rollback commands.

### Scaffold a project

Create the destination directory first. This example uses shell checks as illustrative project gates; replace them with the destination project's real commands.

```sh
mkdir -p ../my-project
bin/ecc-kit new ../my-project --name "My Project" \
  --setup 'git status --short' \
  --test-cmd 'sh -n tools/check.sh' \
  --gate 'sh tools/check.sh' --fast-gate 'sh -n tools/check.sh'
```

The helper writes templates and `.agents/kit.json`, adds ignore entries, and links `.claude/skills` to `.agents/skills`. It keeps existing template destinations unless `--force` is given, though it still writes the kit record and can append to `.gitignore`. The example does not create `tools/check.sh` or install a test framework.

`kit/docs/` holds `SPEC-TEMPLATE.md` (EARS requirements with `REQ-` ids), `PRD-TEMPLATE.md` and `TEST-PLAN-TEMPLATE.md` (`AT-` ids mapped to `REQ-` ids). `kit-new` copies them into the project's `docs/` folder and starts the files that `--spec`, `--prd` and `--test-plan` name (by default `docs/spec/SPEC-v1.md`, `docs/prd/PRD-v1.md` and `docs/test-plan/TEST-PLAN-v1.md`) from them. An existing file at those paths is kept, even with `--force`, and a path outside the project is skipped.

Run `python3 lib/ecctools.py kit-new --help` for `--slug`, document paths, milestone, run ID and command options. The default `uv`, `pytest` and `tools/ci.sh` strings are template values for destination projects, not commands this repository supplies.

Before running ECC in the new project, fill in its high-risk paths, contract paths, milestone document sections, project rules, the generated run skill and a milestone plan. Compare or propagate later kit changes with:

```sh
bin/ecc-kit diff ../my-project
bin/ecc-kit sync ../my-project
```

`diff` shows kit lines as `-` and project lines as `+`. `sync` updates missing files and files whose hashes still match their recorded baseline, and reports locally changed files for manual reconciliation. `ecc-kit --help` (or `-h`) alone prints the subcommand list and exits 0; no command or an unknown one prints the same list and exits 2.

### Generate a milestone plan JSON

`ecc-kit plan-json` turns the task table of a milestone plan into the plan JSON that `ecc create-run` reads, so a project does not need its own generator script. `ecc-kit new` and `ecc-kit sync` deliver its settings file (`.orchestration/plan-json.json`) and a plan template (`.orchestration/PLAN-TEMPLATE.md`).

```sh
cp .orchestration/PLAN-TEMPLATE.md docs/build/M1-plan-v1.md      # then write the real tasks
ecc-kit plan-json docs/build/M1-plan-v1.md .orchestration/plan-m1.json --milestone M1
ecc-kit plan-json docs/build/M1-plan-v1.md .orchestration/plan-m1.json --milestone M1 --check
```

Generation prints the unit count. Invalid input leaves an existing output file unchanged and exits 2 with the file, line and problem. `--check` writes nothing; it exits 0 when the output matches and 1 when it is missing or stale, which suits a project's `tools/ci.sh`. [docs/plan-json.md](docs/plan-json.md) lists what the generator reads and writes and every settings key.

### Operate an ECC project

Use the [plan approval runbook](.agents/skills/shared/skills/ecc-operator/SKILL.md#approve-plan) to record an owner's approval, regenerate and check plan artifacts, commit on the plan branch, and optionally fast-forward the target when the owner authorizes merging. It prints the next ECC commands without dispatching work.

After the external runtime and project configuration are ready, open a new terminal so the installed PATH entry applies, then run from the project directory:

```sh
ecc catalog-refresh
ecc preflight
ecc create-run --run-id my-project-m0a --plan .orchestration/plan-m0.json
ecc drive --run-id my-project-m0a
ecc status --run-id my-project-m0a
```

The [operator skill](.agents/skills/shared/skills/ecc-operator/SKILL.md) from the shared catalog and the [run-guide template](kit/.orchestration/RUN-GUIDE.md) document these commands. Their implementation is external. `bin/ecc` searches upward for `.orchestration/ecc.json` (or takes `--project DIR`), prepends nvm's default Node when it can find it, and on macOS delegates through the orchestrator's Keychain wrapper. It does not implement orchestration or credential loading itself. `ecc --help` alone prints the wrapper's usage and exits 0 without a project, Node or Keychain access; `ecc <command> --help` reaches the orchestrator.

### Report drift

```sh
python3 lib/ecctools.py drift
```

`drift` is read-only and always exits 0. It prints `warning:` lines and a final count when installed CLIs differ from the pins in `stack.conf`, when the Claude Code and Codex ECC installs differ from `ECC_VERSION` or from each other, when an MCP server config uses `npx`, `bunx`, `uvx`, `pnpm dlx` or `npm exec` with `@latest` or no version, or when an installed launchd plist differs from its template. The only commands it runs are `<cli> --version` and `<cli> plugin list --json`, and it prints server names and file paths, never environment values. `bootstrap.sh` runs it in the `verify` step.

### Check requirement to test traceability

```sh
python3 lib/ecctools.py spec-lint --spec docs/spec/SPEC-v1.md --plan .orchestration/plan-m0.md \
  --test-plan docs/test-plan/TEST-PLAN-v1.md --tests tests
```

`spec-lint` is a text scan. It exits 1 and prints `file:line: finding` for a `REQ-` heading that no plan `Criteria` cell cites, a `Criteria` id the spec does not define, an `AT-` id in a test plan table that no test docstring starts a line with, and a docstring id the test plan does not define. It exits 0 when it finds none, and fails on an unreadable input. `--plan` may be repeated.

### Capture and restore selected settings

Run this only on the machine whose settings you want to capture, then review the changes before committing:

```sh
bin/ecc-snapshot
git diff --stat -- machine/
git diff -- machine/
python3 lib/ecctools.py scan machine
```

`bin/ecc-snapshot` has no help switch. Running it, even with `--help`, takes a snapshot. For non-mutating help use `python3 lib/ecctools.py snapshot --help`.

A snapshot replaces `machine/home/` after staging and scanning, and records captured files, removed entry names, skipped items and plugin lists in `machine/manifest.json`. Inputs are selected Claude, Codex and Gemini config and instruction files and user skill, agent and command folders. It is not a full home-directory backup. Home paths in captured text become `__HOME__`.

```sh
python3 lib/ecctools.py restore --root machine --dry-run
./bootstrap.sh --only machine
```

Without overwrite, differing files stay in place and the restored version is written beside them as `.ecc-snapshot`. Plugin restoration may install plugins, so dry-run it first. Restore needs a manifest, which does not exist until a snapshot is taken.

For full OpenClaw state, `bin/ecc-snapshot --openclaw` also runs the infrastructure repository's backup tool. Move the archive and its companion manifest over a private channel, then on the new Mac:

```sh
./bootstrap.sh --openclaw-archive /path/to/openclaw-state.tar.gz
```

The Python restore refuses an existing destination and unsafe archive members (absolute paths, `..` parts, links and devices). The archive must hold an `openclaw` directory at its top level. Extraction happens in a staging folder beside the destination that is removed on success and on failure, and the restored folder gets mode 0700. SHA-256 is verified only when a sibling `manifest.json` supplies `archive_sha256`, so a missing checksum is no integrity guarantee.

## Testing

`tests/test_ecc_operator.py` provides local, read-only documentation checks for the approval workflow, run replacement rules, handoff command order and README links. It does not validate research-mcp integration or execute ECC, project generators, credentials or external repositories. Run it directly with:

```sh
python3 tests/test_ecc_operator.py
```

`.github/workflows/check.yml` runs for every pull request and push to `main`: the Python-only checks on a pinned Ubuntu image with Python 3.9 and 3.13, and `sh scripts/check.sh` on a pinned macOS image with Python 3.13. [docs/ci.md](docs/ci.md) describes it. There is no coverage report.

The full check needs Bash, a POSIX shell, Git, OpenSSL, Python 3.9 or newer, ruff, Node 22 or newer and npm, plus the shared skills submodule (`git clone --recurse-submodules --shallow-submodules`, or `git submodule update --init --depth 1` in an existing clone). It finds the repository from its own path, so it works from another directory.

```sh
sh scripts/check.sh
```

- `unit-tests`: run the isolated Python test suite.
- `bash-syntax`: parse each Bash input separately.
- `sh-syntax`: parse each POSIX shell script separately.
- `python-syntax`: parse both Python helpers with `ast`.
- `ruff-lint`: run `ruff check` with the Python 3.9 settings in `pyproject.toml`.
- `ecctools-help`: exercise the helper entry point.
- `kit-help`: exercise the kit wrapper help path.
- `bootstrap-help`: exercise the safe bootstrap help path.
- `secret-scan`: scan the maintained repository content.
- `plist-lint`: lint the launchd property lists.
- `plugin-tests`: run the GitHub event router Node tests.
- `shared-links`: run `link-consumer --check` from the shared skills catalog submodule.
- `diff-check`: check the working tree diff for whitespace errors.

Every check prints a status line, even after an earlier failure, and the runner exits 1 if any failed. `plist-lint` prints `SKIP` only when `plutil` is absent. `ruff-lint` fails without `ruff` on `PATH`, and `shared-links` fails with `shared skills missing` when the submodule is not checked out.

The tests use temporary home folders and fake `security`, `curl`, token and `openclaw` commands, so they need neither the Keychain nor the network. They do not test macOS installation, provider sign-in, the external runtime or background jobs. Write new tests with temporary destinations and fake data, never real credentials or personal settings. [docs/testing.md](docs/testing.md) describes each test module, the temporary-folder matrix and the project Claude Code hooks in `.claude/settings.json`, which block the commands `AGENTS.md` lists under "Do not run".

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Bootstrap rejects the host | Full setup targets macOS; use the local Python help and scan commands elsewhere |
| A step warns or stays incomplete | Read the summary, finish sign-ins and trust prompts, then rerun `--only STEP` with its prerequisites in place |
| `ecc: no .orchestration/ecc.json` | Run inside a configured project or pass `bin/ecc --project /path/to/project ...` |
| `ecc` cannot launch the orchestrator | Check the configured repository paths, the runtime installation and nvm's default Node |
| Restore leaves `.ecc-snapshot` files | Compare and merge them, or use `--overwrite-config` to replace configs and keep backups |
| Restore has no manifest | Capture on the source machine first; `machine/README.md` alone is not a snapshot |
| Pre-commit refuses content | Inspect the named file and line; remove the credential or investigate the false positive, then rerun the scan |
| Project verification fails | Read the logs under `ECC_STATE_DIR/logs/bootstrap-*.log`; the bootstrap exit status alone does not show success |
| Background jobs fail | Check `~/Library/Logs/openclaw-ecc-orchestrator/` and the runtime's launchd documentation |

## Security boundaries

- Secret detection is heuristic. Snapshot scrubbing removes recognized sensitive keys, environment and header values and token patterns, and text files are screened for patterns. The scanner can miss credentials and can flag harmless strings. It skips unreadable and non-UTF-8 files, so a clean scan does not prove every file was inspected. Review snapshot content and diffs before sharing.
- The pre-commit hook is local. Bootstrap enables `.githooks` through `core.hooksPath`; without bootstrap, run `git config core.hooksPath .githooks`. It scans staged added, copied, modified and renamed file contents. It is not server-side enforcement or a history audit.
- OpenClaw archives hold credentials, sessions and device state. Keep them outside Git and move them over a trusted private channel. Never paste credentials, private configuration or machine inventories into issues, logs or pull requests. `.gitignore` does not broadly exclude archives.
- Bootstrap runs downloaded Homebrew and nvm installers, installs npm CLIs and plugins, sources shell configuration and can install background jobs. Review these sources and `stack.conf` first. Template policies and protected-command lists need the external runtime to enforce them; they do not sandbox these scripts.
- Bootstrap offers macOS's hidden Keychain prompt for missing named items. The `ecc` wrapper leaves credential access to the orchestrator. Tests and contributions should use fakes and not read the owner's Keychain or client configuration.

## Contributing

Keep changes focused, and say which source behavior each documentation claim describes. Run `sh scripts/check.sh`, review the diff for credentials and private paths, and note results and platform limits in the pull request. Behavior changes to the helpers need tests with fake inputs and temporary state; do not use a real machine snapshot as a fixture. When behavior changes, update the README section that describes it in the same change.

Port reusable project practices into `kit/` after comparing with `ecc-kit diff`, and keep project-specific customizations. Skills shared across repositories belong in the catalog (`kennylhilljr/skills-catalog`), which reaches this repository through the `.agents/skills/shared` submodule; never edit the submodule or the `.claude/skills/<name>` links by hand. Other user-level skills need a `SKILL.md` and belong under `skills/`. Keep stack changes in `stack.conf`, and say which pins are exact and which float.

## License

[MIT](LICENSE), copyright (c) 2026 Kenny.
