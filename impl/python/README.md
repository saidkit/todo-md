# todo_md, a Python reader of todo-md

Reads todo-md/2 files (see `SPEC.md` at the root of this repo). Python 3.9 or later, standard library only, no
regular expressions. It reads and never writes a file. Licence: MIT (`impl/LICENSE`).

## Use it

Copy the folder `todo_md/` into your tool whole, and note beside it the commit of this repo it came from. Do not
edit the copy: make a change here first, then copy again.

```python
import todo_md

result = todo_md.read(text, "todo")            # or "backlog"
for f in result["findings"]:
    print(f["line"], f["severity"], f["code"], f["message"])
for e in result["entries"]:
    print(e["line"], e["state"], e["stamp"], e["priority"], e["text"], e["author"], e["id"])
```

`read(text, profile, sections=(), exists=None)`:

- `text`: the file's text, or its lines.
- `profile`: `backlog` or `todo`; the file itself does not say which.
- `sections`: section names a backlog may use beside the ones under `targets:`.
- `exists(target)`: whether a relative link target exists, for R10. Left out, no link is reported missing.

It returns a dict: `profile`, `format`, `format_line`, `targets`, `item_ids`, `sections` (with their notes),
`entries` (with their notes, links, ids, authors, line numbers and raw lines) and `findings` (line, code, message,
severity `error` or `warn`). It never raises on text.

The other public names are the parts of a line (`box_of`, `find_stamp`, `find_token`, `trailing_author`,
`trailing_id`, `sub_split`, `note_kind`, `with_priority` and the rest). A writer uses them to change one part of a
line and keep every other byte.

## The command

```
python3 -m todo_md check <file> [--profile backlog|todo] [--section NAME]...
```

Prints each finding as `<file>:<line>: <error|warning> <code>: <message>`. Without `--profile`, a file whose name
holds `backlog` is a backlog and any other a todo list. Link targets resolve beside the file. Exit 0 when no finding
is an error, 1 when one is, 2 when the file is not readable as UTF-8 text.

## Tests

```
cd impl/python && python3 -m unittest
```

They read every example of `SPEC.md` and the files in `examples/`, and add hostile and near-miss input, the parts
of a line, the command and the package's own limits.
