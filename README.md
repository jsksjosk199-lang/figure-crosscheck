# Figure Crosscheck

**Catch stale numbers in a Markdown report before readers do.**

A number can survive several rewrites after its source table changes. Connect each reviewable figure to a named CSV row. Review differences at the exact Markdown line, with the source beside it.

## Try it

Run from the repository root with Python 3.10 or later.

```shell
python skills/figure-crosscheck/scripts/figure_crosscheck.py examples/report.md examples/figures.json --root examples
```

The demo confirms 1,200 signups. It flags the published 39.2% gross margin against 38.793% in the CSV and exits 1. Edit a copy of the example to 38.8% and rerun with the same map to see both claims pass under its declared rounding tolerance. Add `--format json` for machine-readable evidence.

## Use it with an agent

Copy `skills/figure-crosscheck/` into your client's skills directory. Provide the draft and frozen source tables. Ask “Check our release figures against these CSV exports and tell me which numbers have drifted.” The [map format](skills/figure-crosscheck/references/map.md) covers decimal and percentage sources.

Checks run offline with Python's standard library. Scope is limited to marked figures, exact local source rows, and numeric agreement. Exit 0 means all mapped figures passed, 1 means an assertion failed, and 2 means the inputs could not be loaded.

## Related checks

- [Artifact Acceptance](https://github.com/jsksjosk199-lang/artifact-acceptance) — Check that your report and source files arrive together and verify their bytes against a trusted receipt.
- [Source Trace](https://github.com/jsksjosk199-lang/source-trace) — Check whether claims and quotations still match their frozen text sources.

```shell
python -m unittest discover -s tests -v
```
