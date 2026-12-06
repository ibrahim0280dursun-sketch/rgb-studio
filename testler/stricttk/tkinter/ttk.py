from . import Misc, TclError
class Style:
    def theme_use(self, *a): pass
    def configure(self, *a, **k): pass
    def map(self, *a, **k): pass
    def layout(self, *a, **k): pass
Scrollbar = type("ttk.Scrollbar", (Misc,), {"_cls": "ttk.Scrollbar"})
Treeview = type("ttk.Treeview", (Misc,), {"_cls": "ttk.Treeview"})
