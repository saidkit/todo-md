# Changelog

One entry per format version. A version changes only when a valid file of the previous version stops being valid
or changes meaning.

## 2

The first published version of the format.

- One profile of GitHub Flavored Markdown with task lists and a few org-mode inline extensions, for a backlog and
  for a todo list (see SPEC.md).
- Front matter carries `format: todo-md/2` on both profiles; a backlog may also declare `targets:`.
- The date stamp is `[YYYY-MM-DD]`, the priority cookie `[#A]` `[#B]` `[#C]`, the tag `#word`, the id `@` and 13
  digits, the mention `@name`.
- Under a todo line any plain note is allowed; `in <feature>`, `adr:` and `ref:` are the recognised kinds a board links.
- `[+]` is the in-progress state; it has meaning only from the profile.

Added within version 2 (a valid file stays valid and keeps its meaning):

- The author `~@name` (R13): one a line, right before the id, written by the tool that writes the line; `~@agent`
  when no person asked for the write. A missing author and `~@agent` are warnings; a malformed or second author is
  a finding.
- The note of a heading (R14): a block quote directly under a heading, in both profiles. Before this it was a stray
  line, so an older reader reports it.
- Three note kinds (R15): `after:`, `wait:` and `done:`. An older reader reads them as plain notes; a `done:` note may
  open with a stamp, which an older reader reports in a backlog. The limit of two sub-items (R9) does not count these
  notes; an older reader counts them. A `done:` note on an open entry is now a warning.
- Item ids (R16), turned on by `item-id: first-word` in the front matter.
- The grammar now agrees with the text of R11: an HTML comment may stand anywhere in a todo list.

Beside version 2, no rule changed:

- The first implementation, a Python reader under `impl/python/` (MIT).
