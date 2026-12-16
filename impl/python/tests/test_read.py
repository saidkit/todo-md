"""What one read returns: front matter, sections with their notes, entries with their parts, findings."""
import unittest

import todo_md

from . import support

BACKLOG = support.BACKLOG_HEAD + """# Web
=====
> what this section is for
## Board
- [ ] [2026-03-01] [#A] show the stage #ui ~@alice @1793259681351
  - [260101-idea-demo](backlog/260101-idea-demo/idea.md)
  - [PROJ-01](features/PROJ-01.md)
- [X] [2026-03-02] done one ~@bob @1793259681352
"""
TODO = "---\nformat: todo-md/2\nitem-id: first-word\n---\n" + """# lane
## Now
> paused
- [ ] [2026-03-01] PROJ-01 the footer ~@bob @1793259681351
  - after: PROJ-02
  - in PROJ-09, the grid
  - [+] [2026-03-02] PROJ-02 a child ~@bob @1793259681352
"""


class ReadBacklog(unittest.TestCase):
    def setUp(self):
        self.r = todo_md.read(BACKLOG, "backlog", exists=lambda t: True)

    def test_front(self):
        self.assertEqual(self.r["profile"], "backlog")
        self.assertEqual(self.r["format"], "todo-md/2")
        self.assertEqual(self.r["targets"], {"Web": "external"})
        self.assertEqual(self.r["findings"], [])

    def test_sections_and_notes(self):
        sec = self.r["sections"][0]
        self.assertEqual((sec["title"], sec["kind"], sec["line"]), ("Web", "target", 6))
        self.assertEqual(sec["note"]["lines"], ["> what this section is for"])
        self.assertEqual(sec["topics"][0]["title"], "Board")
        self.assertEqual(len(sec["topics"][0]["entries"]), 2)

    def test_entry(self):
        e = self.r["entries"][0]
        self.assertEqual((e["line"], e["state"], e["stamp"], e["date"], e["priority"]), (10, "open", "260301", "2026-03-01", "A"))
        self.assertEqual((e["text"], e["tags"], e["author"], e["id"]), ("show the stage", ["ui"], "alice", "@1793259681351"))
        self.assertEqual(e["raw"], "- [ ] [2026-03-01] [#A] show the stage #ui ~@alice @1793259681351")
        self.assertTrue(e["key"].startswith("backlog:"))
        self.assertEqual((e["record"], e["feature"]), ("260101-idea-demo", "PROJ-01"))
        self.assertEqual([lk["kind"] for lk in e["links"]], ["record", "feature"])
        self.assertEqual(self.r["entries"][1]["state"], "done")

    def test_known_sections_and_links(self):
        r = todo_md.read(BACKLOG.replace("# Web", "# API"), "backlog")
        self.assertIn("section-undeclared", support.codes(r))
        r = todo_md.read(BACKLOG.replace("# Web", "# API"), "backlog", sections=["API"])
        self.assertEqual(r["sections"][0]["kind"], "known")
        self.assertNotIn("section-undeclared", support.codes(r))
        self.assertNotIn("link-target-missing", support.codes(r))
        self.assertEqual([lk["resolves"] for lk in r["entries"][0]["links"]], [None, None])
        r = todo_md.read(BACKLOG, "backlog", exists=lambda t: False)
        self.assertEqual(support.codes(r).count("link-target-missing"), 2)


class ReadTodo(unittest.TestCase):
    def setUp(self):
        self.r = todo_md.read(TODO, "todo")

    def test_clean(self):
        self.assertEqual(self.r["findings"], [])
        self.assertEqual(self.r["profile"], "todo")

    def test_sections_and_notes(self):
        sec = self.r["sections"][0]
        self.assertEqual(sec["title"], "lane")
        sub = sec["subsections"][0]
        self.assertEqual((sub["title"], sub["note"]["lines"]), ("Now", ["> paused"]))

    def test_entries(self):
        top, child = self.r["entries"]
        self.assertEqual((top["item_id"], child["item_id"]), ("PROJ-01", "PROJ-02"))
        self.assertEqual(child["parent"], top["key"])
        self.assertTrue(top["key"].startswith("todo:"))
        self.assertEqual([n["kind"] for n in top["sub_bullets"]], ["after", "in"])
        self.assertEqual(child["state"], "wip")

    def test_after_unknown_without_the_target(self):
        r = todo_md.read(TODO.replace("PROJ-02 a child", "a child"), "todo")
        self.assertIn("after-unknown", support.codes(r))

    def test_profile_must_be_known(self):
        with self.assertRaises(ValueError):
            todo_md.read(TODO, "roadmap")


class NoHouseRules(unittest.TestCase):
    """A file that is valid by SPEC.md reads clean: no rule of one tool's own is in the package."""

    def test_free_front_matter_keys(self):
        r = todo_md.read(support.TODO_HEAD.replace("---\n", "---\nowner: me\n", 1) + "# lane\n- [ ] [2026-03-01] x ~@b @1793259681351\n", "todo")
        self.assertEqual(r["findings"], [])

    def test_no_separator_rule(self):
        r = todo_md.read(support.BACKLOG_HEAD + "# Web\n- [ ] [2026-03-01] a \u00b7 b ~@b @1793259681351\n", "backlog")
        self.assertEqual(r["findings"], [])

    def test_lowercase_done_message_names_no_tool(self):
        r = todo_md.read(support.TODO_HEAD + "# lane\n- [x] [2026-03-01] x ~@b @1793259681351\n", "todo")
        self.assertEqual(support.codes(r), ["state-lowercase"])
        self.assertNotIn("/", r["findings"][0]["message"].split("`[X]`")[-1])


if __name__ == "__main__":
    unittest.main()
