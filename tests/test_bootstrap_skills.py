"""bootstrap.sh --only skills against a temporary HOME: dangling links into this
repository's skills/ are removed, and everything else is left alone.

Run from the repository root: python3 -m unittest discover -s tests
"""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BOOTSTRAP = os.path.join(ROOT, "bootstrap.sh")
STALE = ("gone-skill", ".gone-hidden", "gone skill with spaces")


class BootstrapSkills(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.home = os.path.join(self.tmp.name, "home dir")
        self.elsewhere = os.path.join(self.tmp.name, "elsewhere")
        os.makedirs(self.elsewhere)
        self.targets = [os.path.join(self.home, d, "skills") for d in (".claude", ".agents")]
        pydir = os.path.dirname(sys.executable)
        self.env = {"HOME": self.home, "USER": "tester", "ECC_BOOTSTRAP_NO_HOOKS": "1",
                    "PATH": f"{pydir}:/usr/bin:/bin:/usr/sbin:/sbin"}

    def tearDown(self):
        self.tmp.cleanup()

    def bootstrap(self, *args, script=BOOTSTRAP):
        r = subprocess.run([script, "--only", "skills", *args], capture_output=True, text=True,
                           env=self.env, stdin=subprocess.DEVNULL)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        return r

    def populate(self):
        """Fill both skill folders; return the entries that must survive."""
        skills = os.path.join(ROOT, "skills")
        keep = {
            "dangling-elsewhere": os.path.join(self.elsewhere, "missing"),
            "resolving-elsewhere": self.elsewhere,
            "resolving-in-repo": os.path.join(skills, "README.md"),
            "similar-prefix": os.path.join(ROOT, "skills-old", "gone-skill"),
            "climbs-out": os.path.join(skills, "..", "gone-skill"),
            "relative-dangling": "skills/gone-skill",
        }
        for target in self.targets:
            os.makedirs(target)
            for name in STALE:
                os.symlink(os.path.join(skills, name), os.path.join(target, name))
            for name, dest in keep.items():
                os.symlink(dest, os.path.join(target, name))
            os.makedirs(os.path.join(target, "plain-folder"))
            with open(os.path.join(target, "plain-file"), "w") as fh:
                fh.write("mine\n")
        return sorted([*keep, "plain-folder", "plain-file"])

    def test_removes_only_dangling_links_into_the_repository(self):
        keep = self.populate()
        r = self.bootstrap()
        for target in self.targets:
            self.assertEqual(sorted(os.listdir(target)), keep)
            for name in STALE:
                lines = [ln for ln in r.stdout.splitlines()
                         if ln.startswith(f"   removed dangling link {target}/{name} ")]
                self.assertEqual(len(lines), 1, r.stdout)
        self.assertEqual(r.stdout.count("removed dangling link"), len(STALE) * len(self.targets))
        self.assertNotIn("removed dangling link", self.bootstrap().stdout)

    def test_dry_run_removes_nothing(self):
        self.populate()
        before = [sorted(os.listdir(t)) for t in self.targets]
        r = self.bootstrap("--dry-run")
        self.assertEqual([sorted(os.listdir(t)) for t in self.targets], before)
        for target in self.targets:
            for name in STALE:
                self.assertIn(f"   + rm -f {target}/{name}\n", r.stdout)
        self.assertEqual(r.stdout.count("+ rm "), len(STALE) * len(self.targets))
        self.assertNotIn("removed dangling link", r.stdout)

    def test_absent_and_empty_skill_folders(self):
        self.bootstrap("--dry-run")
        self.assertFalse(os.path.exists(self.home))
        for _ in range(2):
            r = self.bootstrap()
            self.assertNotIn("removed dangling link", r.stdout)
            self.assertEqual([os.listdir(t) for t in self.targets], [[], []])

    def test_present_skills_stay_linked_while_a_moved_one_goes(self):
        repo = os.path.join(self.tmp.name, "repo copy")
        for name in ("here", "moved"):
            os.makedirs(os.path.join(repo, "skills", name))
            with open(os.path.join(repo, "skills", name, "SKILL.md"), "w") as fh:
                fh.write("---\nname: x\n---\n")
        for name in ("bootstrap.sh", "stack.conf"):
            shutil.copy2(os.path.join(ROOT, name), repo)
        script = os.path.join(repo, "bootstrap.sh")
        self.bootstrap(script=script)
        for target in self.targets:
            self.assertEqual(sorted(os.listdir(target)), ["here", "moved"])
        shutil.rmtree(os.path.join(repo, "skills", "moved"))
        self.bootstrap(script=script)
        for target in self.targets:
            self.assertEqual(os.listdir(target), ["here"])
            self.assertEqual(os.readlink(os.path.join(target, "here")),
                             os.path.join(repo, "skills", "here"))


if __name__ == "__main__":
    unittest.main()
