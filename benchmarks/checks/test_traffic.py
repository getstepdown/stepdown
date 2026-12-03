from benchmarks.traffic import describe, stream


def fixture():
    return [(f"{label} message {i}", label) for label in ("a", "b", "c") for i in range(300)]


def test_traffic_seed_repeat_endpoints_and_drift():
    a = stream(fixture(), 400, seed=2, repeat_rate=0)
    assert a == stream(fixture(), 400, seed=2, repeat_rate=0)
    assert describe(a)["repeated_raw_fraction"] == 0
    b = stream(fixture(), 400, seed=2, repeat_rate=1, near_fraction=0)
    assert describe(b)["exact_repeat_events"] == 399 / 400
    drift = stream(fixture(), 400, seed=2, repeat_rate=0, drift=True)
    early = {r.label for r in drift if r.phase == 0}
    late = {r.label for r in drift if r.phase == 1}
    assert len(late - early) == 1
