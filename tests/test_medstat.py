import csv
import io
import math
from pathlib import Path
import tempfile
import unittest
from medstat_audit import p_value, audit, run, main, Unverified, FIELDS

class ProbTests(unittest.TestCase):
    def test_t(self):
        for x,tail,expected in [(1,"two",.5),(1,"greater",.25),(1,"less",.75),(-1,"greater",.75),(-1,"less",.25),(0,"two",1)]:
            with self.subTest(x=x,tail=tail):
                self.assertAlmostEqual(p_value("t",x,1,tail=tail),expected,places=11)
        self.assertAlmostEqual(p_value("t",2,30,tail="two"),.054625044962983,places=11)
    def test_f(self):
        self.assertAlmostEqual(p_value("f",9,2,2,"upper"),.1,places=11)
        self.assertAlmostEqual(p_value("f",9,1,1,"upper"),2/math.pi*math.atan(1/3),places=11)
    def test_chi(self):
        self.assertAlmostEqual(p_value("chi2",5.99146454710798,2,tail="upper"),.05,places=11)
        self.assertEqual(p_value("chi2",0,4,tail="upper"),1)
        for x in (0.1,1,3,8,25,50):
            self.assertAlmostEqual(p_value("chi2",x,2,tail="upper"),math.exp(-x/2),places=12)
    def test_z(self):
        self.assertAlmostEqual(p_value("z",1.96,tail="two"),.049995790296,places=11)
        self.assertAlmostEqual(p_value("z",-1.96,tail="greater"),.97500210485,places=11)
        self.assertAlmostEqual(p_value("z",-1.96,tail="less"),.02499789515,places=11)
        self.assertEqual(p_value("z",0,tail="two"),1)
    def test_bad_inputs(self):
        for test,x,df1,df2,tail in [("t",1,0,None,"two"),("t",float("nan"),1,None,"two"),("f",-1,1,1,"upper"),("chi2",-1,2,None,"upper"),("f",1,1,-1,"upper"),("t",1,2,None,"bad"),("z",1000,None,None,"two")]:
            with self.subTest(test=test,x=x):
                with self.assertRaises(Unverified):
                    p_value(test,x,df1,df2,tail)
    def row(self,p="0.027",**kw):
        d=dict(test="t",statistic="2.00",df1="30",df2="",tail="two",reported_p=p,alpha="0.05",adjustment="none")
        d.update(kw)
        return d
    def test_audit(self):
        self.assertEqual(audit(self.row())[0],"decision_error")
        self.assertEqual(audit(self.row("0.055"))[0],"consistent")
        self.assertEqual(audit(self.row("<0.05"))[0],"decision_error")
        self.assertEqual(audit(self.row(">0.05"))[0],"consistent")
        self.assertEqual(audit(self.row(adjustment="unknown"))[0],"unverified")
        self.assertEqual(audit(self.row(df1=""))[0],"unverified")
        self.assertEqual(audit(self.row(statistic="inf"))[0],"unverified")
        self.assertEqual(audit(self.row(p="=SUM(A1)"))[0],"unverified")
        self.assertEqual(audit(self.row(p="0.050",test="chi2",statistic="5.991",df1="2",tail="upper"))[0],"rounding_ambiguous")
        self.assertEqual(audit(self.row(p="0.027",tail="greater"))[0],"consistent")
    def test_boundary(self):
        self.assertEqual(audit(self.row(p="0.050",test="z",statistic="1.96",df1="",tail="two"))[0],"rounding_ambiguous")
        self.assertEqual(audit(self.row(p="<0.05",test="z",statistic="1.96",df1="",tail="two"))[0],"rounding_ambiguous")
    def test_rounding(self):
        r=audit(self.row("0.055"))
        self.assertAlmostEqual(float(r[2]),.0540591,places=6)
        self.assertAlmostEqual(float(r[3]),.0551962,places=6)
    def test_report(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.csv"; o=Path(tmp)/"out.csv"
            with p.open("w",newline="",encoding="utf-8") as f:
                w=csv.DictWriter(f,fieldnames=FIELDS); w.writeheader();w.writerow(self.row())
            b=io.StringIO(); self.assertEqual(run(p,b),1)
            self.assertIn("decision_error",b.getvalue())
            self.assertEqual(main([str(p),"--output",str(o)]),1)
            original=o.read_bytes()
            self.assertEqual(main([str(p),"--output",str(o)]),2)
            self.assertEqual(o.read_bytes(),original)
            self.assertEqual(main([str(p),"--output",str(p)]),2)
    def test_empty_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"data.csv";p.write_text(",".join(FIELDS)+"\n")
            self.assertEqual(main([str(p)]),2)
    def test_malformed_csv(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.csv"; p.write_text("test,statistic\nt,2.00\n")
            self.assertEqual(main([str(p)]),2)
if __name__ == "__main__":
    unittest.main()
