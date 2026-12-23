"""Errors the API turns into clear client responses."""


class PillowTestError(Exception):
    code = "error"
    status = 400


class InvalidAudio(PillowTestError):
    code = "invalid_audio"


class NotFound(PillowTestError):
    code = "not_found"
    status = 404


class Conflict(PillowTestError):
    code = "conflict"
    status = 409
