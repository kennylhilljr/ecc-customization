# Test suite and Claude Code hooks

Reference detail for the [Testing](../README.md#testing) section of the README.

There is no coverage report. `tests/` holds `unittest` tests for the `ops` step, the `skills` step (`tests/test_bootstrap_skills.py`), `merge-settings`, `openclaw-gh-app-token`, `openclaw-gh-command-drain` (`tests/test_gh_command_drain.py`) and the check runner, and for these `lib/ecctools.py` helpers:

- `test_scan.py`: every token shape, the long opaque string rule (hex SHAs and single-case strings are not flagged), line numbers, skipped `.git` folders, skipped symlinks met during a folder walk, skipped binary files and the `scan` CLI output and exit codes. A symlink passed directly to `scan` is still scanned.
- `test_scrubbing.py`: what `scrub_json` and `scrub_toml` remove and report. In JSON, harmless `SAFE_KEYS` values and booleans or `null` under secret-named keys are kept. TOML scrubbing is stricter: it also drops `authType` and secret-named booleans.
- `test_kit.py`: `kit-new` output for every kit template, the `.agents/kit.json` record, the `.claude/skills` link, `.gitignore` entries, unknown placeholders, `kit-diff` and `kit-sync`.
- `test_kit_templates.py`: the spec, PRD and test plan templates, their `REQ-` and `AT-` ids, and the seeding of the `--spec`, `--prd` and `--test-plan` paths by `kit-new`.
- `test_ecc_drift.py`: `drift` against fake CLIs, MCP configs and plists in temporary folders.
- `test_spec_lint_cmd.py`: `spec-lint` on consistent documents, a requirement with no plan row, orphans on both sides, comment-only ids and unreadable inputs.
- `test_kit_defaults.py`: the kit's per-unit cost ceiling against the plan template default, the gemini standard model preference, and the risk to tier rule in the plan template.
- `test_gh_command_plist.py`: the plist template has no account paths, keeps `QueueDirectories`, uses a 21600 second backstop, and `render-plist` fills every token, escapes XML and refuses unknown tokens.
- `test_stack_pins.py`: `ECC_VERSION` and the CLI pins are exact versions, `plugin-version` reads a fake CLI, and the `ecc` step carries the mismatch warning.
- `test_ci_workflow.py`: the Linux and macOS job split, pinned runner images, and that no Linux-listed test module needs a macOS-only tool.
- `test_restore.py`: `restore --dry-run` writes nothing, with or without `--overwrite`.
- `test_openclaw_restore.py`: `openclaw-restore` success, refused members, checksum checks, archives without an `openclaw` directory and staging cleanup.

They use temporary home folders, fake `security`, `curl`, token and `openclaw` commands and a fake GitHub API, so they need neither the Keychain nor the network. Fake secret values are assembled at runtime so the test sources pass the scan. Run the repository checks with Bash, a POSIX shell, Git, OpenSSL, Python 3.9 or newer, ruff, Node 22 or newer and npm. The runner finds the repository from its own path, including when called from another directory or from a checkout path containing spaces.

The runner creates temporary storage from the explicit `/tmp/ecc-check.XXXXXX` template instead of trusting an inherited `TMPDIR`. It disables Python bytecode writes, places the npm cache inside that storage, and removes the storage on normal exit or a catchable termination signal. Every check gets a status line even after an earlier failure. The final exit is 1 when any check failed and 0 otherwise. `plist-lint` prints `SKIP` with an explanation only when `plutil` is absent; an installed `plutil` that returns nonzero produces `FAIL`. `ruff-lint` needs `ruff` on `PATH` (the `brew` step installs it) and fails without it. `pyproject.toml` (lint settings only, `target-version = "py39"`) makes it report annotations such as `X | None` that need `from __future__ import annotations` on Python 3.9. Missing scripts and failed prerequisites are not skipped. `shared-links` needs the shared skills catalog submodule checked out (`git clone --recurse-submodules --shallow-submodules`, or `git submodule update --init --depth 1` in an existing clone) and fails with `shared skills missing` without it.

To check that the suite does not depend on the temporary folder location, run it under a disposable `HOME` with `TMPDIR=/tmp` and with `TMPDIR` set to that home's nested `.openclaw/tmp`. Run it with the system Python too, which checks Python 3.9 compatibility on macOS:

```sh
python3 -B tests/run_temp_matrix.py
/usr/bin/python3 -B -m unittest discover -s tests
/usr/bin/python3 -B tests/run_temp_matrix.py
```

The scan returns `0` with no output when it finds no recognized patterns, or `1` with file/line/kind findings. These checks validate syntax and basic CLI entry points; they do not test macOS installation, provider authentication, external runtime behavior or background jobs. Test behavior changes with temporary destinations and fake data, never real credentials or personal settings.

There is no shellcheck configuration. Optional `shellcheck` runs currently report SC1007 warnings and SC1091, SC2015 and SC2016 notes; changes should not add findings.

## Project Claude Code hooks

`.claude/settings.json` gives Claude Code sessions in this repository two hooks, both implemented by `.claude/hooks/check_edit.py` (Python 3.9, standard library only). Before each Bash command, `check_edit.py pre-bash` blocks what the "Do not run" section of `AGENTS.md` forbids: `bootstrap.sh` with anything but `--help` or `-h`, `bin/ecc-snapshot`, `bin/ecc`, `bin/openclaw-gh-app-token`, the command drain without `--dry-run`, `lib/ecctools.py` `snapshot`, `restore`, `openclaw-restore` or `openclaw-plugin` unless their home, destination or state folders are absolute paths (or `$TMPDIR/...`) under `/tmp` or the system temp folder in a command that does not also link or copy files (a `TMPDIR` that holds the home folder, such as `/Users`, is not trusted; when a disposable `HOME` sits under `/tmp`, as in `scripts/check.sh`, other `/tmp` paths stay allowed but that home, its subfolders and the folders holding it do not), and `git config` writes other than to a scratch `--file` under `/tmp`. It reads the command the way the shell does, so a name inside a `grep` pattern or an `echo` string is allowed, while chains (`;`, `&&`, `|`, with or without spaces), subshells, `$(...)`, here-documents, wrappers such as `env`, `timeout` and `xargs`, scripts run through `sh`, `bash -c`, `source`, `eval` or `python3`, and git options that run a program are checked. A command it cannot parse, or whose program name comes from a shell expansion, is blocked too. Like the shell, it reads `$((...))` as arithmetic only when the first `(` closes just before the final `)`, as in `$((2*(3+4)))`; otherwise, as in `$(($X) | head)`, it is a subshell in a command substitution and is checked like `$(...)`.

After a Write, Edit or MultiEdit, `check_edit.py post-edit` runs only the checks for that file, with `TMPDIR` set to a fresh folder under `/tmp`: `bash -n` for `bootstrap.sh`, `stack.conf` and `bin/openclaw-gh-app-token`; `sh -n` for the other `bin/` scripts, `.githooks/pre-commit` and `scripts/*.sh`; `python3 -m py_compile` and the matching test modules for `lib/`, `tests/` and `.claude/hooks/` Python files (`lib/ecctools.py` runs every test that mentions it); `plutil -lint` for property lists; `npm test` for the event router plugin; `python3 -m json.tool` for other JSON files; and `lib/ecctools.py scan` for every text file. Failures go back to Claude as context and never block the edit. The hooks are a guardrail against mistakes by interactive coding agents, not a security boundary: an agent can still run a forbidden command by copying or wrapping it where the parser cannot see it. `tests/test_claude_hooks.py` covers both hooks.
