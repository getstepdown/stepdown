"""Sample production answers and disable tiers when evidence shows a breach."""

from __future__ import annotations

import asyncio
import json
import logging
from collections import deque
from collections.abc import Callable, Coroutine
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from random import Random, SystemRandom
from threading import Lock
from typing import Any

from .calibrate import clopper_pearson_lower, clopper_pearson_upper
from .step import AsyncTeacher, Teacher, checked_answer
from .store import ShadowStateStore

LogEvent = Callable[[str, str, dict[str, object]], None]
_LOGGER = logging.getLogger("stepdown")


@dataclass(frozen=True)
class ShadowStats:
    """Current window statistics, available through `monitor.stats("model")`."""

    observations: int
    errors: int
    upper_bound: float | None
    disabled: bool
    lower_bound: float | None = None


class ShadowMonitor:
    """Sample cheap answers and test for breach after each complete window.

    A tier spends its false-alarm budget across non-overlapping windows.
    Under a stable independent request stream, the chance of a false
    disable across all looks is at most delta per tier and monitor lifetime.
    Registered labels share an additional delta budget equally. Label windows
    combine rule, exact and model answers for that predicted label, using the
    same teacher call. With compile-time bounds, a label test uses the greater of
    epsilon and its bound. A surviving tier starts fresh windows with its own
    bounds. Labels without an applicable bound get no test. Structured
    policies use whole-output tier monitoring. Sampling measures disagreement.

    Example:
        `monitor = ShadowMonitor(teacher, rate=0.02, epsilon=0.01, delta=0.05, window=300)`
    """

    def __init__(
        self,
        teacher: Teacher | None,
        rate: float,
        epsilon: float,
        delta: float,
        window: int,
        *,
        seed: int = 0,
        on_disable: Callable[[str, ShadowStats], None] | None = None,
        log: LogEvent | None = None,
        dispatch: Callable[[Callable[[], None]], None] | None = None,
        labels: tuple[str, ...] = (),
        label_error_bounds: dict[str, float] | None = None,
        tier_label_error_bounds: dict[str, dict[str, float]] | None = None,
    ) -> None:
        if not 0 <= rate <= 1 or not 0 < epsilon < 1 or not 0 < delta < 1 or window < 1:
            raise ValueError("Invalid shadow rate, error budget, confidence or window size.")
        self.labels = tuple(sorted(set(labels)))
        self._label_error_bounds = None if label_error_bounds is None else dict(label_error_bounds)
        self._tier_label_error_bounds = {
            tier: dict(bounds) for tier, bounds in (tier_label_error_bounds or {}).items()
        }
        self.teacher = teacher
        self.rate = rate
        self.epsilon = epsilon
        self.delta = delta
        self.window = window
        self.on_disable = on_disable
        self._log = log
        self.dispatch = dispatch
        self._failed_checks = 0
        self._rng = Random(seed)
        self._lock = Lock()
        self._windows: dict[str, deque[bool]] = {}
        self._disabled: set[str] = set()
        self._samples: dict[str, int] = {}
        self._state_store: ShadowStateStore | None = None
        self._state_key = ""
        self._shadow_executor = ThreadPoolExecutor(
            max_workers=2,
            thread_name_prefix=f"stepdown-shadow-{id(self):x}",
        )

    def _bind(self, store: ShadowStateStore, key: str) -> None:
        with self._lock:
            if self._state_store is not None or self._samples:
                raise ValueError("Attach monitor persistence before observing traffic.")
            self._state_store, self._state_key = store, key
            self._rng = SystemRandom()
            self._modify()

    def _read_state(self, state: str | None) -> None:
        if state is None:
            return
        stored = json.loads(state)
        config = stored["config"]
        if config == [self.epsilon, self.delta, self.window]:
            config = [*config, list(self.labels)]
        if config == self._config()[:4] and self._label_error_bounds is not None:
            # Keep tier evidence and existing disables from pre-baseline artifacts.
            stored["samples"] = {
                k: v for k, v in stored["samples"].items() if k in ("code", "model")
            }
            stored["windows"] = {
                k: v for k, v in stored["windows"].items() if k in ("code", "model")
            }
            config = self._config()[:4] + [self._label_error_bounds]
        if self._tier_label_error_bounds and config == self._config()[:-1]:
            config = self._config()
        if config != self._config():
            raise ValueError("The saved shadow state uses a different monitoring configuration.")
        self._samples = stored["samples"]
        self._windows = {
            tier: deque(window, maxlen=self.window) for tier, window in stored["windows"].items()
        }
        self._disabled.update(stored["disabled"])

    def _refresh(self) -> None:
        if self._state_store is not None:
            self._read_state(self._state_store.read(self._state_key))

    def _config(self) -> list[object]:
        config: list[object] = [self.epsilon, self.delta, self.window, list(self.labels)]
        if self._label_error_bounds is not None:
            config.append(self._label_error_bounds)
        if self._tier_label_error_bounds:
            config.append(self._tier_label_error_bounds)
        return config

    def _modify(self, apply: Callable[[], None] | None = None) -> None:
        def update(previous: str | None) -> str:
            self._read_state(previous)
            if apply is not None:
                apply()
            return json.dumps(
                {
                    "config": self._config(),
                    "samples": self._samples,
                    "windows": {name: list(window) for name, window in self._windows.items()},
                    "disabled": sorted(self._disabled),
                }
            )

        if self._state_store is not None:
            self._state_store.update(self._state_key, update)
        elif apply is not None:
            apply()

    def stats(self, tier: str) -> ShadowStats:
        """Return the latest tier statistics, e.g. `monitor.stats("model")`."""
        with self._lock:
            self._refresh()
            window_key = tier
            if tier.startswith("label:"):
                _, window_key = self._label_window(tier.removeprefix("label:"))
            return self._stats(window_key, tier)

    def _stats(self, key: str, tier: str) -> ShadowStats:
        window = self._windows.get(key)
        count = len(window) if window is not None else 0
        errors = sum(window) if window is not None else 0
        delta = (
            self.delta / len(self.labels)
            if tier.startswith("label:") and self.labels
            else self.delta
        )
        if tier.startswith("label:") and self._tier_label_error_bounds:
            delta /= 2  # At most one surviving-tier phase follows the pooled phase.
        upper = clopper_pearson_upper(errors, count, delta) if count else None
        look, remainder = divmod(self._samples.get(key, 0), self.window)
        lower = None
        if look and not remainder:
            # The sum of 1 / (look * (look + 1)) over all looks is one.
            lower = clopper_pearson_lower(errors, count, delta / (look * (look + 1)))
        return ShadowStats(count, errors, upper, tier in self._disabled, lower)

    def label_stats(self, label: str) -> ShadowStats:
        """Return sampled disagreement evidence for a local output label."""
        return self.stats("label:" + label)

    def is_disabled(self, tier: str) -> bool:
        """Check whether the tier may still serve traffic, e.g. `monitor.is_disabled("code")`."""
        with self._lock:
            self._refresh()
            return tier in self._disabled

    def _disabled_tiers(self) -> tuple[str, ...]:
        with self._lock:
            self._refresh()
            return tuple(sorted(self._disabled))

    def _restore(self, tiers: list[str]) -> None:
        with self._lock:
            self._modify(lambda: self._disabled.update(tiers))

    def sample(
        self,
        text: str,
        answer: str,
        tier: str,
        *,
        dispatch: Callable[[Callable[[], None]], None] | None = None,
    ) -> bool:
        """Sample an answer. Supply a dispatcher to schedule the check asynchronously.

        Example:
            `monitor.sample(text, local_answer, "model")`
        """
        if self.teacher is None or not self._selected(tier):
            return False
        scheduler = self.dispatch if dispatch is None else dispatch
        if scheduler is None:
            # The local answer is already certified, so a failed check must not lose it.
            try:
                self._check(text, answer, tier)
            except Exception:
                self._count_failure()
                _LOGGER.warning(
                    "A shadow check failed. The local answer was returned.", exc_info=True
                )
        else:
            scheduler(lambda: self._check(text, answer, tier))
        return True

    @property
    def failed_checks(self) -> int:
        """Selected checks that failed, for example because the teacher was unreachable."""
        with self._lock:
            return self._failed_checks

    def _count_failure(self) -> None:
        with self._lock:
            self._failed_checks += 1

    def _selected(self, tier: str) -> bool:
        with self._lock:
            self._refresh()
            return tier not in self._disabled and self._rng.random() < self.rate

    def _async_sample(
        self,
        text: str,
        answer: str,
        tier: str,
        teacher: AsyncTeacher | None,
        compare: Callable[[str], str],
    ) -> Coroutine[Any, Any, None] | None:
        if (teacher is None and self.teacher is None) or not self._selected(tier):
            return None

        async def check() -> None:
            loop = asyncio.get_running_loop()
            if teacher is None:
                await loop.run_in_executor(self._shadow_executor, self._check, text, answer, tier)
            else:
                observed = compare(await teacher(text))
                await loop.run_in_executor(
                    self._shadow_executor,
                    self._record_observation,
                    text,
                    answer,
                    observed,
                    tier,
                )

        return check()

    def _check(self, text: str, answer: str, tier: str) -> None:
        assert self.teacher is not None
        teacher_answer = checked_answer(self.teacher(text))
        self._record_observation(text, answer, teacher_answer, tier)

    def _label_window(self, label: str) -> tuple[dict[str, float] | None, str]:
        if self._label_error_bounds is not None:
            for disabled, survivor in (("code", "model"), ("model", "code")):
                if disabled in self._disabled:
                    # Separate keys keep pooled samples out of the new window.
                    return self._tier_label_error_bounds.get(
                        survivor, {}
                    ), f"label-{survivor}:{label}"
        return self._label_error_bounds, "label:" + label

    def _record_observation(self, text: str, answer: str, teacher_answer: str, tier: str) -> None:
        disagreement = teacher_answer != answer
        alerts = []

        def record() -> None:
            if tier in self._disabled:
                return
            bounds, key = self._label_window(answer)
            record_key(tier, tier, self.epsilon)
            if answer in self.labels and (bounds is None or answer in bounds):
                bound = bounds[answer] if bounds is not None else self.epsilon
                record_key(key, "label:" + answer, max(self.epsilon, bound))

        def record_key(key: str, disable_key: str, baseline: float) -> None:
            if disable_key not in self._disabled:
                window = self._windows.setdefault(key, deque(maxlen=self.window))
                window.append(disagreement)
                self._samples[key] = self._samples.get(key, 0) + 1
                if self._samples[key] % self.window == 0:
                    stats = self._stats(key, disable_key)
                    if stats.lower_bound is not None and stats.lower_bound > baseline:
                        self._disabled.add(disable_key)
                        alerts.append((disable_key, replace(stats, disabled=True)))

        with self._lock:
            self._modify(record)
        if self._log is not None:
            self._log(
                text,
                teacher_answer,
                {
                    "source": "shadow",
                    "tier": tier,
                    "local_answer": answer,
                    "disagreement": disagreement,
                },
            )
        if self.on_disable is not None:
            for key, alert in alerts:
                self.on_disable(key, alert)
