"""Where uploaded documents go.

Two backends behind one interface. Which one runs is decided by whether
`BLOB_READ_WRITE_TOKEN` is set, not by a separate flag — a serverless deploy
without a blob token would otherwise write to a filesystem that vanishes when
the invocation ends, and the failure would only show up later as a 404 on a
document the driver definitely uploaded.

Uploads are proxied through the API rather than sent straight from the phone.
That is a deliberate trade: direct-to-blob needs Vercel's Node SDK to mint
client tokens, and this backend is Python. Proxying costs one hop and buys
server-side validation of every byte that gets stored. It works because the app
compresses images before sending — a 6 MB camera JPEG becomes ~400 KB, well
inside the 4.5 MB request-body ceiling a Vercel function has.
"""

from __future__ import annotations

import logging
import uuid
from abc import ABC, abstractmethod
from pathlib import Path

import httpx

from app.config import settings
from app.errors import AppError

logger = logging.getLogger(__name__)

#: Formats a reviewer can actually open. Anything else is rejected at the door
#: rather than stored and discovered unreadable during verification.
ALLOWED_CONTENT_TYPES: dict[str, str] = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "application/pdf": ".pdf",
}

#: Leading bytes for each accepted format. A client controls the Content-Type
#: header it sends; it does not control what the file actually is.
_MAGIC: dict[str, tuple[bytes, ...]] = {
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
    # "RIFF....WEBP" — the size field sits between, so both ends are checked.
    "image/webp": (b"RIFF",),
    "application/pdf": (b"%PDF-",),
}


class UploadRejected(AppError):
    status_code = 422
    code = "UPLOAD_REJECTED"


def validate_upload(data: bytes, content_type: str) -> str:
    """Check size, declared type, and that the bytes match the declaration.

    Returns the file extension to store under. Raises `UploadRejected` with a
    message written for the driver holding the phone, not for a log reader.
    """
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise UploadRejected(
            "Faqat JPG, PNG, WEBP yoki PDF fayl yuklash mumkin",
            field="file",
        )

    if not data:
        raise UploadRejected("Fayl bo'sh", field="file")

    if len(data) > settings.max_upload_bytes:
        limit_mb = settings.max_upload_bytes // (1024 * 1024)
        raise UploadRejected(
            f"Fayl hajmi {limit_mb} MB dan oshmasligi kerak", field="file"
        )

    prefixes = _MAGIC[content_type]
    if not any(data.startswith(prefix) for prefix in prefixes):
        raise UploadRejected("Fayl turi mos kelmadi", field="file")
    if content_type == "image/webp" and data[8:12] != b"WEBP":
        raise UploadRejected("Fayl turi mos kelmadi", field="file")

    return ALLOWED_CONTENT_TYPES[content_type]


def object_key(prefix: str, extension: str) -> str:
    """A collision-free, unguessable path.

    Random rather than derived from the user or vehicle id: these URLs are
    handed to a browser and blob storage serves them without an auth check, so
    the path must not be something an outsider can construct.
    """
    return f"{prefix}/{uuid.uuid4().hex}{extension}"


class Storage(ABC):
    """Somewhere bytes can be put and later fetched by URL."""

    @abstractmethod
    async def put(self, key: str, data: bytes, content_type: str) -> str:
        """Store `data` and return the URL it can be read from."""

    @abstractmethod
    async def delete(self, url: str) -> None:
        """Remove a previously stored object. Missing objects are not an error."""


class LocalStorage(Storage):
    """Writes under `settings.upload_dir`, served back by the API.

    For docker-compose, where the directory is a mounted volume. Not viable on
    serverless: each invocation gets a fresh filesystem.
    """

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or Path(settings.upload_dir)

    async def put(self, key: str, data: bytes, content_type: str) -> str:
        destination = self.root / key
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes(data)
        base = settings.public_base_url.rstrip("/")
        return f"{base}/uploads/{key}"

    async def delete(self, url: str) -> None:
        key = url.split("/uploads/", 1)[-1]
        # Reject anything that escapes the root — a stored URL is data, and data
        # that reaches a filesystem path deserves the same suspicion as input.
        candidate = (self.root / key).resolve()
        if not candidate.is_relative_to(self.root.resolve()):
            logger.warning("refusing to delete outside upload root: %s", url)
            return
        candidate.unlink(missing_ok=True)


class VercelBlobStorage(Storage):
    """Vercel Blob over its HTTP API.

    The Node SDK is the documented path; this speaks the same endpoint directly
    because the backend is Python. `addRandomSuffix` is off — the key already
    carries a UUID, and a second random suffix would make the returned URL
    impossible to predict from the key we recorded.
    """

    ENDPOINT = "https://blob.vercel-storage.com"
    API_VERSION = "7"

    def __init__(self, token: str | None = None) -> None:
        self.token = token or settings.blob_read_write_token

    async def put(self, key: str, data: bytes, content_type: str) -> str:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.put(
                f"{self.ENDPOINT}/{key}",
                content=data,
                headers={
                    "authorization": f"Bearer {self.token}",
                    "x-api-version": self.API_VERSION,
                    "x-content-type": content_type,
                    "x-add-random-suffix": "0",
                    "x-cache-control-max-age": "31536000",
                },
            )
        if response.status_code >= 400:
            logger.error("blob upload failed %s: %s", response.status_code, response.text[:300])
            raise AppError(
                "Faylni saqlab bo'lmadi. Qayta urinib ko'ring.",
                code="STORAGE_UNAVAILABLE",
                status_code=502,
            )
        return str(response.json()["url"])

    async def delete(self, url: str) -> None:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(
                f"{self.ENDPOINT}/delete",
                json={"urls": [url]},
                headers={
                    "authorization": f"Bearer {self.token}",
                    "x-api-version": self.API_VERSION,
                },
            )
        if response.status_code >= 400:
            # A leaked blob costs pennies; failing the driver's request because
            # cleanup failed costs them the job.
            logger.warning("blob delete failed %s: %s", response.status_code, response.text[:200])


def get_storage() -> Storage:
    """The backend this deployment should use.

    Configuration decides, and a serverless deploy with no token is a hard
    error rather than a silent fallback to a disk that will not survive.
    """
    if settings.blob_read_write_token:
        return VercelBlobStorage()

    if settings.serverless:
        raise AppError(
            "Hujjat yuklash sozlanmagan",
            code="STORAGE_NOT_CONFIGURED",
            status_code=503,
        )

    return LocalStorage()
