# Why is my coverage low?

```sh
stepdown why .stepdown/tickets.jsonl --target-error 0.01 --embedding-model bge-small
```

The command cross-validates a local model on your log and tells you which of four
things is in the way:

| What it finds | What it means | What to do |
| --- | --- | --- |
| Too few rows | The certificate needs a minimum number of held-out answers, even with no disagreements. | Log more traffic, or raise the budget. |
| Class-balanced log | Many labels have exactly the same count. The bound would describe that mix, not your traffic. | Compile on a random sample of traffic. |
| The LLM is unsure | Disagreement piles up on requests where the LLM's own probability was split. | Define labels more clearly, or merge labels that overlap. |
| Contradictions | The same input got different answers. | Use temperature 0 and a fixed prompt. |

It also warns about labels that differ only in spelling (`Refund` and `refund`) and
about outputs that look like free text. The LLM-is-unsure check needs [logged label probabilities](probabilities.md). Greedy
decoding (temperature 0) makes an LLM repeat itself, but it does not make it sure:
the split requests are still the ones a local model gets wrong.

These are out-of-fold estimates, not certificates. In Python, use
`sd.diagnose_log(records, target_error=0.01)`; add `--json` for scripts.
