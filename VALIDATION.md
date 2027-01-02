# Local validation

## Version 0.1.0 baseline

Python 3.12.16, 11 unittest test methods with subcases, all passed. Synthetic CSV:
- one decision-changing inconsistency (two-sided t(30)=2.00, reported .027);
- three compatible results;
- one alpha-rounding ambiguity;
- one unverified adjustment.

An additional exploratory independent numerical cross-check used a pre-existing SciPy installation in the test environment (not a runtime dependency). Across 666 synthetic combinations of t/z/chi-square/F, statistic values, degrees of freedom and tails, 641 returned a numeric result and were compared, 25 extreme values returned unverified. All 641 comparisons met the test thresholds: absolute error no more than 1e-8 and relative error no more than 1e-5 for expected probability below 1e-8. Largest observed absolute error 4.103e-9 at t=-0.01 with df=1,000,000. These finite checks are not a proof of numerical accuracy over all inputs. Test vectors include closed-form special cases and independently calculated references. No clinical data, real manuscript, network calls, installation or deployment was involved.


## Version 0.2.0 candidate

21 unittest methods passed (11 existing numerical/CLI tests, 10 headless GUI data-model tests). The numerical source is unchanged except for the version string. The synthetic six-row file produces identical row numbers, status, p values, rounding intervals and reason codes in CLI and GUI. Review-only returns rows 1, 4, 6; all rows are preserved for export. Additional cases: exact displayed precision, TSV/BOM, blank line handling, invalid or duplicate header, malformed quote/row, NaN and unsupported adjustment, formula-looking text not echoed, 5,000-row success and 5,001-row rejection, text-length limit, cancellation without partial results, exclusive creation including existing symlink rejection, empty-export refusal. Python 3.12.16 with Tk 9.0 import succeeded but no DISPLAY was available, so the GUI launch returned the documented CLI fallback with exit 2. The actual graphical window, keyboard/clipboard and file dialog are unverified. No network, real clinical data, patient information or private manuscript input was used.

## 0.3.0-rc.1 release candidate

The behavior-equivalent prototype passed 37 unittest methods (21 baseline + 16 workflow regressions) on Windows Python 3.11.9 and Linux. The added cases cover synthetic 4, 7 and 192 records (192 total, 128 review-required), boundary/form inputs, quoted text, physical source line spans, precision, report-as-input rejection, reset, scopes and exclusive writes. The current staging artifact repeats the same numerical and behavioral tests. No numerical method changes were made apart from the version string.

Windows Tk 8.6.12 hidden-widget checks in the precursor: 16 passed, including actual button actions, counts, selection-copy control, Ctrl+C binding existence, pagination and scoped file output. Clipboard and native file picker were mocked. Actual keyboard/OS clipboard integration, visible layout, native dialog interaction and macOS remain unverified. No patient data. This is numerical screening, not a determination of clinical validity, misconduct, or correctness of the original statistical method.

Stable-release manual gate: in an available (not actively used) desktop, paste examples/p1_four.csv, audit 4 total/2 review, copy selected/filtered/all (1/2/4 rows) using native clipboard and keyboard, cancel then use native save dialogs for new 2/4-row CSVs, re-open them, check refusal to overwrite, Clear to 0, and re-paste a result report (must redirect to original eight fields). Test minimum window size, keyboard navigation, and pagination with 192 synthetic records. A skipped graphical test is not a passed user-interface test.
