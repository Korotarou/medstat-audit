"""Offline paste-and-review UI for MedStat Audit. No runtime third-party dependencies."""
import csv
from collections import Counter
import io
from pathlib import Path
import queue
import sys
import threading
from medstat_audit import FIELDS, OUTPUT, audit

MAX_TEXT = 2_000_000
MAX_GUI_ROWS = 5000
PAGE_SIZE = 100
STATUSES = ('decision_error','inconsistent','rounding_ambiguous','unverified','consistent')
SAMPLE = """test,statistic,df1,df2,tail,reported_p,alpha,adjustment
t,2.00,30,,two,.027,.05,none
t,2.00,30,,two,.055,.05,none
z,1.96,,,two,.050,.05,none
"""

class InputError(ValueError):
    """Safe fixed error message, never raw input."""

def parse_text(text):
    """CSV or spreadsheet TSV; preserve written decimal precision."""
    if len(text) > MAX_TEXT:
        raise InputError("Input exceeds 2 million characters. Use smaller batches or CLI.")
    text = text.removeprefix('\ufeff')
    if not text.strip():
        raise InputError("Paste a header and at least one data row.")
    delim = '\t' if '\t' in text.splitlines()[0] else ','
    try:
        rows = csv.reader(io.StringIO(text, newline=''), delimiter=delim, strict=True)
        headers = next(rows, [])
        if len(headers) != len(FIELDS) or set(headers) != set(FIELDS):
            raise InputError("Header must contain exactly the eight documented fields, once each.")
        output = []
        for values in rows:
            if not values:
                continue
            if len(output) >= MAX_GUI_ROWS:
                raise InputError("More than 5,000 data rows. Use smaller batches or CLI.")
            output.append(dict(zip(headers, values)) if len(values)==len(headers) else None)
    except csv.Error:
        raise InputError("Malformed CSV/TSV. Check quoting or use the sample.") from None
    if not output:
        raise InputError("At least one data row is required.")
    return output

def audit_text(text, cancelled=lambda: False):
    """Validate all rows before returning report; cancellation never returns partial data."""
    rows = parse_text(text)
    result = []
    for n, row in enumerate(rows, 1):
        if cancelled():
            raise InputError("Audit cancelled; no results saved.")
        data = audit(row) if row is not None else ('unverified','','','','malformed_csv_row')
        result.append((n,*data))
    if cancelled():
        raise InputError("Audit cancelled; no results saved.")
    return tuple(result)

def summary(rows):
    counts = Counter(r[1] for r in rows)
    return {s: counts[s] for s in STATUSES}

def visible_rows(rows, review_only):
    return tuple(r for r in rows if not review_only or r[1]!='consistent')

def save_new_report(path, rows):
    """Export only fixed engine output, not source fields; exclusive create."""
    if not rows:
        raise InputError("No results to save.")
    path = Path(path)
    with path.open('x', encoding='utf-8', newline='') as fh:
        writer = csv.writer(fh, lineterminator='\n')
        writer.writerow(OUTPUT)
        writer.writerows(rows)

def main():
    try:
        import tkinter as tk
        from tkinter import ttk, filedialog, messagebox
        root = tk.Tk()
    except (ImportError, RuntimeError, OSError):
        print("Tkinter unavailable; use python medstat_audit.py INPUT.csv", file=sys.stderr)
        return 2
    except Exception:
        print("Graphical display unavailable; use python medstat_audit.py INPUT.csv", file=sys.stderr)
        return 2

    root.title("MedStat Audit 0.2 | 統計整合性チェック")
    root.geometry("1120x760")
    root.minsize(720, 550)
    root.columnconfigure(0, weight=1)
    root.rowconfigure(2, weight=1)
    root.rowconfigure(5, weight=2)
    ttk.Label(root,text="Paste the eight-column CSV/TSV | CSV・表計算から貼り付け",font=("TkDefaultFont",13,"bold")).grid(row=0,column=0,sticky="w",padx=10,pady=6)
    ttk.Label(root,text="Use synthetic or authorized numerical values only. No patient or identifying data. / 数値のみ・患者情報不可").grid(row=1,column=0,sticky="w",padx=10)
    panel=ttk.Frame(root);panel.grid(row=2,column=0,sticky="nsew",padx=10,pady=5)
    panel.columnconfigure(0,weight=1);panel.rowconfigure(0,weight=1)
    inp=tk.Text(panel,wrap="none",undo=True,maxundo=20,height=6)
    inp.grid(row=0,column=0,sticky="nsew")
    v=ttk.Scrollbar(panel,orient="vertical",command=inp.yview);v.grid(row=0,column=1,sticky="ns")
    h=ttk.Scrollbar(panel,orient="horizontal",command=inp.xview);h.grid(row=1,column=0,sticky="ew")
    inp.configure(yscrollcommand=v.set,xscrollcommand=h.set)
    toolbar=ttk.Frame(root);toolbar.grid(row=3,column=0,sticky="ew",padx=10)
    status=tk.StringVar(value="Ready / 準備完了")
    ttk.Label(root,textvariable=status,wraplength=1000).grid(row=4,column=0,sticky="w",padx=10,pady=5)
    results_panel=ttk.Frame(root);results_panel.grid(row=5,column=0,sticky="nsew",padx=10)
    results_panel.columnconfigure(0,weight=1);results_panel.rowconfigure(0,weight=1)
    tree=ttk.Treeview(results_panel,columns=OUTPUT,show="headings")
    widths=(50,145,115,130,130,310)
    for name,width in zip(OUTPUT,widths):
        tree.heading(name,text=name);tree.column(name,width=width,minwidth=45,stretch=True)
    tree.grid(row=0,column=0,sticky="nsew")
    sy=ttk.Scrollbar(results_panel,orient="vertical",command=tree.yview);sy.grid(row=0,column=1,sticky="ns")
    sx=ttk.Scrollbar(results_panel,orient="horizontal",command=tree.xview);sx.grid(row=1,column=0,sticky="ew")
    tree.configure(yscrollcommand=sy.set,xscrollcommand=sx.set)
    for s,color in [('decision_error','#ffe2e0'),('inconsistent','#fff1d3'),('rounding_ambiguous','#fff8c8'),('unverified','#e8eef8')]:
        tree.tag_configure(s,background=color)
    bottom=ttk.Frame(root);bottom.grid(row=6,column=0,sticky="ew",padx=10,pady=5)
    ttk.Label(root,text="Screening only. Check original analysis; not clinical or misconduct judgment. / 原解析で要確認",wraplength=1000).grid(row=7,column=0,sticky="w",padx=10,pady=5)
    result=()
    review=tk.BooleanVar(value=True)
    page=tk.IntVar(value=0)
    page_label=tk.StringVar(value="0 / 0")
    running=False
    stop=threading.Event()
    jobs=queue.Queue()

    def redraw():
        shown=visible_rows(result,review.get())
        pages=max(1,(len(shown)+PAGE_SIZE-1)//PAGE_SIZE)
        page.set(max(0,min(page.get(),pages-1)))
        tree.delete(*tree.get_children())
        for r in shown[page.get()*PAGE_SIZE:(page.get()+1)*PAGE_SIZE]:
            tree.insert("",tk.END,values=r,tags=(r[1],))
        page_label.set(f"{page.get()+1 if shown else 0}/{pages if shown else 0} · {len(shown)} rows")
        save_button.configure(state="normal" if result and not running else "disabled")
        prev.configure(state="normal" if page.get()>0 else "disabled")
        next_btn.configure(state="normal" if page.get()+1<pages else "disabled")

    def invalidate():
        nonlocal result
        result=();page.set(0);redraw()

    def changed(_=None):
        if inp.edit_modified():
            inp.edit_modified(False)
            if not running:
                invalidate();status.set("Input changed; run again. / 再監査してください")

    def replace(text):
        inp.delete("1.0","end");inp.insert("1.0",text)
        inp.edit_reset();inp.edit_modified(False);invalidate()

    def paste(_=None):
        if running:return "break"
        try:
            s=root.clipboard_get()
        except tk.TclError:
            status.set("Clipboard text unavailable. / 貼り付け不可");return "break"
        current=inp.get("1.0","end-1c")
        try: selected=inp.get("sel.first","sel.last")
        except tk.TclError:selected=""
        if len(current)-len(selected)+len(s)>MAX_TEXT:
            status.set("Clipboard exceeds input limit. / 入力上限超過");return "break"
        if selected:inp.delete("sel.first","sel.last")
        inp.insert("insert",s);invalidate()
        return "break"

    def launch():
        nonlocal running
        if running:return
        invalidate()
        s=inp.get("1.0","end-1c")
        if len(s)>MAX_TEXT:
            status.set("Input exceeds limit. / 入力上限超過");return
        running=True;stop.clear()
        inp.configure(state="disabled")
        for b in (sample_button,paste_button,clear_button,audit_button):b.configure(state="disabled")
        cancel_button.configure(state="normal")
        status.set("Checking… / 照合中")
        def work():
            try:jobs.put((audit_text(s,stop.is_set), None))
            except InputError as e:jobs.put(((),str(e)))
            except Exception:jobs.put(((),"Audit failed; no results saved."))
        threading.Thread(target=work,daemon=True).start()
        root.after(50,poll)

    def poll():
        nonlocal running,result
        try: data,error=jobs.get_nowait()
        except queue.Empty:
            root.after(50,poll);return
        if stop.is_set():data,error=(),"Audit cancelled; no results saved."
        running=False;result=data;page.set(0)
        inp.configure(state="normal")
        for b in (sample_button,paste_button,clear_button,audit_button):b.configure(state="normal")
        cancel_button.configure(state="disabled")
        if error:status.set(error)
        else:
            counts=summary(result)
            status.set(f"Total / 全 {len(result)} · Review / 要確認 {len(result)-counts['consistent']} | "+' · '.join(f"{k}: {v}" for k,v in counts.items()))
        redraw()
    def save():
        if running or not result:return
        path=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")],title="Save ALL results as a new file")
        if not path:return
        try:
            save_new_report(path,result)
            messagebox.showinfo("Saved / 保存","All audit rows saved to a new CSV. / 全件保存")
        except (OSError,InputError):
            messagebox.showerror("Not saved / 保存不可","Existing files are never overwritten. A partial new file may remain after an I/O error; choose a different name. / 上書き不可。失敗時は新規の不完全ファイルが残る場合あり。別名で再実行。")

    inp.bind("<<Modified>>",changed)
    inp.bind("<<Paste>>",paste)
    inp.bind("<Control-v>",paste)
    sample_button=ttk.Button(toolbar,text="Sample / 例",command=lambda:replace(SAMPLE));sample_button.pack(side="left",padx=2)
    paste_button=ttk.Button(toolbar,text="Paste / 貼付",command=paste);paste_button.pack(side="left",padx=2)
    clear_button=ttk.Button(toolbar,text="Clear / 消去",command=lambda:replace(""));clear_button.pack(side="left",padx=2)
    audit_button=ttk.Button(toolbar,text="Audit / 照合",command=launch);audit_button.pack(side="left",padx=2)
    cancel_button=ttk.Button(toolbar,text="Cancel / 中断",command=stop.set,state="disabled");cancel_button.pack(side="left",padx=2)
    ttk.Checkbutton(bottom,text="Review only / 要確認のみ",variable=review,command=lambda:(page.set(0),redraw())).pack(side="left")
    prev=ttk.Button(bottom,text="◀",command=lambda:(page.set(page.get()-1),redraw()));prev.pack(side="left")
    ttk.Label(bottom,textvariable=page_label).pack(side="left",padx=4)
    next_btn=ttk.Button(bottom,text="▶",command=lambda:(page.set(page.get()+1),redraw()));next_btn.pack(side="left")
    save_button=ttk.Button(bottom,text="Save all / 全件CSV保存",command=save,state="disabled");save_button.pack(side="right")
    replace(SAMPLE)
    root.protocol("WM_DELETE_WINDOW",lambda:(stop.set(),root.destroy()))
    root.mainloop()
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
