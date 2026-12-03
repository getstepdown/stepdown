"""Local HTTP sidecar tests using a loopback-only ephemeral port."""

import json
from http.client import HTTPConnection
from threading import Thread

import pytest
from conftest import rule_rows

from stepdown import compile_step
from stepdown.serve import RouteServer, local_entrypoint


def test_local_http_routes_and_bounds_bodies():
    policy = compile_step("sidecar", rule_rows(), target_error=0.08, shadow_rate=0)
    try:
        server = RouteServer(("127.0.0.1", 0), policy, max_bytes=80)
    except PermissionError:
        pytest.skip("The local test sandbox disallows a loopback listener.")
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()

    def post(path, payload, headers=None):
        connection = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
        try:
            connection.request(
                "POST",
                path,
                body=payload,
                headers={"Content-Type": "application/json", **(headers or {})},
            )
            response = connection.getresponse()
            return response.status, json.loads(response.read())
        finally:
            connection.close()

    try:
        status, result = post("/route", '{"input":"track my package 10000"}')
        assert status == 200 and result["tier"] == "code"
        assert post("/route", '{"input":"unsupported"}')[0] == 422
        assert post("/route", '{"other":"key"}')[0] == 400
        assert post("/route", "x" * 81)[0] == 413
        assert post("/elsewhere", '{"input":"text"}')[0] == 404
        fallback_calls = []

        def fallback(value):
            fallback_calls.append(value)
            return "fallback"

        policy.fallback = fallback
        body = '{"input":"unsupported"}'
        assert post("/route", body, {"Origin": "https://untrusted.example"})[0] == 403
        assert post("/route", body, {"Origin": "null"})[0] == 403
        assert post("/route", body, {"Host": f"other.example:{server.server_port}"})[0] == 403
        assert post("/route", body, {"Content-Type": "text/plain"})[0] == 415
        assert fallback_calls == []

        origin = f"http://127.0.0.1:{server.server_port}"
        assert post("/route", body, {"Origin": origin})[1]["answer"] == "fallback"
        assert fallback_calls == ["unsupported"]
    finally:
        server.shutdown()
        server.server_close()
        worker.join(2)


def test_local_module_fallback_resolution(rule_compiled):
    assert local_entrypoint(None) is None
    assert local_entrypoint("os:fspath")("local") == "local"
    with pytest.raises(ValueError, match="module:function"):
        local_entrypoint("os")
    with pytest.raises(ValueError, match="must be a callable"):
        local_entrypoint("os:name")
    with pytest.raises(ValueError, match="size limit"):
        RouteServer(("127.0.0.1", 0), rule_compiled, max_bytes=0)
    with pytest.raises(ValueError, match="loopback"):
        RouteServer(("0.0.0.0", 0), rule_compiled)
    with pytest.raises(ValueError, match="token"):
        RouteServer(("127.0.0.1", 0), rule_compiled, token="")


def test_local_http_bearer_token():
    policy = compile_step("sidecar-auth", rule_rows(), target_error=0.08, shadow_rate=0)
    try:
        server = RouteServer(("localhost", 0), policy, token="sidecar-test-token")
    except PermissionError:
        pytest.skip("The local test sandbox disallows a loopback listener.")
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()

    def status(authorization=None):
        with_headers = {"Content-Type": "application/json; charset=utf-8"}
        if authorization is not None:
            with_headers["Authorization"] = authorization
        connection = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
        try:
            connection.request(
                "POST", "/route", body='{"input":"track my package 10000"}', headers=with_headers
            )
            return connection.getresponse().status
        finally:
            connection.close()

    try:
        assert status() == 401
        assert status("Bearer invalid") == 401
        assert status("Bearer sidecar-test-token") == 200
    finally:
        server.shutdown()
        server.server_close()
        worker.join(2)
