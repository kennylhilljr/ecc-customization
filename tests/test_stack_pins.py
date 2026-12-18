"""stack.conf pins and the ECC_VERSION check used by the bootstrap ecc step.

Run from the repository root: python3 -m unittest discover -s tests
Fake claude and codex commands stand in for the real ones; nothing is installed.
"""
import os
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOTSTRAP = os.path.join(ROOT, "bootstrap.sh")
LIB = os.path.join(ROOT, "lib", "ecctools.py")


def pins():
    out = {}
    with open(os.path.join(ROOT, "stack.conf")) as fh:
        for line in fh:
            m = re.match(r'^([A-Z_]+)="(.*)"$', line.strip())
            if m:
                out[m.group(1)] = m.group(2)
    return out


class StackPins(unittest.TestCase):
    def test_ecc_version_is_an_exact_version(self):
        self.assertRegex(pins()["ECC_VERSION"], r"^\d+\.\d+\.\d+$")

    def test_cli_pins_are_exact_versions(self):
        p = pins()
        for key in ("CLAUDE_CODE_PKG", "CODEX_PKG", "GEMINI_PKG", "OPENCLAW_PKG"):
            with self.subTest(key=key):
                self.assertRegex(p[key], r"@\d+\.\d+\.\d+$")

    def test_node_comment_names_the_pinned_ecc_version(self):
        with open(os.path.join(ROOT, "stack.conf")) as fh:
            text = fh.read()
        self.assertIn(f"ECC {pins()['ECC_VERSION']} was validated", text)


FAKE = """#!/bin/sh
# Fake claude or codex: lists one ECC plugin and does nothing else.
if [ "$1" = "plugin" ] && [ "$2" = "list" ]; then
  echo '[{"id": "ecc@ecc", "version": "%s"}]'; exit 0
fi
exit 9
"""


class PluginVersion(unittest.TestCase):
    """The bootstrap ecc step asks `ecctools.py plugin-version`. These tests do not run bootstrap.sh:
    its load_brew puts /opt/homebrew/bin first on PATH, so a fake claude or codex could not keep the
    real one from running."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)

    def fake_cli(self, name, version):
        path = os.path.join(self.tmp.name, name)
        with open(path, "w") as fh:
            fh.write(FAKE % version)
        os.chmod(path, 0o755)

    def run_lib(self, *args):
        env = {"PATH": f"{self.tmp.name}:/usr/bin:/bin", "HOME": self.tmp.name}
        return subprocess.run([sys.executable, LIB, "plugin-version", *args], capture_output=True,
                              text=True, env=env)

    def test_prints_the_installed_version(self):
        self.fake_cli("claude", "2.2.2")
        r = self.run_lib("claude", "ecc@ecc")
        self.assertEqual((r.returncode, r.stdout), (0, "2.2.2\n"))

    def test_missing_cli_exits_nonzero_without_output(self):
        r = self.run_lib("codex", "ecc@ecc")
        self.assertEqual((r.returncode, r.stdout), (1, ""))


class BootstrapSource(unittest.TestCase):
    def test_ecc_step_warns_when_the_installed_version_differs_from_the_pin(self):
        with open(BOOTSTRAP) as fh:
            text = fh.read()
        step = text[text.index("s_ecc() {"):text.index("s_skills() {")]
        self.assertIn("ecctools.py\" plugin-version", step)
        self.assertRegex(step, r'warn "\$h has ECC \$v; stack\.conf pins ECC_VERSION=\$ECC_VERSION')
        self.assertIn('[ "$v" != "$ECC_VERSION" ]', step)


if __name__ == "__main__":
    unittest.main()
