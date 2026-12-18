"""The kit's spec, PRD and test plan templates and how kit-new seeds them.

Run from the repository root: python3 -m unittest discover -s tests
Each test uses a temporary HOME holding a fresh project folder.
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "lib", "ecctools.py")
KIT = os.path.join(ROOT, "kit")
REQ = re.compile(r"\bREQ-(?:[A-Z]+-)?\d+\b")
AT = re.compile(r"\bAT-(?:[A-Z]+-)?\d+\b")


def read(*parts):
    with open(os.path.join(*parts), encoding="utf-8") as fh:
        return fh.read()


class Templates(unittest.TestCase):
    def test_templates_exist_with_ids(self):
        spec = read(KIT, "docs", "SPEC-TEMPLATE.md")
        prd = read(KIT, "docs", "PRD-TEMPLATE.md")
        plan = read(KIT, "docs", "TEST-PLAN-TEMPLATE.md")
        self.assertTrue(re.search(r"(?m)^### REQ-\d+ ", spec))
        self.assertTrue(REQ.search(prd))
        self.assertTrue(AT.search(plan))

    def test_every_spec_requirement_is_in_the_test_plan(self):
        spec = set(REQ.findall(read(KIT, "docs", "SPEC-TEMPLATE.md")))
        plan_rows = [r for r in read(KIT, "docs", "TEST-PLAN-TEMPLATE.md").splitlines()
                     if r.startswith("| AT-")]
        mapped = {m for r in plan_rows for m in REQ.findall(r)}
        self.assertTrue(spec)
        self.assertLessEqual(spec, mapped)

    def test_prose_has_no_dashes_that_break_the_repo_rule(self):
        for name in ("SPEC", "PRD", "TEST-PLAN"):
            text = read(KIT, "docs", f"{name}-TEMPLATE.md")
            self.assertNotIn("—", text)
            self.assertNotIn("–", text)


class KitNewSeeds(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = os.path.realpath(self.tmp.name)
        self.repo = os.path.join(self.home, "proj")
        os.makedirs(self.repo)

    def kit_new(self, *extra):
        return subprocess.run(
            [sys.executable, "-B", LIB, "kit-new", self.repo, "--name", "Demo", "--slug", "demo", *extra],
            capture_output=True, text=True, env=dict(os.environ, HOME=self.home))

    def test_placeholder_paths_resolve_after_kit_new(self):
        r = self.kit_new()
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(self.repo, ".orchestration", "team.json")) as fh:
            docs = json.load(fh)["milestone"]["docs"]
        self.assertEqual(len(docs), 3)
        for d in docs:
            with self.subTest(d["path"]):
                self.assertTrue(os.path.isfile(os.path.join(self.repo, d["path"])))
        self.assertIn("# Demo specification", read(self.repo, "docs", "spec", "SPEC-v1.md"))
        self.assertTrue(os.path.isfile(os.path.join(self.repo, "docs", "SPEC-TEMPLATE.md")))

    def test_existing_spec_is_kept(self):
        path = os.path.join(self.repo, "docs", "spec", "SPEC-v1.md")
        os.makedirs(os.path.dirname(path))
        with open(path, "w") as fh:
            fh.write("mine\n")
        r = self.kit_new("--force")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(read(path), "mine\n")

    def test_path_outside_project_is_skipped(self):
        r = self.kit_new("--spec", "../outside/SPEC.md")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.home, "outside")))
        self.assertIn("outside the project", r.stdout)


if __name__ == "__main__":
    unittest.main()
