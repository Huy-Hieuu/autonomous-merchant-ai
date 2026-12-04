import uuid

from starlette.types import ASGIApp, Message, Receive, Scope, Send

from autonomous_merchant_ai.observability.log import request_id_var

REQUEST_ID_HEADER = "x-request-id"


class RequestIdMiddleware:
    """Takes `X-Request-ID` from the request (or makes one), logs with it and echoes it back.

    Plain ASGI rather than BaseHTTPMiddleware so the id also covers streamed response bodies.
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        headers = dict(scope["headers"])
        incoming = headers.get(REQUEST_ID_HEADER.encode(), b"").decode("latin-1")
        request_id = incoming[:64] if incoming else uuid.uuid4().hex
        token = request_id_var.set(request_id)

        async def send_with_id(message: Message) -> None:
            if message["type"] == "http.response.start":
                message["headers"] = [
                    *message.get("headers", []),
                    (REQUEST_ID_HEADER.encode(), request_id.encode("latin-1")),
                ]
            await send(message)

        try:
            await self.app(scope, receive, send_with_id)
        finally:
            request_id_var.reset(token)
