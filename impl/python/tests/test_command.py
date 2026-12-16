"""The command: python3 -m todo_md check <file>, its output and its exit codes."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from . import support

CLEAN = support.TODO_HEAD + "# lane\n- [ ] [2026-03-01] a line ~@bob @1793259681351\n"
WARN = support.TODO_HEAD + "# lane\n- [ ] [2026-03-01] a line\n"
BAD = support.TODO_HEAD + "# lane\n- [?] [2026-03-01] a line ~@bob @1793259681351\n"
BACKLOG = support.BACKLOG_HEAD + "# Web\n- [ ] [2026-03-01] a line ~@bob @1793259681351\n"


class Command(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.dir)

    def write(self, name, text, mode="w"):
        path = os.path.join(self.dir, name)
        with open(path, mode) as fh:
            fh.write(text)
        return path

    def run_check(self, *args):
        env = dict(os.environ, PYTHONPATH=support.PYTHON)
        p = subprocess.run([sys.executable, "-m", "todo_md", "check"] + list(args), capture_output=True, text=True, env=env, cwd=self.dir)
        return p.returncode, p.stdout, p.stderr

    def test_clean(self):
        self.assertEqual(self.run_check(self.write("todo.md", CLEAN))[:2], (0, ""))

    def test_warnings_print_and_pass(self):
        rc, out, _ = self.run_check(self.write("todo.md", WARN))
        self.assertEqual(rc, 0)
        self.assertIn(":5: warning id-missing:", out)

    def test_error_findings(self):
        rc, out, _ = self.run_check(self.write("todo.md", BAD))
        self.assertEqual(rc, 1)
        self.assertIn(":5: error state-unknown:", out)

    def test_not_readable(self):
        self.assertEqual(self.run_check(os.path.join(self.dir, "absent.md"))[0], 2)
        self.assertEqual(self.run_check(self.dir)[0], 2)
        self.assertEqual(self.run_check(self.write("todo.md", b"\xff\xfe bad", "wb"))[0], 2)
        self.assertEqual(self.run_check()[0], 2)
        self.assertEqual(self.run_check(self.write("todo.md", CLEAN), "--profile", "nope")[0], 2)

    def test_profile_by_name_and_flag(self):
        path = self.write("backlog.md", BACKLOG)
        self.assertEqual(self.run_check(path)[0], 0)
        rc, out, _ = self.run_check(path, "--profile", "todo")
        self.assertEqual(rc, 0)
        other = self.write("plan.md", BACKLOG)
        self.assertEqual(self.run_check(other, "--profile", "backlog")[0], 0)

    def test_known_section(self):
        path = self.write("backlog.md", support.BACKLOG_HEAD + "# API\n- [ ] [2026-03-01] x ~@bob @1793259681351\n")
        rc, out, _ = self.run_check(path)
        self.assertEqual(rc, 1)
        self.assertIn("section-undeclared", out)
        self.assertEqual(self.run_check(path, "--section", "API")[0], 0)

    def test_links_resolve_beside_the_file(self):
        body = support.BACKLOG_HEAD + "# Web\n- [ ] [2026-03-01] x ~@bob @1793259681351\n  - [260101-idea-demo](backlog/260101-idea-demo/idea.md)\n"
        path = self.write("backlog.md", body)
        rc, out, _ = self.run_check(path)
        self.assertEqual(rc, 1)
        self.assertIn("link-target-missing", out)
        os.makedirs(os.path.join(self.dir, "backlog", "260101-idea-demo"))
        self.write(os.path.join("backlog", "260101-idea-demo", "idea.md"), "x\n")
        self.assertEqual(self.run_check(path)[0], 0)


if __name__ == "__main__":
    unittest.main()
