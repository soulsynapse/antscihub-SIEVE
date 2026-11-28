"""The replace every file written whole or not at all ends with. Imports nothing of sieve_player."""
import os
import time

WAITS = (0.001, 0.005, 0.02, 0.05, 0.1)     # seconds before each further try; what they are set against is in docs/findings/2026-11-28-a-replace-refused-onto-a-file-just-written.md


def replace_retried(part, path):
    """`part` moved onto `path` as os.replace moves it, tried again after each of WAITS while the
    move is refused with PermissionError, which Windows raises while another process has `path`
    open; the refusal after the last wait is raised."""
    for wait in WAITS:
        try:
            return os.replace(part, path)
        except PermissionError:
            time.sleep(wait)
    os.replace(part, path)
