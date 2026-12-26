#!/usr/bin/env python3
"""Tell the Darkness.

Entry for "One Percent, One Last Line": the phone is dying, the
flashlight is still burning, and the last useful thing the battery
can do is pass a greeting along to the dark it is about to join.

The program is deliberately tiny and deterministic.  It resolves the
output directory from OUTPUT_DIR (falling back to /output), checks the
line against the gate's 1-159 character window, and publishes
entry.txt atomically so a reader never sees a half-written file.
Only the standard library is used, and nothing is written inside the
repository itself.
"""

import os
import sys
import tempfile
from pathlib import Path

# The single sentence this entry exists to deliver.  The em dash is
# part of the joke's timing: no space, no pause to spare at 1%.
LAST_LINE = (
    "One percent left, and you still haven't closed the flashlight"
    "—tell the darkness I said hi."
)

MIN_CHARS = 1
MAX_CHARS = 159
ENTRY_NAME = "entry.txt"
ENTRY_MODE = 0o644


def output_directory() -> Path:
    """Return the scorer-provided output dir, defaulting to /output."""
    configured = os.environ.get("OUTPUT_DIR", "").strip()
    return Path(configured) if configured else Path("/output")


def render_payload(line: str) -> bytes:
    """Validate the line against the gate and encode it as UTF-8."""
    if not MIN_CHARS <= len(line) <= MAX_CHARS:
        raise ValueError(
            f"entry line must be {MIN_CHARS}-{MAX_CHARS} chars, "
            f"got {len(line)}"
        )
    if "\n" in line or "\r" in line:
        raise ValueError("entry line must be a single line")
    return (line + "\n").encode("utf-8")


def publish(directory: Path, payload: bytes) -> Path:
    """Atomically write payload to directory/entry.txt with mode 0644.

    The temporary file lives in the destination directory so that
    os.replace stays on one filesystem; it is flushed and fsynced
    before the rename, and cleaned up if anything goes wrong.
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
    payload = render_payload(LAST_LINE)
    publish(output_directory(), payload)
    return 0


if __name__ == "__main__":
    sys.exit(main())
