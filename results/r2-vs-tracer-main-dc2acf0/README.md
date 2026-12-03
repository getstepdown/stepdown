# Current-main TRACER comparison

Dev only, label-as-teacher; API $0. Pinned main
`dc2acf02346d62e803d7d75ff403db31ae83cdf1`, including merged #37.

- [Actual accepted-test error versus target](accepted-error.md).
- [Per-seed unseen-class and subset-to-full novel-input failures](novel-class.md).
- [TRACER seed audit](../dev/r2-tracer-seed-audit/summary.md): old stable-order
  IID repetitions are one effective split; these new profiles use explicit
  paired input-order seeds and retain internal model RNG42.
- [Fresh full-size cache equivalence check](../dev/r2-main-cache-validation/summary.md).

Rows remain pending until actual completed checkpoints exist. All three outer
seeds share held-out datasets, so seed variation is not independent new data.
Historical frozen-core reports are [separate](../r2-vs-tracer/README.md).
