"""Offline acceptance tests; synthetic fixtures only."""
from pathlib import Path
import csv,io,tempfile,unittest
import medstat_gui as g
import medstat_workbench as w
D=Path(__file__).resolve().parents[1]/"examples"
def fixture(name):return (D/f"p1_{name}.csv").read_text(encoding='utf8')
def table(x,delimiter=','):return list(csv.reader(io.StringIO(x,newline=''),delimiter=delimiter))
class TestWorkbench(unittest.TestCase):
    def verify(self,name,status,review):
        c=g.Controller();c.screen.accept(w.prepare(fixture(name)))
        self.assertEqual([r[3] for r in c.screen.rows],status)
        self.assertEqual(len(c.screen.scope("view")),review)
        return c
    def test_synthetic_four(self):
        self.verify("four",["decision_error","consistent","rounding_ambiguous","consistent"],2)
    def test_synthetic_seven(self):
        self.verify("seven",["decision_error"]+["consistent"]*4+["unverified","inconsistent"],3)
    def test_synthetic_boundaries(self):
        c=self.verify("boundary",["consistent"]+["unverified"]*3,3)
        self.assertEqual([r[-1] for r in c.screen.rows[1:]],["invalid_reported_p","reported_p_outside_range","invalid_reported_p"])
    def test_synthetic_formats(self):
        c=self.verify("formats",["consistent","decision_error","unverified","unverified"],3)
        self.assertEqual([r[-1] for r in c.screen.rows[2:]],["invalid_numeric","invalid_df1"])
    def test_synthetic_quoted(self):
        c=self.verify("quoted",["consistent","consistent","unverified","unverified"],2)
        a,b,c,d=c.screen.rows
        self.assertEqual(a[3:],b[3:])
        self.assertEqual((c[-1],d[-1]),("invalid_numeric","malformed_csv_row"))
    def test_missing_column_but_subsequent_good(self):
        raw=fixture('four').splitlines()
        res=w.prepare('\n'.join([raw[0],','.join(raw[1].split(',')[:-1]),raw[2]]))
        self.assertEqual((res[0][-1],res[1][3]),("malformed_csv_row","consistent"))
    def test_multiline_blank_and_line_spans(self):
        h=fixture('quoted').splitlines()
        content='\r\n'.join([h[0],'',h[1],h[1].replace(',30,',',"30\r\nx",'),'',h[2]])
        res=w.prepare(content)
        self.assertEqual([r[:3] for r in res],[(1,3,3),(2,4,5),(3,7,7)])
        self.assertEqual(res[1][-1],'invalid_numeric')
        self.assertEqual([r[0] for r in g.audit_text(content)],[1,2,3])
    def test_precision_not_normalised(self):
        x=fixture('four').splitlines();orig=x[0]+'\n'+x[2]
        a=w.prepare(orig)[0];b=w.prepare(orig.replace('2.00','2').replace(',','\t'))[0]
        self.assertEqual(a[4],b[4]);self.assertNotEqual(a[5:7],b[5:7])
        self.assertEqual((a[3],b[3]),('consistent','rounding_ambiguous'))
        self.assertEqual(a,w.prepare(orig.replace(',','\t'))[0])
    def test_result_not_input(self):
        raw=fixture('four')
        for txt in (w.result_text(w.prepare(raw)),','.join(g.OUTPUT)+'\n1,consistent,.01,.01,.01,ok',w.result_text(w.prepare(raw),'\t')):
            with self.assertRaisesRegex(w.InputError,'元の8列'):w.prepare(txt)
        self.assertEqual(len(w.prepare(raw)),4)
    def test_bad_header(self):
        with self.assertRaisesRegex(w.InputError,'ヘッダー'):w.prepare(fixture('four').replace('df1','dfI',1))
    def test_report_copy_and_save_scope(self):
        ctl=g.Controller();ctl.screen.accept(w.prepare(fixture('seven')))
        for mode,n in [('all',7),('view',3)]:
            for op,delim in [('save',','),('copy','\t')]:
                out=[]
                self.assertIn(f'{n}件',ctl.export(mode,op,out.append))
                rows=table(out[0],delim)
                self.assertEqual(rows[0],list(w.LOCATED));self.assertEqual(len(rows)-1,n)
        ctl.screen.review=False;out=[]
        self.assertIn('7件',ctl.export('view','copy',out.append))
    def test_input_copy_raw(self):
        c=g.Controller();out=[];text=fixture('quoted')
        self.assertIn(f'{len(text)}文字',c.copy_input(text,out.append));self.assertEqual(out,[text])
    def test_clear_and_failure_do_not_export(self):
        c=g.Controller();c.screen.accept(w.prepare(fixture('four')));c.screen.page=1
        c.reset()
        self.assertEqual((c.screen.rows,c.screen.page,c.screen.review_count),((),0,0))
        self.assertIn('全 0 件',c.screen.summary)
        with self.assertRaises(w.InputError):c.export('all','save',self.fail)
        c.screen.accept(w.prepare(fixture('seven')));c.running=True
        with self.assertRaises(w.InputError):c.export('all','save',self.fail)
    def test_save_exclusive_and_finished_only(self):
        c=g.Controller();c.screen.accept(w.prepare(fixture('four')))
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'report.csv'
            self.assertIn('全件',c.export('all','save',lambda s:g.write_new(p,s)))
            b=p.read_bytes()
            with self.assertRaises(FileExistsError):
                c.export('view','save',lambda s:g.write_new(p,s))
            self.assertEqual(p.read_bytes(),b)
    def test_192_display_scope_not_page(self):
        l=fixture('four').splitlines();raw='\n'.join(l[:1]+[l[k] for i in range(64) for k in (1,2,3)])
        c=g.Controller();c.screen.accept(w.prepare(raw));c.screen.page=1
        self.assertEqual((len(c.screen.rows),c.screen.review_count),(192,128))
        out=[];c.export('view','copy',out.append)
        self.assertEqual(len(table(out[0],'\t'))-1,128)
    def test_all_consistent_filter_does_not_disable_all(self):
        c=g.Controller();l=fixture('four').splitlines();c.screen.accept(w.prepare('\n'.join((l[0],l[2]))))
        with self.assertRaises(w.InputError):c.export('view','copy',self.fail)
        out=[];self.assertIn('1件',c.export('all','copy',out.append))
