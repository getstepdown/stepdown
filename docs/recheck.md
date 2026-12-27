# After you change the prompt or model

A certificate covers one LLM setup: one model and one prompt. Edit the prompt, move
to a new model version or a quantized copy, and the old bound no longer applies.
Sometimes the local answers are still fine. Sometimes even a new order of the labels
in the prompt breaks them. `stepdown recheck` tells you which case you have before
you relabel a whole log and compile again.

## Run it

1. Take a random sample of recent requests. Do not reuse the logs you compiled from.
2. Answer them with the new prompt or model, and save the pairs in any
   [format Stepdown reads](audit.md).
3. Test the artifact you already have:

```sh
stepdown recheck build/ticket-intent --data new-answers.jsonl
```

```text
Holds: at most 1.57% of local answers differ, at 95% confidence. You can keep this artifact.
400 of 400 requests were answered locally. 2 of those answers (0.50%) differ from the LLM, against a 5.00% budget.
Most common differences (local answer -> LLM answer):
  billing -> other: 1
  shipping -> other: 1
```

The command exits with 0 if the artifact holds and 1 otherwise, so a deploy script can
stop on it. `--json` prints the numbers. In Python, call
`sd.recheck(compiled, pairs)` and read `.verdict`.

## The three answers

| Verdict | Meaning | What to do |
|---|---|---|
| `holds` | The upper bound on disagreement fits the budget. | Keep the artifact. |
| `broken` | The lower bound is over the budget. | Log answers from the new setup and compile again. |
| `unclear` | Too few local answers to tell. | It says how many more you need if the rate stays the same. |

Only requests that the artifact answers locally count. With no disagreement, you need
59 of them at a 5% budget, 99 at 3% and 299 at 1%, all at 95% confidence.

## What the test covers

The artifact is fixed before you look at the new answers, so one exact binomial test
is enough: `holds` is wrong at most 5% of the time at 95% confidence. This needs a
random sample of traffic, as in [the guarantee](guarantee.md).

Decide the sample size first. If you keep adding answers and testing until it passes,
the 5% no longer holds. To allow a second look, split it: use
`--confidence 0.975` for both.

If you serve the new setup with an old artifact that holds, keep the
[shadow monitor](monitoring.md) on, with the new setup as its LLM.
