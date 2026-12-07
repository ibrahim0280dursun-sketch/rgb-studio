import os as _os, tempfile as _tf
_TEST = _os.path.dirname(_os.path.abspath(__file__))
_PROG = _os.path.join(_os.path.dirname(_TEST), "program", "dosyalar")
_TMP = _tf.gettempdir()
import sys
sys.path.insert(0,_os.path.join(_TEST,'stricttk')); sys.modules['openrgb']=None
import tkinter as tk
sys.path.insert(0,_PROG)
import rgb_studio as r
root=tk.Tk()
fs=[r.FlowFrame(root) for _ in range(50)]
for f in fs:
    tk.Label(f,text="a"); f.flow_width=300
for f in fs[1:]: f.schedule()               # pencere açılırken hepsi yerleşim bekliyor
fs[0].relayout()                            # ilki update_idletasks çağırır -> diğerleri onun içinde çalışır
for _ in range(10):
    cbs=list(tk.AFTER); tk.AFTER.clear()
    for cb in cbs: cb and cb()
assert not tk.IDLE_LOOP and not tk.IDLE
print("yerleşim boşta-iş döngüsüne girmiyor: OK")
# eski (11.2/11.3) davranış gerçekten donuyor muydu?
def old(self):
    if r.FlowFrame._busy: self.schedule(); return
    r.FlowFrame._busy=True
    try: self._relayout()
    finally: r.FlowFrame._busy=False
r.FlowFrame.relayout=old
for f in fs[1:]: f.schedule()
fs[0].relayout(); print("eski davranış (v11.2/11.3) sonsuz döngüye giriyor mu:", tk.IDLE_LOOP); assert tk.IDLE_LOOP
