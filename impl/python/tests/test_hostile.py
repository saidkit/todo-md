"""The block parser and the reader under hostile and near-miss input.

Each class of input carries its twin: a changed copy that must read differently, so a reader that ignores the input
fails. Groups: gfm (the block rules the format leans on), reader (the same rules seen as entries and findings), tokens
(near-miss stamps and cookies), nesting, stray lines, hostile input (nothing raises), deep nesting, spans."""
import unittest

import todo_md
from todo_md import blocks

HEAD = "---\nformat: todo-md/2\n---\n# S\n====\n\n## T\n"  # the body starts at line 8
LINE = "- [ ] [2026-03-0%d] %s\n"
ID = "@1793259684001"


def read(body, head=HEAD):
    return todo_md.read(head + body, "backlog", sections=("S",))


def entries(body):
    r = read(body)
    es = [(e["line"], e["state"], e["stamp"], e["priority"], bool(e["parent"]), [s["depth"] for s in e["sub_bullets"]])
          for e in r["entries"]]
    return es, [(f["line"], f["code"]) for f in r["findings"]]


def tree(text):
    return [(b.kind, getattr(b, "line", None)) for b in blocks.walk(blocks.parse(text.split("\n")))][1:]


def kinds(text):
    return [k for k, _ in tree(text)]


def paras(text):
    return [[n for n, _ in b.lines] for b in blocks.walk(blocks.parse(text.split("\n"))) if b.kind == "para"]


def strays(body):
    return [n for n, c in entries(body)[1] if c == "stray-line"]


def one(text):
    r = read("- [ ] " + text + "\n")
    es = r["entries"]
    return (es[0] if es else {}), [f["code"] for f in r["findings"] if f["code"] != "author-missing"]


class Gfm(unittest.TestCase):
    def test_lazy_line(self):
        self.assertEqual(paras("- a\nlazy\n- b"), [[1, 2], [3]])
        self.assertEqual(paras("- a\n\nlazy\n- b"), [[1], [3], [4]])

    def test_indent_by_content_column(self):
        self.assertEqual(kinds("- a\n  - b"), ["list", "item", "para", "list", "item", "para"])
        self.assertEqual(kinds("- a\n - b").count("list"), 1)
        self.assertEqual(kinds("- a\n    - b").count("list"), 2)
        self.assertEqual(kinds("\n    - b"), ["code"])

    def test_setext_and_rules(self):
        self.assertEqual(kinds("para\n---"), ["setext"])
        self.assertEqual(kinds("para\n==="), ["setext"])
        self.assertEqual(kinds("para\n- x"), ["para", "list", "item", "para"])
        k = kinds("- a\n---\n- b")
        self.assertEqual((k.count("thematic"), k.count("list")), (1, 2))
        self.assertEqual(kinds("- a\n- b"), ["list", "item", "para", "item", "para"])

    def test_fences(self):
        for cid, text in (("backtick", "```\n- [ ] x\n```"), ("tilde", "~~~\n- [ ] x\n~~~"), ("indented", "- a\n  ```\n  - [ ] x\n  ```")):
            with self.subTest(cid):
                k = kinds(text)
                self.assertIn("fence", k)
                self.assertEqual(k.count("item"), 1 if cid == "indented" else 0)
        self.assertEqual(kinds("``\n- [ ] x\n``").count("item"), 1)
        self.assertEqual(kinds("````\n```\n- x\n````").count("item"), 0)

    def test_comment_heading_ordered(self):
        self.assertEqual(kinds("<!--\n- x\n-->\n- y"), ["html", "list", "item", "para"])
        self.assertEqual((kinds("####### x"), kinds("###### x")), (["para"], ["heading"]))
        self.assertEqual(kinds("para\n2. x"), ["para"])
        self.assertEqual(kinds("para\n1. x")[1], "list")


class Reader(unittest.TestCase):
    def test_lazy_line(self):
        es, fs = entries(LINE % (1, "real") + "lazy words\n" + LINE % (2, "next"))
        self.assertEqual([e[0] for e in es], [8, 10])
        self.assertIn((9, "stray-line"), fs)
        es, _ = entries(LINE % (1, "real") + "words\n\n" + LINE % (2, "next"))
        self.assertEqual([e[0] for e in es], [8, 11])

    def test_fences(self):
        for fence in ("```", "~~~"):
            es, fs = entries(fence + "\n" + LINE % (1, "fenced") + fence + "\n" + LINE % (2, "real"))
            self.assertEqual([e[0] for e in es], [11])
            self.assertIn((8, "fence"), fs)
        es, fs = entries("~~~\n" + LINE % (1, "fenced"))
        self.assertEqual(es, [])
        self.assertIn((8, "fence-unclosed"), fs)

    def test_note_depths(self):
        self.assertEqual(entries(LINE % (1, "a") + "    - deep\n")[0][0][5], [0])
        self.assertEqual(entries(LINE % (1, "a") + "  - note\n")[0][0][5], [0])
        self.assertEqual(entries(LINE % (1, "a") + "  - note\n      - deeper\n")[0][0][5], [0, 1])
        es, fs = entries(LINE % (1, "a") + "      - deeper\n")
        self.assertEqual(es[0][5], [])
        self.assertIn((9, "stray-line"), fs)

    def test_indented_code_rule_comment_atx(self):
        es, fs = entries("\n    " + LINE[:-1] % (1, "code") + "\n")
        self.assertEqual(es, [])
        self.assertIn("stray-line", [c for _, c in fs])
        self.assertEqual([e[0] for e in entries(LINE % (1, "a") + "---\n" + LINE % (2, "b"))[0]], [8, 10])
        self.assertEqual([e[0] for e in entries("<!--\n" + LINE % (1, "commented") + "-->\n" + LINE % (2, "real"))[0]], [11])
        es, fs = entries("####### seven\n" + LINE % (1, "a"))
        self.assertEqual([e[0] for e in es], [9])
        self.assertIn((8, "stray-line"), fs)


class Tokens(unittest.TestCase):
    def test_near_miss_stamps_and_cookies(self):
        for cid, text, stamp, prio in (
                ("exact", "[2026-03-01] [#A] w", "260301", "A"),
                ("cookie-empty", "[2026-03-01] [#] w", "260301", ""),
                ("cookie-space", "[2026-03-01] [ #A] w", "260301", ""),
                ("cookie-trailing-space", "[2026-03-01] [#A ] w", "260301", ""),
                ("cookie-nonascii", "[2026-03-01] [#A\u00e9] w", "260301", ""),
                ("cookie-two-words", "[2026-03-01] [#A B] w", "260301", ""),
                ("stamp-short-month", "[2026-3-01] [#A] w", "", ""),
                ("stamp-former", "[@260301] w", "", ""),
                ("stamp-no-bracket", "2026-03-01 [#A] w", "", ""),
                ("stamp-letter", "[2026-03-0x] w", "", "")):
            with self.subTest(cid):
                es, _ = entries("- [ ] " + text + "\n")
                self.assertEqual((es[0][2], es[0][3]), (stamp, prio))

    def test_a_changed_cookie_is_a_changed_priority(self):
        self.assertNotEqual(entries("- [ ] [2026-03-01] [#A] w\n")[0][0][3], entries("- [ ] [2026-03-01] [#B] w\n")[0][0][3])

    def test_p_scale(self):
        self.assertIn((8, "priority-p-scale"), entries("- [ ] [2026-03-01] [P1] w\n")[1])
        es, fs = entries("- [ ] [2026-03-01] [#A] w\n")
        self.assertEqual(es[0][3], "A")
        self.assertNotIn("priority-p-scale", [c for _, c in fs])

    def test_stamp_in_note(self):
        self.assertIn((9, "stamp-in-sub-bullet"), entries("- [ ] [2026-03-01] w\n  - [2026-03-02] stamped note\n")[1])
        es, fs = entries("- [ ] [2026-03-01] w\n  - note without a stamp\n")
        self.assertEqual(es[0][5], [0])
        self.assertNotIn("stamp-in-sub-bullet", [c for _, c in fs])


class Nesting(unittest.TestCase):
    def test_box_under_entry(self):
        es, fs = entries(LINE % (1, "a") + "  " + LINE % (2, "nested"))
        self.assertIn((9, "nesting-depth"), fs)
        self.assertTrue(es[1][4])
        _, fs = entries(LINE % (1, "a") + "  " + LINE % (2, "nested") + "  " + LINE % (3, "sibling nested"))
        self.assertEqual([c for _, c in fs].count("nesting-depth"), 2)
        es, fs = entries(LINE % (1, "a") + LINE % (2, "b"))
        self.assertEqual(len(es), 2)
        self.assertFalse(es[1][4])
        self.assertNotIn("nesting-depth", [c for _, c in fs])

    def test_three_notes(self):
        self.assertIn((8, "sub-bullets-over-two"), entries(LINE % (1, "a") + "  - one\n  - two\n  - three\n")[1])
        es, fs = entries(LINE % (1, "a") + "  - one\n  - two\n")
        self.assertEqual(es[0][5], [0, 0])
        self.assertNotIn("sub-bullets-over-two", [c for _, c in fs])

    def test_tabs(self):
        es, fs = entries(LINE % (1, "a") + "\t- tabbed note\n")
        self.assertIn((9, "tab-indent"), fs)
        self.assertNotIn((9, "stray-line"), fs)
        self.assertEqual(es[0][5], [0])
        es, fs = entries(LINE % (1, "a") + "\t" + LINE[:-1] % (2, "tabbed box") + "\n")
        self.assertIn((9, "tab-indent"), fs)
        self.assertEqual([e[0] for e in es], [8, 9])
        self.assertFalse(es[1][4])

    def test_numbered_group(self):
        es, fs = entries("1. Group\n  - [ ] [2026-03-01] grouped\n")
        self.assertIn((8, "group-numbered"), fs)
        self.assertEqual([e[0] for e in es], [9])
        es, fs = entries("1. Group\n" + LINE % (1, "at column zero"))
        self.assertEqual([e[0] for e in es], [9])
        self.assertFalse(es[0][4])
        self.assertNotIn((9, "nesting-depth"), fs)
        self.assertNotIn((9, "entry-indent"), fs)

    def test_deep_nesting_is_bounded(self):
        cap = blocks.MAX_OPEN
        for depth in (900, 40):
            with self.subTest(depth):
                _, fs = entries("".join("  " * i + "- [ ] x\n" for i in range(depth)))
                self.assertEqual([n for n, c in fs if c == "stray-line"], [8 + cap])
        es, fs = entries("".join("  " * i + "- [ ] x\n" for i in range(cap)))
        self.assertEqual(len(es), cap)
        self.assertNotIn("stray-line", [c for _, c in fs])


class Stray(unittest.TestCase):
    def test_one_finding_per_paragraph(self):
        self.assertEqual(strays("three\nstray\nlines\n"), [8])
        self.assertEqual(strays("one\nstray\n\ntwo\nstray\n"), [8, 11])
        self.assertEqual(strays("one\nstray\ntwo\nstray\n"), [8])
        self.assertEqual(strays("three\n\nstray\nlines\n"), [8, 10])
        self.assertEqual(strays(LINE % (1, "real") + "lazy one\nlazy two\nlazy three\n"), [9])
        self.assertEqual(strays(LINE % (1, "real") + "lazy one\n\nlazy two\n"), [9, 11])


class Hostile(unittest.TestCase):
    CASES = (
        ("deep-nesting", "".join(" " * (2 * i) + "- x\n" for i in range(1500))),
        ("deep-quotes", "> " * 3000 + "x\n"),
        ("many-lines", LINE % (1, "x") * 5000),
        ("digit-run", "9" * 40000 + ". group\n"),
        ("bracket-run", "- [ ] " + "[" * 20000 + "\n"),
        ("hash-run", "#" * 30000 + " x\n"),
        ("nul", "- [ ] [2026-03-01] a\x00b\n\x00\n"),
        ("cr-only", "- [ ] [2026-03-01] a\r- [ ] [2026-03-02] b\r"),
        ("lone-fence", "```" * 3000 + "\n"),
        ("tabs", "\t" * 5000 + "- [ ] x\n"),
        ("unicode", "- [ ] [2026-03-01] \u202e\ufeff\U0001f600 x\n"),
        ("lone-surrogate", "- [ ] [2026-03-01] a \ud800 b\n"),
        ("empty", ""),
        ("no-newline", "- [ ] [2026-03-01] last"))

    def test_nothing_raises(self):
        for cid, body in self.CASES:
            for profile in ("backlog", "todo"):
                with self.subTest(cid=cid, profile=profile):
                    r = todo_md.read(HEAD + body, profile, sections=("S",))
                    self.assertIsInstance(r["entries"], list)

    def test_control(self):
        self.assertEqual([e["line"] for e in read("- [ ] [2026-03-01] last")["entries"]], [8])
        self.assertIn("frontmatter-unclosed", [f["code"] for f in read("", head="---\nformat: todo-md/2\n")["findings"]])

    def test_not_a_string(self):
        self.assertEqual(todo_md.read(["- [ ] [2026-03-01] a"], "todo")["entries"][0]["line"], 1)


class Spans(unittest.TestCase):
    def test_stamp_mid_text(self):
        e, fs = one("meet on [2026-05-01] with bob " + ID)
        self.assertEqual((e["stamp"], e["text"]), ("", "meet on [2026-05-01] with bob"))
        self.assertIn("stamp-missing", fs)

    def test_priority_in_code_span_and_mid_text(self):
        e, _ = one("[2026-01-01] see `[#A]` syntax and [#b] " + ID)
        self.assertEqual((e["priority"], e["text"]), ("", "see `[#A]` syntax and [#b]"))
        e, _ = one("[2026-01-01] text [#A] later " + ID)
        self.assertEqual((e["priority"], e["text"]), ("", "text [#A] later"))

    def test_id_and_tag_in_code_span(self):
        e, fs = one("[2026-01-01] run `git log @123 x` now " + ID)
        self.assertNotIn("id-malformed", fs)
        self.assertEqual(e["id"], ID)
        e, _ = one("[2026-01-01] see `x #notatag y` here " + ID)
        self.assertEqual((e["tags"], e["text"]), ([], "see `x #notatag y` here"))

    def test_stage_word(self):
        e, fs = one("[2026-01-01] [#A] see `x [Done] y` here " + ID)
        self.assertEqual(e["stamp"], "260101")
        self.assertNotIn("stage-former", fs)
        self.assertIn("stage-former", one("[2026-01-01] [#A] see [Done] here " + ID)[1])

    def test_exact_forms(self):
        e, fs = one("[2026-01-01] [#A] a #real tag and `b` " + ID)
        self.assertEqual((e["stamp"], e["priority"], e["tags"]), ("260101", "A", ["real"]))
        self.assertEqual(fs, [])
        e, fs = one("[#A] [2026-01-01] x " + ID)
        self.assertIn("token-before-stamp", fs)
        self.assertEqual(e["stamp"], "260101")
        e, fs = one("[2026-\u0660\u0661-01] x " + ID)
        self.assertEqual(e["stamp"], "")
        self.assertIn("stamp-missing", fs)

    def test_id_needs_ascii_digits(self):
        self.assertTrue(todo_md.is_id(ID))
        self.assertFalse(todo_md.is_id("@12"))
        self.assertFalse(todo_md.is_id("@\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669\u0660\u0661\u0662\u0663"))
        self.assertEqual(todo_md.trailing_id("x " + ID), ID)
        self.assertEqual(todo_md.trailing_id("x @12"), "")


if __name__ == "__main__":
    unittest.main()
