"""The parts of a line a writer uses: each part found and put back gives the same line, byte for byte."""
import unittest

import todo_md

LINES = (
    "- [ ] [2026-03-01] [#A] ask @alice about it #ui ~@bob @1793259681351",
    "- [X] [2026-03-01] done ~@bob @1793259681351",
    "- [+] plain text, no stamp",
    "  - [ ] [2026-03-02] a child box ~@agent @1793259681352",
    "- [ ]  [2026-03-01]  two spaces   inside `a  code span` ~@bob @1793259681351",
    "- [ ] [#B] [2026-03-01] the cookie first",
    "- [ ] [2026-03-01] \u00fcnicode text \u2014 kept ~@bob @1793259681351\r",
)


class Parts(unittest.TestCase):
    def test_box(self):
        for ln in LINES:
            with self.subTest(ln):
                body = ln.rstrip("\r")
                indent, state, text, at_state, at_text = todo_md.box_of(body)
                self.assertEqual(body[:at_state] + state + body[at_state + 1:at_text] + text, body)
                self.assertEqual(text, body[at_text:])
        self.assertIsNone(todo_md.box_of("- not a box"))
        self.assertIsNone(todo_md.box_of("- [ x"))

    def test_words_and_lead(self):
        for ln in LINES:
            text = todo_md.box_of(ln.rstrip("\r"))[2]
            with self.subTest(ln):
                spans = todo_md.word_spans(text)
                rebuilt, pos = [], 0
                for a, b in spans:
                    rebuilt.append(text[pos:a] + text[a:b])
                    pos = b
                self.assertEqual("".join(rebuilt) + text[pos:], text)
                for kind, a, b in todo_md.lead_spans(text):
                    self.assertIn((a, b), spans)

    def test_tail(self):
        text = todo_md.box_of(LINES[0])[2]
        self.assertEqual(todo_md.trailing_id(text), "@1793259681351")
        self.assertEqual(todo_md.trailing_author(text), "~@bob")
        core = todo_md.without_tail(text)
        self.assertEqual(core + " ~@bob @1793259681351", text)
        self.assertEqual(todo_md.trailing_author("x ~@bob"), "~@bob")
        self.assertEqual(todo_md.trailing_author("x ~@9bob @1793259681351"), "")

    def test_priority_put_back(self):
        for ln in LINES[:5] + LINES[6:]:
            with self.subTest(ln):
                text = todo_md.box_of(ln.rstrip("\r"))[2]
                tok = todo_md.find_token(text)
                letter = tok[2] if tok else ""
                self.assertEqual(todo_md.with_priority(ln, letter), ln)
                if letter and "  " not in ln:
                    self.assertEqual(todo_md.with_priority(todo_md.with_priority(ln, ""), letter), ln)
        self.assertEqual(todo_md.with_priority("- [ ] [2026-03-01] x", "C"), "- [ ] [2026-03-01] [#C] x")
        self.assertEqual(todo_md.with_priority("- [ ] x", "A"), "- [ ] [#A] x")
        self.assertIsNone(todo_md.with_priority("plain", "A"))

    def test_note(self):
        for ln in ("  - a note", "    - after: PROJ-01; why", "\t- tabbed"):
            with self.subTest(ln):
                indent, text = todo_md.sub_split(ln)
                self.assertEqual(indent + "- " + text, ln)
        self.assertIsNone(todo_md.sub_split("- top"))

    def test_note_kinds(self):
        self.assertEqual(todo_md.note_kind("after: PROJ-01"), "after")
        self.assertEqual(todo_md.note_kind("after the review"), "note")
        self.assertEqual(todo_md.note_kind("ref: a/b.md"), "ref")
        self.assertEqual(todo_md.serves_id("in PROJ-01, the footer"), "PROJ-01")
        self.assertEqual(todo_md.plain_count(["one", "after: X-1", "wait: y", "done: z"]), 1)
        self.assertEqual(todo_md.undated("done: [2026-03-02] merged"), "done: merged")


if __name__ == "__main__":
    unittest.main()
