"""The command drain's launchd plist template and render-plist.

Run from the repository root: python3 -m unittest discover -s tests
This only renders text. It never installs, loads or runs launchctl.
"""
import os
import plistlib
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "lib", "ecctools.py")
TEMPLATE = os.path.join(ROOT, "machine", "launchd", "com.kennylhilljr.openclaw-gh-command.plist")


def render(*args):
    return subprocess.run([sys.executable, LIB, "render-plist", *args], capture_output=True, text=True)


class Template(unittest.TestCase):
    def setUp(self):
        with open(TEMPLATE, "rb") as fh:
            self.raw = fh.read().decode("utf-8")
        self.plist = plistlib.loads(self.raw.encode("utf-8"))

    def test_no_user_paths_or_node_patch_version_are_hardcoded(self):
        self.assertNotIn("/Users/", self.raw)
        self.assertIsNone(re.search(r"node/v\d+\.\d+\.\d+", self.raw))

    def test_queue_trigger_is_kept_and_interval_is_a_six_hour_backstop(self):
        self.assertEqual(len(self.plist["QueueDirectories"]), 1)
        self.assertEqual(self.plist["StartInterval"], 21600)
        self.assertGreaterEqual(self.plist["ThrottleInterval"], 60)


class Render(unittest.TestCase):
    def test_render_fills_every_token_and_parses(self):
        with tempfile.TemporaryDirectory() as home:
            r = render("--home", home, "--python", "/py/bin/python3", "--node-bin", "/n/bin")
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertNotRegex(r.stdout, r"__[A-Z_]+__")
            doc = plistlib.loads(r.stdout.encode("utf-8"))
            real_home = os.path.abspath(home)
            self.assertEqual(doc["ProgramArguments"][0], "/py/bin/python3")
            self.assertEqual(doc["ProgramArguments"][1], os.path.join(ROOT, "lib", "gh_command_drain.py"))
            self.assertEqual(doc["QueueDirectories"], [os.path.join(real_home, ".local/state/github-events/ops")])
            self.assertEqual(doc["EnvironmentVariables"]["HOME"], real_home)
            self.assertIn("/n/bin", doc["EnvironmentVariables"]["PATH"].split(":"))
            self.assertIn("/py/bin", doc["EnvironmentVariables"]["PATH"].split(":"))

    def test_render_escapes_xml_in_paths(self):
        with tempfile.TemporaryDirectory() as d:
            home = os.path.join(d, "a&b <c>")
            r = render("--home", home, "--python", "/py/python3", "--node-bin", "/n/bin")
            self.assertEqual(r.returncode, 0, r.stderr)
            doc = plistlib.loads(r.stdout.encode("utf-8"))
            self.assertEqual(doc["EnvironmentVariables"]["HOME"], os.path.abspath(home))

    def test_render_without_node_fails_clearly(self):
        env = {"PATH": "/usr/bin:/bin", "HOME": "/nonexistent"}
        r = subprocess.run([sys.executable, LIB, "render-plist", "--home", "/h", "--python", "/py/python3"],
                           capture_output=True, text=True, env=env)
        if os.path.exists("/usr/bin/node") or os.path.exists("/bin/node"):
            self.skipTest("node is in a system folder")
        self.assertEqual(r.returncode, 1)
        self.assertIn("--node-bin", r.stderr)

    def test_unknown_token_in_a_template_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "t.plist")
            with open(TEMPLATE) as fh:
                text = fh.read().replace("__HOME__/Library", "__MYSTERY__/Library", 1)
            with open(path, "w") as fh:
                fh.write(text)
            r = render("--template", path, "--home", d, "--python", "/py/python3", "--node-bin", "/n")
            self.assertEqual(r.returncode, 1)
            self.assertIn("__MYSTERY__", r.stderr)


if __name__ == "__main__":
    unittest.main()
