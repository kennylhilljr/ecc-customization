"""lib/ecctools.py spec-lint: requirement to test traceability.

Run from the repository root: python3 -m unittest discover -s tests
Everything uses temporary project folders with small fake documents.
"""
import os
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "lib", "ecctools.py")

SPEC = """# Spec

### REQ-001 First
Status: planned
When x, the system shall y.

### REQ-002 Second
If z, the system shall w.
"""
PLAN = """## 2. Tasks

| # | Task | Criteria | Depends on |
| --- | --- | --- | --- |
| M0-01 | One | REQ-001 | none |
| M0-02 | Two | REQ-002 | M0-01 |
"""
TEST_PLAN = """| Id | Requirement | Action |
| --- | --- | --- |
| AT-001 | REQ-001 | do it |
| AT-002 | REQ-002 | do it too |
"""
TESTS = '''import unittest


class T(unittest.TestCase):
    def test_a(self):
        """AT-001: first behavior."""

    def test_b(self):
        """AT-002: second behavior."""
'''


class SpecLint(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.d = self.tmp.name
        os.makedirs(os.path.join(self.d, "tests"))
        self.write("spec.md", SPEC)
        self.write("plan.md", PLAN)
        self.write("test-plan.md", TEST_PLAN)
        self.write("tests/test_x.py", TESTS)

    def write(self, rel, text):
        with open(os.path.join(self.d, rel), "w") as fh:
            fh.write(text)

    def lint(self):
        p = lambda r: os.path.join(self.d, r)  # noqa: E731
        return subprocess.run(
            [sys.executable, "-B", LIB, "spec-lint", "--spec", p("spec.md"), "--plan", p("plan.md"),
             "--test-plan", p("test-plan.md"), "--tests", p("tests")],
            capture_output=True, text=True)

    def test_consistent_documents_pass(self):
        r = self.lint()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("0 finding(s)", r.stdout)

    def test_requirement_without_plan_row_fails(self):
        self.write("plan.md", PLAN.replace("| M0-02 | Two | REQ-002 | M0-01 |\n", ""))
        r = self.lint()
        self.assertEqual(r.returncode, 1)
        self.assertIn("REQ-002 is in no plan Criteria cell", r.stdout)
        self.assertIn("spec.md:7:", r.stdout)

    def test_plan_row_citing_unknown_requirement_is_an_orphan(self):
        self.write("plan.md", PLAN + "| M0-03 | Three | REQ-009 | M0-02 |\n")
        r = self.lint()
        self.assertEqual(r.returncode, 1)
        self.assertIn("REQ-009 in a plan Criteria cell is not defined in the spec", r.stdout)

    def test_acceptance_test_without_docstring_fails(self):
        self.write("tests/test_x.py", TESTS.replace('"""AT-002: second behavior."""', "pass"))
        r = self.lint()
        self.assertEqual(r.returncode, 1)
        self.assertIn("AT-002 appears in no test docstring", r.stdout)

    def test_docstring_id_missing_from_test_plan_is_an_orphan(self):
        self.write("tests/test_x.py", TESTS + '\n    def test_c(self):\n        """AT-777: stray."""\n')
        r = self.lint()
        self.assertEqual(r.returncode, 1)
        self.assertIn("AT-777 in a test docstring is not in the test plan", r.stdout)

    def test_id_only_in_a_comment_does_not_count(self):
        self.write("tests/test_x.py", TESTS.replace('"""AT-002: second behavior."""', "# AT-002\n        pass"))
        r = self.lint()
        self.assertEqual(r.returncode, 1)

    def test_missing_file_is_an_error_not_a_pass(self):
        os.remove(os.path.join(self.d, "spec.md"))
        r = self.lint()
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("cannot read", r.stderr + r.stdout)

    def test_kit_templates_are_consistent(self):
        kit = os.path.join(ROOT, "kit", "docs")
        plan = os.path.join(self.d, "plan2.md")
        with open(plan, "w") as fh:
            fh.write("| # | Criteria |\n| --- | --- |\n| M0-01 | REQ-001, REQ-002 |\n")
        r = subprocess.run(
            [sys.executable, "-B", LIB, "spec-lint", "--spec", os.path.join(kit, "SPEC-TEMPLATE.md"),
             "--plan", plan, "--test-plan", os.path.join(kit, "TEST-PLAN-TEMPLATE.md"),
             "--tests", os.path.join(self.d, "tests")], capture_output=True, text=True)
        # The templates define AT-001 and AT-002; the fake tests carry both.
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
