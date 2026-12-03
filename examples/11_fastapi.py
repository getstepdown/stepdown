"""Serve a compiled step with fallback, shadow monitoring and structured metadata logs.
Cost: $0, fake teacher. Runtime: offline TestClient self-check <10s; no socket opened.
Optional: uvicorn --app-dir examples 11_fastapi:create_demo_app --factory --host 127.0.0.1
"""

import json
from dataclasses import asdict

from _bootstrap import fake_teacher, pairs, sd


def create_app(compiled):
    try:
        from fastapi import FastAPI
        from pydantic import BaseModel, Field
    except ImportError:
        raise ImportError("Install examples/integration-requirements.txt") from None

    class Input(BaseModel):
        text: str = Field(min_length=1, max_length=4096)

    app = FastAPI()

    @app.post("/route")
    def route(body: Input):
        r = compiled.route(body.text)
        # Log only operational metadata; never emit the original request body.
        print(
            json.dumps(
                dict(event="route", tier=r.tier, latency_ms=r.latency_ms, shadowed=r.shadowed)
            ),
            flush=True,
        )
        return asdict(r)

    if compiled.monitor:
        compiled.monitor.on_disable = lambda tier, stats: print(
            json.dumps(dict(event="tier_disabled", tier=tier, observations=stats.observations)),
            flush=True,
        )
    return app


def create_demo_app():
    compiled = sd.compile_step(
        records=pairs(3000),
        name="service",
        fallback=fake_teacher,
        target_error=0.02,
        shadow_rate=0.02,
        seed=0,
    )
    return create_app(compiled)


def main():
    from fastapi.testclient import TestClient

    with TestClient(create_demo_app()) as client:
        r = client.post("/route", json=dict(text="refund ticket please"))
        assert r.status_code == 200 and r.json()["answer"] == "refund"
        assert client.post("/route", json=dict(text="")).status_code == 422
    print("FastAPI ASGI route and validation pass offline; API $0.")


if __name__ == "__main__":
    main()
