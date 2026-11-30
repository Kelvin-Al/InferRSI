# EPD CI repair validation

Candidate: `8d887094a14bd345e17afdb5820e0ba43f44b518`.
Upstream main: `647d8691f056977cddca497d95e85c15856e6da7`.
Previous PR head: `65fe939df5f6c965e1f02321ea881b4022c8651f`.

The candidate incorporates current main without a Git merge conflict. Its
repair commit changes only the SearchSpace coordinate index, the installed
resource count, and the empty-reference audit fixture. EPD case Markdown,
source JSON, and casebook registration bytes are unchanged.

## Results

- `targeted.xml`: 245 passed, seven deselected. These seven Windows directory
  rename failures also fail on current main; `focused.xml` retains the
  unfiltered run (245 passed, seven failed).
- `related.xml`: a broader Knowledge/apps selection reports 1,910 passed,
  15 failed, eight skipped and ten errors. This is not the entire repository
  test suite. Every failing node reproduces in the retained main-baseline
  selections (`base-platform.xml`, `base-extra.xml`, `base-mlx.xml`).
- All three generator checks pass. Compiled catalog inputs are regenerated
  from the unchanged committed source pin `17f7adc21158f34dae1f2c4978505a9f707366b3`;
  the SearchSpace coordinate index is independently regenerated and checked.
- Changed-file Ruff and `git diff --check` pass. Full-tree Ruff reports the
  same 203 F811 diagnostics on candidate and main; see `ruff-comparison.json`.
- `clean-wheel-report.json` records detached checkout, measured HEAD, empty
  pre-build status including ignored/untracked files, committed-file byte
  comparisons, build dependency versions, sdist/wheel identities, a fresh
  core installation outside the checkout, the complete installed-package
  checker, and actual EPD `find`/`read` with matching bundle revision.
- All 779 installed resources match the checkout. The wheel's EPD Markdown
  and JSON also match the source and reader bytes.

Environment: Windows, Python 3.14.6, pytest 9.0.3, Ruff 0.15.1.
The published text is a redacted copy: local paths use labelled placeholders
and JUnit hostname attributes are omitted. Text line endings are LF, and
trailing whitespace in diagnostic logs/XML is normalized. File digests in `SHA256SUMS.json`
identify the retained copies.

## Reproduction and limits

`commands.json` lists local check selections. `verify_clean.py` accepts a
local Git checkout, the full candidate SHA, and a new short work directory.
It builds both sdist and wheel explicitly from that clean source checkout.
The first default build (wheel extracted from sdist) hit Windows path-length
limits; `first-build-path-limit.log` retains that failure. The successful
retry and its actual command are retained separately.

These are author-executed CPU and package checks, not independently reproduced
checks. They do not establish a passing Linux Python 3.10/3.11 Review CI run.
Any hosted run is linked separately from the PR. No GPU or Agent experiment
was rerun, and formal serving-campaign acceptance remains INCONCLUSIVE.
