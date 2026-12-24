---
title: "ecc-customization: product requirements"
type: prd
version: 1
status: draft
owner: "kennylhilljr"
artifact_type: product-specification
date: 2026-12-24
---

# ecc-customization: product requirements (v1)

Status: Draft, awaiting the owner's approval.

This describes the repository at commit `a259d32`. The design is in [SPEC-v1](../spec/SPEC-v1.md), which also holds the evidence behind every status here. Items marked "Proposed" are inferred from the code and wait for your decision.

Left out because they would be empty for a one-person project: vision, scope map, component PRDs, capacity targets, support levels and responsibility matrix.

## 1. Problem

Setting up a Mac for this work means installing several agent CLIs, the ECC plugin, OpenClaw, launchd jobs, Keychain items and per-project instructions. Doing that by hand is slow, and two machines drift apart. The repository keeps the setup in one place so that a new Mac or a new project can be brought to the same state with a few commands.

## 2. Users

| User | Need |
| --- | --- |
| The owner | Set up or repair a Mac, start a project, and send commands to the ops agent from GitHub |
| Coding agents (Claude Code, Codex, Gemini) | Read the same instructions and plan format in every project |
| The OpenClaw ops agent | Receive only verified commands and hold a short-lived GitHub token |

## 3. Scope and non-goals

In scope: the bootstrap, the project kit, snapshots, the GitHub command path, the ops agent's settings, and the checks on this repository.

| Non-goal | Reason |
| --- | --- |
| Running or scheduling agent work | The orchestrator, `openclaw-ecc-orchestrator`, does this |
| Storing secret values | They stay in the macOS Keychain |
| Full support for Linux or Windows | The bootstrap targets macOS and stops elsewhere unless overridden. CI uses Linux only for Python checks |
| Changing ECC itself | The plugin is installed from its own marketplace |
| Backing up OpenClaw state to Git | The archive holds credentials and stays local |

## 4. Outcomes

The repository records no baseline or target figures, so none are given. Proposed outcome: one full bootstrap on a clean Mac, and one live `@openclaw` command that ends in a single reply.

## 5. Requirement groups

| Group | Criteria |
| --- | --- |
| Bootstrap a Mac | BOOT-1 to BOOT-10 |
| Project kit | KIT-1 to KIT-7 |
| Machine snapshot and restore | SNAP-1 to SNAP-9 |
| GitHub commands to the ops agent | CMD-1 to CMD-11 |
| Ops agent identity and settings | OPS-1 to OPS-3 |
| Secret and edit guards | GUARD-1 to GUARD-5 |
| Repository checks | QA-1 to QA-4 |
| Qualities that apply everywhere | NFR-1 to NFR-3 |

P1 means the product fails its purpose without it. P2 is important and can wait. P3 is a convenience. The priorities are Proposed too, since the repository does not rank its features.

A status has one of four values. "Built and tested" means an automated test covers the behavior. "Built but untested" means the code exists and no test proves the whole criterion. "Partly built" and "Not built" mean what they say.

| Status | Count |
| --- | --- |
| Built and tested | 27 |
| Built but untested | 11 |
| Partly built | 4 |
| Not built | 10 |
| Total | 52 |

The framework keeps status out of approved documents. Before you approve this one, move the status columns into a separate trace file.

## 6. Requirements

### 6.1 Bootstrap a Mac

One script sets up the whole stack from `stack.conf`. It is meant to be run again whenever something is missing.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| BOOT-1 | When a new Mac is bootstrapped, `bootstrap.sh` shall install each runner CLI at the exact version pinned in `stack.conf`. | P1 | Built but untested |
| BOOT-2 | When `--dry-run` is given, every bootstrap step shall leave files, settings and services unchanged. | P1 | Built but untested |
| BOOT-3 | When the ops step runs twice, the second run shall leave the token command and the ops settings file untouched. | P1 | Built and tested |
| BOOT-4 | If an installed token command differs from the repository copy, then the ops step shall replace it only with consent and shall keep a `.ecc-backup` copy. | P1 | Built and tested |
| BOOT-5 | When a skill folder leaves `skills/`, the skills step shall remove the dangling links that point into this repository and no other link. | P2 | Built and tested |
| BOOT-6 | If a platform repository is on another branch or has local changes, then the repos step shall leave that checkout as it is. | P1 | Built but untested |
| BOOT-7 | If a Keychain item is missing, then the secrets step shall name it as an owner task without reading or printing any secret value. | P1 | Built but untested |
| BOOT-8 | Proposed: If `--only` or `--skip` names a step that does not exist, then `bootstrap.sh` shall stop with exit code 2 before any step runs. | P1 | Not built |
| BOOT-9 | Proposed: If any step records a warning, then `bootstrap.sh` shall finish the remaining steps and exit with a nonzero code. | P2 | Not built |
| BOOT-10 | When the machine step finds a captured snapshot, it shall restore that snapshot into the home folder. | P1 | Partly built |

### 6.2 Project kit

The kit puts the same agent instructions, plan format and settings into each project.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| KIT-1 | When `ecc-kit new` runs on a project, it shall write every kit file with all placeholders filled in. | P1 | Built and tested |
| KIT-2 | If a project already has a specification, then `ecc-kit new` shall keep it. | P1 | Built and tested |
| KIT-3 | When `ecc-kit sync` runs, it shall update files the project has not edited and keep files it has edited. | P1 | Built and tested |
| KIT-4 | When `ecc-kit plan-json` reads a valid plan, it shall write the units file, and with `--check` it shall report a stale one. | P1 | Built and tested |
| KIT-5 | If a plan is invalid, then `ecc-kit plan-json` shall keep the existing output file. | P1 | Built and tested |
| KIT-6 | When `ecc` runs a command inside a project, it shall find `.orchestration/ecc.json` upward and pass the command to the orchestrator. | P1 | Built but untested |
| KIT-7 | Proposed: The `ecc-kit` command shall offer `spec-lint` and `drift` as subcommands. | P3 | Not built |

### 6.3 Machine snapshot and restore

A snapshot carries your agent settings to another Mac without their secrets. OpenClaw state travels separately, in a local archive.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| SNAP-1 | When settings are captured, the scrubber shall remove values under secret-looking keys and values shaped like tokens. | P1 | Built and tested |
| SNAP-2 | If a secret shape remains after scrubbing, then `ecc-snapshot` shall refuse and leave the previous snapshot in place. | P1 | Built but untested |
| SNAP-3 | If a restored file differs from the one on the Mac, then `restore` shall keep the local file and write the snapshot beside it as `.ecc-snapshot`. | P1 | Built but untested |
| SNAP-4 | Where `--overwrite-config` is given, `restore` shall keep the replaced file as `.ecc-backup`. | P1 | Built but untested |
| SNAP-5 | If the OpenClaw state folder exists, the archive holds an unsafe member, or its recorded checksum differs, then `openclaw-restore` shall refuse and change nothing. | P1 | Built and tested |
| SNAP-6 | Proposed: If an OpenClaw archive has no recorded checksum, then `openclaw-restore` shall refuse unless the owner passes an explicit override. | P2 | Not built |
| SNAP-7 | Proposed: If a manifest path resolves outside the home folder, then `restore` shall refuse the whole snapshot. | P2 | Not built |
| SNAP-8 | Proposed: If writing a new snapshot fails, then `ecc-snapshot` shall keep the previous snapshot usable. | P2 | Not built |
| SNAP-9 | Proposed: When `ecc-snapshot --help` runs, it shall print usage and capture nothing. | P2 | Not built |

### 6.4 GitHub commands to the ops agent

You can comment `@openclaw` on GitHub and have the ops agent act on it. The Slack post only signals that something happened; the drain fetches the comment from the GitHub API before it trusts it.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| CMD-1 | The router plugin shall queue only posts from configured bot senders and shall queue nothing when its configuration is missing or invalid. | P1 | Built and tested |
| CMD-2 | The drain shall wake the ops agent only with comments that the GitHub API attributes to `kennylhilljr` and that contain the whole handle `@openclaw`. | P1 | Built and tested |
| CMD-3 | The drain shall accept only comments updated from 15 minutes before to 2 minutes after the event arrived. | P1 | Built and tested |
| CMD-4 | If an agent run times out or fails, then the drain shall keep the comment pending and shall not send it again until the owner runs `--retry-pending`. | P1 | Built and tested |
| CMD-5 | If the OpenClaw gateway does not answer, then the drain shall defer the event without marking the comment pending. | P1 | Built and tested |
| CMD-6 | When the router could not queue a command, the drain shall publish the saved request on its next run. | P2 | Built and tested |
| CMD-7 | When `--dry-run` is given, the drain shall change no queue, state or lock file. | P1 | Built and tested |
| CMD-8 | If the queue folder is a symlink or lacks its marker, then the drain shall refuse it with exit code 2. | P1 | Built and tested |
| CMD-9 | When the owner comments `@openclaw` on GitHub, the installed router, launchd job and drain shall produce one ops agent reply in Slack. | P1 | Built but untested |
| CMD-10 | Proposed: When an event moves to the dead letter folder, the drain shall send one Slack alert that names the event. | P2 | Not built |
| CMD-11 | Proposed: Where the owner opts in, `bootstrap.sh` shall install the router plugin and the drain launchd job. | P3 | Not built |

### 6.5 Ops agent identity and settings

The ops agent works as a GitHub App with its own settings file.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| OPS-1 | When the ops agent asks for a GitHub token, `openclaw-gh-app-token` shall exchange the Keychain key for an installation token, and on failure it shall exit nonzero with no token. | P1 | Built and tested |
| OPS-2 | When ops settings are merged, `merge-settings` shall enforce the keys this repository owns and keep every other key. | P1 | Built and tested |
| OPS-3 | When the ops agent commits from its sandbox, the installed settings shall allow the commit. | P1 | Built but untested |

### 6.6 Secret and edit guards

These stop common mistakes. `AGENTS.md` says plainly that the Claude Code hooks are no security boundary.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| GUARD-1 | When `scan` finds a secret shape, it shall name the file, line and kind, exit 1 and never print the value. | P1 | Built and tested |
| GUARD-2 | If a staged file holds a secret shape, then the pre-commit hook shall refuse the commit. | P1 | Built and tested |
| GUARD-3 | If Claude Code tries a command on the "Do not run" list, then the project hook shall block it with exit code 2. | P2 | Built and tested |
| GUARD-4 | When Claude Code edits a file, the project hook shall report syntax, test and secret problems without blocking. | P2 | Built and tested |
| GUARD-5 | Proposed: If `scan` cannot read a file as UTF-8, then it shall name that file as unscanned. | P2 | Not built |

### 6.7 Repository checks

The checks run locally through one script and in GitHub Actions.

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| QA-1 | When one check fails, `scripts/check.sh` shall still run every later check, print one status for each and exit 1. | P1 | Built and tested |
| QA-2 | When Python files are checked, the `python-syntax` check shall parse every `lib/*.py` file. | P2 | Partly built |
| QA-3 | Proposed: The test suite shall run `snapshot`, a real `restore`, `openclaw-plugin`, the `ecc` handoff and every bootstrap step against temporary folders and fake commands. | P1 | Partly built |
| QA-4 | Proposed: The repository documents shall describe the same checks, pins and install steps as the code. | P2 | Partly built |

### 6.8 Qualities that apply everywhere

| ID | Requirement and acceptance criterion | Priority | Status |
| --- | --- | --- | --- |
| NFR-1 | The repository shall hold no secret value. It shall name Keychain items only. | P1 | Built and tested |
| NFR-2 | The Python helpers shall run on Python 3.9 with the standard library only. | P1 | Built and tested |
| NFR-3 | When `bootstrap.sh` runs again on a finished Mac, it shall change nothing beyond fast-forwarding clean checkouts and refreshing the runtime copy and launchd jobs. | P1 | Built but untested |

## 7. Requirements owned by the orchestrator

The orchestrator's specification (`docs/sdd/SPEC.md` in `openclaw-ecc-orchestrator`) already defines REQ-ECC-001 to REQ-ECC-008 for this repository, with work units in `docs/sdd/plans/ecc-customization.json`. They are referenced here and left out of the count above. That document still marks all eight as planned, although pull request #58 built most of them.

| Reference | Status seen here | Note |
| --- | --- | --- |
| REQ-ECC-001 | Built and tested | Runs as `ecctools.py drift`. I found no call to it in the weekly recertification job. |
| REQ-ECC-002 | Built and tested | No gap found. |
| REQ-ECC-003 | Built and tested | Runs as `ecctools.py spec-lint`. |
| REQ-ECC-004 | Not built | The orchestrator's manual steps document records it as skipped on purpose. See the decision on question 3. |
| REQ-ECC-005 | Built and tested | No gap found. |
| REQ-ECC-006 | Built and tested | No gap found. |
| REQ-ECC-007 | Partly built | The bootstrap warning is checked against source text only. The OpenClaw pin has not moved. See the decision on question 4. |
| REQ-ECC-008 | Built and tested | No gap found. |

## 8. What must never happen

| ID | The system must never | Checked by |
| --- | --- | --- |
| INV-1 | Print, commit or log a secret value | SNAP-1, SNAP-2, GUARD-1, GUARD-2, OPS-1 |
| INV-2 | Hand the ops agent text taken from a Slack post instead of a comment verified through the GitHub API | CMD-1, CMD-2 |
| INV-3 | Send the same command to the ops agent twice without the owner asking | CMD-4 |
| INV-4 | Replace a differing file on the Mac without consent and a backup | BOOT-4, SNAP-3, SNAP-4 |

## 9. Constraints

`bootstrap.sh` and `stack.conf` must work in Bash 3.2, and the other shell scripts are POSIX `sh` apart from the token command. Helpers use Python 3.9 and its standard library. The repository is public under the MIT license, so everything committed here can be read by anyone.

## 10. Definition of done

Proposed: version 1 is done when every P1 criterion is built and tested, a clean Mac has been bootstrapped once, and CMD-9 and OPS-3 have been seen working live. The last two need you, because they touch real services.

## 11. Questions answered by the owner

On 24 December 2026 the owner accepted every recommendation below. Each one is now the decision.

- [x] Q: 1. Should `bootstrap.sh` exit with a nonzero code when a step records a warning? Recommendation: yes. Run every step, then exit 1 if there were warnings, and keep 0 when only owner tasks remain.
- [x] Q: 2. Should bootstrap fast-forward the project repositories (`research-mcp` and `ctxd`)? The code does, while the comment in `stack.conf` says they are never changed. Recommendation: leave them alone and report when one is behind.
- [x] Q: 3. Should REQ-ECC-004 stay on the plan? Recommendation: withdraw it in the orchestrator's specification and record the reason already given in its manual steps document.
- [x] Q: 4. Should the OpenClaw pin move from 2026.9.6? The orchestrator's recommendations report a newer version on this Mac, which I did not check. Recommendation: run the drift report, test both plugins against the installed version, then pin that version.
- [x] Q: 5. Where should machine snapshots live? This repository is public, and a snapshot holds your settings, instruction files and personal skills even after secrets are removed. Recommendation: keep them in a private repository and take the first snapshot there.
- [x] Q: 6. Should `openclaw-restore` refuse an archive that has no recorded checksum? Recommendation: yes, with an explicit override flag for old backups.
- [x] Q: 7. Should bootstrap install the event router plugin and the command drain job? Recommendation: keep both manual until one live command has worked from comment to reply, then add an opt-in step.
- [x] Q: 8. Should `main` be protected with required checks? GitHub reports it as unprotected, and the last macOS job on `main` failed because no runner was assigned. Recommendation: require the two Linux jobs now, and add the macOS job once its queue is reliable.

## 12. Approval

| Gate | Decision | Name | Date |
| --- | --- | --- | --- |
| Requirements approved | | | |
