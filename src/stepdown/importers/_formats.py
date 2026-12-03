"""Adapters for documented provider exports and trace schemas."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any


class BadRow(ValueError):
    """A sanitized, countable row failure."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(reason.replace("_", " "))


@dataclass(frozen=True)
class Turn:
    text: Any
    answer: Any
    step: Any = None
    prompt: Any = None
    teacher: Any = None
    timestamp: Any = ""
    prompt_identity: Any = None


def field(value: Any, path: str) -> Any:
    """Read a dotted object path with optional signed list indices."""
    if isinstance(value, dict) and path in value:
        return value[path]
    for part in path.split("."):
        value = decoded(value)
        match = re.fullmatch(r"([^.[\]]+)((?:\[-?\d+\])*)", part)
        if match is None:
            raise BadRow("invalid_field_path")
        try:
            if not isinstance(value, dict):
                raise BadRow("missing_field")
            value = value[match[1]]
            for index in re.findall(r"\[(-?\d+)\]", match[2]):
                value = decoded(value)
                if not isinstance(value, list):
                    raise BadRow("missing_field")
                value = value[int(index)]
        except (KeyError, IndexError) as exc:
            raise BadRow("missing_field") from exc
    return value


def object_row(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise BadRow("expected_object")
    return value


def decoded(value: Any) -> Any:
    if isinstance(value, str) and value.lstrip().startswith(("{", "[")):
        try:
            return json.loads(value)
        except (ValueError, RecursionError):
            pass
    return value


def text_blocks(value: Any) -> str:
    if isinstance(value, str):
        return value
    if not isinstance(value, list):
        raise BadRow("missing_text")
    result = []
    for item in value:
        block = object_row(item)
        kind = block.get("type")
        if kind in ("tool_use", "tool_call", "tool_result", "tool_call_response"):
            raise BadRow("tool_use")
        if kind in ("text", "input_text", "output_text"):
            text = block.get("text", block.get("content"))
            if not isinstance(text, str):
                raise BadRow("missing_text")
            result.append(text)
    if not result:
        raise BadRow("missing_text")
    return "\n".join(result)


def message_text(message: dict[str, Any]) -> str:
    if message.get("tool_calls"):
        raise BadRow("tool_use")
    if message.get("refusal"):
        raise BadRow("refusal")
    return text_blocks(message.get("content", message.get("parts")))


def messages(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        raise BadRow("missing_messages")
    return [object_row(item) for item in value]


def last_user(value: Any) -> str:
    for message in reversed(messages(value)):
        if message.get("role") == "user":
            return message_text(message)
    raise BadRow("missing_user_message")


def system(value: Any) -> list[Any]:
    return [
        m.get("content", m.get("parts"))
        for m in messages(value)
        if m.get("role") in ("system", "developer")
    ]


def check_stop(response: dict[str, Any]) -> None:
    stop = response.get("stop_reason", response.get("finish_reason"))
    if stop in ("refusal", "content_filter"):
        raise BadRow("refusal")
    if stop in ("length", "max_tokens"):
        raise BadRow("max_tokens")
    if stop in ("tool_calls", "tool_use", "function_call"):
        raise BadRow("tool_use")


def chat(row: dict[str, Any], anthropic: bool = False) -> Turn:
    request = object_row(decoded(row.get("request", row)))
    history = request.get("messages", row.get("messages"))
    response = decoded(row.get("response", row))
    if anthropic:
        reply = object_row(response)
        check_stop(reply)
        answer = text_blocks(reply.get("content"))
    elif isinstance(response, str):
        answer = response
    else:
        reply = object_row(response)
        choices = reply.get("choices", row.get("choices"))
        if choices is None and "response" in row and "content" in reply:
            check_stop(reply)
            answer = message_text(reply)
        elif choices is None and "response" in row:
            answer = row["response"]
        elif choices is None:
            answer = message_text(
                next((m for m in reversed(messages(history)) if m.get("role") == "assistant"), {})
            )
        else:
            if not isinstance(choices, list) or len(choices) != 1:
                raise BadRow("ambiguous_choices")
            choice = object_row(choices[0])
            check_stop(choice)
            answer = message_text(object_row(choice.get("message")))
    model = (
        response.get("model", request.get("model"))
        if isinstance(response, dict)
        else request.get("model")
    )
    return Turn(
        last_user(history),
        answer,
        row.get("step_id"),
        request.get("system") if anthropic else system(history),
        model,
        row.get("ts")
        or row.get("timestamp")
        or (response.get("created") if isinstance(response, dict) else ""),
    )


def trace(
    row: dict[str, Any], langfuse: bool, input_path: str | None, output_path: str | None
) -> Turn:
    identity: tuple[Any, ...]
    if langfuse:
        if row.get("type") not in (None, "GENERATION", "generation"):
            raise BadRow("non_generation")
        source, target = decoded(row.get("input")), decoded(row.get("output"))
        identity = (
            row.get("prompt_name", row.get("promptName")),
            row.get("prompt_version", row.get("promptVersion")),
        )
        model = row.get("provided_model_name", row.get("providedModelName"))
    else:
        if row.get("error") or row.get("status") == "error":
            raise BadRow("failed_run")
        if row.get("run_type") not in (None, "llm"):
            raise BadRow("non_generation")
        source, target = decoded(row.get("inputs")), decoded(row.get("outputs"))
        identity = ()
        model = target.get("model") if isinstance(target, dict) else None

    prompt = []

    if input_path is not None:
        text = field(row, input_path)
    elif isinstance(source, dict) and "messages" in source:
        text = last_user(source["messages"])
        prompt.extend(system(source["messages"]))
    elif isinstance(source, list):
        text = last_user(source)
        prompt.extend(system(source))
    else:
        text = source
    if output_path is not None:
        answer = field(row, output_path)
    elif isinstance(target, dict) and "choices" in target:
        answer = chat(
            {"messages": [{"role": "user", "content": "unused"}], "response": target}
        ).answer
    elif isinstance(target, dict) and "content" in target:
        check_stop(target)
        answer = message_text(target)
    else:
        answer = target
    timestamp = row.get("start_time") or row.get("startTime") or row.get("timestamp")
    return Turn(text, answer, row.get("name"), prompt, model, timestamp, identity)


def otlp_value(value: dict[str, Any]) -> Any:
    if "arrayValue" in value:
        items = object_row(value["arrayValue"]).get("values")
        return [otlp_value(item) for item in messages(items)]
    if "kvlistValue" in value:
        items = object_row(value["kvlistValue"]).get("values")
        return otlp_attributes(messages(items))
    return next(iter(value.values()), None)


def otlp_attributes(items: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        item["key"]: otlp_value(item["value"])
        for item in items
        if isinstance(item.get("key"), str) and isinstance(item.get("value"), dict)
    }


def otel(row: dict[str, Any]) -> Turn:
    attrs = row.get("attributes", row)
    if isinstance(attrs, list):
        attrs = otlp_attributes(messages(attrs))
    attrs = object_row(attrs)
    incoming = decoded(attrs.get("gen_ai.input.messages"))
    outgoing = messages(decoded(attrs.get("gen_ai.output.messages")))
    if len(outgoing) != 1:
        raise BadRow("ambiguous_choices")
    check_stop(outgoing[0])
    instructions = decoded(attrs.get("gen_ai.system_instructions"))
    return Turn(
        last_user(incoming),
        message_text(outgoing[0]),
        attrs.get("gen_ai.prompt.name"),
        instructions or system(incoming),
        attrs.get("gen_ai.request.model"),
    )


def detected(row: dict[str, Any]) -> str | None:
    if "attributes" in row or "gen_ai.input.messages" in row:
        return "otel"
    if "inputs" in row and "outputs" in row:
        return "langsmith"
    if "input" in row and "output" in row:
        if any(key in row for key in ("trace_id", "traceId", "prompt_name", "promptName")):
            return "langfuse"
        return "native"
    request = row.get("request", row)
    response = row.get("response", row)
    if isinstance(request, dict) and "messages" in request:
        return "anthropic" if isinstance(response, dict) and "stop_reason" in response else "openai"
    return None
