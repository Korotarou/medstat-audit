# MedStat Audit — 医学研究統計整合性監査 0.1.0

論文中の検定統計量とp値の組み合わせを、オフラインで再計算・丸め幅を考慮して照合する小さなCLIです。Python標準ライブラリのみ。個人情報・症例記録は不要です。MITライセンスで利用できます。利用実績、臨床検証、査読、OSS支援制度の適格性は主張していません。

[English README](README.md) · [ライセンス](LICENSE) · [検証](VALIDATION.md)

## 実行

```sh
python medstat_audit.py examples/synthetic.csv
python medstat_audit.py examples/synthetic.csv --output audit-new.csv
python -B -m unittest discover -s tests -v
```

入力列：test（t/z/chi2/f）、statistic（印刷時の桁を保つ、例2.00）、df1、df2（Fのみ）、tail（t/zはtwo/greater/less、F/χ²はupper）、reported_p（例0.055、<0.05）、alpha（事前指定の閾値）、adjustment（未補正noneを明示）。自由度は正確な値として解釈するため、Welch等では原解析出力から正確な値を入力してください。CSVに個人名・患者識別子・自由文は含めないでください。

判定はconsistent（一致候補）、inconsistent（範囲が不一致）、decision_error（αの反対側に分かれる不一致）、rounding_ambiguous（αをまたぐ/接する丸め幅）、unverified（未確認）です。出力はデータ行番号・計算値・幅・固定理由のみ。既存出力や原本は上書きしません。終了コード0は全行一致候補、1は要確認あり、2は入出力不備。ヘッダだけの空データは終了コード2です。

例：t(30)=2.00, 両側p=.027 は計算上約.054625。丸め範囲でも約.054059〜.055196であり、0.05水準の判定が変わる不一致。ただし転記、検定方向、自由度などの可能性があるため、原出力を確認してください。研究不正や意図を推定しません。

未補正の指定分布のみ対応。検定法の適切性、調整済みp、正確検定、CI、バイアス、因果・臨床判断を自動検証しません。極端な値、非収束・数値不安定は未確認扱いです。最終判断は著者・統計専門家が行います。比較では最大絶対1e-8と相対1e-5の小さい方を許容差とし、境界は保守的に扱います。

## 画面出力例と進め方
```text
row,status,p_estimate,p_rounding_low,p_rounding_high,reason
1,decision_error,0.054625044963,0.0540591077879,0.0551961657396,p_intervals_disjoint
2,consistent,0.054625044963,0.0540591077879,0.0551961657396,p_intervals_overlap_not_method_validation
```
1. 原稿の頁・表・セル番号と検定法を手元の別台帳に記録する。
2. 数字だけをCSVへ転記し、実行する。行1は原解析確認を優先、行2はこの照合では修正不要の候補。
3. すべての要確認行を原解析に突合し、著者が修正を判断する。修正候補を別版で再確認する。

既存の研究統計監査や引用照合と異なり、このツールは指定分布のp値の整合性照合に対象を限定しています。既存ツールに対する新規性・優位性や研究全体の正当性を主張しません。
