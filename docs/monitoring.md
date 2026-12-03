# Monitoring and drift

The runtime contract accepts `shadow_rate` during compile. A random subset of
cheap answers is checked against the fallback teacher; disagreements should
update tier health and eventually disable a failing tier. Those calls cost money
even when the cheap answer was served. Use the same teacher model/prompt version
or explicitly treat the change as drift.

`examples/04_monitoring.py` uses an offline teacher, full shadow sampling and
an intentional label change. It requires a cheap route before drift, then
observes the actual core disabling that tier and using fallback. A failure to
accept or disable raises an error instead of presenting a simulated success.

The merged runtime checks shadows synchronously by default. Inspect
`compiled.monitor.stats(tier)` and `compiled.monitor.is_disabled(tier)`; attach
`compiled.monitor.on_disable` for alerts. A dispatcher can schedule checks
asynchronously, in which case the application must manage outstanding work.
The example uses the default synchronous behavior.

Before deployment, inspect accepted counts, disagreement, disabled tiers,
fallback volume, teacher version and shadow cost. Low traffic may provide too
little evidence for timely drift detection. Account for response delays, process
restarts and multiple workers. Monitor state is local to the process; saved artifacts carry disabled-tier
flags, while durable multi-worker monitoring is future work. Recompile using fresh representative logs after drift.

The merged monitor disables a tier only when a **lower** confidence bound on
its disagreement exceeds epsilon: evidence of degradation. It checks complete,
non-overlapping windows and spends delta across successive looks using
`delta / (look * (look + 1))`. A high upper bound from too little data does not
trigger disable. The former implementation did disable healthy tiers; a later core change
replaced that policy. The example now checks a healthy phase before adding drift.

This can detect drift slowly at low shadow rates. Restarting a monitor resets its
look counter and confidence allowance; saved disabled flags do not preserve the
full statistical history. Multiple workers need coordinated state to claim a
single lifetime alarm budget. Recompile after investigating an alarm.
