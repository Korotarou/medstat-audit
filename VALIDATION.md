# Local validation of version 0.1.0

Python 3.12.16, 11 unittest test methods with subcases, all passed. Synthetic CSV:
- one decision-changing inconsistency (two-sided t(30)=2.00, reported .027);
- three compatible results;
- one alpha-rounding ambiguity;
- one unverified adjustment.

An additional exploratory independent numerical cross-check used a pre-existing SciPy installation in the test environment (not a runtime dependency). Across 666 synthetic combinations of t/z/chi-square/F, statistic values, degrees of freedom and tails, 641 returned a numeric result and were compared, 25 extreme values returned unverified. All 641 comparisons met the test thresholds: absolute error no more than 1e-8 and relative error no more than 1e-5 for expected probability below 1e-8. Largest observed absolute error 4.103e-9 at t=-0.01 with df=1,000,000. These finite checks are not a proof of numerical accuracy over all inputs. Test vectors include closed-form special cases and independently calculated references. No clinical data, real manuscript, network calls, installation or deployment was involved.
