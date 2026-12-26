"""Async teachers work end to end, and an unreachable teacher never costs a local answer."""

import asyncio
import json
import logging
import threading
import urllib.error
import urllib.request

import pytest

import stepdown as sd
from stepdown.serve import RouteServer, local_entrypoint

ROWS = [
    (f"{word} request {i}", label)
    for i in range(400)
    for word, label in (("refund", "billing"), ("package", "shipping"))
]
LOCAL, UNSEEN = "refund request 5000", "entirely unrelated words"


async def ask(text):
    await asyncio.sleep(0)
    return "billing" if "refund" in text else "other"


def down(text):
    raise ConnectionError("LLM is down")


def compiled(fallback, **options):
    options = {"target_error": 0.05, "shadow_rate": 0, **options}
    return sd.compile_step("tickets", ROWS, fallback=fallback, **options)


@pytest.fixture(params=["compiled", "loaded"])
def async_step(request, tmp_path):
    step = compiled(ask, shadow_rate=1.0)
    if request.param == "compiled":
        return step
    step.save(tmp_path / "artifact")
    return sd.load(tmp_path / "artifact", fallback=ask)


def test_async_fallback_is_awaited_and_checked(async_step):
    async def exercise():
        assert (await async_step.aroute(UNSEEN)).answer == "other"
        local = await async_step.aroute(LOCAL)
        assert local.tier != "fallback" and local.shadowed
        await async_step.drain_shadow()

    asyncio.run(exercise())
    stats = async_step.monitor.stats("code")
    assert (stats.observations, stats.errors) == (1, 0)


def test_sync_route_names_the_async_method(async_step):
    assert async_step.route(LOCAL).answer == "billing"
    with pytest.raises(TypeError, match="await step.aroute"):
        async_step.route(UNSEEN)


def test_hidden_coroutine_is_refused():
    step = compiled(lambda text: ask(text))
    with pytest.raises(TypeError, match="async def"):
        step.route(UNSEEN)


def test_two_async_teachers_are_ambiguous():
    with pytest.raises(ValueError, match="Pass one of them"):
        compiled(ask, async_fallback=ask)


def test_async_step_logs_and_compiles(tmp_path):
    @sd.step("tickets", store=tmp_path / "log.jsonl")
    async def classify(text):
        return await ask(text)

    async def exercise():
        assert await classify("refund please") == "billing"
        await asyncio.gather(*(classify(f"note {i}") for i in range(20)))

    asyncio.run(exercise())
    assert len(classify.store) == 21
    classify.record(ROWS)
    step = classify.compile(target_error=0.05, shadow_rate=0)
    assert asyncio.run(step.aroute(UNSEEN)).answer == "other"


def test_outage_during_a_check_keeps_the_local_answer(caplog):
    step = compiled(down, shadow_rate=1.0)
    with caplog.at_level(logging.WARNING, logger="stepdown"):
        result = step.route(LOCAL)
    assert result.answer == "billing" and result.shadowed
    assert "local answer was returned" in caplog.text
    assert step.monitor.failed_checks == 1
    assert step.monitor.stats("code").observations == 0  # a failure is not a disagreement
    with pytest.raises(ConnectionError):
        step.route(UNSEEN)  # without a local answer the error must reach the caller


def test_async_outage_is_counted():
    async def down_async(text):
        down(text)

    step = compiled(down_async, shadow_rate=1.0)

    async def exercise():
        asyncio.get_running_loop().set_exception_handler(lambda *_: None)
        assert (await step.aroute(LOCAL)).answer == "billing"
        await step.drain_shadow()
        await asyncio.sleep(0)

    asyncio.run(exercise())
    assert step.monitor.failed_checks == 1


@pytest.mark.parametrize("text", [None, 5, b"refund"])
def test_requests_must_be_strings(text):
    with pytest.raises(TypeError, match="Pass the request text as a string"):
        compiled(down).route(text)


def test_batch_accepts_iterables_but_not_one_string():
    step = compiled(lambda text: "llm")
    assert [r.answer for r in step.route_batch(t for t in (LOCAL, UNSEEN))] == ["billing", "llm"]
    with pytest.raises(TypeError, match="Pass a list of requests"):
        step.route_batch(LOCAL)


LOOPS = []


async def remember_loop(text):
    LOOPS.append(asyncio.get_running_loop())
    return "other"


def test_async_entrypoint_reuses_one_loop():
    fallback = local_entrypoint(f"{__name__}:remember_loop")
    assert [fallback("a"), fallback("b")] == ["other", "other"]
    assert LOOPS[0] is LOOPS[1] and not LOOPS[0].is_closed()


def test_health_endpoint_and_async_entrypoint():
    fallback = local_entrypoint(f"{__name__}:ask")
    assert fallback(UNSEEN) == "other"
    with RouteServer(("127.0.0.1", 0), compiled(fallback), token="secret") as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        with urllib.request.urlopen(base + "/health", timeout=5) as reply:
            body = json.load(reply)
        assert body == {
            "status": "ok",
            "step": "tickets",
            "certified": True,
            "switched_off": [],
            "failed_checks": 0,
        }
        for path, host, status in (("/", None, 404), ("/health", "evil.example", 403)):
            request = urllib.request.Request(base + path, headers={"Host": host} if host else {})
            with pytest.raises(urllib.error.HTTPError) as error:
                urllib.request.urlopen(request, timeout=5)
            assert error.value.code == status
        server.shutdown()
        thread.join()
