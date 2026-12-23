"""Request dependencies: database, owner, upload body and sleeper profile."""

import hashlib
import sqlite3
from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Header, Path, Query, Request

from pillowtest.api.errors import TooLarge
from pillowtest.calibration.errors import InvalidInput
from pillowtest.hearing.profile import SleeperProfile, parse_audiogram
from pillowtest.storage.db import connect

MIN_KEY = 16


def database(request: Request) -> Iterator[sqlite3.Connection]:
    with connect(request.app.state.settings.db_path) as conn:
        yield conn


def owner_id(x_pillowtest_key: Annotated[str | None, Header()] = None) -> str:
    """Separates data by a client-held key. This is not an account system."""
    if x_pillowtest_key is None:
        return "local"
    if not MIN_KEY <= len(x_pillowtest_key) <= 200:
        raise InvalidInput(f"X-PillowTest-Key must be {MIN_KEY} to 200 characters.")
    return hashlib.sha256(x_pillowtest_key.encode()).hexdigest()


async def audio_body(request: Request) -> bytes:
    """Read a raw WAV body into memory. Multipart is avoided because it spools to disk."""
    limit = request.app.state.settings.max_upload_mb * 1024 * 1024
    declared = request.headers.get("content-length", "")
    if declared.isdigit() and int(declared) > limit:
        raise TooLarge("Recording is too large.")
    data = bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data) > limit:
            raise TooLarge("Recording is too large.")
    if not data:
        raise InvalidInput("Send the WAV file as the request body.")
    return bytes(data)


def sleeper_query(
    age: Annotated[int | None, Query()] = None,
    sex: str = "unspecified",
    known_hearing_loss: bool = False,
    audiogram: Annotated[str, Query(max_length=300)] = "",
    sleeps_door_closed: bool = False,
    removes_hearing_aids: bool = False,
) -> SleeperProfile | None:
    if age is None:
        return None
    return SleeperProfile(age, sex, known_hearing_loss, parse_audiogram(audiogram),
                          sleeps_door_closed, removes_hearing_aids)


# Upper bound keeps oversized ids from overflowing SQLite.
MAX_ID = 2**62
Id = Annotated[int, Path(ge=1, le=MAX_ID)]
# scope="function" commits before the response is sent.
Db = Annotated[sqlite3.Connection, Depends(database, scope="function")]
Owner = Annotated[str, Depends(owner_id)]
Audio = Annotated[bytes, Depends(audio_body)]
Sleeper = Annotated[SleeperProfile | None, Depends(sleeper_query)]

# OpenAPI description of the raw audio body.
WAV_BODY = {
    "requestBody": {
        "required": True,
        "content": {"audio/wav": {"schema": {"type": "string", "format": "binary"}}},
    }
}
