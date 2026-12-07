import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys, types
sys.path.insert(0,_os.path.join(_TEST,'stricttk')); sys.modules['openrgb']=None
import tkinter as tk
sys.path.insert(0,_PROG)
import rgb_studio as r
binds={}
def bind(self, seq=None, func=None, add=None):
    self._chk(); binds.setdefault((id(self),seq),[]).append(func); return "b"
tk.Misc.bind=bind
root=tk.Tk(); box=tk.Frame(root)
for _ in range(50):                       # 50 kez yeniden çizim (eski etiketler silinir)
    for w in box.winfo_children(): w.destroy()
    lbl=tk.Label(box, text="x"); r.auto_wrap(lbl, box)
cbs=binds[(id(box),"<Configure>")]; print("bağlantı sayısı:", len(cbs)); assert len(cbs)==1
dead=tk.Label(box,text="y"); r.auto_wrap(dead, box); dead.destroy()
for cb in cbs: cb(types.SimpleNamespace(width=500))
assert lbl.kw["wraplength"]==456 and len(box._wrap_targets)==1
# eski davranış: silinmiş etikete yazmaya çalışırdı
print("silinmiş etiketler atlandı, canlı etiket güncellendi: OK")
