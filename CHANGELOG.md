# Changelog

## 0.3.0-rc.1

- Reset counts/results/page on Clear and input edits.
- Scope and count for input/selected/filtered/all copying; filtered and all-result CSV saves.
- Distinguish input and result reports; explain why 2.00 and 2 can differ in rounding assessment.
- Add physical source line span to GUI output; existing CLI and Python helper APIs keep six fields.
- 16 synthetic regressions added; previous 21 retained. Numerical algorithms unchanged. Native clipboard, visible GUI and native dialog are not yet verified.


## 0.2.0

- Added optional bilingual (English/Japanese controls) offline Tkinter paste-and-review interface for CSV and spreadsheet TSV. The original statistical engine is unchanged.
- Added result totals and review-only filter, paginated display, cancellation, and exclusive creation of a local CSV containing all audit results.
- Added strict GUI input headers, batch size limits, input-change invalidation and fixed error messages that do not echo arbitrary data.
- Added 10 headless data-model tests while retaining all 11 original tests (21 passed locally). Actual GUI/clipboard operation remains unverified where no graphical display is available; CLI remains supported.
- Updated CLI version string and documentation.

## 0.1.0

- Initial offline numerical CLI with rounding-aware p-value consistency checks, synthetic examples and tests.
