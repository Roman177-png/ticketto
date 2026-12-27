from pathlib import Path
from typing import Protocol

from django.conf import settings


class FileNotStoredError(Exception):
    pass


class FileStorage(Protocol):
    def save(self, *, path: str, content: bytes) -> None: ...
    def read(self, *, path: str) -> bytes: ...
    def exists(self, *, path: str) -> bool: ...


class LocalFileStorage:
    """Saves under MEDIA_ROOT. Fine for a single-instance deployment; a real
    multi-instance one would swap this for an S3-backed adapter behind the same
    Protocol — nothing above this layer would need to change."""

    def _full_path(self, path: str) -> Path:
        return Path(settings.MEDIA_ROOT) / path

    def save(self, *, path: str, content: bytes) -> None:
        full_path = self._full_path(path)
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(content)

    def read(self, *, path: str) -> bytes:
        full_path = self._full_path(path)
        if not full_path.exists():
            raise FileNotStoredError(path)
        return full_path.read_bytes()

    def exists(self, *, path: str) -> bool:
        return self._full_path(path).exists()


class FakeFileStorage:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    def save(self, *, path: str, content: bytes) -> None:
        self.files[path] = content

    def read(self, *, path: str) -> bytes:
        if path not in self.files:
            raise FileNotStoredError(path)
        return self.files[path]

    def exists(self, *, path: str) -> bool:
        return path in self.files

    def clear(self) -> None:
        self.files.clear()


fake_file_storage = FakeFileStorage()


def get_file_storage() -> FileStorage:
    if settings.FILE_STORAGE_BACKEND == "fake":
        return fake_file_storage
    return LocalFileStorage()
