# A replace refused onto a file just written

2026-11-28, on v5-playground-one-store at the commit that files this, on the Windows 11 desktop,
in a folder under `%TEMP%`. Run as
`python -X utf8 docs/findings/experiments/2026-11-28-a-replace-refused-onto-a-file-just-written.py`.

`os.replace` of a `.part` onto a destination is refused now and then with `PermissionError`,
WinError 5, where the destination was written some milliseconds before, and never where it did not
exist or was written long before. It came to light as the first test of `tests/test_held.py`
failing once in four runs of the suite, at the replace in `held.File.write`.

## What was measured

1500 rounds, each round one replace onto each destination, so a burst falls on all four alike.
Two runs:

| the destination | refused, first run | second run |
|---|---|---|
| never existed | 0 | 0 |
| written before the first round | 0 | 0 |
| written in place just before | 14 | 7 |
| replaced onto just before | 1 | 3 |

Every refusal was `PermissionError`, WinError 5. Tried again with no wait, the longest took 3.7 ms
to clear in the first run and 2.2 ms in the second. `sieve_player.replacing.replace_retried` over
1500 replaces onto a file just replaced raised none in either run.

A reviewing session's probes the same day, not kept in the tree, add: at 68 refusals the `.part`
could be moved to another name and the destination opened for reading and for writing, so the
destination is what is held and by a handle that shares reading and writing and not deletion;
`held.File.write` in a loop was refused 23 times of 2305, always at the replace; the longest
refusal of 135 seen cleared in 5.1 ms; and the rate comes in bursts, one run of 1249 writes having
none.

## What is not known

Which process holds the file. Defender's real-time protection was off on this machine when this
was run; an endpoint sensor and the search indexer were running. Naming the one takes a handle
trace with rights this session did not have. Nor was a folder outside `%TEMP%` measured, nor the
tail past the refusals counted here: that `replace_retried`'s waits are enough is these figures
carried further than they reach.

## What stands on it

`replace_retried` is the replace of `held.File.write`, `document.save`, `recent`'s two files and
`tools/_csvfile.replace`. Left on a bare `os.replace`: `decoder`'s times file and `_cutfile`'s
sidecar, whose destinations are not written just before, and `dev/console`'s log, which has its
own way out.
