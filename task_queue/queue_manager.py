"""QueueManager — dedup guard uses normalized absolute paths.

The old dedup compared raw path strings, so ``C:\\x\\y.mp3`` and
``C:\\x\\sub\\..\\y.mp3`` (same file, different spelling) would both be
added. We now keep a ``set`` of ``normcase(normpath(abspath(p)))`` keys,
which collapses case differences on Windows and relative-path wiggles on
every OS. ``clear()`` resets both the list and the key set.
"""
from __future__ import annotations

import os

from engine.ffmpeg_engine import SUPPORTED_EXTENSIONS


class QueueManager:
    def __init__(self) -> None:
        self.files: list[dict] = []
        self._keys: set[str] = set()

    @staticmethod
    def _norm_key(file_path: str) -> str:
        return os.path.normcase(os.path.normpath(os.path.abspath(file_path)))

    def add(self, file_path: str) -> bool:
        name = os.path.basename(file_path)
        key = self._norm_key(file_path)
        if key in self._keys:
            return False
        try:
            size_mb = os.path.getsize(file_path) / (1024 * 1024)
            self.files.append({"src": file_path, "name": name, "size": f"{size_mb:.2f} MB"})
            self._keys.add(key)
            return True
        except Exception:
            return False

    def scan_directory(self, folder: str, recursive: bool = False) -> None:
        if recursive:
            for root_dir, _, fs in os.walk(folder):
                for f in fs:
                    if f.lower().endswith(SUPPORTED_EXTENSIONS) or f.lower().endswith('.zip'):
                        self.add(os.path.join(root_dir, f))
        else:
            for f in os.listdir(folder):
                if f.lower().endswith(SUPPORTED_EXTENSIONS) or f.lower().endswith('.zip'):
                    self.add(os.path.join(folder, f))

    def clear(self) -> None:
        self.files.clear()
        self._keys.clear()

    def get_all(self) -> list[dict]:
        return self.files
