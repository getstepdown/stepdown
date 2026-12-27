# Monitoring and drift

The compile-time bound assumes traffic keeps looking like your logs. Monitoring is
the check for when it stops. A random share of local answers (`shadow_rate`, 2% by
default) is also sent to your LLM, and a route or label that clearly disagrees too
often is switched off. Those checks are real LLM calls, so they cost money. Use the
same model and prompt version as the logs. If you plan to change either one,
[test the artifact first](recheck.md).

## Watch it

```python
compiled.monitor.stats("model")          # samples, disagreements and bound for one route
compiled.monitor.is_disabled("model")    # also "code", or "label:<answer>"
compiled.monitor.on_disable = alert      # your function, called with the key and details
```

`route` runs the check before it returns. `aroute` runs it in the background; call
`await compiled.drain_shadow()` at shutdown.

If your LLM is down when a check runs, the caller still gets the local answer.
`compiled.monitor.failed_checks` counts these failures. Alert on it, because drift
goes unnoticed while checks fail.

`examples/04_monitoring.py` runs the whole cycle offline: a healthy phase, a
deliberate label change, then the route switching off and requests going to the LLM.

## Keep the history

By default the counts live in memory and are lost on restart. To keep them, and to
share them between workers, attach a SQLite file before serving:

```python
compiled.persist_monitor("requests.sqlite")
```

Call it again with the same file after loading the same artifact. Without it, each
process starts its own count, and only the switched-off flags are saved with an
artifact.

## When it switches something off

A route is switched off when a **lower** confidence bound on its disagreement exceeds
the budget, so it takes evidence that something is wrong. A high upper bound from too
little data does not trigger it. A label is switched off when its lower bound exceeds
the higher of the budget and the bound that label had at compile time.

The monitor looks at complete, separate windows of samples and splits its false-alarm
allowance over them, using `delta / (look * (look + 1))` at each look. At a 1% budget
a window is 299 samples, so at a 2% shadow rate the first look comes after about
15,000 local answers.

This is slow at low shadow rates. Rare labels can need tens of thousands of requests
before anything can be concluded ([measured cases](limitations.md)). Before you
deploy, check the expected number of samples per week, and watch fallback volume
and LLM version next to the monitor. After an alarm, find the cause and recompile on
fresh logs.
