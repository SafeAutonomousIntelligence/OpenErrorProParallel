import json
import os
import tempfile
from pathlib import Path
from typing import Any


class JsonStore:
    def __init__(self, path: str | Path, indent: int = 4):
        self._path = Path(path)
        self._indent = indent

    def save(self, data: Any) -> None:
        self._path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=self._path.parent,
                                         delete=False, suffix=".tmp",
                                         encoding="utf-8") as tmp:
            json.dump(data, tmp, indent=self._indent, ensure_ascii=False)
            tmp_path = tmp.name
        os.replace(tmp_path, self._path)