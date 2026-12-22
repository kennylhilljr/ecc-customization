# Agent instructions for ecc-customization

This file is for agents changing this repository. The files in `kit/` (`kit/AGENTS.md`, `kit/CLAUDE.md`, `kit/GEMINI.md` and the rest) are templates that `bin/ecc-kit new` renders into other projects. They do not apply here.

## Layout

- `bootstrap.sh`: the macOS install steps, run in the order listed in `ALL_STEPS`.
- `pyproject.toml`: ruff lint settings only (target Python 3.9); the repository is not a Python package.
- `.github/workflows/backup-review.yml`: a copy of the backup PR review workflow from `kennylhilljr/pr-review-bots`, rolled out by that repository's installer; change it there. `.github/dependabot.yml` proposes updates to its pinned action SHAs.
- `stack.conf`: versions, repository names, paths and Keychain item names. `bootstrap.sh`, `bin/ecc` and `bin/ecc-snapshot` source it as shell; `lib/ecctools.py` reads `ECC_RUNTIME_DIR` and `ECC_STATE_DIR` from it.
- `bin/`: POSIX `sh` wrappers. `ecc` delegates to the external orchestrator, `ecc-kit` calls `lib/ecctools.py kit-*`, `ecc-snapshot` calls `lib/ecctools.py snapshot`, `openclaw-gh-command-drain` calls `lib/gh_command_drain.py`. `openclaw-gh-app-token` is bash (it uses process substitution to keep the private key off disk); the `ops` step installs it into `~/.local/bin` with the App ids from `stack.conf` filled in.
- `lib/ecctools.py`: every helper (kit, snapshot, restore, OpenClaw restore and plugin, settings merge, secret scan).
- `lib/gh_command_drain.py`: the verified-command drain. It reads `command` events from `~/.local/state/github-events/ops/`, checks the comment author with the GitHub API, wakes the ops agent with `openclaw agent`, and moves failures to `ops-deferred/` or `ops-rejected/`. State lives in `~/.local/state/openclaw-gh-command-drain/state.json`. Never run it against the real queue except with `--dry-run`.
- `kit/`: project templates. Every file under `kit/` except `kit/gitignore` is copied into the destination project, and `{{NAME}}`-style placeholders are filled from `KIT_VARS` in `lib/ecctools.py`. An unknown placeholder makes rendering fail. A new file in `kit/` reaches every project on its next `ecc-kit sync`.
- `skills/`: user-level skills that are not in the shared catalog (none today). `bootstrap.sh` links each folder that has a `SKILL.md` into `~/.claude/skills` and `~/.agents/skills`. Keep the list in `skills/README.md` current.
- `.agents/skills/shared`: the shared skills catalog (`kennylhilljr/skills-catalog`) as a submodule, pinned to a release tag's commit. `.claude/skills/<name>` holds one relative link per shared skill, written by the catalog's `tools/link-consumer`. Both change only through a catalog bump PR. Never edit anything inside the submodule (the parent repository sees only the gitlink, so the edit is lost) or the links by hand; propose skill changes on the catalog. `ecc-operator` and `ears-notation` come from here; `tests/test_ecc_operator.py` checks the pinned `ecc-operator`.
- `machine/`: snapshot output (`manifest.json`, `home/`), written only by `bin/ecc-snapshot`. The exception is `machine/ops/workspace-ops.settings.json`, which is edited by hand and merged into the OpenClaw ops agent's `.claude/settings.json` by the `ops` step, and `machine/launchd/`, which holds hand-maintained launchd plists installed by hand (see README).
- `openclaw-plugins/`: OpenClaw plugins kept here and installed by hand with `openclaw plugins install --link`. `github-event-router` is plain ES module JavaScript with no dependencies and `node --test` tests; see its README for install and rollback. `bootstrap.sh` does not install it.
- `tests/`: `unittest` tests. They use temporary home folders and fake `security`, `curl`, token and `openclaw` commands; `test_gh_command_drain.py` also fakes the GitHub API.
- `.githooks/pre-commit`: runs `lib/ecctools.py scan` on staged files. It runs only when `git config core.hooksPath` prints `.githooks`. `bootstrap.sh` sets that unless `ECC_BOOTSTRAP_NO_HOOKS=1`, which the tests set.

## Checks

`.github/workflows/check.yml` runs the repository checks for every pull request and push to `main` on macOS with Python 3.9 and 3.13 (see `docs/ci.md`). There is no bats setup or shellcheck config. Run the repository checks after a change, in a clone with the shared skills submodule checked out. If `.agents/skills/shared` is empty, report it instead of initializing it yourself: `git submodule update --init` writes the repository config (see "Do not run"), and the harness that made the clone or worktree initializes submodules. They require Bash, a POSIX shell, Git, OpenSSL, Python 3.9 or newer, ruff, Node 22 or newer and npm. The script resolves the repository from its own location, so it also works when invoked through an absolute or relative path from another directory.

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
- `secret-scan`: scan the repository's maintained content roots.
- `plist-lint`: lint the maintained launchd property lists.
- `plugin-tests`: run the GitHub event router Node tests.
- `shared-links`: run `link-consumer --check` from the shared skills catalog submodule: `.gitmodules` names `.agents/skills/shared` at `https://github.com/kennylhilljr/skills-catalog.git` with `shallow = true`, the submodule is checked out, and every `.claude/skills/<name>` link is present and resolves into it.
- `diff-check`: check the working tree diff for whitespace errors.

The runner creates `/tmp/ecc-check.XXXXXX` storage without using the incoming `TMPDIR`, directs Python bytecode and the npm cache away from the checkout, and removes the storage on exit or a catchable termination signal. It prints one status for every check and continues after failures, then exits 1 if any check failed. `plist-lint` is skipped with an explanation only when `plutil` is unavailable; a failing `plutil` is a failed check. `ruff-lint` needs `ruff` on `PATH` (`brew install ruff`; the bootstrap `brew` step installs it) and fails without it; with `target-version = "py39"` its `FA102` rule reports `X | None` style annotations that would break at import on Python 3.9. A missing required script or other prerequisite is also a failure.

Claude Code also loads the project hooks in `.claude/settings.json`, both run by `.claude/hooks/check_edit.py`. Before a Bash command, `pre-bash` blocks the commands listed under "Do not run" below (exit 2 with the rule); after a Write, Edit or MultiEdit, `post-edit` runs the syntax check, matching test module and secret scan for that one file and reports failures without blocking. They are a guardrail against mistakes, not a security boundary; `tests/test_claude_hooks.py` covers them.

The scan prints nothing and exits 0 when clean, or exits 1 and names file, line and kind. If you run `shellcheck`, the current scripts already report SC1007 warnings and SC1091, SC2015 and SC2016 notes; do not add new findings. To try a `kit/` change, run `bin/ecc-kit new` against an empty temporary folder, never a real project.

## Do not run

- `./bootstrap.sh` with anything but `--help` (the tests run `--only ops` with a temporary `HOME`; never with your own). Even `--dry-run` probes the real machine, for example `security find-generic-password` for each Keychain name in the `secrets` step.
- `git config` that writes the repository config (for example `git config core.hooksPath .githooks`). Agent worktrees share one `.git/config` with every other worktree of the clone, and the orchestrator stops the unit when it changes. Leave the hook off; the checks above cover the scan.
- `bin/ecc-snapshot`. It has no help switch and always rewrites `machine/` from your home folder.
- `bin/openclaw-gh-command-drain` without `--dry-run`: it moves real queue files and runs `openclaw agent`. Do not run `bin/openclaw-gh-app-token` for real either.
- `bin/ecc`, `lib/ecctools.py restore`, `openclaw-restore` or `openclaw-plugin` against the real home folder or OpenClaw state. Use temporary folders and fake data.

## Conventions

- `bootstrap.sh` and `stack.conf` must work in Bash 3.2. Scripts in `bin/` and `.githooks/` are POSIX `sh`, except `bin/openclaw-gh-app-token`, which is Bash 3.2.
- `lib/ecctools.py` uses Python 3.9 or newer and the standard library only. Output names the file, line and kind of a finding, never the matched value.
- `stack.conf` holds plain `KEY="value"` lines and no secret values. `KEYCHAIN_SECRETS` lists names only.
- When behavior changes, update the `README.md` section that describes it in the same change.
- Prose in this repository uses no em dashes or en dashes.
