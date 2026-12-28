"""Test helper: a minimal stand-in for tkinter, enough to build and drive the engine window without a display.

Records every text shown; buttons can be found by text and invoked. Not Tk: layout, fonts and events are not checked.
"""
import sys, types


class Widget:
    def __init__(self, parent=None, **options):
        self.parent, self.options, self.children, self.alive = parent, dict(options), [], True
        if parent is not None:
            parent.children.append(self)

    def cget(self, key):
        return self.options.get(key, '')

    def configure(self, **options):
        self.options.update(options)
    config = configure

    def __setitem__(self, key, value):
        self.options[key] = value

    def __getitem__(self, key):
        return self.options.get(key)

    def winfo_children(self):
        return [x for x in self.children if x.alive]

    def destroy(self):
        self.alive = False
        for x in self.children:
            x.destroy()

    def invoke(self):
        if self.options.get('state') != 'disabled' and self.options.get('command'):
            return self.options['command']()

    def bbox(self, *args):
        return (0, 0, 1, 1)

    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        return lambda *args, **named: None

    # combobox
    def get(self):
        return self.options.get('value', '')

    def set(self, value):
        self.options['value'] = value


class Tk(Widget):
    def __init__(self, *args, **named):
        super().__init__(None)
        self.tk = types.SimpleNamespace(call=lambda *a: 'x11')


class Font:
    def __init__(self, *args, **named):
        pass

    def metrics(self, *args):
        return 15

    def measure(self, text):
        return 7 * len(str(text))


def texts(widget):
    out = []
    for x in widget.winfo_children():
        if x.options.get('text'):
            out.append(str(x.options['text']))
        out.extend(texts(x))
    return out


def buttons(widget, title):
    found = []
    for x in widget.winfo_children():
        if x.options.get('text') == title and 'command' in x.options:
            found.append(x)
        found.extend(buttons(x, title))
    return found


def install():
    tk = types.ModuleType('tkinter')
    for name in ('Frame', 'Label', 'Button', 'Canvas', 'Text', 'Scrollbar', 'Toplevel'):
        setattr(tk, name, type(name, (Widget,), {}))
    tk.Tk = Tk
    tk.ttk = types.ModuleType('tkinter.ttk')
    tk.ttk.Combobox = type('Combobox', (Widget,), {})
    tk.ttk.Scrollbar = type('Scrollbar', (Widget,), {})
    tk.font = types.ModuleType('tkinter.font')
    tk.font.Font = Font
    tk.messagebox = types.SimpleNamespace(askyesnocancel=lambda *a, **k: None, askokcancel=lambda *a, **k: False,
                                          showerror=lambda *a, **k: None)
    tk.filedialog = types.SimpleNamespace(askdirectory=lambda *a, **k: '')
    tk.simpledialog = types.SimpleNamespace(askstring=lambda *a, **k: None)
    sys.modules.update({'tkinter': tk, 'tkinter.ttk': tk.ttk, 'tkinter.font': tk.font})
    return tk
