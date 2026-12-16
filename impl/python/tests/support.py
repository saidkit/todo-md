"""Shared helpers of the tests: where the repo files are, and short ways to read a text."""
import os

import todo_md

HERE = os.path.dirname(os.path.abspath(__file__))
PYTHON = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(PYTHON))
SPEC = os.path.join(REPO, "SPEC.md")
EXAMPLES = os.path.join(REPO, "examples")
PACKAGE = os.path.join(PYTHON, "todo_md")

BACKLOG_HEAD = "---\nformat: todo-md/2\ntargets:\n  Web: external\n---\n"
TODO_HEAD = "---\nformat: todo-md/2\n---\n"


def codes(result, skip=()):
    return [f["code"] for f in result["findings"] if f["code"] not in skip]


def pairs(result):
    return [(f["line"], f["code"]) for f in result["findings"]]
