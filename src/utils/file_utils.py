"""
File utilities.

Safe file writing helpers. Writing to a temporary file first and then
replacing the original avoids corrupting the data if the program or the
computer stops in the middle of a save.
"""

import json
import os
import tempfile
from typing import Any


def atomic_write_json(path: str, data: Any) -> None:
    """
    Write data as JSON to path without leaving a half-written file.

    The data is written to a temporary file in the same folder, flushed to
    disk, and then moved over the original file in a single step.

    Args:
        path: Destination file path.
        data: JSON-serializable object.

    Raises:
        OSError / TypeError / ValueError: If writing fails. The original
        file is left untouched and the temporary file is removed.
    """
    folder = os.path.dirname(os.path.abspath(path))
    os.makedirs(folder, exist_ok=True)

    fd, tmp_path = tempfile.mkstemp(dir=folder, suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
    except BaseException:
        try:
            os.remove(tmp_path)
        except OSError:
            pass
        raise
