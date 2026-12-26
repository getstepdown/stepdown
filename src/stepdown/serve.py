"""Minimal local HTTP routing using the standard library."""

from __future__ import annotations

import asyncio
import json
from dataclasses import asdict
from hmac import compare_digest
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib import import_module
from threading import Thread
from typing import Any, cast

from .errors import Abstain
from .runtime import CompiledStep
from .step import Teacher, is_async

_LOOPBACK_HOSTS = ("127.0.0.1", "localhost")


def local_entrypoint(specification: str | None) -> Teacher | None:
    """Resolve an explicitly configured local module:function fallback."""
    if specification is None:
        return None
    module, separator, name = specification.partition(":")
    if not separator or not module or not name.isidentifier():
        raise ValueError("Use module:function for --fallback-entrypoint.")
    teacher = getattr(import_module(module), name, None)
    if not callable(teacher):
        raise ValueError("The fallback entry point must be a callable that accepts text.")
    if is_async(teacher):
        # One loop for all requests, because async clients keep connections per loop.
        loop = asyncio.new_event_loop()
        Thread(target=loop.run_forever, name="stepdown-async-fallback", daemon=True).start()
        return lambda text: asyncio.run_coroutine_threadsafe(teacher(text), loop).result()
    return cast(Teacher, teacher)


class RouteServer(ThreadingHTTPServer):
    """Serve `POST /route` with a bounded UTF-8 JSON request."""

    def __init__(
        self,
        address: tuple[str, int],
        compiled: CompiledStep,
        max_bytes: int = 65_536,
        *,
        token: str | None = None,
    ) -> None:
        if not 1 <= max_bytes <= 1_048_576:
            raise ValueError("Request size limit must be between 1 byte and 1 MiB.")
        host, port = address
        if host.lower() not in _LOOPBACK_HOSTS:
            raise ValueError("Use a loopback sidecar host (127.0.0.1 or localhost).")
        if token is not None and (not token or any(not 33 <= ord(c) <= 126 for c in token)):
            raise ValueError("Use a nonempty printable ASCII sidecar token without spaces.")
        self.compiled = compiled
        self.max_bytes = max_bytes
        self.authorization = f"Bearer {token}".encode() if token is not None else None
        super().__init__(("127.0.0.1", port), _Handler)
        self.hosts = {f"{host}:{self.server_port}" for host in _LOOPBACK_HOSTS}
        if self.server_port == 80:
            self.hosts.update(_LOOPBACK_HOSTS)


class _Handler(BaseHTTPRequestHandler):
    server: RouteServer
    timeout = 5

    def log_message(self, format: str, *args: object) -> None:
        pass

    def _reply(self, status: HTTPStatus, result: dict[str, Any]) -> None:
        payload = json.dumps(result, allow_nan=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def _is_local(self) -> bool:
        """Refuse other host names, which stops DNS rebinding from a web page."""
        hosts = self.headers.get_all("Host", [])
        if len(hosts) == 1 and hosts[0].lower() in self.server.hosts:
            return True
        self._reply(HTTPStatus.FORBIDDEN, {"error": "Use the sidecar's loopback address."})
        return False

    def do_GET(self) -> None:
        """Answer health probes, without a token because the reply holds no request data."""
        if not self._is_local():
            return
        if self.path != "/health":
            self._reply(HTTPStatus.NOT_FOUND, {"error": "Use POST /route or GET /health."})
            return
        compiled = self.server.compiled
        monitor = compiled.monitor
        self._reply(
            HTTPStatus.OK,
            {
                "status": "ok",
                "step": compiled.name,
                "certified": compiled.report.coverage > 0,
                "switched_off": list(monitor._disabled_tiers()) if monitor is not None else [],
                "failed_checks": monitor.failed_checks if monitor is not None else 0,
            },
        )

    def do_POST(self) -> None:
        if self.path != "/route":
            self._reply(HTTPStatus.NOT_FOUND, {"error": "Use POST /route."})
            return
        if not self._is_local():
            return
        hosts = self.headers.get_all("Host", [])
        origins = self.headers.get_all("Origin", [])
        host = hosts[0].lower()
        if self.server.server_port == 80:
            host = host.removesuffix(":80")
        if origins and origins != [f"http://{host}"]:
            self._reply(HTTPStatus.FORBIDDEN, {"error": "Cross-origin requests are forbidden."})
            return
        authorization = self.server.authorization
        if authorization is not None:
            headers = self.headers.get_all("Authorization", [])
            if len(headers) != 1 or not compare_digest(headers[0].encode(), authorization):
                self._reply(HTTPStatus.UNAUTHORIZED, {"error": "Send a valid bearer token."})
                return
        if (
            len(self.headers.get_all("Content-Type", [])) != 1
            or self.headers.get_content_type() != "application/json"
        ):
            self._reply(HTTPStatus.UNSUPPORTED_MEDIA_TYPE, {"error": "Send application/json."})
            return
        lengths = self.headers.get_all("Content-Length", [])
        if len(lengths) != 1 or self.headers.get("Transfer-Encoding") is not None:
            self._reply(HTTPStatus.LENGTH_REQUIRED, {"error": "Send one Content-Length."})
            return
        try:
            length = int(lengths[0])
        except ValueError:
            length = 0
        if length <= 0 or length > self.server.max_bytes:
            self._reply(
                HTTPStatus.REQUEST_ENTITY_TOO_LARGE,
                {"error": "Send a nonempty request within the configured size limit."},
            )
            return
        try:
            payload = self.rfile.read(length)
            if len(payload) != length:
                raise ValueError
            body = json.loads(payload.decode("utf-8"))
            if not isinstance(body, dict) or set(body) != {"input"}:
                raise ValueError
            text = body["input"]
            if not isinstance(text, str):
                raise ValueError
        except TimeoutError:
            self._reply(HTTPStatus.REQUEST_TIMEOUT, {"error": "Request body timed out."})
            return
        except (ValueError, RecursionError):
            self._reply(HTTPStatus.BAD_REQUEST, {"error": 'Send JSON with an "input" string.'})
            return
        try:
            result = self.server.compiled.route(text)
        except Abstain as exc:
            self._reply(
                HTTPStatus.UNPROCESSABLE_ENTITY, {"error": "abstained", "reason": exc.reason}
            )
            return
        except Exception:
            self._reply(HTTPStatus.BAD_GATEWAY, {"error": "Routing or local fallback failed."})
            return
        self._reply(HTTPStatus.OK, asdict(result))
