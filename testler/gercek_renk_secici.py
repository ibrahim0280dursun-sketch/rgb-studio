# -*- coding: utf-8 -*-
"""Renk seçiciyi GERÇEK Tk penceresiyle dener (sahte 'stricttk' boyut / yerleşim hatalarını göremez).
Uygulamayı baştan kurmaz: doğrudan renk seçiciyi açar. Ekran yoksa (bulut) atlanır.

    python testler/gercek_renk_secici.py
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "program", "dosyalar"))
import tkinter as tk

try:
    root = tk.Tk()
except tk.TclError as e:
    print("atlandı: ekran yok (%s)" % e)
    sys.exit(0)
from studio.parcaciklar import ColorPicker

root.geometry("900x600+80+80")
tk.Frame(root, width=900, height=600).pack()
root.update()
cp = ColorPicker(root, (255, 0, 0))
win, P = cp.win, cp.PAD


def wait(ms):
    done = tk.BooleanVar(value=False)
    root.after(ms, lambda: done.set(True))
    root.wait_variable(done)


def click(x, y):
    cp.sv.event_generate("<Button-1>", x=x, y=y)
    root.update()
    return cp.rgb()


# 1) açılışta kendi kendine büyümez
sizes = []
for _ in range(6):
    wait(250)
    sizes.append((win.winfo_width(), win.winfo_height(), cp.SV))
assert len(set(sizes)) == 1 and cp.SV == ColorPicker.SV, sizes
print("açılış boyutu sabit:", sizes[0])

# 2) dört köşe: hem karenin son pikseli hem çevresindeki pay
S = cp.SV
for name, (x, y), want in (("sağ üst", (S + P - 1, P), (255, 0, 0)), ("sağ üst pay", (S + 2 * P - 1, 0), (255, 0, 0)),
                           ("sol üst pay", (0, 0), (255, 255, 255)), ("sol alt pay", (0, S + 2 * P - 1), (0, 0, 0)),
                           ("sağ alt pay", (S + 2 * P - 1, S + 2 * P - 1), (0, 0, 0))):
    got = click(x, y)
    assert got == want, (name, got, want)
x0, y0, x1, y1 = cp.sv.coords(cp._sv_mark)
assert x0 >= 0 and y0 >= 0 and x1 <= S + 2 * P and y1 <= S + 2 * P, (x0, y0, x1, y1)     # halka köşede de tam görünür
print("köşeler seçiliyor, halka tuvalin içinde")

# 3) pencere elle büyütülünce kare aynı kadar büyür ve orada durur
w, h = sizes[0][0], sizes[0][1]
win.geometry("%dx%d" % (w + 100, h + 100))
sizes = []
for _ in range(5):
    wait(250)
    sizes.append((win.winfo_width(), win.winfo_height(), cp.SV))
assert sizes[-1] == (w + 100, h + 100, ColorPicker.SV + 100) and len(set(sizes[1:])) == 1, sizes
assert click(cp.SV + 2 * P - 1, 0) == cp.rgb() and cp.s == 1.0 and cp.v == 1.0
print("elle büyütme:", sizes[-1])
win.destroy()
root.destroy()
print("gerçek pencere: renk seçici tamam")
