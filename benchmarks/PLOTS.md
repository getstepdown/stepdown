# Benchmark plot assets

The report renderer writes transparent `*-light.svg` and `*-dark.svg` files.
Use the dark SVG on dark surfaces; text and series colors are chosen separately
for each theme. Existing unqualified `.svg` and `.png` paths remain light-theme
aliases. SVG text stays selectable, and captions retain the teacher/dev status.

Coverage plots separate scenarios into panels with a shared legend: percentage
error targets for size curves, or training-log counts for epsilon curves. Axes
show percentages and short log counts. Error bars retain the existing mean and
sample standard deviation across seeds at each exact scenario/size/budget.
Full-pool sizes may differ by seed; nearby sizes are not silently averaged.
CLINC150's official full test includes an OOS-prior shift; the official-split
panel does not assert strict IID or a shift guarantee.

The current-main Banking77 and CLINC150 matrix size plots are regenerated in
this PR, including both themes. The README can use the `coverage-vs-size-light.svg`
and `coverage-vs-size-dark.svg` siblings in each study folder for the README
`<picture>` element. README.md and its hero assets are untouched.

Regenerate plots only, from existing aggregate CSVs and recorded metadata:

```sh
python -m benchmarks.plots \
  results/dev/r2-main-dc2acf0/c/banking77-matrix \
  results/dev/r2-main-dc2acf0/c/clinc150-matrix \
  --plots coverage-vs-size
```

Omit `--plots` to regenerate all three report figures, including coverage versus
error budget and modeled savings versus added error. This command only renders
existing measurements. It never fits a model, labels data, or calls a provider;
it leaves CSVs and metadata unchanged. Unsupported/unscored studies are rejected.
Historical plots elsewhere remain historical until explicitly regenerated.
