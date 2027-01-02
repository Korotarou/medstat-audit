"""Offline Tk client. No dependency installation, external service, or telemetry."""
import csv
from collections import Counter
from pathlib import Path
import queue
import sys
import threading
from medstat_audit import OUTPUT
from medstat_workbench import (MAX_TEXT,MAX_GUI_ROWS,LOCATED,STATUSES,HELP,Screen,
    InputError,records,prepare,original_rows,result_text)
PAGE_SIZE=100
SAMPLE="""test,statistic,df1,df2,tail,reported_p,alpha,adjustment
t,2.00,30,,two,.027,.05,none
t,2.00,30,,two,.055,.05,none
z,1.96,,,two,.050,.05,none
"""
def parse_text(text):
    return [r.fields for r in records(text,max_chars=MAX_TEXT,max_rows=MAX_GUI_ROWS)]
def audit_text(text,cancelled=lambda:False):
    return original_rows(prepare(text,cancelled,max_chars=MAX_TEXT,max_rows=MAX_GUI_ROWS))
def summary(rows):
    counts=Counter(r[1] for r in rows)
    return {s:counts[s] for s in STATUSES}
def visible_rows(rows,review_only):
    return tuple(r for r in rows if not review_only or r[1]!='consistent')
def save_new_report(path,rows):
    if not rows:raise InputError("No results to save.")
    with Path(path).open('x',encoding='utf-8',newline='') as fh:
        writer=csv.writer(fh,lineterminator='\n');writer.writerow(OUTPUT);writer.writerows(rows)
def write_new(path,txt):
    with Path(path).open('x',encoding='utf-8',newline='') as f:f.write(txt)

class Controller:
    """One tested path for every clipboard and save action."""
    def __init__(self):self.screen=Screen();self.running=False
    def reset(self):self.screen.clear()
    def invalidate(self):self.reset()
    def export(self,mode,operation,send):
        if self.running:raise InputError("照合中は結果を出力できません。")
        rows=self.screen.scope(mode)
        if not rows:raise InputError("対象は0件です。")
        label="全件（絞り込み前）" if mode=="all" else "表示対象（全ページ）"
        send(result_text(rows,'\t' if operation=='copy' else ','))
        return f"{label} {len(rows)}件を"+("コピーしました。" if operation=='copy' else "新しい結果CSVに保存しました。")
    def copy_input(self,raw,send):
        if self.running or not raw:raise InputError("コピーできる入力がありません。")
        send(raw);return f"入力欄の全文（{len(raw)}文字）をコピーしました。"

def main():
    try:
        import tkinter as tk
        from tkinter import ttk,filedialog,messagebox
        root=tk.Tk()
    except Exception:
        print("Tk/display unavailable; use python medstat_audit.py INPUT.csv",file=sys.stderr);return 2
    root.title("MedStat Audit 0.3.0-rc.1 | 統計整合性チェック")
    root.geometry("1100x740");root.minsize(700,530)
    root.columnconfigure(0,weight=1);root.rowconfigure(2,weight=1);root.rowconfigure(6,weight=2)
    ctrl=Controller();screen=ctrl.screen;stop=threading.Event();jobs=queue.Queue()
    ttk.Label(root,text="統計整合性チェック　｜　元の8列CSV・TSVを入力",font=("TkDefaultFont",13,"bold")).grid(row=0,column=0,sticky="w",padx=10,pady=4)
    ttk.Label(root,text="原報告の 2.00 を 2 に変えない・0を補わない。架空または利用許可のある数値のみ。患者情報は入力不可。",wraplength=690).grid(row=1,column=0,sticky="w",padx=10)
    panel=ttk.Frame(root);panel.grid(row=2,column=0,sticky="nsew",padx=10,pady=3)
    panel.columnconfigure(0,weight=1);panel.rowconfigure(0,weight=1)
    inp=tk.Text(panel,wrap="none",undo=True,maxundo=20,height=5)
    inp.grid(row=0,column=0,sticky="nsew")
    for orient,row,col,stick,cmd,opt in [('vertical',0,1,'ns',inp.yview,'yscrollcommand'),('horizontal',1,0,'ew',inp.xview,'xscrollcommand')]:
        w=ttk.Scrollbar(panel,orient=orient,command=cmd);w.grid(row=row,column=col,sticky=stick);inp.configure(**{opt:w.set})
    tb=ttk.Frame(root);tb.grid(row=3,column=0,sticky="w",padx=10)
    info=tk.StringVar(value="準備完了");counts=tk.StringVar();paging=tk.StringVar();review=tk.BooleanVar(value=True)
    ttk.Label(root,textvariable=info,wraplength=680).grid(row=4,column=0,sticky="w",padx=10,pady=3)
    ttk.Label(root,textvariable=counts,wraplength=680).grid(row=5,column=0,sticky="w",padx=10)
    rp=ttk.Frame(root);rp.grid(row=6,column=0,sticky="nsew",padx=10,pady=3);rp.rowconfigure(0,weight=1);rp.columnconfigure(0,weight=1)
    tree=ttk.Treeview(rp,columns=LOCATED,show="headings",selectmode="extended")
    for name,width in zip(LOCATED,(48,76,88,134,98,110,110,272)):
        tree.heading(name,text=name);tree.column(name,width=width,minwidth=44)
    tree.grid(row=0,column=0,sticky="nsew")
    for orient,row,col,stick,cmd,opt in [('vertical',0,1,'ns',tree.yview,'yscrollcommand'),('horizontal',1,0,'ew',tree.xview,'xscrollcommand')]:
        w=ttk.Scrollbar(rp,orient=orient,command=cmd);w.grid(row=row,column=col,sticky=stick);tree.configure(**{opt:w.set})
    for s,c in [('decision_error','#ffe2e0'),('inconsistent','#fff1d3'),('rounding_ambiguous','#fff8c8'),('unverified','#e8eef8')]:tree.tag_configure(s,background=c)
    nav=ttk.Frame(root);nav.grid(row=7,column=0,sticky='w',padx=10)
    outputs=ttk.Frame(root);outputs.grid(row=8,column=0,sticky='w',padx=10,pady=5)
    ttk.Label(root,text="表示対象＝絞り込み後の全ページ。結果CSVでは再判定できません。判定は原解析で確認してください。",wraplength=680).grid(row=9,column=0,sticky="w",padx=10,pady=2)
    def get():return inp.get('1.0','end-1c')
    def button(parent,title,cb):
        b=ttk.Button(parent,text=title,command=cb);b.pack(side='left',padx=2);return b
    def update_ui():
        view=screen.scope('view');pages=(len(view)+PAGE_SIZE-1)//PAGE_SIZE
        screen.page=min(max(0,screen.page),max(0,pages-1));i=screen.page*PAGE_SIZE
        for item in tree.get_children():tree.delete(item)
        for r in view[i:i+PAGE_SIZE]:tree.insert('',tk.END,values=r,tags=(r[3],))
        tree.yview_moveto(0.0)
        paging.set(f"{screen.page+1 if pages else 0}/{pages}ページ")
        counts.set(screen.summary)
        for b,label,mode in output_buttons:
            count=len(screen.scope(mode))
            b.configure(text=f"{label} ({count})",state='normal' if count and not ctrl.running else 'disabled')
        selected_button.configure(state='normal' if tree.selection() and not ctrl.running else 'disabled')
        prev.configure(state='normal' if screen.page else 'disabled')
        nxt.configure(state='normal' if screen.page+1<pages else 'disabled')
        for b in inputs:b.configure(state='disabled' if ctrl.running else 'normal')
        cancel.configure(state='normal' if ctrl.running else 'disabled')
    def clear_results(msg):
        ctrl.invalidate();info.set(msg);update_ui()
    def changed(_=None):
        if inp.edit_modified():
            inp.edit_modified(False)
            if not ctrl.running:clear_results("入力が変わりました。再照合してください。")
    def replace(raw,msg):
        inp.delete('1.0','end');inp.insert('1.0',raw);inp.edit_reset();inp.edit_modified(False);clear_results(msg)
    def clip(s):root.clipboard_clear();root.clipboard_append(s)
    def copy_selected(_=None):
        chosen={int(tree.set(i,LOCATED[0])) for i in tree.selection()}
        if ctrl.running or not chosen:
            info.set("コピーする結果行を選択してください。");return "break"
        try:
            rows=tuple(r for r in screen.scope("view") if r[0] in chosen)
            clip(result_text(rows,"\t"));info.set(f"選択した結果 {len(rows)}件をコピーしました。")
        except tk.TclError:info.set("選択行をコピーできませんでした。")
        return "break"
    def copy_input():
        try:info.set(ctrl.copy_input(get(),clip))
        except (InputError,tk.TclError):info.set("入力全文をコピーできませんでした。")
    def paste(_=None):
        if ctrl.running:return 'break'
        try:s=root.clipboard_get()
        except tk.TclError:info.set("クリップボードにテキストがありません。");return 'break'
        try:selected=inp.get('sel.first','sel.last')
        except tk.TclError:selected=''
        if len(get())-len(selected)+len(s)>MAX_TEXT:info.set("入力上限を超えています。");return 'break'
        if selected:inp.delete('sel.first','sel.last')
        inp.insert('insert',s);clear_results("貼り付けました。照合してください。");return 'break'
    def launch():
        if ctrl.running:return
        raw=get()
        if len(raw)>MAX_TEXT:clear_results("入力上限を超えています。");return
        ctrl.running=True;stop.clear();inp.configure(state='disabled');clear_results("照合中…")
        def worker():
            try:jobs.put((prepare(raw,stop.is_set),None))
            except InputError as e:jobs.put(((),str(e)))
            except Exception:jobs.put(((),"照合できませんでした。結果は保存されていません。"))
        threading.Thread(target=worker,daemon=True).start();root.after(50,poll)
    def poll():
        try:rows,error=jobs.get_nowait()
        except queue.Empty:root.after(50,poll);return
        if stop.is_set():rows,error=(),"照合を中断しました。"
        ctrl.running=False;inp.configure(state='normal');screen.accept(rows)
        info.set(error or "照合が完了しました。要確認は原報告と照合してください。");update_ui()
    def export(mode,op):
        if ctrl.running or not screen.scope(mode):return
        label="全件" if mode=='all' else "表示対象（全ページ）"
        try:
            if op=='save':
                path=filedialog.asksaveasfilename(title=f"{label} {len(screen.scope(mode))}件を新規CSVに保存",defaultextension=".csv",filetypes=[("CSV","*.csv")])
                if not path:info.set("保存をキャンセルしました。");return
                send=lambda s:write_new(path,s)
            else:send=clip
            info.set(ctrl.export(mode,op,send))
        except (OSError,InputError,tk.TclError):
            info.set("保存またはコピーは完了しませんでした。既存ファイルは上書きしません。保存失敗時は別名で再試行してください。")
    def change_filter():
        screen.review=bool(review.get());screen.page=0;update_ui()
    def turn(step):screen.page+=step;update_ui()
    inp.bind('<<Modified>>',changed);inp.bind('<<Paste>>',paste);inp.bind('<Control-v>',paste)
    inputs=[button(tb,'例',lambda:replace(SAMPLE,'例を読み込みました。')),button(tb,'貼付',paste),button(tb,'入力全文をコピー',copy_input),button(tb,'Clear / 消去',lambda:replace('','入力と結果を消去しました。')),button(tb,'Audit / 照合',launch)]
    cancel=button(tb,'中断',stop.set);button(tb,'使い方',lambda:messagebox.showinfo("使い方｜入力の精度と出力の範囲",HELP))
    ttk.Checkbutton(nav,text="要確認のみ",variable=review,command=change_filter).pack(side='left')
    prev=button(nav,'◀',lambda:turn(-1));ttk.Label(nav,textvariable=paging).pack(side='left');nxt=button(nav,'▶',lambda:turn(1))
    selected_button=button(nav,'選択行をコピー (Ctrl+C)',copy_selected)
    tree.bind('<<TreeviewSelect>>',lambda _:selected_button.configure(state='normal' if tree.selection() and not ctrl.running else 'disabled'))
    tree.bind('<Control-c>',copy_selected)
    output_buttons=[]
    for name,mode,op in [('表示対象をコピー','view','copy'),('全件をコピー','all','copy'),('表示対象を保存','view','save'),('全件を保存','all','save')]:
        output_buttons.append((button(outputs,name,lambda m=mode,o=op:export(m,o)),name,mode))
    replace(SAMPLE,"例を表示中。元の8列の数値で照合できます。");root.protocol("WM_DELETE_WINDOW",lambda:(stop.set(),root.destroy()));root.mainloop();return 0

if __name__=='__main__':raise SystemExit(main())
