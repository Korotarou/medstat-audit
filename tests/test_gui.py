"""Headless UI data-model checks; does not assert a working graphical display."""
import csv
import io
from pathlib import Path
import tempfile
import unittest
import unittest.mock
import medstat_audit as core
import medstat_gui as gui

ROOT=Path(__file__).resolve().parents[1]
SAMPLE=(ROOT/'examples/synthetic.csv').read_text()

class GuiModelTests(unittest.TestCase):
    def test_engine_equivalence(self):
        out=io.StringIO()
        self.assertEqual(core.run(ROOT/'examples/synthetic.csv',out),1)
        expected=list(csv.reader(io.StringIO(out.getvalue())))[1:]
        self.assertEqual([[str(v) for v in row] for row in gui.audit_text(SAMPLE)],expected)
    def test_summary_and_filter(self):
        r=gui.audit_text(SAMPLE)
        self.assertEqual(len(r),6)
        self.assertEqual(len(gui.visible_rows(r,True)),3)
        self.assertEqual(gui.visible_rows(r,False),r)
        self.assertEqual(gui.summary(r),dict(decision_error=1,inconsistent=0,rounding_ambiguous=1,unverified=1,consistent=3))
        self.assertEqual([x[0] for x in gui.visible_rows(r,True)],[1,4,6])
    def test_tsv_and_bom(self):
        tsv=SAMPLE.replace(',', '\t')
        self.assertEqual(gui.audit_text('\ufeff'+tsv),gui.audit_text(SAMPLE))
        self.assertEqual(gui.parse_text(tsv)[0]['statistic'],'2.00')
        self.assertEqual(gui.audit_text(SAMPLE.replace('\n','\n\n')),gui.audit_text(SAMPLE))
    def test_header_errors(self):
        for data in ('',','.join(core.FIELDS),SAMPLE.replace('test,','bogus,',1),SAMPLE.replace('test,','statistic,',1),SAMPLE.replace('test,','test,extra,',1)):
            with self.subTest(data=data[:20]),self.assertRaises(gui.InputError):gui.audit_text(data)
    def test_bad_row_and_no_echo(self):
        head=','.join(core.FIELDS)
        raw=head+'\n"unclosed,2.00,30,,two,.05,.05,none\n' # invalid quoting
        with self.assertRaises(gui.InputError):gui.audit_text(raw)
        raw=head+'\n"=HYPERLINK(""bad"")",2.00,30,,two,.05,.05,none\ninvalid\n'
        result=gui.audit_text(raw)
        self.assertEqual([r[1] for r in result],['unverified','unverified'])
        self.assertNotIn('HYPERLINK',str(result))
        self.assertEqual(result[1][-1],'malformed_csv_row')
    def test_unsupported_inputs(self):
        head=','.join(core.FIELDS)
        for row in ('t,NaN,30,,two,.05,.05,none','t,2.00,30,,two,.05,.05,unknown','f,-1,2,2,upper,.05,.05,none'):
            with self.subTest(row=row):
                self.assertEqual(gui.audit_text(head+'\n'+row)[0][1],'unverified')
    def test_limits(self):
        with self.assertRaises(gui.InputError):gui.parse_text('x'*(gui.MAX_TEXT+1))
        head=','.join(core.FIELDS)+'\n'
        row='z,2.00,,,two,.046,.05,none\n'
        self.assertEqual(len(gui.audit_text(head+row*gui.MAX_GUI_ROWS)),gui.MAX_GUI_ROWS)
        with self.assertRaises(gui.InputError):gui.audit_text(head+row*(gui.MAX_GUI_ROWS+1))
    def test_cancel(self):
        with self.assertRaises(gui.InputError):gui.audit_text(SAMPLE,lambda:True)
        calls=iter([False,False,True])
        with self.assertRaises(gui.InputError):gui.audit_text(SAMPLE,lambda:next(calls))
    def test_save_no_overwrite_or_echo(self):
        rows=gui.audit_text(SAMPLE)
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'report.csv'
            gui.save_new_report(p,rows)
            before=p.read_bytes()
            actual=list(csv.reader(io.StringIO(before.decode())))
            self.assertEqual(actual[0],list(core.OUTPUT))
            self.assertEqual(len(actual),7)
            with self.assertRaises(FileExistsError):gui.save_new_report(p,rows[:1])
            self.assertEqual(before,p.read_bytes())
            try:
                link=Path(tmp)/'link.csv';link.symlink_to(p)
            except (OSError,NotImplementedError):
                return
            with self.assertRaises(FileExistsError):gui.save_new_report(link,rows)
            self.assertEqual(before,p.read_bytes())
    def test_empty_save(self):
        with self.assertRaises(gui.InputError):gui.save_new_report('never-created.csv',())

if __name__=='__main__':
    unittest.main()
