"""Read-only text streams over the file cache."""

import errno
import io
import os

from pyficache.main import getlines, unmap_file


class _Reader(io.StringIO):
    def writable(self):
        super().writable()  # Check that the stream is still open.
        return False

    def _readonly(self, *args, **kwargs):
        raise io.UnsupportedOperation("not writable")

    write = writelines = truncate = _readonly


def open(
    file,
    mode="r",
    buffering=-1,
    encoding=None,
    errors=None,
    newline=None,
    closefd=True,
    opener=None,
):
    """Open a read-only snapshot of the plain text in the file cache.

    As with getlines(), call checkcache() to refresh an existing entry.
    Refreshing or clearing the cache does not affect an open stream.
    """
    if isinstance(file, int) or mode not in ("r", "rt", "tr"):
        raise NotImplementedError("Only text reads from a path are supported")
    options = (encoding, errors, newline, opener)
    if buffering != -1 or not closefd or any(v is not None for v in options):
        raise NotImplementedError("Cached text requires default open options")

    name = os.fsdecode(file)
    path = unmap_file(name)
    # Python's linecache can add a newline to an unterminated final line.
    lines = getlines(path, {"output": "plain", "use_linecache_lines": False})
    if lines is None:
        if not os.path.exists(path):
            raise FileNotFoundError(errno.ENOENT, "No such file", name)
        raise OSError(f"Could not read {name!r} into the file cache")

    # Entries from linecache may have their line endings stripped. Restore
    # the separators between lines without inventing a final newline.
    text = "".join(
        line if i == len(lines) - 1 or line.endswith("\n") else line + "\n"
        for i, line in enumerate(lines)
    )
    stream = _Reader(text)
    stream.name = name
    stream.mode = mode
    return stream
