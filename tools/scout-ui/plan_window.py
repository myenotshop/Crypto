"""Read-only synthetic UI01 inspector: python -I -B plan_window.py ID ROOT."""
import argparse
from pathlib import Path
import sys

if __name__ == "__main__":
    if not sys.flags.isolated:
        raise SystemExit("Нужен запуск python -I -B plan_window.py")
    sys.path.insert(0, str(Path(__file__).resolve().parent))

import plan_history as history

RELOAD = "Открыть исходный план"
COMPARE = "Сверить с копией"


class Inspector:
    """No profile selection by default, no writes, no reveal action."""

    def __init__(self, window, root, episode):
        import tkinter as tk
        self.root, self.episode = root, episode
        self.plan = None
        self.busy = False
        window.title("Енот · проверка сохранённого объяснения")
        window.geometry("900x640")
        window.minsize(470, 350)
        bar = tk.Frame(window, padx=10, pady=8)
        bar.pack(fill="x")
        self.reload = tk.Button(bar, text=RELOAD, command=self.open)
        self.compare = tk.Button(bar, text=COMPARE, command=self.choose)
        for control in (self.reload, self.compare):
            control.pack(side="left", padx=4)
        scroll = tk.Scrollbar(window)
        scroll.pack(side="right", fill="y")
        self.body = tk.Text(window, wrap="word", padx=18, pady=16, font=("TkDefaultFont", 12),
                            spacing3=8, yscrollcommand=scroll.set)
        self.body.pack(fill="both", expand=True)
        scroll.configure(command=self.body.yview)
        self.open()

    def display(self, code, text):
        if code:
            self.plan = None
        self.body.configure(state="normal", foreground="#933615" if code else "#12364b")
        self.body.delete("1.0", "end")
        self.body.insert("1.0", text)
        self.body.configure(state="disabled")
        self.compare.configure(state="normal" if self.plan else "disabled")

    def open(self):
        if self.busy:
            return
        self.plan = None
        try:
            plan = history.read_plan(self.root, self.episode)
            result = history.describe(plan)
            self.plan = plan
        except history.app.RegistrationMismatch:
            result = 2, "Версия программы или учебного набора изменилась. Нужна исходная версия."
        except Exception:
            result = 2, "Исходный план не подтверждён. Проверьте копию и номер эпизода."
        self.display(*result)

    def choose(self):
        from tkinter import filedialog
        if self.busy or self.plan is None:
            return
        self.busy = True
        self.reload.configure(state="disabled")
        self.compare.configure(state="disabled")
        try:
            path = filedialog.askdirectory(title="Вторая тестовая копия истории", mustexist=True)
            # Recheck the original even on cancel. The modal dialog runs its own event loop.
            result = history.inspect(self.episode, self.root, Path(path) if path else None,
                                     expected=self.plan)
        except Exception:
            result = 2, "Сверка прервана. Откройте исходный план заново."
        finally:
            self.busy = False
            self.reload.configure(state="normal")
        self.display(*result)


def main():
    import tkinter as tk
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("episode")
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    window = tk.Tk()
    Inspector(window, args.root, args.episode)
    window.mainloop()


if __name__ == "__main__":
    main()
