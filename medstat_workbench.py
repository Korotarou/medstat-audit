"""Paste-and-review presentation model. Calculation engine and six-field API stay unchanged."""
import csv
import io
from dataclasses import dataclass
from collections import Counter
from medstat_audit import FIELDS, OUTPUT, audit

MAX_TEXT = 2_000_000
MAX_GUI_ROWS = 5000
LOCATED = (OUTPUT[0], "source_line", "source_end_line", *OUTPUT[1:])
STATUSES = ('decision_error','inconsistent','rounding_ambiguous','unverified','consistent')
REPORT_ERROR = ("結果CSVは再判定用の入力ではありません。元の8列の入力CSV/TSVを貼り付けてください。"
                " / This is an output report. Re-audit the original eight input fields.")
HELP = """入力と結果は別の形式です。
再判定には8列の元CSVかTSVを使用。「入力をコピー」は入力欄全文をそのままコピーします。
結果CSVは判定・理由を読むための一覧です。元の statistic や自由度は復元できません。

表示精度を守る：原報告が 2.00 なら 2.00 のまま、2 なら 2 のまま入力します。
Excelの一般表示で 2.00 → 2 となると、同じ中心p値でも丸め幅が変わり、判定が異なり得ます。
表計算に読み込むときは対象列を文字列にし、元データと照合してください。後から勝手に0を足しません。

CSVはカンマ、TSVはタブ区切り。二重引用符、引用内の区切り・改行、空欄に対応。
例：df1 の "30,0" は1項目ですが数値としては不正です。引用せず 30,0 と書いて
列が増えれば列数エラー。空行はデータ件数に数えません。row はデータの通し番号、
source_line / source_end_line はヘッダーを1とする元テキストの開始行／終了行です。
要確認のみ表示のとき、「表示対象」はその条件に合う全ページ、「全件」は絞り込み前の全結果です。
スクリーンは原解析の再確認用で、医学的妥当性や不正の認定ではありません。"""

class InputError(ValueError):
    """Fixed or numeric-only error messages; never echo private text."""

@dataclass(frozen=True)
class Record:
    start: int
    end: int
    fields: object

def records(text, *, max_chars=MAX_TEXT, max_rows=MAX_GUI_ROWS):
    if len(text)>max_chars: raise InputError("Input exceeds 2 million characters. Use smaller batches or CLI.")
    raw=text.removeprefix('\ufeff')
    if not raw.strip():raise InputError("入力は空です。元の8列ヘッダーとデータを貼り付けてください。")
    first=raw.splitlines()[0]
    reader=csv.reader(io.StringIO(raw,newline=''),delimiter='\t' if '\t' in first else ',',strict=True)
    try:
        header=next(reader,[])
        if frozenset(OUTPUT).issubset(header):raise InputError(REPORT_ERROR)
        if len(header)!=len(FIELDS) or set(header)!=set(FIELDS):raise InputError("8列の入力ヘッダーを確認してください。 / Expected the eight input fields, once each.")
        out=[]
        while True:
            start=reader.line_num+1
            values=next(reader,None)
            if values is None:break
            if not values:continue
            if len(out)>=max_rows:raise InputError("More than 5,000 data rows. Use smaller batches or CLI.")
            out.append(Record(start,reader.line_num,dict(zip(header,values)) if len(header)==len(values) else None))
    except csv.Error:
        raise InputError(f"CSV/TSVを読み取れません（元の{reader.line_num}行目付近）。引用符を確認。 / Malformed quoting or field size.") from None
    if not out:raise InputError("At least one data row is required.")
    return out

def prepare(text,cancelled=lambda:False,**limits):
    out=[]
    for n,rec in enumerate(records(text,**limits),1):
        if cancelled():raise InputError("Audit cancelled; no results saved.")
        data=audit(rec.fields) if rec.fields is not None else ('unverified','','','','malformed_csv_row')
        out.append((n,rec.start,rec.end,*data))
    if cancelled():raise InputError("Audit cancelled; no results saved.")
    return tuple(out)

def original_rows(located):return tuple((r[0],*r[3:]) for r in located)
def result_text(rows,delimiter=','):
    fh=io.StringIO(newline='')
    writer=csv.writer(fh,delimiter=delimiter,lineterminator='\r\n')
    writer.writerow(LOCATED)
    writer.writerows(rows)
    return fh.getvalue()

class Screen:
    def __init__(self):
        self.review=True
        self.clear()
    def clear(self):
        self.rows=()
        self.page=0
    def accept(self,rows):
        self.rows=tuple(rows);self.page=0
    @property
    def review_count(self):return sum(r[3]!='consistent' for r in self.rows)
    def scope(self,mode):
        if mode=='all':return self.rows
        if mode!='view':raise ValueError("Unknown export scope")
        return tuple(r for r in self.rows if not self.review or r[3]!='consistent')
    @property
    def summary(self):
        c=Counter(r[3] for r in self.rows)
        return (f"全 {len(self.rows)} 件　要確認 {self.review_count} 件　表示対象 {len(self.scope('view'))} 件"
                + ("  |  "+" · ".join(f"{s}: {c[s]}" for s in STATUSES) if self.rows else ""))
