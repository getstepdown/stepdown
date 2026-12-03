# Current-main cache equivalence

Dev only, label-as-teacher; API $0.

Pinned main dc2acf02346d62e803d7d75ff403db31ae83cdf1 includes #37. Full Banking77, 9978 training rows, 3080 held-out requests, epsilon1%, seed0, same Mac and 15 threads. Fresh CLI processes with and without the disk encoding cache produced exactly identical full compile reports (including thresholds) and all held-out answer/tier pairs. Cache remains enabled for the new study. Machine and ONNX CPU provider are recorded in summary.json.
