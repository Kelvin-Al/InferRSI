# EPD catalog sync verification

The branch was integrated with main at `b262f684a93355b1c7aaed5d7e419b7430a27ef8`. The conflict resolution regenerated the catalog inputs, provenance and coverage view. The EPD case sources and its targeted tests retain their previous bytes.

115 targeted tests passed. An isolated wheel built at the new head found and opened the same case revision. The Windows base/head comparison reproduced the same five pytest events and the same 183 Ruff diagnostics.

- [Current-head validation](validation.json)
- [Baseline comparison](baseline-comparison.json)
