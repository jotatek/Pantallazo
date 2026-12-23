#!/usr/bin/env python3
"""PyPrintScreen - clon ligero de Gadwin PrintScreen (Windows + Linux/X11).

Dependencias:  pip install pillow mss pynput
"""
import os, sys, re, io, json, time, queue, shutil, subprocess
import tkinter as tk
from tkinter import ttk, colorchooser, filedialog, messagebox, font as tkfont

import mss
from PIL import Image, ImageDraw, ImageFont, ImageTk, ImageEnhance
from pynput import keyboard, mouse

IS_WIN = sys.platform.startswith("win")
if IS_WIN:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        pass

CFG_FILE = os.path.join(os.path.expanduser("~"), ".pyprintscreen.json")
BLUE = "#1e5a96"

DEFAULT_WM = dict(text="Jaime %#d-%b-%y %#H.%M", font="Segoe UI" if IS_WIN else "DejaVu Sans",
                  wrap=True, size=8, style="Italic", weight="Bold", underline=True, strike=False,
                  halign="Right", valign="Bottom", angle=-45, color="#800000", opacity=100)
DEFAULT = dict(hide=True, cursor=False, resize=False, resize_pct=50, wm_on=False,
               hk_full="<print_screen>", hk_region="<ctrl>+<print_screen>",
               save=True, folder=os.path.join(os.path.expanduser("~"), "Pictures"),
               fmt="png", pattern="Capture_%Y%m%d_%H%M%S", clip=False, open=False, wm=DEFAULT_WM)


def load_cfg():
    cfg = json.loads(json.dumps(DEFAULT))
    try:
        with open(CFG_FILE, encoding="utf-8") as f:
            data = json.load(f)
        wm = data.pop("wm", {})
        cfg.update(data); cfg["wm"].update(wm)
    except Exception:
        pass
    return cfg


def save_cfg(cfg):
    try:
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    except Exception:
        pass


# ---------------------------------------------------------------- fechas
def fmt_time(t):
    """Acepta %#d (Windows) y %-d (Linux) en ambos sistemas."""
    t = re.sub(r"%[#-](\w)", lambda m: time.strftime("%" + m.group(1)).lstrip("0") or "0", t)
    return time.strftime(t)


# ---------------------------------------------------------------- fuentes
_fonts = None


def font_files():
    global _fonts
    if _fonts is None:
        _fonts = []
        if IS_WIN:
            dirs = [os.path.join(os.environ.get("WINDIR", "C:/Windows"), "Fonts")]
        else:
            dirs = ["/usr/share/fonts", "/usr/local/share/fonts",
                    os.path.expanduser("~/.local/share/fonts"), os.path.expanduser("~/.fonts")]
        for d in dirs:
            for r, _, fs in os.walk(d):
                for f in fs:
                    if f.lower().endswith((".ttf", ".otf")):
                        _fonts.append((os.path.join(r, f),
                                       re.sub(r"[-_ ]", "", os.path.splitext(f)[0].lower())))
    return _fonts


def find_font(name, bold, italic, px):
    for n in (name, "DejaVu Sans", "Liberation Sans", "Arial"):
        key = n.lower().replace(" ", "")
        best, best_score = None, -1
        for path, stem in font_files():
            if not stem.startswith(key):
                continue
            r = stem[len(key):]
            if any(x in r for x in ("semi", "light", "cond", "black", "thin", "medium")):
                continue
            b = "bold" in r or r in ("b", "bi", "z", "bd", "bdit")
            i = "italic" in r or "oblique" in r or r in ("i", "bi", "z", "it", "bdit")
            if r and not (b or i) and r not in ("regular", "book"):
                continue
            score = (b == bold) + (i == italic)
            if score > best_score:
                best, best_score = path, score
        if best:
            try:
                return ImageFont.truetype(best, px)
            except Exception:
                pass
    return ImageFont.load_default(px)


# ---------------------------------------------------------------- marca de agua
def render_wm(base, wm, text):
    base = base.convert("RGB")
    f = find_font(wm["font"], wm["weight"] == "Bold", wm["style"] == "Italic",
                  max(6, round(wm["size"] * 96 / 72)))
    meas = ImageDraw.Draw(Image.new("L", (1, 1)))
    lines, maxw = [], int(base.width * 0.9)
    for para in text.split("\n"):
        if wm["wrap"]:
            cur = ""
            for w in para.split(" "):
                t = (cur + " " + w).strip()
                if cur and meas.textlength(t, font=f) > maxw:
                    lines.append(cur); cur = w
                else:
                    cur = t
            lines.append(cur)
        else:
            lines.append(para)
    asc, desc = f.getmetrics()
    lh = asc + desc + 2
    widths = [int(meas.textlength(l, font=f)) for l in lines]
    W, H = max(widths + [1]) + 4, lh * len(lines) + 4
    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(layer)
    c = wm["color"].lstrip("#")
    fill = (int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), int(255 * wm["opacity"] / 100))
    lw = max(1, round(f.size / 12))
    for k, (l, w) in enumerate(zip(lines, widths)):
        x = {"Left": 2, "Center": (W - w) // 2, "Right": W - w - 2}[wm["halign"]]
        y = 2 + k * lh
        ld.text((x, y), l, font=f, fill=fill)
        if wm["underline"]:
            ld.line((x, y + asc + 2, x + w, y + asc + 2), fill=fill, width=lw)
        if wm["strike"]:
            ld.line((x, y + int(asc * 0.6), x + w, y + int(asc * 0.6)), fill=fill, width=lw)
    layer = layer.rotate(-wm["angle"], expand=True, resample=Image.BICUBIC)
    m = 6
    x = {"Left": m, "Center": (base.width - layer.width) // 2,
         "Right": base.width - layer.width - m}[wm["halign"]]
    y = {"Top": m, "Middle": (base.height - layer.height) // 2,
         "Bottom": base.height - layer.height - m}[wm["valign"]]
    base.paste(layer, (x, y), layer)
    return base


# ---------------------------------------------------------------- portapapeles
def to_clipboard(img):
    try:
        if IS_WIN:
            import ctypes
            buf = io.BytesIO(); img.convert("RGB").save(buf, "BMP")
            data = buf.getvalue()[14:]
            k, u = ctypes.windll.kernel32, ctypes.windll.user32
            k.GlobalAlloc.restype = ctypes.c_void_p
            k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
            k.GlobalLock.restype = ctypes.c_void_p
            k.GlobalLock.argtypes = [ctypes.c_void_p]
            k.GlobalUnlock.argtypes = [ctypes.c_void_p]
            u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
            h = k.GlobalAlloc(0x42, len(data)); p = k.GlobalLock(h)
            ctypes.memmove(p, data, len(data)); k.GlobalUnlock(h)
            u.OpenClipboard(None); u.EmptyClipboard(); u.SetClipboardData(8, h); u.CloseClipboard()
            return True
        buf = io.BytesIO(); img.save(buf, "PNG")
        for cmd in (["wl-copy", "--type", "image/png"],
                    ["xclip", "-selection", "clipboard", "-t", "image/png", "-i"]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, input=buf.getvalue(), timeout=5)
                return True
    except Exception:
        pass
    return False


# ---------------------------------------------------------------- diálogo Watermark Format
class WatermarkDialog(tk.Toplevel):
    def __init__(self, parent, wm, on_ok):
        super().__init__(parent)
        self.title("Watermark Format"); self.resizable(False, False)
        self.transient(parent); self.on_ok = on_ok
        self.v = {
            "text": tk.StringVar(value=wm["text"]), "font": tk.StringVar(value=wm["font"]),
            "wrap": tk.BooleanVar(value=wm["wrap"]), "size": tk.IntVar(value=wm["size"]),
            "style": tk.StringVar(value=wm["style"]), "weight": tk.StringVar(value=wm["weight"]),
            "underline": tk.BooleanVar(value=wm["underline"]), "strike": tk.BooleanVar(value=wm["strike"]),
            "halign": tk.StringVar(value=wm["halign"]), "valign": tk.StringVar(value=wm["valign"]),
            "angle": tk.IntVar(value=wm["angle"]), "opacity": tk.IntVar(value=wm["opacity"]),
        }
        self.color = wm["color"]
        self.grid_var = tk.BooleanVar(value=False)
        p = dict(padx=6, pady=5, sticky="w")
        ttk.Label(self, text="Text:").grid(row=0, column=0, **p)
        ttk.Entry(self, textvariable=self.v["text"], width=64).grid(row=0, column=1, columnspan=5, padx=6, sticky="we")
        ttk.Label(self, text="Font:").grid(row=1, column=0, **p)
        ttk.Combobox(self, textvariable=self.v["font"], width=28,
                     values=sorted(set(tkfont.families(parent)))).grid(row=1, column=1, columnspan=2, **p)
        ttk.Checkbutton(self, text="Word Wrapping", variable=self.v["wrap"]).grid(row=1, column=3, **p)
        ttk.Label(self, text="Size:").grid(row=2, column=0, **p)
        ttk.Spinbox(self, from_=4, to=200, textvariable=self.v["size"], width=8).grid(row=2, column=1, **p)
        ttk.Label(self, text="Horizontal Alignment:").grid(row=2, column=2, **p)
        ttk.Combobox(self, textvariable=self.v["halign"], values=["Left", "Center", "Right"],
                     state="readonly", width=10).grid(row=2, column=3, **p)
        ttk.Label(self, text="Style:").grid(row=3, column=0, **p)
        ttk.Combobox(self, textvariable=self.v["style"], values=["Normal", "Italic"],
                     state="readonly", width=8).grid(row=3, column=1, **p)
        ttk.Label(self, text="Vertical Alignment:").grid(row=3, column=2, **p)
        ttk.Combobox(self, textvariable=self.v["valign"], values=["Top", "Middle", "Bottom"],
                     state="readonly", width=10).grid(row=3, column=3, **p)
        ttk.Label(self, text="Weight:").grid(row=4, column=0, **p)
        ttk.Combobox(self, textvariable=self.v["weight"], values=["Normal", "Bold"],
                     state="readonly", width=8).grid(row=4, column=1, **p)
        ttk.Label(self, text="Drawing Angle:").grid(row=4, column=2, **p)
        ttk.Spinbox(self, from_=-180, to=180, textvariable=self.v["angle"], width=8).grid(row=4, column=3, **p)
        ttk.Checkbutton(self, text="Underline", variable=self.v["underline"]).grid(row=5, column=1, **p)
        ttk.Label(self, text="Color:").grid(row=5, column=2, **p)
        self.cbtn = tk.Button(self, width=10, bg=self.color, activebackground=self.color,
                              relief="groove", command=self.pick_color)
        self.cbtn.grid(row=5, column=3, **p)
        ttk.Checkbutton(self, text="Strikethrough", variable=self.v["strike"]).grid(row=6, column=1, **p)
        ttk.Label(self, text="Opacity:").grid(row=6, column=2, **p)
        ttk.Scale(self, from_=0, to=100, variable=self.v["opacity"], length=120,
                  command=lambda _=None: self.preview()).grid(row=6, column=3, **p)
        self.canvas = tk.Canvas(self, width=180, height=165, bg="white", highlightthickness=1,
                                highlightbackground="#cccccc")
        self.canvas.grid(row=1, column=4, rowspan=6, padx=10, pady=5)
        ttk.Separator(self).grid(row=7, column=0, columnspan=6, sticky="we", pady=8, padx=6)
        ttk.Checkbutton(self, text="Show Transparency Grid", variable=self.grid_var,
                        command=self.preview).grid(row=8, column=0, columnspan=3, **p)
        ttk.Button(self, text="OK", command=self.ok).grid(row=8, column=4, sticky="e", padx=6)
        ttk.Button(self, text="Cancel", command=self.destroy).grid(row=8, column=5, padx=6)
        for k, var in self.v.items():
            if k != "text":
                var.trace_add("write", lambda *_: self.preview())
        self.preview()
        self.grab_set()

    def pick_color(self):
        c = colorchooser.askcolor(self.color, parent=self)[1]
        if c:
            self.color = c; self.cbtn.config(bg=c, activebackground=c); self.preview()

    def get(self):
        d = {}
        for k, var in self.v.items():
            try:
                d[k] = var.get()
            except tk.TclError:
                d[k] = DEFAULT_WM[k]
        d["color"] = self.color
        return d

    def preview(self):
        W, H = 180, 165
        bg = Image.new("RGB", (W, H), "white")
        if self.grid_var.get():
            d = ImageDraw.Draw(bg)
            for yy in range(0, H, 10):
                for xx in range(0, W, 10):
                    if (xx // 10 + yy // 10) % 2:
                        d.rectangle((xx, yy, xx + 9, yy + 9), fill="#d8d8d8")
        try:
            img = render_wm(bg, self.get(), "AaBb CcDd")
        except Exception:
            img = bg
        self.tkimg = ImageTk.PhotoImage(img)
        self.canvas.create_image(0, 0, anchor="nw", image=self.tkimg)

    def ok(self):
        self.on_ok(self.get()); self.destroy()


# ---------------------------------------------------------------- app principal
class App:
    PAGES = ["Preferences", "Hot-Keys", "Image", "Post-Capture"]

    def __init__(self):
        self.cfg = load_cfg()
        self.q = queue.Queue()
        self.listener = None
        self.root = tk.Tk()
        self.root.title("PyPrintScreen"); self.root.geometry("680x440")
        side = tk.Frame(self.root, bg="#f0f0f0", width=150); side.pack(side="left", fill="y")
        self.body = tk.Frame(self.root, bg="white"); self.body.pack(side="left", fill="both", expand=True)
        self.status = tk.StringVar(value="Ready")
        bar = tk.Frame(self.body, bg="#f0f0f0"); bar.pack(side="bottom", fill="x")
        ttk.Button(bar, text="Capture Screen", command=lambda: self.capture("full")).pack(side="left", padx=6, pady=6)
        ttk.Button(bar, text="Capture Region", command=lambda: self.capture("region")).pack(side="left", pady=6)
        ttk.Label(bar, textvariable=self.status).pack(side="right", padx=8)
        self.pages, self.tabs = {}, {}
        for n in self.PAGES:
            t = tk.Label(side, text=n, anchor="w", padx=12, pady=14, bg="#f0f0f0", font=("TkDefaultFont", 10, "bold"))
            t.pack(fill="x"); t.bind("<Button-1>", lambda e, n=n: self.show(n)); self.tabs[n] = t
            self.pages[n] = tk.Frame(self.body, bg="white", padx=16, pady=12)
        self.build_prefs(); self.build_hotkeys(); self.build_image(); self.build_post()
        self.show("Image")
        self.start_hotkeys()
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.after(100, self.poll)

    # ---- helpers UI
    def show(self, name):
        for n, f in self.pages.items():
            f.pack_forget(); self.tabs[n].config(bg="#f0f0f0", fg="black")
        self.pages[name].pack(fill="both", expand=True)
        self.tabs[name].config(bg=BLUE, fg="white")

    def check(self, page, text, key, row, indent=0):
        v = tk.BooleanVar(value=self.cfg[key])
        v.trace_add("write", lambda *_: self.set(key, v.get()))
        ttk.Checkbutton(self.pages[page], text=text, variable=v).grid(row=row, column=0, sticky="w", padx=indent, pady=4)

    def set(self, key, val):
        self.cfg[key] = val; save_cfg(self.cfg)

    # ---- páginas
    def build_prefs(self):
        self.check("Preferences", "Hide this window while capturing", "hide", 0)

    def build_hotkeys(self):
        p = self.pages["Hot-Keys"]
        ttk.Label(p, text="Format: <ctrl>+<shift>+f   /   <print_screen>   /   <alt>+<f9>",
                  foreground="#666").grid(row=0, column=0, columnspan=2, sticky="w", pady=6)
        self.hk = {}
        for i, (key, label) in enumerate((("hk_full", "Capture screen:"), ("hk_region", "Capture region:")), 1):
            ttk.Label(p, text=label).grid(row=i, column=0, sticky="w", pady=6)
            self.hk[key] = tk.StringVar(value=self.cfg[key])
            ttk.Entry(p, textvariable=self.hk[key], width=30).grid(row=i, column=1, sticky="w", padx=8)
        ttk.Button(p, text="Apply", command=self.apply_hotkeys).grid(row=3, column=1, sticky="w", padx=8, pady=8)

    def build_image(self):
        P = "Image"; p = self.pages[P]
        self.check(P, "Capture the Mouse Cursor", "cursor", 0)
        self.check(P, "Resize Captured Image", "resize", 1)
        r = tk.Frame(p, bg="white"); r.grid(row=2, column=0, sticky="w", padx=22)
        ttk.Label(r, text="Size (%):").pack(side="left")
        pct = tk.IntVar(value=self.cfg["resize_pct"])
        pct.trace_add("write", lambda *_: self._safe(pct, "resize_pct"))
        ttk.Spinbox(r, from_=1, to=400, textvariable=pct, width=6).pack(side="left", padx=6)
        self.check(P, "Add Watermark", "wm_on", 3)
        tk.Button(p, text="...", bg=BLUE, fg="white", relief="flat", width=4,
                  command=lambda: WatermarkDialog(self.root, self.cfg["wm"], self.set_wm)).grid(row=3, column=1, padx=10)

    def _safe(self, var, key):
        try:
            self.set(key, var.get())
        except tk.TclError:
            pass

    def set_wm(self, wm):
        self.cfg["wm"] = wm; save_cfg(self.cfg)

    def build_post(self):
        P = "Post-Capture"; p = self.pages[P]
        self.check(P, "Save to file", "save", 0)
        r = tk.Frame(p, bg="white"); r.grid(row=1, column=0, sticky="w", padx=22)
        folder = tk.StringVar(value=self.cfg["folder"])
        folder.trace_add("write", lambda *_: self.set("folder", folder.get()))
        ttk.Entry(r, textvariable=folder, width=38).pack(side="left")
        ttk.Button(r, text="...", width=3,
                   command=lambda: folder.set(filedialog.askdirectory(initialdir=folder.get()) or folder.get())).pack(side="left", padx=4)
        r2 = tk.Frame(p, bg="white"); r2.grid(row=2, column=0, sticky="w", padx=22, pady=4)
        ttk.Label(r2, text="Format:").pack(side="left")
        fmt = tk.StringVar(value=self.cfg["fmt"])
        fmt.trace_add("write", lambda *_: self.set("fmt", fmt.get()))
        ttk.Combobox(r2, textvariable=fmt, values=["png", "jpg", "bmp"], state="readonly", width=6).pack(side="left", padx=6)
        ttk.Label(r2, text="Name:").pack(side="left")
        pat = tk.StringVar(value=self.cfg["pattern"])
        pat.trace_add("write", lambda *_: self.set("pattern", pat.get()))
        ttk.Entry(r2, textvariable=pat, width=24).pack(side="left", padx=6)
        self.check(P, "Copy to clipboard", "clip", 3)
        self.check(P, "Open file after saving", "open", 4)

    # ---- hotkeys
    def start_hotkeys(self):
        if self.listener:
            self.listener.stop()
        try:
            self.listener = keyboard.GlobalHotKeys({
                self.cfg["hk_full"]: lambda: self.q.put("full"),
                self.cfg["hk_region"]: lambda: self.q.put("region")})
            self.listener.start()
        except Exception as e:
            self.listener = None
            self.status.set("Invalid hot-key")
            messagebox.showwarning("Hot-Keys", f"Could not register hot-keys:\n{e}")

    def apply_hotkeys(self):
        for k, v in self.hk.items():
            self.cfg[k] = v.get().strip()
        save_cfg(self.cfg); self.start_hotkeys()
        if self.listener:
            self.status.set("Hot-keys updated")

    def poll(self):
        try:
            while True:
                self.capture(self.q.get_nowait())
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    # ---- captura
    def capture(self, mode):
        if self.cfg["hide"]:
            self.root.withdraw()
        self.root.after(250, lambda: self._grab(mode))

    def _grab(self, mode):
        try:
            with mss.mss() as sct:
                mon = sct.monitors[1]
                raw = sct.grab(mon)
                img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            if self.cfg["cursor"]:
                x, y = mouse.Controller().position
                x -= mon["left"]; y -= mon["top"]
                pts = [(0, 0), (0, 17), (4, 13), (8, 20), (11, 19), (7, 12), (12, 12)]
                ImageDraw.Draw(img).polygon([(x + a, y + b) for a, b in pts], fill="white", outline="black")
            if mode == "region":
                self.select_region(img)
            else:
                self.finish(img)
        except Exception as e:
            self.root.deiconify(); self.status.set(f"Error: {e}")

    def select_region(self, shot):
        top = tk.Toplevel(self.root)
        top.attributes("-fullscreen", True); top.attributes("-topmost", True)
        top.config(cursor="crosshair")
        top.update_idletasks()
        cw, ch = top.winfo_screenwidth(), top.winfo_screenheight()
        dim = ImageEnhance.Brightness(shot).enhance(0.55).resize((cw, ch))
        tkimg = ImageTk.PhotoImage(dim)
        cv = tk.Canvas(top, width=cw, height=ch, highlightthickness=0); cv.pack()
        cv.create_image(0, 0, anchor="nw", image=tkimg); cv.image = tkimg
        st = {}

        def down(e): st["a"] = (e.x, e.y); st["r"] = cv.create_rectangle(e.x, e.y, e.x, e.y, outline="#ff3030", width=2)
        def move(e):
            if "a" in st: cv.coords(st["r"], st["a"][0], st["a"][1], e.x, e.y)
        def up(e):
            if "a" not in st: return
            x0, y0 = st["a"]; x1, y1 = e.x, e.y
            top.destroy()
            sx, sy = shot.width / cw, shot.height / ch
            box = (int(min(x0, x1) * sx), int(min(y0, y1) * sy), int(max(x0, x1) * sx), int(max(y0, y1) * sy))
            if box[2] - box[0] > 2 and box[3] - box[1] > 2:
                self.finish(shot.crop(box))
            else:
                self.root.deiconify()
        def esc(e): top.destroy(); self.root.deiconify()
        cv.bind("<ButtonPress-1>", down); cv.bind("<B1-Motion>", move); cv.bind("<ButtonRelease-1>", up)
        top.bind("<Escape>", esc); top.focus_force()

    def finish(self, img):
        c = self.cfg
        if c["resize"] and c["resize_pct"] != 100:
            f = c["resize_pct"] / 100
            img = img.resize((max(1, int(img.width * f)), max(1, int(img.height * f))), Image.LANCZOS)
        if c["wm_on"]:
            img = render_wm(img, c["wm"], fmt_time(c["wm"]["text"]))
        msg = []
        if c["save"]:
            os.makedirs(c["folder"], exist_ok=True)
            path = os.path.join(c["folder"], fmt_time(c["pattern"]) + "." + c["fmt"])
            img.convert("RGB").save(path)
            msg.append(os.path.basename(path))
            if c["open"]:
                try:
                    os.startfile(path) if IS_WIN else subprocess.Popen(["xdg-open", path])
                except Exception:
                    pass
        if c["clip"]:
            msg.append("clipboard" if to_clipboard(img) else "clipboard failed (install xclip/wl-clipboard)")
        self.status.set("Saved: " + ", ".join(msg) if msg else "Captured")
        self.root.deiconify()

    def quit(self):
        if self.listener:
            self.listener.stop()
        save_cfg(self.cfg); self.root.destroy()

    def run(self):
        self.root.mainloop()


if __name__ == "__main__":
    App().run()
