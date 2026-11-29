# CLAUDE.md


## Comments and docstrings
- Write no comment by default. When one is needed, one line stating a why the
  code cannot; prefer a clearer name to a comment.
- A docstring states the contract: what goes in, what comes out, and the
  constraints a caller cannot see from the signature. Prose, no section
  headings. It never narrates what the body does.
- A module docstring says what the module is and where its seams are, within
  the length tests/test_seams.py allows. It is not a changelog.
- A change to behaviour, a name or a contract updates or deletes every comment,
  docstring and cross-reference it invalidates, wherever they sit, not only in
  the lines touched. A comment contradicting the code is a correctness bug.
  Write comments about the code as it now is; the change itself is the commit
  message's to tell.
- Prose contradicting code you did not change is reported, never silently
  fixed or cut: which side is wrong is the author's call, and the comment may
  be a bug's only witness.
- Moving or refactoring code keeps its comments unless the change makes one
  obsolete.

## Tests
- `tests/` holds seams and invariants: what a later change elsewhere could break without anyone
  looking. A feature is not pinned to a test for having been built.
- That a behaviour was seen working once is shown by a one-off script under
  `docs/findings/experiments/`, not by a new test. A one-off is deterministic as a test is: it
  takes the worker's turns on its own thread and hands a view what it draws; it opens no player
  window and polls nothing until done.
- A spec's `Check:` is a one-off by the same rule and a test only for a seam or an invariant; a
  check already ticked as a test stands.
- Tests built of wall time carry the `simulation` marker and stay out of the default run;
  `pyproject.toml` holds the marker.
- A test asserts only what holds whichever thread runs first and however slow the machine is. A
  count or a position that a second thread or a timer can move is fixed by taking that thread out:
  the worker's turns are taken on the test's thread, a clock is handed in, a value a timer may have
  moved is read before the act and compared after. Waiting on another thread for an end state that
  must come is allowed; asserting what it passed through on the way is not.
- A test's name and docstring claim only what it checks: the rule taken out of the code turns that
  test red. A claim nothing checks is a defect in the test, settled by an assertion or by cutting
  the claim.
- A wait on another thread fails the test where what it waits for never comes; it does not fall
  through to the assertions after it.
- A test puts back what it changed of a module as it found it, never as a figure written in the test.
- A test that fails some runs is a defect in the test or a race in the code, and is settled as one
  or the other: never rerun until green, never widened by a row, never measured for how often.

## Specs
- A spec under `docs/spec/` lives for the length of its branch: the merge that lands it deletes it.
  By then what must stay true is in the code, a docstring or a seam test, what was left out is in
  `docs/spec/todo.md`, and why is in the commit messages.
- A spec Kendrick has said is kept says so in its first lines, and no merge deletes it.
- A spec still there whose branch has landed is a record of that branch and binds nothing: where it
  and the code disagree the code stands, and the disagreement is not a finding.

## Running
- Run Python and pytest through `.venv/Scripts/python.exe`; the anaconda `python` on PATH has no PySide6.
- Files are LF. A script that rewrites one must open it with `newline="\n"` (or write bytes); Python's
  default on Windows writes CRLF, and git then warns on every touch.
- A Python script fed to the Bash tool by heredoc has its `\n` escapes turned into real newlines;
  write or edit files with the Write and Edit tools instead.

## Wrapping up
- If it is clear you should commit and push, do so.
- Do not delete branches for me.