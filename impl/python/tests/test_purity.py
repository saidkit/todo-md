"""The package: standard library only, no regular expressions, no file written by the reader."""
import ast
import os
import sys
import unittest

from . import support

STDLIB = set(getattr(sys, "stdlib_module_names", ())) or {"hashlib", "os", "sys", "json", "argparse"}


def modules():
    for name in sorted(os.listdir(support.PACKAGE)):
        if name.endswith(".py"):
            path = os.path.join(support.PACKAGE, name)
            with open(path, encoding="utf-8") as fh:
                yield name, ast.parse(fh.read(), path)


def imports(tree):
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                yield a.name.split(".")[0], 0
        elif isinstance(node, ast.ImportFrom):
            yield (node.module or "").split(".")[0], node.level


class Purity(unittest.TestCase):
    def test_package_has_modules(self):
        self.assertGreaterEqual(len(list(modules())), 3)

    def test_standard_library_only_and_no_re(self):
        for name, tree in modules():
            for mod, level in imports(tree):
                with self.subTest(module=name, imports=mod):
                    self.assertNotEqual(mod, "re")
                    self.assertTrue(level > 0 or mod in STDLIB, mod)

    def test_no_file_opened_for_writing(self):
        for name, tree in modules():
            for node in ast.walk(tree):
                if isinstance(node, ast.Call) and getattr(node.func, "id", "") == "open":
                    args = node.args[1:2] + [k.value for k in node.keywords if k.arg == "mode"]
                    for a in args:
                        with self.subTest(module=name):
                            self.assertFalse(isinstance(a, ast.Constant) and set(str(a.value)) & set("wax+"))

    def test_ascii_source(self):
        for name in os.listdir(support.PACKAGE):
            if name.endswith(".py"):
                with open(os.path.join(support.PACKAGE, name), "rb") as fh:
                    self.assertTrue(all(b < 128 for b in fh.read()), name)

    def test_the_checks_bite(self):
        tree = ast.parse("import re\nfrom . import blocks\nimport yaml\nopen(p, 'w')\n")
        self.assertEqual(sorted(imports(tree)), [("", 1), ("re", 0), ("yaml", 0)])


if __name__ == "__main__":
    unittest.main()
