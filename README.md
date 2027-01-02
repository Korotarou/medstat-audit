# MedStat Audit — version 0.3.0-rc.1

**Release candidate.**

A small, offline Python CLI for checking whether a reported p-value is compatible with a **specified** t, z, chi-square, or F statistic. Designed for research manuscript preparation, not clinical decision-making. It neither reads clinical records nor calls an API. All examples are synthetic.

> MIT-licensed research utility. No claim of adoption, deployment, peer review, or OSS-program eligibility is made.

[日本語 README](README.ja.md) · [License](LICENSE) · [Validation](VALIDATION.md)

## Quick start (Python 3.10+)

```sh
python medstat_audit.py examples/synthetic.csv
python medstat_audit.py examples/synthetic.csv --output audit-new.csv
python -B -m unittest discover -s tests -v
```

No package installation, account, or network connection. The example intentionally includes a decision-changing inconsistency and one unverified row, so the CLI returns exit status 1.

## Paste-and-review desktop interface (optional)

Run python medstat_gui.py on a computer with an existing Python Tkinter module and desktop environment. If unavailable, use the CLI above. Controls are primarily Japanese.

1. Sample / 例 or Paste / 貼付: supply the original eight input columns and preserve printed precision. Use synthetic or authorized numerical values only; do not insert personal, patient or confidential text.
2. Audit / 照合 calculates the results. Review only / 要確認のみ initially hides consistent rows; clear it to see all. Pages contain up to 100 result rows.
3. 入力全文をコピー copies the entire input. 選択行をコピー copies selected result rows (Ctrl+C in the result table is bound to this function). 表示対象をコピー copies all results matching the current filter across every page; 全件をコピー copies every result before filtering. The results are TSV with headers.
4. 表示対象を保存 saves filter-matching rows; 全件を保存 saves every result. Each writes a new CSV only. Buttons and completion messages show scope and count. A failed write may leave a partial new file; retry under a different name.
5. Clear / 消去 resets input, results, counts and page. Any input change invalidates previous results; cancellation discards partial results. Saved files and clipboard history are not deleted.

A result report is NOT an input file. For re-audit, retain the original eight-field CSV/TSV. Never infer source values from reports. Preserve the source number exactly: 2.00 and 2 yield the same central p estimate but different rounding bounds and potentially different statuses. Use text cells or a plain text editor; do not add zeros without the source precision.

The GUI accepts CSV/TSV (eight headers once each, any order), standard quoted fields, doubled quotes, quoted separators, quoted newlines and empty fields. Completely empty lines are not records. A wrong number of fields is unverified; quoted "30,0" is one field but is not a supported numeric value. Unclosed quotes reject the input. This does not cover every CSV dialect. Limits are 5,000 data records and 2 million characters. GUI exports add source_line and source_end_line (1-based physical start/end line of pasted text, header at line 1) to the previous row/status/p-value/rounding bounds/reason fields. CLI and prior Python APIs retain six fields.

Explicit Copy input puts the original text on the OS clipboard, which may be retained or synced; never include sensitive information. No telemetry or automatic save.

Preview verification: see Validation. The prior 21 tests plus 16 new workflow regressions passed; hidden Tk controls were exercised in the precursor with mock clipboard and file chooser. Visible layout, native clipboard/keyboard and file dialog behavior remain unverified.

## Input

UTF-8 CSV with these headers. Include no patient identifiers or confidential text; manually transcribe only statistics you are authorized to inspect.

| Field | Description |
|---|---|
| test | t, z, chi2, f |
| statistic | Printed decimal, retaining trailing zeroes. E.g. 2.00 |
| df1 | Degrees of freedom for t/chi2; numerator degrees for f (required) |
| df2 | Denominator degrees for f only |
| tail | t/z: two, greater, less; chi2/f: upper |
| reported_p | Printed probability or bound (e.g. 0.055, <0.01, <=0.05) |
| alpha | Exact pre-specified significance threshold, e.g. 0.05 |
| adjustment | Explicit none (unknown or adjusted values are unverified) |

df values are interpreted as exact for this calculation. If a displayed Welch df is rounded, transcribe full precision from the original analysis or do not rely on the result. The statistic is treated as rounded to its last displayed decimal digit, so 2.00 denotes [1.995,2.005]. Use actual displayed precision, not automatically reformatted cells. A printed p-value is similarly treated as rounded; bounds are conservatively screened with numerical tolerance (min(1e-8, 1e-5 × the larger magnitude of compared endpoints)) rather than declared incompatible at touching endpoints. The actual original output should resolve borderline cases.

## Results

The CLI report contains row number (data row starting at 1), status, point p estimate, p interval from statistic rounding, and a fixed reason code. No input identifiers/free text are echoed. It will not overwrite an existing output or the input.

- consistent: the p intervals overlap; **not** proof the paper, method, or analysis is valid.
- inconsistent: the intervals have no overlap beyond numerical tolerance.
- decision_error: the intervals disagree and imply opposite sides of alpha.
- rounding_ambiguous: possible p values touch or cross alpha; consult original full-precision output.
- unverified: unsupported test, unknown adjustment, malformed input, missing degrees of freedom, numerical uncertainty, etc.

CLI exit codes: 0 = all screened rows consistent; 1 = at least one row needs review; 2 = input/output validation failure. A file with only a header is rejected (exit 2); this is not evidence of verification.

## Numerical basis and limitations

Two-sided Student t uses a regularized incomplete beta expression; z uses the standard normal survival function via erfc. Chi-square uses the upper regularized gamma function; F uses the beta expression of the upper tail. These functions use bounded iterative algorithms and return unverified for unsupported/extreme/non-convergent cases. No value is silently imputed as zero. Independently computed closed-form special cases and synthetic vectors appear in tests. This is a screening tool, not a validated medical device, statistical package, or evidence of intent. It does not verify choice of test, sample validity, multiple comparisons, adjusted p-values, exact/permutation tests, confidence intervals, causal conclusions, or statistical integrity as a whole. A discrepancy can be an innocent reporting or rounding mistake. Confirm the original analysis, statistic, df, tail, adjustment and provenance; only the responsible author/statistician makes corrections.

The CLI supports up to 100,000 rows and finite statistic/df magnitudes up to 10^6 (extreme values may still be unverified). Do not send confidential information to an issue tracker. No telemetry or third-party packages.

## Reading the synthetic example

```text
row,status,p_estimate,p_rounding_low,p_rounding_high,reason
1,decision_error,0.054625044963,0.0540591077879,0.0551961657396,p_intervals_disjoint
2,consistent,0.054625044963,0.0540591077879,0.0551961657396,p_intervals_overlap_not_method_validation
```
Start at manuscript location and record test details privately, transcribe the printed number, run this tool and map data row numbers to the original output. Row 1 calls for original analysis verification; row 2 need not be corrected on this check alone. This is narrower than a full research audit: it is a deterministic numerical screen, not a citation audit, data-entry verification, clinical calculation, or substitute for established statistical checkers. It does not claim novelty or superiority over existing software.
