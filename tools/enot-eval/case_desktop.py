"""Енот v0.1 «Разведчик». One local writer, one fixed synthetic example.

Keep the separate receipts directory trusted. It detects accidental changes
to the sessions, not replacement of the entire local profile.
"""
from datetime import datetime
from pathlib import Path
import json
import re
import shutil
import uuid

import case_screen as case
from costs import require
from memory import as_bytes
from trial import digest, persist


def inventory(folder):
    """Bind every file, including the exports and the original role replies."""
    entries = []
    for path in sorted(folder.rglob("*"), key=lambda p: p.relative_to(folder).as_posix()):
        require(not path.is_symlink() and not getattr(path, "is_junction", lambda: False)(),
                "Linked entry")
        require(path.is_dir() or path.is_file(), "Unexpected file type")
        entries.append([path.relative_to(folder).as_posix(),
                        None if path.is_dir() else digest(path.read_bytes())])
    return digest(as_bytes(entries))


class Episodes:
    def __init__(self, home):
        self.home = Path(home)
        self.receipts = self.home / "receipts"
        self.sessions = self.home / "sessions"

    def paths(self, name):
        require(re.fullmatch(r"[0-9]{8}-[0-9]{6}-[a-f0-9]{10}", name), "Bad episode")
        return self.sessions / name, self.receipts / name

    def names(self):
        if not self.receipts.exists() and not self.sessions.exists():
            return []
        names = {p.name for p in self.receipts.iterdir()} | {p.name for p in self.sessions.iterdir()}
        for name in names:
            self.paths(name)
        return sorted(names, reverse=True)

    def new(self):
        name = datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:10]
        folder, anchors = self.paths(name)
        anchors.mkdir(parents=True)
        folder.mkdir(parents=True)
        stage = folder / "plan"
        stage.mkdir()
        pin = case.prepare(stage / "journal")
        self._commit(stage, anchors, pin, None)
        return name

    @staticmethod
    def _commit(stage, anchors, pin, result):
        journal = stage / "journal"
        generated = case.export(journal, pin, result)
        generated.rename(stage / "screen")
        generated.parent.rmdir()
        case.export(journal, pin, result, check=stage / "screen")
        receipt = as_bytes([pin, result, inventory(stage)])
        persist(anchors / stage.name, receipt)

    def read(self, name):
        folder, anchors = self.paths(name)
        for p in (self.home, self.sessions, self.receipts, folder, anchors):
            require(p.is_dir() and not p.is_symlink() and not getattr(p,"is_junction",lambda: False)(),
                    "Bad storage")
        stages = {p.name for p in folder.iterdir()}
        require(stages == {p.name for p in anchors.iterdir()} and
                stages in ({"plan"}, {"plan","outcome"}), "Incomplete save")
        original = None
        for step in ("plan","outcome"):
            if step not in stages:
                break
            stage, anchor = folder / step, anchors / step
            require(stage.is_dir() and not stage.is_symlink() and not anchor.is_symlink()
                    and not getattr(stage,"is_junction",lambda: False)(), "Linked stage")
            raw = anchor.read_bytes()
            pin, result, expected = json.loads(raw)
            require(raw == as_bytes([pin, result, expected]) and inventory(stage) == expected,
                    "Changed episode")
            if step == "plan":
                require(result is None, "Premature disclosure")
                original = pin
            else:
                require(pin == original and result, "Mismatched outcome")
            case.export(stage / "journal", pin, result, check=stage / "screen")
        before, report = case.view(stage / "journal", original, result)
        return original, result, before, report

    def reveal(self, name):
        folder, anchors = self.paths(name)
        pin, result, _, _ = self.read(name)
        require(result is None, "Already revealed")
        stage = folder / "outcome"
        # Exclusive claim. An interrupted save is visible, never silently
        # rolled back to an old plan or another previously successful case.
        stage.mkdir()
        journal = stage / "journal"
        shutil.copytree(folder / "plan" / "journal", journal)
        result = case.reveal(journal, pin, "demo")
        self._commit(stage, anchors, pin, result)


def content(before, report):
    """Presentation derived only from the verified fixture, in decision order."""
    row = before["row"]
    data = {c["symbol"]: c["inputs"] for c in before["snapshot"]["candidates"]}
    cards = []
    for symbol in case.PLAN.initial:
        turnover = row["selection"]["selected"][symbol]["value"]
        prices = [p for _, _, p, _ in before["minutes"][symbol]]
        if symbol in row["rejected"]:
            lines = ["Отсев радара", row["rejected"][symbol], "До оценки не дошёл"]
        else:
            answers = {a["actor"]: a for a in row["answers"] if a["symbol"] == symbol}
            idea = answers["local"]
            lines = [f'Цена {data[symbol]["price"]["value"]}    OI {data[symbol]["oi"]["value"]}',
                     f'Вход {idea["trigger"]["level"]}   Отмена {idea["cancel"]["level"]}   Цель {idea["target"]["level"]}',
                     "По обороту — " + ("вход" if answers["A"]["status"] == "idea" else "пропуск")]
        cards.append((symbol, turnover, prices, lines))
    fee, start = case.linked.FEE, case.linked.INITIAL
    first, second = [data[s]["price"]["value"] + fee for s in (case.A, case.B)]
    notes = [
        f"За выбор A говорит больший открытый интерес (OI). Против — у B больше оборот. Порог отбора {case.M.rule.reject_below}.",
        f"На каждом счёте {start}. Енот проверяет A первой по OI. С комиссией нужно {first}, останется {start-first}. На B нужно {second}.",
        f"Альтернатива берёт лидера оборота. Третий вариант пропускает оба входа. Комиссия за сторону {fee}.",
        "Выход через 60 секунд. Исполнение по уровням отмены и цели не моделируется. Нет данных о стакане и проскальзывании.",
        case._timing(before)]
    results = case._accounts(report)[0] if report is not None else []
    return cards, notes, results


NAVY, TEAL, PAPER, MUTED = "#142c45", "#087563", "#eff4f7", "#445e72"


class Window:
    def __init__(self, root, store):
        import tkinter as tk
        from tkinter import ttk
        self.tk, self.store, self.active = tk, store, None
        root.title("Енот v0.1 «Разведчик»  /  Учебный эпизод M1")
        root.geometry("1080x780")
        root.minsize(760, 490)
        root.configure(bg=PAPER)
        bar = tk.Frame(root, bg=NAVY, padx=20, pady=14)
        bar.pack(fill="x")
        self.label(bar,"Енот   /   Разведчик     ·     M1",18,"white",True).pack(side="left")
        self.label(bar,"ИМИТАЦИЯ    /    БЕЗ ТОРГОВЛИ",11,"#88edce",True).pack(side="right")
        menu = tk.Frame(root, bg=PAPER, padx=18, pady=12)
        menu.pack(fill="x")
        def button(title, action, color):
            widget = tk.Button(menu, text=title, command=action, bg=color, fg="white",
                               activebackground="#275670", activeforeground="white",
                               font=("Segoe UI",10,"bold"), relief="flat", padx=13, pady=7)
            widget.pack(side="left", padx=(0,8))
            return widget
        self.new_button = button("Новый пример", self.new, NAVY)
        self.show_button = button("Раскрыть", self.reveal, TEAL)
        self.show_button.configure(state="disabled")
        self.picker = ttk.Combobox(menu, state="readonly", width=29, postcommand=self.refresh)
        self.picker.pack(side="left", padx=8)
        self.picker.bind("<<ComboboxSelected>>", lambda _: self.clear())
        self.open_button = button("Открыть прежний", self.open, NAVY)
        self.canvas = tk.Canvas(root, bg=PAPER, highlightthickness=0)
        scroll = ttk.Scrollbar(root, command=self.canvas.yview)
        scroll.pack(side="right", fill="y")
        self.canvas.configure(yscrollcommand=scroll.set)
        self.canvas.pack(fill="both", expand=True)
        self.body = tk.Frame(self.canvas, bg=PAPER, padx=18)
        item = self.canvas.create_window(0, 0, anchor="nw", window=self.body)
        self.canvas.bind("<Configure>",lambda evt: self.canvas.itemconfigure(item,width=evt.width))
        self.body.bind("<Configure>",lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        root.bind("<MouseWheel>",lambda evt: self.canvas.yview_scroll(-1 if evt.delta>0 else 1,"units"))
        self.label(self.body,"Создайте учебный пример или выберите сохранённый эпизод.",14).pack(pady=40)
        self.refresh()

    def label(self, parent, value, size=11, color=NAVY, bold=False):
        return self.tk.Label(parent, text=value, bg=parent.cget("bg"), fg=color, justify="left",
                             anchor="w", font=("Segoe UI",size,"bold" if bold else "normal"))

    def clear(self):
        self.active = None
        self.show_button.configure(state="disabled")
        for child in self.body.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)

    def error(self):
        self.clear()
        self.label(self.body,"Проверка не пройдена. Результат скрыт.",15,"#a63521",True).pack(pady=24)
        self.label(self.body,"Проверьте журнал, обе квитанции и версию программы. Исходные файлы сохранены.").pack()

    def refresh(self):
        try:
            choices = self.store.names()
            self.picker.configure(values=choices)
            if choices and not self.picker.get():
                self.picker.set(choices[0])
        except Exception:
            self.error()

    def new(self):
        self.load("new")

    def open(self):
        self.load("open")

    def reveal(self):
        self.load("reveal")

    def load(self, action):
        old = self.active
        self.clear()
        try:
            name = self.picker.get()
            if action == "new":
                name = self.store.new()
                self.picker.set(name)
                self.picker.configure(values=self.store.names())
            elif action == "reveal":
                require(old and name == old, "Wrong selection")
                self.store.reveal(name)
            if not name:
                self.label(self.body,"Сохранённых примеров пока нет. Нажмите «Новый пример».").pack(pady=30)
                return
            pin, result, before, report = self.store.read(name)
            self.draw(pin, result, before, report)
            self.active = name
            if not result:
                self.show_button.configure(state="normal")
        except Exception:
            self.error()

    def draw(self, pin, result, before, report):
        cards, notes, results = content(before, report)
        def line(value, size=11, color=MUTED, bold=False):
            widget = self.label(self.body,value,size,color,bold)
            widget.pack(fill="x",pady=2)
            widget.bind("<Configure>",lambda e: widget.configure(wraplength=max(100,e.width-12)))
        def grid():
            frame = self.tk.Frame(self.body,bg=PAPER)
            frame.pack(fill="x",pady=8)
            panels = []
            for i in range(3):
                frame.columnconfigure(i, weight=1, uniform="card")
                p = self.tk.Frame(frame,bg="white",padx=12,pady=10)
                p.grid(row=0,column=i,sticky="nsew",padx=4)
                panels.append(p)
            return panels
        line("01    План до исхода     /     " + pin[:12],14,NAVY,True)
        line("Цены на 0, 15, 30 и 45 секундах минуты. У каждого графика своя шкала.",10)
        for panel,(symbol, turnover, prices, detail) in zip(grid(),cards,strict=True):
            self.label(panel, f"{symbol}    ·    оборот {turnover}",11,NAVY,True).pack(anchor="w")
            chart = self.tk.Canvas(panel,bg="white",height=46,width=180,highlightthickness=0)
            chart.pack(fill="x")
            def plot(evt, graph=chart, values=prices):
                graph.delete("all")
                lo, hi = min(values), max(values)
                coords = [(14+i*(evt.width-30)/(len(values)-1),29-24*(v-lo)/max(1,hi-lo))
                          for i,v in enumerate(values)]
                graph.create_line(*[n for point in coords for n in point],fill=TEAL,width=2)
                for (x,y),v in zip(coords,values):
                    graph.create_oval(x-3,y-3,x+3,y+3,fill=TEAL,outline="")
                    graph.create_text(x,40,text=str(v),fill=MUTED,font=("Segoe UI",9))
            chart.bind("<Configure>", plot)
            for value in detail:
                self.label(panel,value,10).pack(anchor="w")
        for note in notes:
            line(note,10)
        if not results:
            line("План сохранён. Нажмите «Раскрыть», чтобы увидеть исход.",12,TEAL,True)
            return
        line("02    Через минуту   /   после комиссий     ·     " + result[:12],14,NAVY,True)
        for panel,(role,title,detail,net) in zip(grid(),results,strict=True):
            self.label(panel,role,11,NAVY,True).pack(anchor="w")
            self.label(panel,title,16,TEAL if net and net>0 else "#a63521" if net else NAVY,True).pack(anchor="w")
            for value in detail:
                self.label(panel,value,10).pack(anchor="w")
        line(case._entry_note(report),10)
        line("Просадка по шагам 10 секунд. Один пример не доказывает прибыльность.",10)


def main():
    import tkinter as tk
    root = tk.Tk()
    Window(root, Episodes(Path.home() / "Enot-M1-v01"))
    root.mainloop()


if __name__ == "__main__":
    main()
