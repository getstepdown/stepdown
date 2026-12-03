# Anthropic classification with Step

Run `python examples/08_anthropic_sdk.py`. It wraps a mocked
`client.beta.messages.create` call with `Step`, records synthetic logs, compiles
at 2%, and asserts a local route. It creates no SDK client, reads no credential
and refuses non-mock clients to keep this example offline.

The request follows [official structured outputs](https://platform.claude.com/docs/en/build-with-claude/structured-outputs):
`output_config.format` contains a required enum label; `effort` is low,
`claude-opus-5-5` is the example default, and output has 2,048-token
headroom. Refusal or truncation stops without retry or label substitution.
Fallback blocks discard earlier partial text before parsing the final answer.
This validates integration shape with fake responses, not the quality or cost
of a live model. Keep prompt/model/schema versions together when logging a step.
