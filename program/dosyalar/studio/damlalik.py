"""Ekrandan renk alma penceresi: ayrı süreçte çalışır (sistem.ekrandan_renk), ekranın görüntüsünü tam ekran gösterir;
tıklanan noktanın rengini "#rrggbb" olarak yazar, Esc / sağ tık vazgeçer. WebView2'nin kendi damlalığı çalışmıyor.

Bağlı olduğu modüller: yok (tkinter, pillow)
"""
import ctypes
import sys
import tkinter as tk

from PIL import Image, ImageGrab, ImageTk

ZOOM, CELLS = 12, 11          # büyüteç: 11 × 11 piksel, 12 kat


def magnify(img, x, y):
    """(x, y) çevresindeki CELLS × CELLS pikselin büyütülmüş görüntüsü."""
    h = CELLS // 2
    return img.crop((x - h, y - h, x + h + 1, y + h + 1)).resize((CELLS * ZOOM,) * 2, Image.NEAREST)


def main():
    u = ctypes.windll.user32
    u.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))     # gerçek pikseller (ölçekli ve çok monitörlü ekranlar)
    left, top = u.GetSystemMetrics(76), u.GetSystemMetrics(77)
    shot = ImageGrab.grab(all_screens=True).convert("RGB")
    w, h = shot.size
    root = tk.Tk()
    root.overrideredirect(True)
    root.geometry(f"{w}x{h}{left:+d}{top:+d}")
    root.attributes("-topmost", True)
    cv = tk.Canvas(root, width=w, height=h, highlightthickness=0, cursor="crosshair")
    cv.pack()
    photo = ImageTk.PhotoImage(shot)
    cv.create_image(0, 0, image=photo, anchor="nw")
    size = CELLS * ZOOM
    lens = cv.create_image(0, 0, anchor="nw")
    ring = cv.create_rectangle(0, 0, 0, 0, outline="#ffffff", width=2)
    cell = cv.create_rectangle(0, 0, 0, 0, outline="#ff0000")
    back = cv.create_rectangle(0, 0, 0, 0, fill="#111111", outline="#ffffff")
    text = cv.create_text(0, 0, fill="#ffffff", font=("Segoe UI", -16, "bold"))
    color = lambda e: "#%02x%02x%02x" % shot.getpixel((max(0, min(w - 1, e.x)), max(0, min(h - 1, e.y))))

    def move(e):
        x = e.x + 24 if e.x + 24 + size < w else e.x - 24 - size          # ekranın kenarında öteki yana geçer
        y = e.y + 24 if e.y + 60 + size < h else e.y - 60 - size
        cv.lens = ImageTk.PhotoImage(magnify(shot, e.x, e.y))
        cv.itemconfigure(lens, image=cv.lens)
        cv.coords(lens, x, y)
        cv.coords(ring, x, y, x + size, y + size)
        m = CELLS // 2 * ZOOM
        cv.coords(cell, x + m, y + m, x + m + ZOOM, y + m + ZOOM)
        cv.coords(back, x, y + size, x + size, y + size + 30)
        cv.coords(text, x + size / 2, y + size + 15)
        cv.itemconfigure(text, text=color(e).upper())

    def pick(e):
        print(color(e), flush=True)
        root.destroy()

    cv.bind("<Motion>", move)
    cv.bind("<Button-1>", pick)
    cv.bind("<Button-3>", lambda e: root.destroy())
    root.bind("<Escape>", lambda e: root.destroy())
    root.focus_force()
    root.mainloop()


if __name__ == "__main__" and sys.platform == "win32":
    main()
