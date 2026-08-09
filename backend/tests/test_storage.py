"""Upload validation and the local storage backend.

Validation is the part worth testing: it is the only thing standing between the
document store and whatever a client chooses to send it. The Vercel Blob backend
is not covered here — exercising it would mean either mocking httpx (which tests
the mock) or uploading to real storage from CI.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from app.config import settings
from app.services.storage import (
    LocalStorage,
    UploadRejected,
    object_key,
    validate_upload,
)

JPEG = b"\xff\xd8\xff\xe0" + b"\x00" * 64
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 64
WEBP = b"RIFF" + b"\x00\x00\x00\x00" + b"WEBP" + b"\x00" * 64
PDF = b"%PDF-1.7\n" + b"\x00" * 64


class TestValidateUpload:
    @pytest.mark.parametrize(
        ("data", "content_type", "extension"),
        [
            (JPEG, "image/jpeg", ".jpg"),
            (PNG, "image/png", ".png"),
            (WEBP, "image/webp", ".webp"),
            (PDF, "application/pdf", ".pdf"),
        ],
    )
    def test_accepts_each_supported_format(
        self, data: bytes, content_type: str, extension: str
    ) -> None:
        assert validate_upload(data, content_type) == extension

    def test_rejects_an_unsupported_content_type(self) -> None:
        with pytest.raises(UploadRejected) as caught:
            validate_upload(b"GIF89a" + b"\x00" * 32, "image/gif")
        assert caught.value.code == "UPLOAD_REJECTED"

    def test_rejects_an_empty_file(self) -> None:
        with pytest.raises(UploadRejected):
            validate_upload(b"", "image/jpeg")

    def test_rejects_a_file_over_the_size_ceiling(self) -> None:
        oversized = JPEG + b"\x00" * settings.max_upload_bytes
        with pytest.raises(UploadRejected) as caught:
            validate_upload(oversized, "image/jpeg")
        assert "MB" in caught.value.message

    def test_rejects_bytes_that_contradict_the_declared_type(self) -> None:
        """A client controls the header it sends; it does not control the bytes.

        This is the check that stops an executable being stored as `photo.jpg`
        and later served back from the same host as the app.
        """
        with pytest.raises(UploadRejected):
            validate_upload(b"MZ\x90\x00" + b"\x00" * 64, "image/jpeg")

    def test_rejects_a_riff_container_that_is_not_webp(self) -> None:
        """RIFF alone is not enough — a WAV file starts the same way."""
        riff_wave = b"RIFF" + b"\x00\x00\x00\x00" + b"WAVE" + b"\x00" * 64
        with pytest.raises(UploadRejected):
            validate_upload(riff_wave, "image/webp")


class TestObjectKey:
    def test_keys_are_unique_for_the_same_prefix(self) -> None:
        keys = {object_key("documents/abc", ".jpg") for _ in range(200)}
        assert len(keys) == 200

    def test_key_carries_the_prefix_and_extension(self) -> None:
        key = object_key("documents/abc", ".png")
        assert key.startswith("documents/abc/")
        assert key.endswith(".png")


class TestLocalStorage:
    async def test_put_writes_the_bytes_and_returns_a_readable_url(
        self, tmp_path: Path
    ) -> None:
        storage = LocalStorage(root=tmp_path)
        key = object_key("documents/x", ".jpg")

        url = await storage.put(key, JPEG, "image/jpeg")

        assert url == f"/uploads/{key}"
        assert (tmp_path / key).read_bytes() == JPEG

    async def test_delete_removes_the_file(self, tmp_path: Path) -> None:
        storage = LocalStorage(root=tmp_path)
        key = object_key("documents/x", ".jpg")
        url = await storage.put(key, JPEG, "image/jpeg")

        await storage.delete(url)

        assert not (tmp_path / key).exists()

    async def test_deleting_a_missing_file_is_not_an_error(self, tmp_path: Path) -> None:
        """Cleanup runs after the commit; it must never fail the request."""
        await LocalStorage(root=tmp_path).delete("/uploads/documents/x/gone.jpg")

    async def test_delete_refuses_to_escape_the_upload_root(self, tmp_path: Path) -> None:
        """A stored URL is data. Data that becomes a filesystem path is input.

        Without the containment check, a row whose url contained `../` would let
        a delete reach any file the process can write.
        """
        outside = tmp_path.parent / "secret.txt"
        outside.write_text("do not delete me")
        storage = LocalStorage(root=tmp_path)

        await storage.delete("/uploads/../secret.txt")

        assert outside.exists()
