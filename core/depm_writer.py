from core.model.depm import DEPM
from core.json_store import JsonStore


class DEPMWriter:
    def __init__(self, path: str):
        self._store = JsonStore(path)

    def write(self, depm: DEPM) -> None:
        self._store.save(self._build_document(depm))

    def _build_document(self, depm: DEPM) -> dict:
        return {
            "version": "1.0",
            "model": depm.to_dict(),
        }
