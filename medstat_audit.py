"""Offline screening of reported p-values; no dependencies outside Python."""
import argparse
import csv
from decimal import Decimal, InvalidOperation
import math
from pathlib import Path
import re
import sys

VERSION = "0.1.0-candidate"
EPS = 3e-14
TINY = 1e-300
MAX_ITER = 10000
MAX_NUM = 1e6
MAX_ROWS = 100000
FIELDS = ("test", "statistic", "df1", "df2", "tail", "reported_p", "alpha", "adjustment")
OUTPUT = ("row", "status", "p_estimate", "p_rounding_low", "p_rounding_high", "reason")

class Unverified(ValueError):
    """Insufficient, unsupported, malformed or numerically unstable input."""

def _finite(v):
    if not math.isfinite(v):
        raise Unverified("nonfinite_numeric")
    return v

def _num(s):
    try:
        d = Decimal(s.strip())
        v = _finite(float(d))
    except (ValueError, InvalidOperation, OverflowError, AttributeError):
        raise Unverified("invalid_numeric") from None
    if abs(v) > MAX_NUM or not d.is_finite():
        raise Unverified("numeric_outside_supported_range")
    return v, d

def _round_interval(s, exact=False):
    v, d = _num(s)
    if exact:
        return v, v, v
    try:
        step = float(Decimal(1).scaleb(d.as_tuple().exponent) / 2)
    except (InvalidOperation, OverflowError):
        raise Unverified("invalid_precision") from None
    if not math.isfinite(step) or step <= 0 or (step > 0 and (v-step == v or v+step == v)):
        raise Unverified("precision_outside_supported_range")
    return v, v-step, v+step

def _prob(p):
    _finite(p)
    if p < -EPS or p > 1+EPS:
        raise Unverified("numerical_range_failure")
    if p <= 0:
        raise Unverified("zero_or_numerical_underflow")
    return min(1.0, p)

def _nz(x):
    return math.copysign(max(abs(x), TINY), x)

def _betacf(a, b, x):
    qab, qap, qam = a+b, a+1, a-1
    c = 1.
    d = 1/_nz(1-qab*x/qap)
    h = d
    for m in range(1, MAX_ITER+1):
        m2 = 2*m
        aa = m*(b-m)*x/((qam+m2)*(a+m2))
        d = 1/_nz(1+aa*d)
        c = _nz(1+aa/c)
        h *= d*c
        aa = -(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
        d = 1/_nz(1+aa*d)
        c = _nz(1+aa/c)
        delta = d*c
        h *= delta
        if abs(delta-1) < EPS:
            return _finite(h)
    raise Unverified("beta_nonconvergence")

def _ibeta(a, b, x):
    if x <= 0:
        return 0.
    if x >= 1:
        return 1.
    logbt = math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x)
    if logbt < -700:
        raise Unverified("beta_extreme_tail")
    bt = math.exp(logbt)
    if x < (a+1)/(a+b+2):
        return bt*_betacf(a,b,x)/a
    return 1-bt*_betacf(b,a,1-x)/b

def _gamma_q(a, x):
    if x == 0:
        return 1.
    logsc = -x + a*math.log(x)-math.lgamma(a)
    if logsc < -700:
        raise Unverified("gamma_extreme_tail")
    sc = math.exp(logsc)
    if x < a+1:
        term = total = 1/a
        ap = a
        for _ in range(MAX_ITER):
            ap += 1
            term *= x/ap
            total += term
            if abs(term) < abs(total)*EPS:
                return 1-total*sc
        raise Unverified("gamma_series_nonconvergence")
    b = x+1-a
    c = 1/TINY
    d = 1/_nz(b)
    h = d
    for i in range(1, MAX_ITER+1):
        an = -i*(i-a)
        b += 2
        d = 1/_nz(an*d+b)
        c = _nz(b+an/c)
        delta = d*c
        h *= delta
        if abs(delta-1) < EPS:
            return sc*h
    raise Unverified("gamma_cf_nonconvergence")

def p_value(test, stat, df1=None, df2=None, tail="two"):
    """Probability for specified test distribution; not a test choice validator."""
    stat = _finite(stat)
    if abs(stat) > MAX_NUM:
        raise Unverified("statistic_outside_supported_range")
    if test in {"t", "chi2", "f"} and (df1 is None or not math.isfinite(df1) or not 0 < df1 <= MAX_NUM):
        raise Unverified("invalid_df1")
    if test == "f" and (df2 is None or not math.isfinite(df2) or not 0 < df2 <= MAX_NUM):
        raise Unverified("invalid_df2")
    if test in {"t", "z"}:
        if tail not in {"two", "greater", "less"}:
            raise Unverified("invalid_tail")
        if test == "t":
            # two-sided: regularized incomplete beta at df/(df+t²)
            if stat == 0:
                small = .5
            else:
                x = df1/(df1+stat*stat)
                if x == 1:
                    raise Unverified("t_precision_loss")
                small = .5*_ibeta(df1/2,.5,x)
        else:
            small = .5*math.erfc(abs(stat)/math.sqrt(2))
        if small <= 0:
            raise Unverified("tail_underflow")
        p = 2*small if tail == "two" else (
            small if (stat >= 0) == (tail == "greater") else 1-small)
        return _prob(p)
    if test not in {"chi2", "f"}:
        raise Unverified("unknown_test")
    if tail != "upper":
        raise Unverified("invalid_tail")
    if stat < 0:
        raise Unverified("negative_upper_tail_statistic")
    if stat == 0:
        return 1.
    if test == "chi2":
        return _prob(_gamma_q(df1/2, stat/2))
    x = df2/(df2+df1*stat)
    if x == 1:
        raise Unverified("f_precision_loss")
    return _prob(_ibeta(df2/2,df1/2,x))

def _report_interval(raw):
    s = raw.strip()
    m = re.fullmatch(r"(<=|>=|<|>|=)?\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?)", s)
    if not m:
        raise Unverified("invalid_reported_p")
    op, num = m.group(1), m.group(2)
    p, d = _num(num)
    if not 0 <= p <= 1:
        raise Unverified("reported_p_outside_range")
    if op in {"<", "<="}:
        if p == 0:
            raise Unverified("impossible_reported_bound")
        return 0., p, op
    if op in {">", ">="}:
        if p == 1:
            raise Unverified("impossible_reported_bound")
        return p, 1., op
    if p == 0 and not d.as_tuple().exponent < 0:
        raise Unverified("zero_p_without_precision")
    _, low, high = _round_interval(num)
    return max(0.,low), min(1.,high), "="

def _tol(a,b):
    # Conservative relative tolerance in extreme tails, capped absolute tolerance elsewhere.
    return min(1e-8, max(abs(a),abs(b))*1e-5)

def _side(lo, hi, alpha):
    tol = _tol(alpha,alpha)
    if hi < alpha-tol:
        return "significant"
    if lo > alpha+tol:
        return "not_significant"
    return "indeterminate"

def audit(row):
    """Evaluate one row. Output never embeds arbitrary input strings."""
    try:
        test, tail = row["test"].strip().lower(), row["tail"].strip().lower()
        if row["adjustment"].strip().lower() != "none":
            raise Unverified("adjustment_unknown_or_not_supported")
        av, _ = _num(row["alpha"])
        if not 0 < av < 1:
            raise Unverified("invalid_alpha")
        stat, low, high = _round_interval(row["statistic"])
        df1 = _num(row["df1"])[0] if test in {"t","chi2","f"} else None
        df2 = _num(row["df2"])[0] if test == "f" else None
        p = p_value(test,stat,df1,df2,tail)
        if test in {"f","chi2"}:
            low = max(0.,low)
        samples = [low,high]
        if low <= 0 <= high:
            samples.append(0.)
        ps = [p_value(test,s,df1,df2,tail) for s in samples]
        pl, ph = min(ps), max(ps)
        rl, rh, op = _report_interval(row["reported_p"])
        if ph < rl-_tol(ph,rl) or pl > rh+_tol(pl,rh):
            sa, sb = _side(pl,ph,av), _side(rl,rh,av)
            if op == "<" and rh == av:
                sb = "significant"
            elif op == ">" and rl == av:
                sb = "not_significant"
            status = "decision_error" if sa != "indeterminate" and sb != "indeterminate" and sa != sb else "inconsistent"
            reason = "p_intervals_disjoint"
        else:
            if _side(pl,ph,av) == "indeterminate":
                status, reason = "rounding_ambiguous", "p_range_crosses_or_touches_alpha"
            else:
                status, reason = "consistent", "p_intervals_overlap_not_method_validation"
        return status, format(p,".12g"), format(pl,".12g"), format(ph,".12g"), reason
    except (Unverified, KeyError, ArithmeticError, TypeError, ValueError) as e:
        return "unverified","","","",str(e) if isinstance(e,Unverified) else "invalid_or_missing_input"

def run(source, destination):
    with open(source,encoding="utf-8-sig",newline="") as fh:
        reader = csv.DictReader(fh)
        if reader.fieldnames is None or len(set(reader.fieldnames)) != len(reader.fieldnames) or not set(FIELDS).issubset(reader.fieldnames):
            raise Unverified("missing_or_duplicate_header")
        # No output until input validation completes. No private text is copied.
        results = []
        for n,row in enumerate(reader,1):
            if n > MAX_ROWS:
                raise Unverified("row_limit_exceeded")
            if None in row or any(row.get(k) is None for k in FIELDS):
                results.append((n,"unverified","","","","malformed_csv_row"))
            else:
                results.append((n,*audit(row)))
    if not results:
        raise Unverified("no_data_rows")
    writer = csv.writer(destination,lineterminator="\n")
    writer.writerow(OUTPUT)
    writer.writerows(results)
    return 1 if any(r[1] != "consistent" for r in results) else 0

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, help="create a new file only; default stdout")
    parser.add_argument("--version",action="version",version=VERSION)
    args=parser.parse_args(argv)
    try:
        if args.output is not None:
            if args.input.resolve() == args.output.resolve():
                raise Unverified("input_output_same_path")
            # Generate report in memory first, exclusive creation prevents overwrite.
            import io
            buf = io.StringIO()
            code = run(args.input,buf)
            with args.output.open("x",encoding="utf-8",newline="") as out:
                out.write(buf.getvalue())
            return code
        return run(args.input,sys.stdout)
    except (OSError, csv.Error, Unverified, UnicodeError):
        print("Input/output or CSV validation failed; no existing file was overwritten.",file=sys.stderr)
        return 2

if __name__ == "__main__":
    raise SystemExit(main())
