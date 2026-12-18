# Check workflow

`.github/workflows/check.yml` runs `sh scripts/check.sh` for every pull request and every push to `main`. It runs on macOS with Python 3.9 and Python 3.13. With `fail-fast: false`, a failure on one Python version does not cancel the other job. A new push to a pull request cancels that pull request's unfinished run; each push to `main` runs in its own concurrency group, so none is cancelled or replaced.

The workflow has read-only `contents` permission, does not keep the checkout credentials, uses no secrets and pins each action to a full commit SHA, with the release tag in a comment. To update an action, replace both the SHA and the tag comment.

Node 24 matches `NODE_VERSION` in `stack.conf`. Keep the workflow's `node-version` in sync when changing `NODE_VERSION`. macOS supplies `plutil` for the property list checks and `/bin/bash` for the Bash 3.2 syntax checks.

The `ruff-lint` check needs `ruff`, which macOS runners do not include, so the workflow installs a pinned version with pip before running the script.

`tests/test_ci_docs.py` checks the workflow file against these rules.

## Shared skills

The shared skills catalog (`kennylhilljr/skills-catalog`) is a submodule at `.agents/skills/shared`, pinned to a release tag's commit. `.claude/skills/<name>` holds one relative link per shared skill, for example `.claude/skills/verify-change -> ../../.agents/skills/shared/skills/verify-change`. The links stay inside the repository and are written by the catalog's own `tools/link-consumer`; never edit them or anything inside the submodule by hand. A catalog bump PR moves the gitlink and rewrites the links together.

The workflow's checkout step sets `submodules: true`, so the job has the pinned catalog. The catalog is public, so the checkout needs no credential.

The `shared-links` check runs `link-consumer --check` from the pinned submodule. It fails on a missing, dangling, extra or wrong-target link, or a real folder that shadows a shared name. Without the submodule checked out, it fails with `shared skills missing`. It also fails when `.gitmodules` has no `.agents/skills/shared` entry or its URL is anything but `https://github.com/kennylhilljr/skills-catalog.git`.
