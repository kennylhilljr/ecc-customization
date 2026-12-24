---
title: "ecc-customization: technical specification"
type: spec
version: 1
status: draft
owner: "kennylhilljr"
derives_from: docs/prd/PRD-v1.md
artifact_type: high-level-design
date: 2026-12-24
---

# ecc-customization: technical specification (v1)

Status: Draft, awaiting the owner's approval.

This is the design behind [PRD-v1](../prd/PRD-v1.md), written from the code at commit `a259d32`. It describes what exists. Changes that have not been agreed are marked "Proposed".

Left out because they would be empty for a one-person project: capacity planning, service levels, low-level design documents and a staffing plan.

## 1. Principles seen in the code

Each script checks before it changes anything. A file that differs is kept, or replaced only with consent and a backup. Text from GitHub or Slack is treated as untrusted until the GitHub API confirms who wrote it. Versions live in one file, `stack.conf`.

The stack is Bash 3.2, POSIX `sh`, Python 3.9 with its standard library, and a small Node plugin that has no build step.

## 2. Context

| Neighbor | Relationship |
| --- | --- |
| `openclaw-ecc-orchestrator` | Cloned by bootstrap. `bin/ecc` hands commands to it, and its launchd templates and OpenClaw plugin are installed from a runtime copy |
| `agent-control-plane-infra` | Cloned by bootstrap. Supplies the inventory and the OpenClaw backup |
| `skills-catalog` | Git submodule at `.agents/skills/shared` |
| ECC marketplace, npm, Homebrew, nvm | Sources of installed software |
| GitHub API | Confirms comments and issues app tokens |
| OpenClaw and Slack | Deliver posts to the router and replies to the owner |
| macOS Keychain and launchd | Hold secrets and start scheduled jobs |

## 3. Components

| Component | Files | Responsibility |
| --- | --- | --- |
| Bootstrap | `bootstrap.sh`, `stack.conf` | Fifteen ordered steps, from system checks to a final verify |
| Helper library | `lib/ecctools.py` | Kit, plan conversion, snapshot, restore, scan, drift, spec lint, settings merge and plist rendering |
| Wrappers | `bin/ecc`, `bin/ecc-kit`, `bin/ecc-snapshot` | Short commands on `PATH` |
| Project kit | `kit/` | Templates copied into projects |
| Event router | `openclaw-plugins/github-event-router/` | Turns GitHub posts in Slack into queue files |
| Command drain | `lib/gh_command_drain.py`, `bin/openclaw-gh-command-drain` | Verifies queued commands and wakes the ops agent |
| Token command | `bin/openclaw-gh-app-token` | Issues a GitHub App installation token |
| Machine files | `machine/` | Ops settings, the drain's plist template and, once captured, the snapshot |
| Guards | `.githooks/pre-commit`, `.claude/hooks/check_edit.py` | Refuse secrets and forbidden commands |
| Checks | `scripts/check.sh`, `.github/workflows/` | Thirteen local checks, run in full by the macOS CI job |

## 4. Main flows

### 4.1 Bootstrap

The steps run in this order: prereqs, brew, node, clis, repos, runtime, ecc, skills, shell, machine, openclaw, ops, secrets, launchd, verify. Each one reports what it did, a warning, or a task for the owner. The summary prints all three lists. A few failures stop the run with exit 1, such as an unsupported system or a failed OpenClaw restore; most become warnings, and the script then exits 0.

### 4.2 GitHub command

1. A GitHub App post that mentions `@openclaw` reaches Slack.
2. The router checks the sender against its configuration and writes an event file. If that write fails, it saves the request in its own file for later.
3. launchd starts the drain when the queue changes, with a run every six hours as a backstop.
4. The drain takes a lock, republishes saved requests, gets a token and asks the GitHub API for recent comments.
5. It keeps comments by `kennylhilljr` that name the whole handle and fall inside the time window.
6. It checks the gateway, records the comment as pending, and starts the ops agent with the comment in a private temporary file.
7. A clean exit marks the comment delivered. A timeout or error leaves it pending and sends a Slack alert.

### 4.3 Snapshot and restore

`ecc-snapshot` copies known settings, user skills and plugin lists into a temporary folder, removes secret-looking values, scans the result and moves it to `machine/home`. On another Mac the machine step writes the files back. Existing files that differ are left alone unless `--overwrite-config` was given.

## 5. Data and state

| Data | Location | Notes |
| --- | --- | --- |
| Pins and names | `stack.conf` | Plain values, no secrets |
| Kit record | `.agents/kit.json` in each project | Hashes that tell edited files from untouched ones |
| Snapshot | `machine/home`, `machine/manifest.json` | Never committed so far |
| Command queue | `~/.local/state/github-events/ops` | Deferred, rejected and dead letter folders sit beside it |
| Drain state | `~/.local/state/openclaw-gh-command-drain/state.json` | Pending and delivered comment keys. Delivered keys expire after 7 days |
| Orchestrator state | `~/.local/state/openclaw-ecc-orchestrator` | Owned by the orchestrator |
| OpenClaw backups | `~/AgentPlatformBackups` | Contain credentials and stay out of Git |

## 6. Trust boundaries

| Boundary | Control |
| --- | --- |
| Slack post to queue | Sender allow list with no default. Bad configuration queues nothing |
| Queue to agent | Author, handle and time are checked through the GitHub API |
| Queue folder | A marker file is required and symlinks are refused |
| Keychain to process | Values are never printed. The app key is used to sign one request |
| Archive to disk | Links, absolute paths and parent paths are refused |
| Snapshot to disk | Weak: manifest paths are trusted (SNAP-7) |
| Working tree to Git | The pre-commit scan covers staged content |

The secret scan matches known token shapes and long opaque strings. It cannot find every secret, so a snapshot still needs a human review before it is committed.

## 7. Failure behavior

| Failure | What happens |
| --- | --- |
| A bootstrap step cannot finish | Usually a warning or owner task, and the next step runs |
| GitHub or the token command fails | The event is deferred. After 24 attempts it moves to the dead letter folder |
| The gateway is down | The event is deferred and nothing is marked pending |
| The agent run ends badly | The comment stays pending until the owner runs `--retry-pending` |
| The drain's state file is corrupt | It is set aside and a new one is started |
| Local settings are broken JSON | The merge is refused and the file is kept |

The drain exits 0 when everything was handled, 1 when an event was deferred or given up on, and 2 when the queue folder is refused.

## 8. Rollout and rollback

A change takes effect on a Mac when its checkout is updated and the matching bootstrap step runs again. To roll back, revert the commit and run that step again. Files replaced with consent have an `.ecc-backup` copy. The router and the drain job are installed by hand, as described in the router README and `docs/command-drain.md`.

Proposed order for the open work:

1. Apply the decisions on questions 1, 2 and 5.
2. Build the tests in QA-3, because later changes depend on them.
3. Fix BOOT-8, SNAP-7, SNAP-8 and SNAP-9.
4. Correct the stale documents.
5. Take the first snapshot and try one live command. Both need the owner.

## 9. Testing

Python tests use temporary folders and fake commands. The router has its own Node tests. On Linux, CI runs a fixed list of 16 Python modules on 3.9 and 3.13. The macOS job runs `scripts/check.sh` on 3.13.

For this document I ran 21 of the Python modules (237 tests) and all 71 router tests, and they passed. `tests/test_pre_commit.py` had 10 failures in my sandbox; the ones I could read came from `mktemp` being blocked. I did not run `test_bootstrap_ops`, `test_bootstrap_skills`, `test_check_script`, `test_claude_hooks`, `test_openclaw_gh_app_token` or `test_ecc_operator`. For those modules and the pre-commit one, the evidence is the macOS job that passed on pull request #61 (run 51182000922).

After that merge, the macOS job on `main` (run 51188303900) failed because GitHub assigned no runner. The Linux jobs passed.

## 10. Commands

| Command | Purpose | Ran or read |
| --- | --- | --- |
| `python3 lib/ecctools.py --help` | List helper commands | Ran |
| `bin/ecc-kit --help` | Kit usage | Ran |
| `python3 lib/ecctools.py scan docs` | Scan the documents for secrets | Ran |
| `ruff check --no-cache .` | Lint Python | Ran |
| `python3 -m unittest tests.test_ci_docs` | Run one test module | Ran |
| `node --test tests/*.test.js` | Router tests, from the plugin folder | Ran |
| `sh scripts/check.sh` | All local checks | Read |
| `./bootstrap.sh --help` | Bootstrap usage | Read |
| `./bootstrap.sh --only ops` | Run one step | Read |
| `bin/ecc-kit new`, `diff`, `sync`, `plan-json` | Kit actions on a project | Read |
| `python3 lib/ecctools.py drift` | Report drift from the pins | Read |
| `bin/ecc-snapshot` | Capture this Mac. It rewrites `machine/` at once | Read |
| `bin/openclaw-gh-command-drain --dry-run` | Preview the drain. It still calls GitHub | Read |

## 11. Traceability

Every PRD requirement appears once. A test name without a file is in `tests/`.

| Requirement | Status | Implementation | Evidence or gap |
| --- | --- | --- | --- |
| BOOT-1 | Built but untested | `s_clis` in `bootstrap.sh`, pins in `stack.conf` | `test_cli_pins_are_exact_versions` checks the pin format only. No test runs the install step. |
| BOOT-2 | Built but untested | `run`, `runq` and the `DRY` tests inside each step | Only the ops and skills steps have a dry run test (`test_bootstrap_ops.py`, `test_bootstrap_skills.py`). The rest was checked by reading. |
| BOOT-3 | Built and tested | `s_ops` | `test_install_merge_and_idempotence` in `tests/test_bootstrap_ops.py` |
| BOOT-4 | Built and tested | `s_ops` | `test_existing_different_token_command_needs_consent` |
| BOOT-5 | Built and tested | `s_skills` | `tests/test_bootstrap_skills.py`, four tests |
| BOOT-6 | Built but untested | `clone_or_update` | No test calls the repos step. The decision on question 2 covers the project repositories. |
| BOOT-7 | Built but untested | `s_secrets` | No test runs this step. The ops step has its own tested key check. |
| BOOT-8 | Not built | `want` in `bootstrap.sh` | `want` ignores unknown names, so `--only typo` runs no step and prints "everything is in place". A test relies on `--only none` and would need to change. |
| BOOT-9 | Not built | `summary` in `bootstrap.sh` | `summary` always returns 0. Decided in question 1, so it can be built. |
| BOOT-10 | Partly built | `s_machine`, `restore` | The code exists. `machine/manifest.json` has never been committed, so on a new Mac the step has nothing to restore. |
| KIT-1 | Built and tested | `kit_new`, `kit/` | `test_every_placeholder_is_a_kit_var`, `test_every_template_rendered` |
| KIT-2 | Built and tested | `_seed_docs` | `test_existing_spec_is_kept` |
| KIT-3 | Built and tested | `kit_sync` | `test_sync_updates_unchanged_files`, `test_sync_keeps_project_edits` |
| KIT-4 | Built and tested | `parse_plan`, `build_units`, `kit_plan_json` | `tests/test_plan_json.py`, `tests/test_plan_json_parser.py`, `test_fresh_and_stale` |
| KIT-5 | Built and tested | `kit_plan_json` | `test_invalid_input_keeps_existing_output` |
| KIT-6 | Built but untested | `bin/ecc` | `tests/test_ecc_wrapper.py` covers help and a missing project. Nothing tests the handoff. |
| KIT-7 | Not built | `bin/ecc-kit` | Both run only through `python3 lib/ecctools.py`. The kit test plan template calls the first one `ecc spec-lint`, which does not exist. |
| SNAP-1 | Built and tested | `scrub_json`, `scrub_toml` | `tests/test_scrubbing.py` |
| SNAP-2 | Built but untested | `snapshot` | No test calls `snapshot`. The scan it depends on is tested. |
| SNAP-3 | Built but untested | `restore` | `tests/test_restore.py` covers the dry run only. |
| SNAP-4 | Built but untested | `restore` | `test_with_overwrite` is a dry run and checks no backup file. |
| SNAP-5 | Built and tested | `openclaw_restore` | `tests/test_openclaw_restore.py` |
| SNAP-6 | Not built | `openclaw_restore` | A missing `manifest.json` skips the check with no message. Decided in question 6, so it can be built. |
| SNAP-7 | Not built | `restore` | Paths are joined to the home folder with no containment check. |
| SNAP-8 | Not built | `snapshot` | The old `machine/home` is deleted before the new one is moved into place. |
| SNAP-9 | Not built | `bin/ecc-snapshot` | There is no help switch. `--help` takes a snapshot, as `AGENTS.md` warns. |
| CMD-1 | Built and tested | `openclaw-plugins/github-event-router/` | `fail-closed-owners.test.js`, `router.test.js` |
| CMD-2 | Built and tested | `lib/gh_command_drain.py` | `test_trusted_comment_wakes_agent`, `test_untrusted_comments_ignored`, `test_mention_must_be_whole_handle` |
| CMD-3 | Built and tested | `lib/gh_command_drain.py` | `test_update_time_window_bounds_are_inclusive` |
| CMD-4 | Built and tested | `wake_agent`, state file | `test_timeout_keeps_pending`, `test_nonzero_exit_keeps_pending`, `test_crash_after_invoke_is_not_repeated` |
| CMD-5 | Built and tested | `gateway_reachable` | `test_gateway_unreachable_defers_without_pending` |
| CMD-6 | Built and tested | `replay_one`, `publish_event` | `test_failed_request_file_is_drained`, `failed-command.test.js` |
| CMD-7 | Built and tested | `lib/gh_command_drain.py` | `test_dry_run_changes_nothing`, `test_dry_run_leaves_existing_lock_file_alone` |
| CMD-8 | Built and tested | `lib/gh_command_drain.py` | `test_refuses_symlinked_queue`, `test_refuses_unmarked_directory`, `test_wrapper_refuses_and_exits_two` |
| CMD-9 | Built but untested | Router, plist template, drain | The parts are tested apart. The README and the router README list the live path as unverified. |
| CMD-10 | Not built | `send_alert`, dead letter move | The move is only logged. `send_alert` exists and serves unfinished agent runs. |
| CMD-11 | Not built | `bootstrap.sh`, `machine/launchd/` | Both are manual today. Decided in question 7, so it can be built. |
| OPS-1 | Built and tested | `bin/openclaw-gh-app-token` | `tests/test_openclaw_gh_app_token.py` |
| OPS-2 | Built and tested | `merge_settings` | `test_foreign_keys_kept_and_owned_keys_enforced`, `test_second_run_writes_nothing` |
| OPS-3 | Built but untested | `machine/ops/workspace-ops.settings.json` | The README lists a sandboxed ops commit as unverified. |
| GUARD-1 | Built and tested | `scan_paths`, `secret_kind` | `test_findings_exit_one_without_values`, `test_each_token_shape_is_detected` |
| GUARD-2 | Built and tested | `.githooks/pre-commit` | `tests/test_pre_commit.py` |
| GUARD-3 | Built and tested | `.claude/hooks/check_edit.py` | `test_each_forbidden_command_exits_2_and_names_its_rule` |
| GUARD-4 | Built and tested | `.claude/hooks/check_edit.py` | `tests/test_claude_hooks.py` |
| GUARD-5 | Not built | `scan_paths` | Unreadable and binary files are skipped with no message. |
| QA-1 | Built and tested | `scripts/check.sh` | `tests/test_check_script.py` |
| QA-2 | Partly built | `python_syntax` in `scripts/check.sh` | Both current files are parsed, by hardcoded name, so a new one would be missed. Open issue #64 tracks this and is reserved for the issue worker bot. |
| QA-3 | Partly built | `tests/` | The ops and skills steps are covered this way. The rest is not. |
| QA-4 | Partly built | `AGENTS.md`, `stack.conf`, `machine/README.md` | `tests/test_ci_docs.py` pins part of the wording. The spec lists four stale passages in section 12. |
| NFR-1 | Built and tested | `stack.conf`, `scan` | `scan` over the maintained folders printed nothing (ran 2026-12-24). |
| NFR-2 | Built and tested | `lib/`, `pyproject.toml` | The `python-linux (3.9)` job passed for pull request #61. It runs the Linux module list, not the whole suite. |
| NFR-3 | Built but untested | `bootstrap.sh` | Proven for the ops and skills steps only. |

Requirements defined by the orchestrator's specification:

| Requirement | Status seen here | Evidence |
| --- | --- | --- |
| REQ-ECC-001 | Built and tested | `tests/test_ecc_drift.py` |
| REQ-ECC-002 | Built and tested | `tests/test_kit_templates.py` |
| REQ-ECC-003 | Built and tested | `tests/test_spec_lint_cmd.py` |
| REQ-ECC-004 | Not built | No such logic in `merge_settings` |
| REQ-ECC-005 | Built and tested | `test_twenty_fourth_attempt_goes_to_dead_letter`, `tests/test_gh_command_plist.py` |
| REQ-ECC-006 | Built and tested | `tests/test_kit_defaults.py` |
| REQ-ECC-007 | Partly built | `tests/test_ecc_drift.py`, `tests/test_stack_pins.py` |
| REQ-ECC-008 | Built and tested | `tests/test_ci_workflow.py` |

## 12. Stale passages

| File | What it says | What the code does |
| --- | --- | --- |
| `AGENTS.md` | CI runs on macOS with Python 3.9 and 3.13 | Linux runs both versions and macOS runs 3.13 |
| `stack.conf` | Project repositories are never changed after cloning | Clean `main` checkouts are fast-forwarded |
| `machine/README.md` | The drain's plist is copied by hand | The template must first go through `ecctools.py render-plist` |
| `kit/.orchestration/plan-json.json` | Its comment points to the README | The format is described in `docs/plan-json.md` |

## 13. Risks

| Risk | Proposed response |
| --- | --- |
| A mistyped step name looks like success | BOOT-8 |
| A run with failures looks like success to a script | BOOT-9, after question 1 |
| A new Mac comes up without your settings because no snapshot exists | Decide question 5, then capture one |
| Private settings become public through a snapshot | Question 5 |
| A command that can never succeed is dropped with only a log line | CMD-10 |
| Restore code fails on the day it is needed | QA-3 |

## 14. Owner decisions

The eight questions and their decisions are in [PRD section 11](../prd/PRD-v1.md#11-questions-answered-by-the-owner). They are kept in one place so the two documents cannot disagree.

## 15. Approval

| Gate | Decision | Name | Date |
| --- | --- | --- | --- |
| Design approved | | | |
