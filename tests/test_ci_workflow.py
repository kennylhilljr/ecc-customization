"""The check workflow's job split: Python-only checks on Linux, the rest on macOS.

Reads the workflow as text, like tests/test_ci_docs.py; Actions itself is not run.
Paths are relative to this file so the tests also run in check-runner copies.
"""

from pathlib import Path
import re
import unittest

ROOT = Path(__file__).resolve().parent.parent
WORKFLOW = (ROOT / ".github/workflows/check.yml").read_text(encoding="utf-8")
# Tools that exist only on macOS (or need bootstrap.sh and Bash 3.2).
MACOS_ONLY = ("plutil", "launchctl", "PlistBuddy", "/usr/bin/security", "bootstrap.sh", "/bin/bash")


def job(name):
    match = re.search(rf"^  {re.escape(name)}:\n(.*?)(?=^  [a-z][-a-z]*:\n|\Z)",
                      WORKFLOW, flags=re.MULTILINE | re.DOTALL)
    if match is None:
        raise AssertionError("Missing job: " + name)
    return match.group(1)


def linux_modules():
    line = [part for part in job("python-linux").splitlines() if "python -m unittest" in part]
    if len(line) != 1:
        raise AssertionError("expected one unittest step in the Linux job")
    return re.findall(r"\btests\.(test_[a-z0-9_]+)\b", line[0])


class JobSplit(unittest.TestCase):
    def test_runners_are_pinned_images_not_latest(self):
        runners = re.findall(r"^    runs-on: (\S+)$", WORKFLOW, flags=re.MULTILINE)
        self.assertEqual(sorted(runners), ["macos-15", "ubuntu-24.04"])

    def test_linux_job_runs_python_checks_and_not_the_macos_runner(self):
        linux = job("python-linux")
        self.assertIn("runs-on: ubuntu-24.04", linux)
        self.assertIn("ruff check", linux)
        self.assertIn("lib/ecctools.py scan", linux)
        self.assertNotIn("scripts/check.sh", linux)
        self.assertIn("python-version: ['3.9', '3.13']", linux)

    def test_macos_job_keeps_the_full_runner(self):
        mac = job("check")
        self.assertIn("runs-on: macos-15", mac)
        self.assertIn("run: sh scripts/check.sh", mac)

    def test_every_linux_module_exists_and_needs_no_macos_tool(self):
        modules = linux_modules()
        self.assertIn("test_gh_command_drain", modules)
        self.assertEqual(len(modules), len(set(modules)))
        for name in modules:
            with self.subTest(module=name):
                path = ROOT / "tests" / f"{name}.py"
                self.assertTrue(path.is_file())
                if name == Path(__file__).stem:
                    continue   # this file names the tools it forbids
                text = path.read_text(encoding="utf-8")
                for tool in MACOS_ONLY:
                    self.assertNotIn(tool, text, f"{name} uses {tool}")

    def test_macos_only_modules_are_not_in_the_linux_list(self):
        modules = set(linux_modules())
        for name in ("test_bootstrap_ops", "test_check_script", "test_stack_pins", "test_ci_docs"):
            self.assertNotIn(name, modules)


if __name__ == "__main__":
    unittest.main()
