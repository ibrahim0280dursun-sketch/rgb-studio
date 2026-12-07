"""Gerçek tkinter'in çökme yaratan kurallarını taklit eden sıkı sahte Tk (ekransız test için)."""
import json, os, itertools
import multiprocessing as _mp
if _mp.current_process().name != "MainProcess":
    # Windows'ta fan süreci "spawn" ile açılır ve test dosyasını baştan çalıştırır (ikinci bir uygulama kurar,
    # test takılır). Alt süreç burada hemen çıkar: testler gerçek fan donanımına da dokunmamış olur.
    os._exit(0)
import sys as _sys, traceback as _tb
def _fail(*exc):
    # Test hata verince uygulamanın iş parçacıkları süreci açık tutuyordu (çalıştırıcı 10 dk bekliyordu).
    _tb.print_exception(*exc); _sys.stderr.flush(); _sys.stdout.flush(); os._exit(1)
_sys.excepthook = _fail
# Windows'ta pystray kurulu: testler gerçek tepsi simgesi açıyor, onun iş parçacığı test bitince süreci kapatmıyordu.
# Kurulu değilmiş gibi davranılır (Linux'taki durum); tepsiyi deneyen test kendi sahtesini önceden koyar.
_sys.modules.setdefault("pystray", None)
_HERE = os.path.dirname(os.path.dirname(__file__))
OPTS = json.load(open(os.path.join(_HERE, "tk_options.json")))
REAL_METHODS = set(open(os.path.join(_HERE, "tk_methods.txt")).read().split())
class TclError(Exception): pass
_ids = itertools.count(1)
AFTER = []
IDLE = []
IDLE_LOOP = False
class _Interp: pass
INTERP = _Interp()
_root = None
GRID_OPTS = {"row","column","rowspan","columnspan","sticky","padx","pady","ipadx","ipady","in_"}
PACK_OPTS = {"after","anchor","before","expand","fill","in_","ipadx","ipady","padx","pady","side"}
PLACE_OPTS = {"x","y","relx","rely","anchor","width","height","relwidth","relheight","bordermode","in_"}
ROWCOL_OPTS = {"weight","minsize","pad","uniform"}
def _check_opts(cls, kw):
    allowed = set(OPTS.get(cls, {}).get("opts", []))
    if not allowed: return
    bad = [k for k in kw if k.rstrip("_") not in allowed and k not in allowed]
    if bad: raise TclError(f'{cls}: bilinmeyen seçenek "-{bad[0]}"')
class Misc:
    _cls = "Misc"
    def __init__(self, master=None, cnf=None, **kw):
        global _root
        if master is None: master = _root
        _check_opts(self._cls, kw)
        self.master = master
        self.tk = INTERP
        self.children = {}
        self.widgetName = self._cls.lower()
        self._name = f"!{self.widgetName}{next(_ids)}"
        self._w = (master._w.rstrip(".") + "." + self._name) if master is not None else "."
        self.kw = dict(kw); self._gm = None; self._slaves = {"pack":0,"grid":0}; self.items=[]
        if master is not None: master._chk(); master.children[self._name] = self
    def _chk(self):
        if self.__dict__.get("_dead"):
            raise TclError(f'invalid command name "{self._w}"')
        if not (isinstance(self._w, str) and self._w.startswith(".")):
            raise TclError(f'bad window path name "{self._w!r}" (tkinter iç adı _w bozulmuş)')
        if self.tk is not INTERP or not isinstance(self.children, dict):
            raise TclError("tkinter iç alanları (tk/children) bozulmuş")
    def __getattr__(self, name):
        if name.startswith("__") or name not in REAL_METHODS:
            raise AttributeError(f"{type(self).__name__} nesnesinde '{name}' yok")
        def noop(*a, **k):
            self._chk(); return None
        return noop
    # --- seçenekler ---
    def configure(self, cnf=None, **kw):
        self._chk(); _check_opts(self._cls, kw); self.kw.update(kw)
    config = configure
    def __setitem__(self, k, v): self.configure(**{k: v})
    def __getitem__(self, k): self._chk(); return self.kw.get(k, 0)
    def cget(self, k): return self[k]
    # --- yerleşim yöneticileri ---
    def _manage(self, mgr, kw, allowed):
        self._chk()
        bad = [k for k in kw if k not in allowed]
        if bad: raise TclError(f'{mgr}: bilinmeyen seçenek "-{bad[0]}"')
        m = self.master
        other = "grid" if mgr == "pack" else "pack" if mgr == "grid" else None
        if other and m._slaves[other] > 0:
            raise TclError(f"cannot use geometry manager {mgr} inside {m._w} which already has slaves managed by {other}")
        if self._gm in ("pack","grid"): m._slaves[self._gm] -= 1
        self._gm = mgr
        if mgr in ("pack","grid"): m._slaves[mgr] += 1
    def pack(self, cnf=None, **kw): self._manage("pack", kw, PACK_OPTS)
    pack_configure = pack
    def grid(self, cnf=None, **kw): self._manage("grid", kw, GRID_OPTS)
    grid_configure = grid
    def place(self, cnf=None, **kw): self._manage("place", kw, PLACE_OPTS)
    place_configure = place
    def _forget(self):
        self._chk()
        if self._gm in ("pack","grid"): self.master._slaves[self._gm] -= 1
        self._gm = None
    pack_forget = grid_forget = place_forget = _forget
    def columnconfigure(self, index, cnf=None, **kw):
        self._chk(); bad=[k for k in kw if k not in ROWCOL_OPTS]
        if bad: raise TclError(f'columnconfigure: bilinmeyen "-{bad[0]}"')
    rowconfigure = grid_columnconfigure = grid_rowconfigure = columnconfigure
    def destroy(self):
        self.__dict__["_dead"] = True
        for c in list(self.children.values()): c.destroy()
        if self.master is not None:
            self.master.children.pop(self._name, None)
            if self._gm in ("pack","grid"): self.master._slaves[self._gm] -= 1
    def winfo_children(self): self._chk(); return list(self.children.values())
    def winfo_exists(self):
        if self.__dict__.get("_dead"): return 0
        w = self
        while w.master is not None:
            if w.master.children.get(w._name) is not w: return 0
            w = w.master
        return 1
    # --- bilgiler / olaylar ---
    def winfo_width(self): self._chk(); return 900
    def winfo_height(self): self._chk(); return 400
    def winfo_reqwidth(self): self._chk(); return 80
    def winfo_reqheight(self): self._chk(); return 30
    def bind(self, seq=None, func=None, add=None): self._chk(); return "b"
    def bind_all(self, seq=None, func=None, add=None): self._chk(); return "b"
    def after(self, ms, func=None, *a): self._chk(); AFTER.append(func); return "after#1"
    def after_idle(self, func, *a):
        # gerçek Tk gibi: boşta işleri update_idletasks() içinde HEMEN çalıştırılır (yeni eklenenler dahil)
        self._chk(); cell = {"f": func, "done": False}; IDLE.append(cell)
        def run(cell=cell):
            if not cell["done"]:
                cell["done"] = True; cell["f"]()
        AFTER.append(run); return "after#2"
    def update_idletasks(self):
        self._chk(); n = 0
        while IDLE:
            cell = IDLE.pop(0)
            if cell["done"]: continue
            n += 1
            if n > 5000:
                global IDLE_LOOP; IDLE_LOOP = True
                raise TclError("update_idletasks: sonsuz boşta-iş döngüsü (arayüz donardı)")
            cell["done"] = True; cell["f"]()
    def state(self, newstate=None): self._chk(); return getattr(self, "_state", "normal")
    def withdraw(self): self._chk(); self._state = "withdrawn"
    def deiconify(self): self._chk(); self._state = "normal"
class Tk(Misc):
    _cls = "Tk"
    def __init__(self, *a, **k):
        global _root
        Misc.__init__(self, None); _root = self; self.report_callback_exception = None
    def mainloop(self, n=0): pass
def _w(name, base=Misc):
    return type(name, (base,), {"_cls": name})
Frame = _w("Frame"); Label = _w("Label"); Button = _w("Button"); Toplevel = _w("Toplevel")
Scale = _w("Scale"); Checkbutton = _w("Checkbutton"); Spinbox = _w("Spinbox"); Entry = _w("Entry")
class Listbox(Misc):
    _cls = "Listbox"
    def insert(self, idx, *els):
        self._chk()
        for e in els:
            if idx == "end": self.items.append(e)
            else: self.items.insert(int(idx), e)
    def delete(self, first, last=None):
        self._chk()
        if first == 0 and last == "end": self.items = []; return
        if isinstance(first,int) and first < len(self.items): self.items.pop(first)
    def yview(self, *a):
        self._chk()
        if a: return None
        return (getattr(self, "_top", 0.0), 1.0)
    def yview_moveto(self, f): self._chk(); self._top = float(f)
    def see(self, i): self._chk(); self._seen = i
    def selection_clear(self, *a): self._chk(); self.__dict__.pop("sel", None)
    def get(self, i, last=None): self._chk(); return self.items[i] if isinstance(i,int) and i < len(self.items) else ""
    def size(self): return len(self.items)
    def itemconfigure(self, index, cnf=None, **kw):
        self._chk()
        bad=[k for k in kw if k not in ("background","bg","foreground","fg","selectbackground","selectforeground")]
        if bad: raise TclError(f'Listbox itemconfigure: bilinmeyen "-{bad[0]}"')
    def selection_set(self, first, last=None): self._chk(); self.sel = first
    def curselection(self): return (self.sel,) if hasattr(self,"sel") else ()
class Canvas(Misc):
    _cls = "Canvas"
    def _create(self, kind, *a, **kw):
        self._chk()
        allowed = set(OPTS["Canvas"]["items"].get("create_"+kind, []))
        bad = [k for k in kw if k not in allowed]
        if bad: raise TclError(f'create_{kind}: bilinmeyen seçenek "-{bad[0]}"')
        return next(_ids)
    def create_rectangle(self,*a,**k): return self._create("rectangle",*a,**k)
    def create_oval(self,*a,**k): return self._create("oval",*a,**k)
    def create_text(self,*a,**k): return self._create("text",*a,**k)
    def create_line(self,*a,**k): return self._create("line",*a,**k)
    def create_window(self,*a,**k): return self._create("window",*a,**k)
    def create_image(self,*a,**k): return self._create("image",*a,**k)
class _Var:
    def __init__(self, master=None, value=None, name=None): self.v = value
    def get(self): return self.v
    def set(self, v): self.v = v
    def trace_add(self, *a): return "t"
IntVar = DoubleVar = BooleanVar = StringVar = _Var
class PhotoImage:
    def __init__(self, name=None, cnf=None, master=None, **kw):
        if not (kw.get("data") or kw.get("file") or (kw.get("width") and kw.get("height"))):
            raise TclError("PhotoImage: veri yok")
        self.w, self.h = kw.get("width"), kw.get("height")
    def put(self, data, to=None):
        rows = data.split("} {")
        if self.h and len(rows) != self.h: raise TclError(f"PhotoImage.put: {len(rows)} satır, {self.h} bekleniyor")
        first = rows[0].strip("{}").split()
        if self.w and len(first) != self.w: raise TclError(f"PhotoImage.put: {len(first)} sütun, {self.w} bekleniyor")
        for hx in first[:5]:
            if not (hx.startswith("#") and len(hx) == 7): raise TclError(f"geçersiz renk {hx}")
