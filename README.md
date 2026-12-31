# MedStat Audit — version 0.1.0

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

The report contains row number (data row starting at 1), status, point p estimate, p interval from statistic rounding, and a fixed reason code. No input identifiers/free text are echoed. It will not overwrite an existing output or the input.

- consistent: the p intervals overlap; **not** proof the paper, method, or analysis is valid.
- inconsistent: the intervals have no overlap beyond numerical tolerance.
- decision_error: the intervals disagree and imply opposite sides of alpha.
- rounding_ambiguous: possible p values touch or cross alpha; consult original full-precision output.
- unverified: unsupported test, unknown adjustment, malformed input, missing degrees of freedom, numerical uncertainty, etc.

Exit codes: 0 = all screened rows consistent; 1 = at least one row needs review; 2 = input/output validation failure. A file with only a header is rejected (exit 2); this is not evidence of verification.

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
