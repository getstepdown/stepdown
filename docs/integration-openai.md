# OpenAI classification with Step

Run `python examples/09_openai_sdk.py`. The adapter uses the documented
[Responses request](https://developers.openai.com/api/reference/resources/responses/methods/create)
and strict JSON-schema enum output. Its model must be supplied explicitly; the
offline example names a mock rather than suggesting a paid run. It records
synthetic labels, compiles and asserts a local route with API spend $0.

Only an injected mock is accepted. The SDK is optional, with no live client
creation on import, and `store=False` is part of the mocked request. Incomplete
responses, refusals, malformed JSON and labels outside the vocabulary fail
instead of becoming dataset labels. This exercise measures neither real-provider
teacher quality nor API latency. No real-provider execution path is enabled.
