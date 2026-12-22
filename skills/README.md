# Shared skills

User-level skills every agent on this machine can use. `bootstrap.sh` links each folder here that has a `SKILL.md` into `~/.claude/skills` (Claude Code) and `~/.agents/skills` (Codex and Gemini CLI). Each skill is a folder with a `SKILL.md` (Agent Skills format: `name` and `description` frontmatter, then instructions).

Project-specific skills do not belong here: they live in each repository's `.agents/skills` (templates in `../kit`).

No skill lives here today. The skills that used to be here are delivered by the shared skills catalog, [`kennylhilljr/skills-catalog`](https://github.com/kennylhilljr/skills-catalog), which this repository holds as a submodule at `.agents/skills/shared` (skills-catalog BMP-7). Change them through a pull request on the catalog; a bump PR then moves the submodule here. In this repository, Claude Code loads them through the `.claude/skills/<name>` links and Codex finds them in the submodule. For the personal skill folders, install catalog releases with the catalog's `tools/install-local`, for example `python3 .agents/skills/shared/tools/install-local --dry-run`, then again without `--dry-run`.

| Catalog skill | Was here as | Use |
| --- | --- | --- |
| `ecc-operator` | `skills/ecc-operator` | Set a repository up for ECC, [approve a plan](../.agents/skills/shared/skills/ecc-operator/SKILL.md#approve-plan), and start, drive or check a milestone run |
| `ears-notation` | `skills/ears-notation` | Write testable requirements in EARS syntax |

An earlier `bootstrap.sh` run linked `~/.claude/skills/ecc-operator`, `~/.claude/skills/ears-notation` and the same two names under `~/.agents/skills` to the folders here. Those links now dangle. The `skills` step (`./bootstrap.sh --only skills`) removes every link in those two folders that points into this `skills/` folder and no longer resolves, and prints each one; run it before `install-local`. With `--dry-run` it only prints the removals. Links to other places, links that still resolve, and real files or folders are left alone.
