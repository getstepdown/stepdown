"""Runtime cascade for compiled Stepdown artifacts."""

from __future__ import annotations

import asyncio
from collections.abc import Callable, Coroutine, Iterable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from math import isfinite
from pathlib import Path
from threading import BoundedSemaphore, Lock
from time import perf_counter
from typing import Any
from uuid import uuid4

from .errors import Abstain
from .gate import NoveltyGate, Thresholds, require_rule_familiarity
from .monitor import LogEvent, ShadowMonitor
from .normalize import NORMALIZATION_VERSION, normalize
from .report import CompileReport
from .step import AsyncTeacher, Teacher, checked_answer
from .store import ShadowStateStore
from .tiers.model import LocalModel
from .tiers.rules import CodeTier

_CheapResult = tuple[str | None, str, float | None, float | None, str | None]


class _FallbackWorkers:
    def __init__(self, name: str, capacity: int) -> None:
        self.capacity = capacity
        self.executor = ThreadPoolExecutor(
            max_workers=capacity,
            thread_name_prefix=f"stepdown-fallback-{name}",
        )
        self.slots = BoundedSemaphore(capacity)

    def call(self, teacher: Teacher, text: str, timeout: float) -> str:
        deadline = perf_counter() + timeout
        if not self.slots.acquire(timeout=timeout):
            raise TimeoutError("This step's fallback workers are busy.")
        try:
            future = self.executor.submit(teacher, text)
        except BaseException:
            self.slots.release()
            raise
        future.add_done_callback(lambda _: self.slots.release())
        try:
            return future.result(timeout=max(0.0, deadline - perf_counter()))
        finally:
            future.cancel()


@dataclass(frozen=True)
class RouteResult:
    """An answer with route diagnostics, available from `compiled.route(text)`."""

    answer: str
    tier: str
    confidence: float | None
    novelty_p: float | None
    latency_ms: float
    reason: str | None = None
    code_path: str | None = None
    shadowed: bool = False
    fallback_latency_ms: float | None = None
    fallback_error: str | None = None


class CompiledStep:
    """A calibrated code/model cascade, for example `compiled = classifier.compile()`."""

    def __init__(
        self,
        name: str,
        code: CodeTier,
        model: LocalModel | None,
        novelty: NoveltyGate | None,
        thresholds: Thresholds | None,
        report: CompileReport,
        data_hash: str,
        fallback: Teacher | None = None,
        monitor: ShadowMonitor | None = None,
        *,
        log: LogEvent | None = None,
        disabled_tiers: tuple[str, ...] = (),
        async_fallback: AsyncTeacher | None = None,
        monitor_key: str | None = None,
        normalization_version: int = NORMALIZATION_VERSION,
        rule_thresholds: Thresholds | None = None,
        label_error_bounds: dict[str, float] | None = None,
        tier_label_error_bounds: dict[str, dict[str, float]] | None = None,
    ) -> None:
        self.name = name
        self.report = report
        self.fallback = fallback
        self.monitor = monitor
        self.async_fallback = async_fallback
        self._code = code
        self._model = model
        self._novelty = novelty
        self._thresholds = thresholds
        self._rule_thresholds = rule_thresholds
        self._label_error_bounds = dict(label_error_bounds or {})
        self._tier_label_error_bounds = {
            tier: dict(bounds) for tier, bounds in (tier_label_error_bounds or {}).items()
        }
        self._data_hash = data_hash
        self._log = log
        self._disabled_tiers = disabled_tiers
        self._shadow_tasks: set[asyncio.Task[None]] = set()
        self._shadow_lock = Lock()
        self._shadow_limit = 32
        self._shadow_dropped = 0
        self._monitor_key = monitor_key or uuid4().hex
        self._normalization_version = normalization_version
        self._fallback_timeout: float | None = None
        self._on_fallback_error: Callable[[str, Exception], str] | None = None
        self._fallback_workers: _FallbackWorkers | None = None
        self._fallback_lock = Lock()

    def configure_fallback(
        self,
        *,
        timeout: float | None = None,
        on_fallback_error: Callable[[str, Exception], str] | None = None,
        max_concurrency: int = 4,
    ) -> None:
        """Set an optional timeout in seconds and a replacement-answer handler."""
        if timeout is not None and (not isfinite(timeout) or timeout <= 0):
            raise ValueError("Fallback timeout must be a positive, finite number of seconds.")
        if type(max_concurrency) is not int or max_concurrency < 1:
            raise ValueError("Fallback max_concurrency must be a positive integer.")
        with self._fallback_lock:
            if (
                self._fallback_workers is not None
                and self._fallback_workers.capacity != max_concurrency
            ):
                raise ValueError(
                    "Configure max_concurrency before the first timed synchronous fallback."
                )
            self._max_fallback_concurrency = max_concurrency
            self._fallback_timeout = timeout
            self._on_fallback_error = on_fallback_error

    def _call_fallback(self, teacher: Teacher, text: str) -> tuple[str, str | None]:
        try:
            with self._fallback_lock:
                timeout = self._fallback_timeout
                if timeout is not None and self._fallback_workers is None:
                    self._fallback_workers = _FallbackWorkers(
                        self.name, self._max_fallback_concurrency
                    )
                workers = self._fallback_workers
            if timeout is None or workers is None:
                return checked_answer(teacher(text)), None
            return checked_answer(workers.call(teacher, text, timeout)), None
        except Exception as exc:
            if self._on_fallback_error is None:
                raise
            return self._on_fallback_error(text, exc), type(exc).__name__

    async def _call_async_fallback(
        self, teacher: AsyncTeacher, text: str
    ) -> tuple[str, str | None]:
        try:
            return await asyncio.wait_for(teacher(text), timeout=self._fallback_timeout), None
        except Exception as exc:
            if self._on_fallback_error is None:
                raise
            return await asyncio.to_thread(self._on_fallback_error, text, exc), type(exc).__name__

    def _disabled(self, tier: str) -> bool:
        return tier in self._disabled_tiers or (
            self.monitor is not None and self.monitor.is_disabled(tier)
        )

    def _code_result(self, text: str) -> _CheapResult | None:
        return self._code_results([text])[0]

    def _code_results(self, texts: Sequence[str]) -> list[_CheapResult | None]:
        if not self.report.code_enabled:
            return [None] * len(texts)
        if self._rule_thresholds is not None:
            if self._model is None or self._novelty is None:
                raise ValueError("Gated rules require their model and novelty reference.")
            candidates = self._novelty.filter_rules(
                self._model, self._code, texts, self._rule_thresholds
            )
        else:
            candidates = [self._code.predict(text) for text in texts]
        results: list[_CheapResult | None] = []
        for candidate in candidates:
            if candidate is None:
                results.append(None)
            elif self._disabled("code"):
                # The model was certified outside the gated code partition.
                results.append((None, "fallback", None, None, "code_disabled_by_monitor"))
            else:
                results.append((candidate[0], candidate[1], None, None, None))
        return results

    def _predict_model(self, texts: Sequence[str]) -> list[_CheapResult]:
        if self._model is None or self._novelty is None or self._thresholds is None:
            return [(None, "fallback", None, None, "model_not_certified")] * len(texts)
        if self._disabled("model"):
            return [(None, "fallback", None, None, "model_disabled_by_monitor")] * len(texts)
        predictions, distances = self._novelty.signals(self._model, texts)
        results: list[_CheapResult] = []
        for text, prediction, distance in zip(texts, predictions, distances, strict=True):
            score = require_rule_familiarity(
                self._novelty.score(prediction, float(distance)),
                self._code,
                text,
                self._rule_thresholds,
            )
            reason = score.rejection(self._thresholds)
            results.append(
                (
                    score.label if reason is None else None,
                    "model",
                    score.confidence,
                    score.novelty_p,
                    reason,
                )
            )
        return results

    def _label_result(self, result: _CheapResult) -> _CheapResult:
        answer = result[0]
        if answer is not None and self._disabled("label:" + answer):
            return None, "fallback", None, None, "label_disabled_by_monitor"
        return result

    def _normalize(self, text: str) -> str:
        # Check here: artifacts embed the source of `normalize`, so it must not change.
        if not isinstance(text, str):
            raise TypeError(f"Pass the request text as a string, not {type(text).__name__}.")
        return normalize(text, version=self._normalization_version)

    def _cheap(self, text: str) -> _CheapResult:
        code = self._code_result(text)
        return self._label_result(code if code is not None else self._predict_model([text])[0])

    def _cheap_many(self, texts: Sequence[str]) -> list[_CheapResult]:
        code = self._code_results(texts)
        model_rows = [text for text, result in zip(texts, code, strict=True) if result is None]
        model = iter(self._predict_model(model_rows) if model_rows else ())
        return [
            self._label_result(result if result is not None else next(model)) for result in code
        ]

    def _route(self, text: str, *, replay: str | None = None, observe: bool = True) -> RouteResult:
        start = perf_counter()
        normalized = self._normalize(text)
        return self._finish_route(text, self._cheap(normalized), start, replay, observe)

    def _finish_route(
        self,
        text: str,
        result: _CheapResult,
        start: float,
        replay: str | None,
        observe: bool,
    ) -> RouteResult:
        answer, path, confidence, novelty, reason = self._label_result(result)
        if answer is not None:
            code_path = path if path in {"exact", "rule"} else None
            tier = "code" if code_path is not None else "model"
            shadowed = bool(
                observe and self.monitor is not None and self.monitor.sample(text, answer, tier)
            )
            return RouteResult(
                answer,
                tier,
                confidence,
                novelty,
                (perf_counter() - start) * 1000,
                code_path=code_path,
                shadowed=shadowed,
            )
        fallback_latency = None
        fallback_error = None
        if self.fallback is not None:
            fallback_start = perf_counter()
            answer, fallback_error = self._call_fallback(self.fallback, text)
            fallback_latency = (perf_counter() - fallback_start) * 1000
            if observe and self._log is not None and fallback_error is None:
                self._log(
                    text,
                    answer,
                    {
                        "source": "fallback",
                        "reason": reason,
                        "latency_ms": fallback_latency,
                    },
                )
        elif replay is not None:
            answer = replay
        elif self.async_fallback is not None:
            raise TypeError(
                "This step's LLM function is async, so route() cannot call it. "
                "Use `await step.aroute(text)`."
            )
        else:
            raise Abstain(reason or "no_local_answer")
        return RouteResult(
            answer,
            "fallback",
            confidence,
            novelty,
            (perf_counter() - start) * 1000,
            reason=reason,
            fallback_latency_ms=fallback_latency,
            fallback_error=fallback_error,
        )

    def route(self, text: str) -> RouteResult:
        """Route one request, e.g. `compiled.route("Where is my package?")`."""
        return self._route(text)

    @property
    def shadow_dropped(self) -> int:
        """Number of selected background samples dropped before dispatch."""
        with self._shadow_lock:
            return self._shadow_dropped

    def configure_shadow(self, *, max_pending: int) -> None:
        """Set the per-step limit on outstanding background observations."""
        if type(max_pending) is not int or max_pending < 1:
            raise ValueError("Shadow max_pending must be a positive integer.")
        with self._shadow_lock:
            self._shadow_limit = max_pending

    def _queue_shadow(self, observation: Coroutine[Any, Any, None]) -> bool:
        loop = asyncio.get_running_loop()
        with self._shadow_lock:
            if len(self._shadow_tasks) >= self._shadow_limit:
                observation.close()
                self._shadow_dropped += 1
                return False
            task = loop.create_task(observation)
            self._shadow_tasks.add(task)

        def done(result: asyncio.Task[None]) -> None:
            with self._shadow_lock:
                self._shadow_tasks.discard(result)
            if not result.cancelled() and (error := result.exception()) is not None:
                if self.monitor is not None:
                    self.monitor._count_failure()
                loop.call_exception_handler(
                    {"message": "Stepdown shadow observation failed", "exception": error}
                )

        task.add_done_callback(done)
        return True

    async def drain_shadow(self) -> None:
        """Wait for pending shadow observations on the current event loop."""
        loop = asyncio.get_running_loop()
        with self._shadow_lock:
            pending = [task for task in self._shadow_tasks if task.get_loop() is loop]
        if pending:
            await asyncio.gather(*pending, return_exceptions=True)

    def persist_monitor(self, database: str | Path) -> None:
        """Resume monitor state from a local SQLite log or dedicated database."""
        if self.monitor is None:
            raise ValueError("Configure a teacher and a nonzero shadow rate before persisting.")
        self.monitor._bind(ShadowStateStore(database), self._monitor_key)

    async def aroute(self, text: str) -> RouteResult:
        """Route asynchronously and schedule shadow work outside the request path."""
        start = perf_counter()
        result = await asyncio.to_thread(self._cheap, self._normalize(text))
        answer, path, confidence, novelty, reason = self._label_result(result)
        if answer is not None:
            code_path = path if path in {"exact", "rule"} else None
            tier = "code" if code_path else "model"
            shadow = (
                self.monitor._async_sample(
                    text,
                    answer,
                    tier,
                    self.async_fallback,
                    self._comparison_key,
                )
                if self.monitor is not None
                else None
            )
            shadowed = shadow is not None and self._queue_shadow(shadow)
            return RouteResult(
                answer,
                tier,
                confidence,
                novelty,
                (perf_counter() - start) * 1000,
                code_path=code_path,
                shadowed=shadowed,
            )
        if self.async_fallback is None:
            return await asyncio.to_thread(self._finish_route, text, result, start, None, True)
        fallback_start = perf_counter()
        answer, fallback_error = await self._call_async_fallback(self.async_fallback, text)
        fallback_latency = (perf_counter() - fallback_start) * 1000
        if self._log is not None and fallback_error is None:
            await asyncio.to_thread(
                self._log,
                text,
                answer,
                {
                    "source": "fallback",
                    "reason": reason,
                    "latency_ms": fallback_latency,
                },
            )
        return RouteResult(
            answer,
            "fallback",
            confidence,
            novelty,
            (perf_counter() - start) * 1000,
            reason=reason,
            fallback_latency_ms=fallback_latency,
            fallback_error=fallback_error,
        )

    def route_batch(self, texts: Iterable[str]) -> list[RouteResult]:
        """Route in order, vectorizing model inference across requests."""
        if isinstance(texts, str):
            raise TypeError("Pass a list of requests, or use route() for a single one.")
        texts = list(texts)
        start = perf_counter()
        proposals = self._cheap_many([self._normalize(text) for text in texts])
        results = []
        for text, proposal in zip(texts, proposals, strict=True):
            _, path, _, _, _ = proposal
            tier = "code" if path in {"exact", "rule"} else "model"
            if path != "fallback" and self._disabled(tier):
                proposal = (None, "fallback", None, None, f"{tier}_disabled_by_monitor")
            results.append(self._finish_route(text, proposal, start, None, True))
        return results

    def _comparison_key(self, answer: str) -> str:
        return answer

    def __call__(self, text: str) -> str:
        """Return only a label, e.g. `compiled("Where is my package?")`."""
        return self.route(text).answer

    def save(self, directory: str | Path) -> None:
        """Save a portable artifact, e.g. `compiled.save("build/tickets")`."""
        from .artifact import save

        save(self, directory)
