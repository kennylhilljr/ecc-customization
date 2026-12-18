"""lib/ecctools.py drift: read-only drift report.

Run from the repository root: python3 -m unittest discover -s tests
Everything uses a temporary home, fake CLIs on PATH and fake config files.
"""
import json
import os
import stat
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "lib", "ecctools.py")

STACK = """CLAUDE_CODE_PKG="@anthropic-ai/claude-code@2.1.331"
CODEX_PKG="@openai/codex@0.172.0"
GEMINI_PKG="@google/gemini-cli@0.71.1"
OPENCLAW_PKG="openclaw@2026.9.6"
ECC_PLUGIN="ecc@ecc"
ECC_VERSION="2.2.2"
GITHUB_DIR="$HOME/Documents/GitHub"
"""

SECRET = "sk-" + "A" * 30


def fake_cli(bindir, name, version, plugin_version=None):
    plugins = json.dumps([{"id": "ecc@ecc", "version": plugin_version}]) if plugin_version else "[]"
    body = (
        "#!/bin/sh\n"
        f'if [ "$1" = "--version" ]; then echo "{name} {version}"; exit 0; fi\n'
        f'if [ "$1" = "plugin" ] && [ "$2" = "list" ]; then echo \'{plugins}\'; exit 0; fi\n'
        "echo unexpected >&2; exit 9\n")
    path = os.path.join(bindir, name)
    with open(path, "w") as fh:
        fh.write(body)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)


def rendered(home):
    r = subprocess.run([sys.executable, LIB, "render-plist", "--home", home, "--node-bin", "/fake/node/bin",
                        "--python", "/fake/python/bin/python3"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


class Drift(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.tmp.name, "home")
        self.bin = os.path.join(self.tmp.name, "bin")
        self.launch = os.path.join(self.home, "Library", "LaunchAgents")
        for d in (self.home, self.bin, self.launch):
            os.makedirs(d)
        self.stack = os.path.join(self.tmp.name, "stack.conf")
        with open(self.stack, "w") as fh:
            fh.write(STACK)

    def tearDown(self):
        self.tmp.cleanup()

    def run_drift(self, *extra):
        env = {"PATH": self.bin + ":/usr/bin:/bin", "HOME": self.home}
        return subprocess.run(
            [sys.executable, LIB, "drift", "--stack", self.stack, "--home", self.home,
             "--launchd-dir", self.launch, *extra],
            capture_output=True, text=True, env=env)

    def all_clis(self, **versions):
        v = {"claude": "2.1.331", "codex": "0.172.0", "gemini": "0.71.1", "openclaw": "2026.9.6"}
        v.update(versions)
        fake_cli(self.bin, "claude", v["claude"], "2.2.2")
        fake_cli(self.bin, "codex", v["codex"], "2.2.2")
        fake_cli(self.bin, "gemini", v["gemini"])
        fake_cli(self.bin, "openclaw", v["openclaw"])

    def test_clean_machine_reports_no_warnings(self):
        self.all_clis()
        r = self.run_drift("--mcp-config", os.path.join(self.home, "none.json"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("warning:", r.stdout)
        self.assertIn("drift: 0 warning(s)", r.stdout)

    def test_version_mismatch_warns_and_exits_zero(self):
        self.all_clis(openclaw="2026.11.1")
        r = self.run_drift()
        self.assertEqual(r.returncode, 0)
        self.assertIn("warning: openclaw is 2026.11.1; stack.conf pins 2026.9.6", r.stdout)

    def test_missing_cli_warns_and_exits_zero(self):
        r = self.run_drift()
        self.assertEqual(r.returncode, 0)
        self.assertIn("warning: claude is not installed", r.stdout)

    def test_ecc_installs_that_differ_are_reported(self):
        self.all_clis()
        fake_cli(self.bin, "codex", "0.172.0", "2.1.0")
        r = self.run_drift()
        self.assertEqual(r.returncode, 0)
        self.assertIn("codex has ECC 2.1.0; stack.conf ECC_VERSION is 2.2.2", r.stdout)
        self.assertIn("the Claude Code and Codex ECC installs differ", r.stdout)

    def test_unpinned_mcp_launchers_in_json_and_toml(self):
        self.all_clis()
        js = os.path.join(self.home, ".claude.json")
        with open(js, "w") as fh:
            json.dump({"projects": {"/p": {"mcpServers": {
                "latest": {"command": "npx", "args": ["-y", "pkg-a@latest"],
                           "env": {"API_KEY": SECRET}},
                "bare": {"command": "npx", "args": ["-y", "@scope/pkg-b"]},
                "pinned": {"command": "npx", "args": ["-y", "@scope/pkg-c@1.2.3"]},
                "uv": {"command": "uvx", "args": ["tool==1.0.0"]},
                "local": {"command": "node", "args": ["server.js"]}}}}}, fh)
        tm = os.path.join(self.home, "config.toml")
        with open(tm, "w") as fh:
            fh.write('[mcp_servers.tomlbare]\ncommand = "npx"\nargs = ["-y", "pkg-d"]\n'
                     '[mcp_servers.tomlbare.env]\nTOKEN = "' + SECRET + '"\n'
                     '[mcp_servers.tomlok]\ncommand = "npx"\nargs = ["-y", "pkg-e@2.0.0"]\n')
        r = self.run_drift("--mcp-config", js, "--mcp-config", tm)
        self.assertEqual(r.returncode, 0)
        out = r.stdout
        self.assertIn("MCP server latest", out)
        self.assertIn("pkg-a uses @latest", out)
        self.assertIn("MCP server bare", out)
        self.assertIn("MCP server tomlbare", out)
        for fine in ("MCP server pinned", "MCP server uv", "MCP server local", "MCP server tomlok"):
            self.assertNotIn(fine, out)
        self.assertNotIn(SECRET, out + r.stderr)

    def test_plist_difference_is_named_without_changing_files(self):
        self.all_clis()
        label = "com.kennylhilljr.openclaw-gh-command"
        installed = os.path.join(self.launch, label + ".plist")
        text = rendered(self.home)
        text = text.replace("<integer>21600</integer>", "<integer>60</integer>", 1)
        with open(installed, "w") as fh:
            fh.write(text)
        before = os.stat(installed).st_mtime_ns
        r = self.run_drift("--mcp-config", os.path.join(self.home, "none.json"))
        self.assertEqual(r.returncode, 0)
        self.assertIn(f"warning: {label}.plist differs", r.stdout)
        self.assertIn("StartInterval", r.stdout)
        self.assertEqual(os.stat(installed).st_mtime_ns, before)

    def test_installed_plist_equal_to_template_is_ok(self):
        self.all_clis()
        label = "com.kennylhilljr.openclaw-gh-command"
        with open(os.path.join(self.launch, label + ".plist"), "w") as fh:
            fh.write(rendered(self.home))
        r = self.run_drift("--mcp-config", os.path.join(self.home, "none.json"))
        self.assertIn(f"ok: {label}.plist matches its template", r.stdout)

    def test_stack_conf_declares_ecc_version(self):
        with open(os.path.join(ROOT, "stack.conf")) as fh:
            self.assertRegex(fh.read(), r'(?m)^ECC_VERSION="\d+\.\d+\.\d+"$')


if __name__ == "__main__":
    unittest.main()
