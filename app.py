import csv
import os
import sqlite3
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from pathlib import Path

APP_NAME = "LiftGurtlyHil"
APP_VERSION = "2.5.4"
BRANDS = ("Otis", "KONE", "Schindler")
DISCLAIMER = ("СПРАВОЧНАЯ ИНФОРМАЦИЯ. Приложение не заменяет официальную документацию "
              "производителя. Диагностику и любые работы с лифтом должен выполнять "
              "только обученный и допущенный специалист.")

def data_dir():
    root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / APP_NAME
    root.mkdir(parents=True, exist_ok=True)
    return root

DB_PATH = data_dir() / "liftgurtlyhil.db"

def connect():
    db = sqlite3.connect(DB_PATH)
    db.row_factory = sqlite3.Row
    db.executescript("""
    PRAGMA foreign_keys=ON;
    CREATE TABLE IF NOT EXISTS manufacturers(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL);
    CREATE TABLE IF NOT EXISTS models(id INTEGER PRIMARY KEY, manufacturer_id INTEGER NOT NULL REFERENCES manufacturers(id), name TEXT NOT NULL, UNIQUE(manufacturer_id,name));
    CREATE TABLE IF NOT EXISTS errors(id INTEGER PRIMARY KEY, model_id INTEGER NOT NULL REFERENCES models(id), code TEXT NOT NULL, name TEXT DEFAULT '', description TEXT DEFAULT '', possible_causes TEXT DEFAULT '', check_steps TEXT DEFAULT '', urgency TEXT DEFAULT '', safety_note TEXT DEFAULT '', source_note TEXT DEFAULT '', UNIQUE(model_id,code));
    CREATE TABLE IF NOT EXISTS favorites(error_id INTEGER PRIMARY KEY REFERENCES errors(id) ON DELETE CASCADE);
    CREATE TABLE IF NOT EXISTS search_history(id INTEGER PRIMARY KEY, query TEXT NOT NULL, searched_at TEXT DEFAULT CURRENT_TIMESTAMP);
    """)
    for brand in BRANDS:
        db.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)", (brand,))
    db.commit()
    return db

class LiftGurtlyHil:
    def __init__(self, root):
        self.root = root
        self.db = connect()
        self.closing = False
        self.root.title(f"{APP_NAME} v{APP_VERSION}")
        self.root.geometry("1080x700")
        self.root.minsize(850, 560)
        self.root.configure(bg="#f1f5f9")
        self.root.protocol("WM_DELETE_WINDOW", self.animate_exit)
        self.build_ui()
        self.refresh()

    def build_ui(self):
        top = tk.Frame(self.root, bg="#0f172a", height=76)
        top.pack(fill="x")
        top.pack_propagate(False)
        tk.Label(top, text=f"⬆  Lift", fg="white", bg="#0f172a",
                 font=("Segoe UI", 22, "bold")).pack(side="left", padx=(22, 0))
        tk.Label(top, text="GurtlyHil", fg="#38bdf8", bg="#0f172a",
                 font=("Segoe UI", 22, "bold")).pack(side="left")
        tk.Label(top, text="СПРАВОЧНИК КОДОВ ОШИБОК ЛИФТОВ", fg="#cbd5e1",
                 bg="#0f172a", font=("Segoe UI", 9)).pack(side="right", padx=22)

        bar = ttk.Frame(self.root, padding=12)
        bar.pack(fill="x")
        self.brand = tk.StringVar(value="Все производители")
        self.model = tk.StringVar(value="Все модели")
        self.query = tk.StringVar()
        ttk.Label(bar, text="Производитель").pack(side="left")
        self.brand_box = ttk.Combobox(bar, textvariable=self.brand, state="readonly", width=18,
                                      values=("Все производители",) + BRANDS)
        self.brand_box.pack(side="left", padx=(6, 14))
        self.brand_box.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Label(bar, text="Поиск").pack(side="left")
        search = ttk.Entry(bar, textvariable=self.query, width=34)
        search.pack(side="left", padx=6)
        search.bind("<KeyRelease>", lambda e: self.refresh())
        ttk.Button(bar, text="Импорт CSV", command=self.import_csv).pack(side="right", padx=4)
        ttk.Button(bar, text="Шаблон CSV", command=self.export_template).pack(side="right", padx=4)

        body = ttk.Panedwindow(self.root, orient="horizontal")
        body.pack(fill="both", expand=True, padx=12, pady=(0, 10))
        left = ttk.Frame(body, padding=6)
        right = ttk.Frame(body, padding=12)
        body.add(left, weight=1); body.add(right, weight=2)
        ttk.Label(left, text="Найденные коды", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=6)
        self.results = tk.Listbox(left, font=("Segoe UI", 10), activestyle="none")
        self.results.pack(fill="both", expand=True)
        self.results.bind("<<ListboxSelect>>", self.show_selected)
        ttk.Label(right, text="Карточка ошибки", font=("Segoe UI", 12, "bold")).pack(anchor="w")
        self.details = tk.Text(right, wrap="word", font=("Segoe UI", 10), bg="white",
                               relief="flat", padx=12, pady=12)
        self.details.pack(fill="both", expand=True, pady=8)
        self.details.configure(state="disabled")
        foot = tk.Frame(self.root, bg="#fff7ed")
        foot.pack(fill="x", side="bottom")
        tk.Label(foot, text="⚠  " + DISCLAIMER, bg="#fff7ed", fg="#9a3412",
                 font=("Segoe UI", 8), wraplength=1020, justify="left",
                 padx=12, pady=8).pack(fill="x")

    def refresh(self):
        q = self.query.get().strip()
        brand = self.brand.get()
        sql = """SELECT e.*, m.name AS model, mf.name AS manufacturer
                 FROM errors e JOIN models m ON m.id=e.model_id
                 JOIN manufacturers mf ON mf.id=m.manufacturer_id WHERE 1=1"""
        args = []
        if brand != "Все производители":
            sql += " AND mf.name=?"; args.append(brand)
        if q:
            sql += " AND (e.code LIKE ? OR e.name LIKE ? OR e.description LIKE ?)"
            args += [f"%{q}%"] * 3
            if len(q) >= 2:
                self.db.execute("INSERT INTO search_history(query) VALUES(?)", (q,))
        sql += " ORDER BY mf.name,m.name,e.code LIMIT 500"
        self.rows = self.db.execute(sql, args).fetchall()
        self.results.delete(0, "end")
        for r in self.rows:
            self.results.insert("end", f"[{r['manufacturer']}] {r['model']} — {r['code']}  {r['name']}")
        self.set_details("Выберите код ошибки слева.\n\nДобавляйте проверенные сведения через импорт CSV.")

    def set_details(self, value):
        self.details.configure(state="normal"); self.details.delete("1.0", "end")
        self.details.insert("1.0", value); self.details.configure(state="disabled")

    def show_selected(self, _event=None):
        sel = self.results.curselection()
        if not sel: return
        r = self.rows[sel[0]]
        fields = [("Производитель", r["manufacturer"]), ("Модель", r["model"]),
                  ("Код", r["code"]), ("Название", r["name"]), ("Описание", r["description"]),
                  ("Возможные причины", r["possible_causes"]), ("Шаги проверки", r["check_steps"]),
                  ("Срочность", r["urgency"]), ("Предупреждение", r["safety_note"]),
                  ("Источник", r["source_note"])]
        self.set_details("\n\n".join(f"{k}:\n{v or '—'}" for k,v in fields))

    def import_csv(self):
        path = filedialog.askopenfilename(filetypes=[("CSV", "*.csv")])
        if not path: return
        count = 0
        try:
            with open(path, "r", encoding="utf-8-sig", newline="") as f:
                reader = csv.DictReader(f)
                required = {"manufacturer","model","code"}
                if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                    raise ValueError("Нужны колонки manufacturer, model, code")
                for row in reader:
                    brand = (row.get("manufacturer") or "").strip()
                    model = (row.get("model") or "").strip()
                    code = (row.get("code") or "").strip()
                    if not brand or not model or not code: continue
                    self.db.execute("INSERT OR IGNORE INTO manufacturers(name) VALUES(?)",(brand,))
                    mid = self.db.execute("SELECT id FROM manufacturers WHERE name=?",(brand,)).fetchone()[0]
                    self.db.execute("INSERT OR IGNORE INTO models(manufacturer_id,name) VALUES(?,?)",(mid,model))
                    model_id = self.db.execute("SELECT id FROM models WHERE manufacturer_id=? AND name=?",(mid,model)).fetchone()[0]
                    cols = ("name","description","possible_causes","check_steps","urgency","safety_note","source_note")
                    vals = [row.get(c,"") or "" for c in cols]
                    self.db.execute("""INSERT INTO errors(model_id,code,name,description,possible_causes,check_steps,urgency,safety_note,source_note)
                      VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(model_id,code) DO UPDATE SET
                      name=excluded.name,description=excluded.description,possible_causes=excluded.possible_causes,
                      check_steps=excluded.check_steps,urgency=excluded.urgency,safety_note=excluded.safety_note,source_note=excluded.source_note""",
                      [model_id,code]+vals)
                    count += 1
            self.db.commit(); self.refresh()
            messagebox.showinfo(APP_NAME, f"Импортировано/обновлено записей: {count}")
        except Exception as exc:
            self.db.rollback(); messagebox.showerror("Ошибка импорта", str(exc))

    def export_template(self):
        path = filedialog.asksaveasfilename(defaultextension=".csv", initialfile="LiftGurtlyHil_errors_template.csv",
                                             filetypes=[("CSV","*.csv")])
        if not path: return
        columns = ["manufacturer","model","code","name","description","possible_causes","check_steps","urgency","safety_note","source_note"]
        with open(path,"w",encoding="utf-8-sig",newline="") as f:
            w=csv.DictWriter(f,fieldnames=columns); w.writeheader()
        messagebox.showinfo(APP_NAME, "Пустой шаблон CSV сохранён.")

    def animate_exit(self):
        if self.closing: return
        self.closing = True
        try:
            self.root.attributes("-alpha", 1.0)
            def fade(a=1.0):
                a -= 0.08
                if a <= 0:
                    self.db.close(); self.root.destroy(); return
                self.root.attributes("-alpha", a)
                self.root.after(22, lambda: fade(a))
            fade()
        except tk.TclError:
            self.db.close(); self.root.destroy()

def draw_brand(canvas):
    # Vector-style rendering based on the supplied LiftGurtlyHil SVG mark.
    canvas.create_rectangle(0,0,640,240,fill="white",outline="")
    canvas.create_rectangle(42,34,202,194,fill="#1e3a8a",outline="",width=0)
    canvas.create_rectangle(83,60,161,168,fill="#0f172a",outline="")
    canvas.create_rectangle(88,65,120,163,fill="#e2e8f0",outline="")
    canvas.create_rectangle(124,65,156,163,fill="#cbd5e1",outline="")
    canvas.create_polygon(122,42,140,60,104,60,fill="#fbbf24",outline="")
    canvas.create_polygon(122,186,140,168,104,168,fill="#fbbf24",outline="")
    canvas.create_text(235,105,text="Lift",anchor="w",fill="#0f172a",font=("Segoe UI",42,"bold"))
    canvas.create_text(325,105,text="GurtlyHil",anchor="w",fill="#0ea5e9",font=("Segoe UI",42,"bold"))
    canvas.create_rectangle(238,126,300,131,fill="#fbbf24",outline="")
    canvas.create_text(238,157,text="LIFTLER  •  HYZMAT  •  YGTYBARLYLYK",anchor="w",
                       fill="#475569",font=("Segoe UI",11))

def launch():
    root = tk.Tk()
    root.withdraw()
    splash = tk.Toplevel(root)
    splash.overrideredirect(True)
    splash.configure(bg="white")
    width,height=640,240
    x=(splash.winfo_screenwidth()-width)//2; y=(splash.winfo_screenheight()-height)//2
    splash.geometry(f"{width}x{height}+{x}+{y}")
    splash.attributes("-alpha",0.0)
    canvas=tk.Canvas(splash,width=width,height=height,bg="white",highlightthickness=0)
    canvas.pack(fill="both",expand=True)
    draw_brand(canvas)
    canvas.create_text(320,210,text=f"Загрузка справочника…  •  v{APP_VERSION}",fill="#64748b",font=("Segoe UI",9))
    def fade_in(a=0.0):
        a=min(1.0,a+0.08); splash.attributes("-alpha",a)
        if a<1: splash.after(25,lambda:fade_in(a))
        else: splash.after(950, open_main)
    def open_main():
        splash.destroy()
        root.deiconify()
        LiftGurtlyHil(root)
    fade_in()
    root.mainloop()

if __name__ == "__main__":
    launch()
