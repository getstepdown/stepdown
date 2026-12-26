"""Teacher wrapper and decorator."""

from __future__ import annotations

from collections.abc import Awaitable, Callable, Iterable, Mapping
from functools import update_wrapper
from inspect import isawaitable, iscoroutine, iscoroutinefunction
from pathlib import Path
from time import perf_counter
from typing import TYPE_CHECKING, Any, cast

from .probabilities import KEY, Answer
from .store import LogStore, Record, open_store

if TYPE_CHECKING:
    from .runtime import CompiledStep

Teacher = Callable[[str], str]
AsyncTeacher = Callable[[str], Awaitable[str]]
Pairs = Iterable[tuple[str, str]]


def is_async(fn: object) -> bool:
    """Whether calling `fn` returns a coroutine, for example `is_async(client_call)`."""
    return iscoroutinefunction(fn) or iscoroutinefunction(getattr(fn, "__call__", None))  # noqa: B004


def split_teacher(
    fallback: Teacher | AsyncTeacher | None, async_fallback: AsyncTeacher | None
) -> tuple[Teacher | None, AsyncTeacher | None]:
    """Move an async function passed as `fallback` to the async path."""
    if fallback is None or not is_async(fallback):
        return cast("Teacher | None", fallback), async_fallback
    if async_fallback is not None:
        raise ValueError("Both LLM functions are async. Pass one of them.")
    return None, cast(AsyncTeacher, fallback)


def checked_answer(answer: str) -> str:
    """Refuse an unawaited result instead of returning it as an answer."""
    if isawaitable(answer):
        if iscoroutine(answer):
            answer.close()
        raise TypeError(
            "The LLM function returned a coroutine. Define it with `async def` and use "
            "`await step.aroute(text)`."
        )
    return answer


class Step:
    """Wrap a text classifier and record teacher responses in a local log.

    Example:
        `classifier = Step("tickets", lambda text: "billing", "tickets.jsonl")`
    """

    def __init__(
        self,
        name: str,
        fn: Teacher | AsyncTeacher,
        store: str | Path | LogStore | None = None,
        redact: Callable[[str], str] | None = None,
    ) -> None:
        if not name.strip():
            raise ValueError("A step name is required.")
        self.name = name
        self._teacher = fn
        self._redact = redact
        if store is None:
            if name in {".", ".."} or "/" in name or "\\" in name:
                raise ValueError(
                    "Provide an explicit log path for names containing path separators."
                )
            store = Path(".stepdown") / f"{name}.jsonl"
        self._store = open_store(store) if isinstance(store, (str, Path)) else store

    @property
    def store(self) -> LogStore:
        """Return the backing store, for example `len(classifier.store)`."""
        return self._store

    def _make_record(
        self,
        text: str,
        answer: str,
        meta: dict[str, object] | None = None,
    ) -> Record:
        if self._redact is not None:
            text = self._redact(text)
        if isinstance(answer, Answer):
            meta = {**(meta or {}), KEY: answer.probabilities}
            answer = str.__str__(answer)
        return Record(text, answer, meta={} if meta is None else meta)

    def _log(self, text: str, answer: str, meta: dict[str, object]) -> None:
        self._store.append(self._make_record(text, answer, meta))

    def __call__(self, text: str) -> Any:
        """Call the teacher on raw text and log a successful answer.

        If the teacher is async, this returns a coroutine: `await classifier(text)`.
        """
        if is_async(self._teacher):
            return self._acall(text)
        start = perf_counter()
        answer = checked_answer(cast(Teacher, self._teacher)(text))
        self._log(text, answer, {"latency_ms": (perf_counter() - start) * 1000})
        return answer

    async def _acall(self, text: str) -> str:
        start = perf_counter()
        answer = await cast(AsyncTeacher, self._teacher)(text)
        self._log(text, answer, {"latency_ms": (perf_counter() - start) * 1000})
        return answer

    def record(self, pairs: Pairs) -> None:
        """Bulk import teacher pairs, for example `classifier.record([("refund", "billing")])`.

        Use `Answer(label, probabilities)` as the label to log probabilities too.
        """
        self._store.extend(self._make_record(text, label) for text, label in pairs)

    def compile(
        self,
        target_error: float = 0.01,
        confidence: float = 0.95,
        calib_fraction: float = 0.3,
        shadow_rate: float = 0.02,
        seed: int = 0,
        *,
        embedding_model: str | Path | None = None,
        encoding_cache: str | Path | None = None,
        output_schema: Mapping[str, Any] | None = None,
        certification: str = "joint",
        field_errors: Mapping[str, float] | None = None,
        async_fallback: AsyncTeacher | None = None,
        use_probabilities: bool = True,
    ) -> CompiledStep:
        """Compile the log, for example `classifier.compile(target_error=0.03, seed=7)`."""
        from .compiler import compile_step

        return compile_step(
            self.name,
            self.store,
            self._teacher,
            target_error,
            confidence,
            calib_fraction,
            shadow_rate,
            seed,
            embedding_model=embedding_model,
            encoding_cache=encoding_cache,
            output_schema=output_schema,
            certification=certification,
            field_errors=field_errors,
            async_fallback=async_fallback,
            use_probabilities=use_probabilities,
            log=self._log,
        )


def step(
    name: str,
    store: str | Path | LogStore | None = None,
    *,
    redact: Callable[[str], str] | None = None,
) -> Callable[[Teacher | AsyncTeacher], Step]:
    """Decorate a teacher, for example `@step("tickets", store="tickets.jsonl")`."""

    def decorate(fn: Teacher | AsyncTeacher) -> Step:
        wrapper = Step(name, fn, store, redact)
        update_wrapper(wrapper, fn, updated=())
        return wrapper

    return decorate
