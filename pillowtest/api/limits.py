"""Cap non-audio request bodies. Audio routes stream against the upload limit instead."""

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from pillowtest.api.errors import error_response

MAX_JSON_BYTES = 64 * 1024
AUDIO_PATHS = ("/api/v1/analyze", "/api/v1/hearing/simulate", "/api/v1/devices/from-recording",
               "/api/v1/level")


class BodyLimit:
    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http" or scope["path"] in AUDIO_PATHS:
            await self.app(scope, receive, send)
            return
        body = bytearray()
        more = True
        while more:
            message = await receive()
            if message["type"] != "http.request":
                return
            body.extend(message.get("body", b""))
            more = message.get("more_body", False)
            if len(body) > MAX_JSON_BYTES:
                response = error_response(413, "too_large", "Request body is too large.")
                await response(scope, receive, send)
                return
        replayed = False

        async def replay() -> Message:
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}

        await self.app(scope, replay, send)
