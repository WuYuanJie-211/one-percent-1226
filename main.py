#!/usr/bin/env python3
"""One Percent, One Last Line.

The phone is at one percent, the flashlight is still burning, and
the last useful thing the battery can do is pass a greeting along
to the darkness it is about to join.

This entry is deliberately tiny and deterministic: it resolves the
output directory from OUTPUT_DIR (falling back to /output), checks
the line against the gate's 1-159 character window, and publishes
entry.txt atomically so a reader never sees a half-written file.
Only the standard library is used, and nothing is ever written
inside the repository itself.
"""

import os
import sys
import tempfile
from pathlib import Path

# The single sentence this entry exists to deliver.  The em dash
# carries the timing of the joke: no space, no pause to spare at
# one percent, the greeting lands before the screen goes black.
ENTRY_LINE = (
    "One percent left, and you still haven't closed the flashlight"
    "—tell the darkness I said hi."
)

MIN_CHARS = 1
MAX_CHARS = 159
ENTRY_NAME = "entry.txt"
ENTRY_MODE = 0o644


def resolve_output_dir() -> Path:
    """Return the scorer-provided output dir, defaulting to /output."""
    configured = os.environ.get("OUTPUT_DIR", "").strip()
    return Path(configured) if configured else Path("/output")


def render_entry(line: str) -> bytes:
    """Validate the line against the gate and encode it as UTF-8.

    The gate accepts 1-159 characters of UTF-8 in entry.txt with a
    trailing newline; anything else is a bug in this file, so fail
    loudly before a single byte reaches the output directory.
    """
    if not MIN_CHARS <= len(line) <= MAX_CHARS:
        raise ValueError(
            f"entry line must be {MIN_CHARS}-{MAX_CHARS} chars, "
            f"got {len(line)}"
        )
    if "\n" in line or "\r" in line:
        raise ValueError("entry line must be a single line")
    if line != line.strip():
        raise ValueError("entry line must not have surrounding space")
    return (line + "\n").encode("utf-8")


def write_entry(directory: Path, payload: bytes) -> Path:
    """Atomically write payload to directory/entry.txt, mode 0644.

    The temporary file lives in the destination directory so that
    os.replace stays on one filesystem; it is flushed and fsynced
    before the rename, chmodded before it becomes visible, and
    cleaned up if anything goes wrong along the way.
    """
    directory.mkdir(parents=True, exist_ok=True)
    destination = directory / ENTRY_NAME

    fd, tmp_name = tempfile.mkstemp(
        dir=str(directory), prefix=".entry-", suffix=".tmp"
    )
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(tmp_path, ENTRY_MODE)
        os.replace(tmp_path, destination)
    except BaseException:
        # Never leave a stray temp file behind on failure.
        try:
            tmp_path.unlink()
        except FileNotFoundError:
            pass
        raise

    # Re-assert the mode on the final path in case umask or a
    # pre-existing file influenced the result.
    os.chmod(destination, ENTRY_MODE)
    return destination

def main() -> int:
    """Render the last line and publish it to the output directory."""
    payload = render_entry(ENTRY_LINE)
    write_entry(resolve_output_dir(), payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())

