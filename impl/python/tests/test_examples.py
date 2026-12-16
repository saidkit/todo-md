"""The files under examples/ read with no finding at all."""
import os
import unittest

import todo_md

from . import support


class Examples(unittest.TestCase):
    def test_examples_read_clean(self):
        names = sorted(n for n in os.listdir(support.EXAMPLES) if n.endswith(".md"))
        self.assertGreaterEqual(len(names), 2)
        for name in names:
            with open(os.path.join(support.EXAMPLES, name), encoding="utf-8") as fh:
                text = fh.read()
            profile = "backlog" if "backlog" in name else "todo"
            with self.subTest(name=name):
                result = todo_md.read(text, profile, exists=lambda t: True)
                self.assertEqual(result["findings"], [])
                self.assertTrue(result["entries"])

    def test_a_changed_example_is_not_clean(self):
        with open(os.path.join(support.EXAMPLES, "todo.md"), encoding="utf-8") as fh:
            text = fh.read()
        self.assertNotEqual(todo_md.read(text.replace("- [", "- [?", 1), "todo")["findings"], [])


if __name__ == "__main__":
    unittest.main()
