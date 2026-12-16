"""Every example of SPEC.md: a valid one reads with no finding, an invalid one with exactly the finding its label names."""
import unittest

import todo_md

from . import support

IGNORED = ("id-missing", "author-missing")  # an example shows its own rule; R12 and R13 have their own cases
RECORD = "backlog/260101-idea-demo/idea.md"


def spec_examples(path):
    """[(rule, profile, code or None, text)] of the `## R<n>` sections of the spec."""
    out, rule, label, fence = [], None, None, None
    with open(path, encoding="utf-8") as fh:
        lines = fh.read().split("\n")
    for ln in lines:
        if fence is not None:
            if ln.startswith("```"):
                out.append((rule, label[0], label[1], "\n".join(fence) + "\n"))
                fence, label = None, None
            else:
                fence.append(ln)
            continue
        if ln.startswith("## "):
            rule = ln[3:].split()[0] if ln[3:].startswith("R") else None
        elif rule is None:
            continue
        elif ln.startswith("```") and label is not None:
            fence = []
        elif ln.startswith(("Valid:", "Todo valid:")):
            label = ("todo" if ln.startswith("Todo") else "backlog", None)
        elif ln.startswith(("Invalid (", "Todo invalid (")):
            label = ("todo" if ln.startswith("Todo") else "backlog", ln[ln.index("(") + 1:ln.index(")")])
    return out


def read_example(profile, text):
    if not text.startswith("---"):
        text = (support.BACKLOG_HEAD if profile == "backlog" else support.TODO_HEAD) + text
    return todo_md.read(text, profile, exists=lambda target: target == RECORD)


class Conformance(unittest.TestCase):
    def setUp(self):
        self.examples = spec_examples(support.SPEC)

    def test_every_rule_has_a_valid_and_an_invalid_example(self):
        rules = sorted({r for r, _, _, _ in self.examples}, key=lambda r: int(r[1:]))
        self.assertGreaterEqual(len(rules), 16)
        for r in rules:
            kinds = {code is None for rr, _, code, _ in self.examples if rr == r}
            self.assertEqual(kinds, {True, False}, r)

    def test_valid_examples_read_clean(self):
        for rule, profile, code, text in self.examples:
            if code is None:
                with self.subTest(rule=rule, text=text):
                    self.assertEqual(support.codes(read_example(profile, text), IGNORED), [])

    def test_invalid_examples_give_their_one_finding(self):
        for rule, profile, code, text in self.examples:
            if code is not None:
                with self.subTest(rule=rule, code=code, text=text):
                    self.assertEqual(support.codes(read_example(profile, text), IGNORED), [code])

    def test_the_parser_of_examples_bites(self):
        got = spec_examples_from_text("## R1 x\nValid:\n```text\na\n```\nInvalid (c):\n```text\nb\n```\n## Other\nValid:\n```text\nz\n```\n")
        self.assertEqual(got, [("R1", "backlog", None, "a\n"), ("R1", "backlog", "c", "b\n")])


def spec_examples_from_text(text):
    import os
    import tempfile
    fd, path = tempfile.mkstemp(suffix=".md")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        return spec_examples(path)
    finally:
        os.remove(path)


if __name__ == "__main__":
    unittest.main()
