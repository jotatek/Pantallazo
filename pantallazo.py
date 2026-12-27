#!/usr/bin/env python3
"""Pantallazo - capturas de pantalla con marca de agua (Windows + Linux, X11 y Wayland).

Clon ligero del diálogo "Watermark Format" de Gadwin PrintScreen.
Dependencias: pillow, mss, pynput, pystray
"""
import argparse
import io
import json
import math
import os
import queue
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import webbrowser
import tkinter as tk
from tkinter import colorchooser, filedialog, font as tkfont, messagebox, ttk

from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageTk
from pynput import keyboard, mouse

try:
    import pystray
except ImportError:  # la bandeja es opcional
    pystray = None

import mss

IS_WIN = sys.platform.startswith("win")
IS_LINUX = sys.platform.startswith("linux")
WAYLAND = (not IS_WIN) and os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland"
APP = "Pantallazo"
REPO_URL = "https://github.com/jotatek/Pantallazo"
RAW_URL = "https://raw.githubusercontent.com/jotatek/Pantallazo/HEAD/pantallazo.py"
VERSION = "2.3"  # súbela en cada cambio

if IS_WIN:
    try:
        import ctypes
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP)
    except Exception:
        pass

CFG_FILE = os.path.join(os.path.expanduser("~"), ".pantallazo.json")
OLD_CFG_FILE = os.path.join(os.path.expanduser("~"), ".pyprintscreen.json")
GRAPHITE = "#2b2f36"
RED = "#e0533d"

# ------------------------------------------------------------------ idiomas
STRINGS = {
    "es": {
        "prefs": "Preferencias", "hotkeys": "Atajos", "image": "Imagen", "post": "Post-captura",
        "lang_btn": "English", "version": "Versión",
        "about": "Acerca de", "m_full": "Pantalla", "m_region": "Región", "m_window": "Ventana", "m_config": "Configuración", "m_copy": "Copiar", "m_open": "Abrir archivo", "m_folder": "Abrir carpeta de capturas", "m_close": "Cerrar", "check_upd": "Buscar actualización", "checking": "Comprobando...",
        "upd_new": "Hay una versión nueva: {}. Descárgala desde GitHub.",
        "upd_ok": "Tienes la última versión.", "upd_fail": "No se pudo comprobar. Revisa la conexión.", "status_ready": "Listo",
        "cap_full": "Pantalla completa", "cap_region": "Región", "cap_window": "Ventana",
        "hide": "Ocultar esta ventana al capturar",
        "tray_close": "Al cerrar, minimizar a la bandeja",
        "thumb": "Círculo: mostrar miniatura tras capturar",
        "fade": "Círculo: semitransparente en reposo",
        "autostart": "Iniciar con el sistema, oculta",
        "wayland_hk_info": "En Wayland el sistema bloquea los atajos globales. Asigna atajos de KDE/GNOME a:\n  pantallazo.py --full | --region | --window",
        "hk_info": "Pulsa el campo y escribe la combinación (Esc cancela).",
        "hk_full": "Pantalla completa:", "hk_region": "Región:", "hk_window": "Ventana:",
        "hk_reset": "Restablecer", "hk_dup": "Los atajos no pueden repetirse.",
        "hk_invalid": "Combinación no válida",
        "cursor": "Capturar el cursor del ratón",
        "resize": "Redimensionar la imagen capturada",
        "size_pct": "Tamaño (%):",
        "wm_on": "Añadir marca de agua",
        "save": "Guardar en archivo",
        "folder": "Carpeta:", "fmt": "Formato:", "pattern": "Nombre:",
        "clip": "Copiar al portapapeles",
        "open": "Abrir el archivo tras guardar",
        "saved_title": "Pantallazo guardado",
        "clipboard_ok": "portapapeles", "clipboard_fail": "portapapeles (instala xclip/wl-clipboard)",
        "cancel_title": "Captura cancelada", "cancel_msg": "No se guardó ninguna imagen.",
        "grab_fail": "No se pudo capturar la pantalla",
        "wayland_win": "En Wayland no se pueden enumerar ventanas. Usa la captura de Región.",
        "spectacle_fail": "Falló la captura con Spectacle. Inténtalo de nuevo.",
        "no_windows": "No se encontraron ventanas visibles.",
        "show_window": "Mostrar ventana", "exit": "Salir",
        "wm_title": "Watermark Format",
        "wm_text": "Text:", "wm_font": "Font:", "wm_wrap": "Word Wrapping",
        "wm_size": "Size:", "wm_halign": "Horizontal Alignment:",
        "wm_style": "Style:", "wm_valign": "Vertical Alignment:",
        "wm_weight": "Weight:", "wm_angle": "Drawing Angle:",
        "wm_underline": "Underline", "wm_color": "Color:",
        "wm_strike": "Strikethrough", "wm_opacity": "Opacity:",
        "wm_grid": "Show Transparency Grid", "ok": "OK", "cancel": "Cancel",
        "saved": "Guardado: ", "captured": "Capturado", "error": "Error",
        "tray_fail": "No se pudo iniciar la bandeja del sistema.",
        "hotkeys_title": "Atajos", "hotkeys_err": "No se pudieron registrar los atajos",
    },
    "en": {
        "prefs": "Preferences", "hotkeys": "Hot-Keys", "image": "Image", "post": "Post-Capture",
        "lang_btn": "Español", "version": "Version",
        "about": "About", "m_full": "Screen", "m_region": "Region", "m_window": "Window", "m_config": "Settings", "m_copy": "Copy", "m_open": "Open file", "m_folder": "Open captures folder", "m_close": "Close", "check_upd": "Check for updates", "checking": "Checking...",
        "upd_new": "New version available: {}. Download it from GitHub.",
        "upd_ok": "You have the latest version.", "upd_fail": "Could not check. Verify your connection.", "status_ready": "Ready",
        "cap_full": "Capture Screen", "cap_region": "Capture Region", "cap_window": "Capture Window",
        "hide": "Hide this window while capturing",
        "tray_close": "Minimize to tray on close",
        "thumb": "Circle: show thumbnail after capture",
        "fade": "Circle: see-through when idle",
        "autostart": "Start with system, hidden",
        "wayland_hk_info": "Wayland blocks global hotkeys. Assign KDE/GNOME shortcuts to:\n  pantallazo.py --full | --region | --window",
        "hk_info": "Click a field and press the key combination (Esc cancels).",
        "hk_full": "Capture screen:", "hk_region": "Capture region:", "hk_window": "Capture window:",
        "hk_reset": "Reset", "hk_dup": "Hot-keys must be unique.",
        "hk_invalid": "Invalid hot-key",
        "cursor": "Capture the Mouse Cursor",
        "resize": "Resize Captured Image",
        "size_pct": "Size (%):",
        "wm_on": "Add Watermark",
        "save": "Save to file",
        "folder": "Folder:", "fmt": "Format:", "pattern": "Name:",
        "clip": "Copy to clipboard",
        "open": "Open file after saving",
        "saved_title": "Pantallazo saved",
        "clipboard_ok": "clipboard", "clipboard_fail": "clipboard (install xclip/wl-clipboard)",
        "cancel_title": "Capture cancelled", "cancel_msg": "No image was saved.",
        "grab_fail": "Could not capture the screen",
        "wayland_win": "Wayland cannot list windows. Use Region capture instead.",
        "spectacle_fail": "Spectacle capture failed. Try again.",
        "no_windows": "No visible windows found.",
        "show_window": "Show window", "exit": "Exit",
        "wm_title": "Watermark Format",
        "wm_text": "Text:", "wm_font": "Font:", "wm_wrap": "Word Wrapping",
        "wm_size": "Size:", "wm_halign": "Horizontal Alignment:",
        "wm_style": "Style:", "wm_valign": "Vertical Alignment:",
        "wm_weight": "Weight:", "wm_angle": "Drawing Angle:",
        "wm_underline": "Underline", "wm_color": "Color:",
        "wm_strike": "Strikethrough", "wm_opacity": "Opacity:",
        "wm_grid": "Show Transparency Grid", "ok": "OK", "cancel": "Cancel",
        "saved": "Saved: ", "captured": "Captured", "error": "Error",
        "tray_fail": "Could not start the system tray.",
        "hotkeys_title": "Hot-Keys", "hotkeys_err": "Could not register hot-keys",
    },
}
LANG = "es"


def tr(key):
    return STRINGS.get(LANG, STRINGS["es"]).get(key, key)


# ------------------------------------------------------------------ configuración
DEFAULT_WM = dict(text="Jaime %#d-%b-%y %#H.%M", font="Segoe UI" if IS_WIN else "DejaVu Sans",
                  wrap=True, size=8, style="Italic", weight="Bold", underline=True, strike=False,
                  halign="Right", valign="Bottom", angle=-45, color="#800000", opacity=100)

DEFAULT = dict(thumb=True, fade=True, lang="es", hide=True, cursor=False, resize=False, resize_pct=50, wm_on=False,
               hk_full="<print_screen>", hk_region="<ctrl>+<print_screen>",
               hk_window="<ctrl>+<shift>+<print_screen>",
               save=True, folder=os.path.join(os.path.expanduser("~"), "Pictures"),
               fmt="png", pattern="Capture_%Y%m%d_%H%M%S", clip=False, open=False,
               tray_close=True, autostart=False, wm=dict(DEFAULT_WM))

HOTKEY_KEYS = ("hk_full", "hk_region", "hk_window")


def normalize_hotkey(s):
    """En pynput las teclas sueltas van sin <>: <ctrl>+<c> -> <ctrl>+c."""
    return re.sub(r"<(.)>", r"\1", (s or "").strip())


def valid_hotkey(s):
    try:
        keyboard.HotKey.parse(normalize_hotkey(s))
        return True
    except Exception:
        return False


def load_cfg():
    global LANG
    cfg = json.loads(json.dumps(DEFAULT))
    path = CFG_FILE
    migrated = False
    if not os.path.exists(path) and os.path.exists(OLD_CFG_FILE):
        path = OLD_CFG_FILE  # migración desde PyPrintScreen
        migrated = True
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            wm = data.pop("wm", {}) or {}
            for k, v in data.items():
                if k in cfg:
                    cfg[k] = v
            for k, v in wm.items():
                if k in cfg["wm"]:
                    cfg["wm"][k] = v
    except Exception:
        pass
    if cfg.get("lang") not in STRINGS:
        cfg["lang"] = "es"
    LANG = cfg["lang"]
    for k in HOTKEY_KEYS:
        if not valid_hotkey(cfg.get(k)):
            cfg[k] = DEFAULT[k]
    if cfg.get("fmt") not in ("png", "jpg", "bmp"):
        cfg["fmt"] = "png"
    if not isinstance(cfg.get("folder"), str) or not cfg["folder"]:
        cfg["folder"] = DEFAULT["folder"]
    try:
        cfg["resize_pct"] = max(1, min(400, int(cfg.get("resize_pct", 50))))
    except Exception:
        cfg["resize_pct"] = 50
    try:
        cfg["wm"]["size"] = max(4, min(200, int(cfg["wm"].get("size", 8))))
        cfg["wm"]["angle"] = max(-180, min(180, int(cfg["wm"].get("angle", -45))))
        cfg["wm"]["opacity"] = max(0, min(100, int(cfg["wm"].get("opacity", 100))))
    except Exception:
        cfg["wm"].update(DEFAULT_WM)
    if migrated:
        save_cfg(cfg)
    return cfg


def save_cfg(cfg):
    try:
        with open(CFG_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2, ensure_ascii=False)
    except Exception:
        pass


# ------------------------------------------------------------------ fechas
def fmt_time(t):
    """Acepta %#d (Windows) y %-d (Linux) en AMBOS sistemas."""
    t = re.sub(r"%[#-](\w)", lambda m: time.strftime("%" + m.group(1)).lstrip("0") or "0", t)
    return time.strftime(t)


# ------------------------------------------------------------------ logotipo "Visor"
def make_logo(size=64):
    """El logo de icon.png; si falta el archivo, uno dibujado."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
    try:
        return Image.open(path).convert("RGBA").resize((size, size), Image.LANCZOS)
    except Exception:
        return drawn_logo(size)


def drawn_logo(size=64):
    """Cuadrado redondeado grafito, esquinas de visor blancas y barras rojas."""
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((8, 8, S - 8, S - 8), radius=96, fill="#2b2f36")

    # Cuatro esquinas de visor blancas con trazo redondeado
    m, L, w = 96, 104, 26
    for cx, cy, dx, dy in ((m, m, 1, 1), (S - m, m, -1, 1),
                           (m, S - m, 1, -1), (S - m, S - m, -1, -1)):
        d.line((cx, cy + dy * L, cx, cy, cx + dx * L, cy), fill="white", width=w, joint="curve")
        r = w // 2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill="white")
        d.ellipse((cx + dx * L - r, cy + dy * L - r, cx + dx * L + r, cy + dy * L + r), fill="white")

    # Dos barras diagonales rojas
    bw = 46
    d.line((m + 85, S - m - 55, S - m - 55, m + 85), fill="#e0533d", width=bw)
    d.line((m + 205, S - m + 15, S - m + 15, m + 205), fill="#e0533d", width=bw)
    return img.resize((size, size), Image.LANCZOS)


def export_icons():
    root = os.path.dirname(os.path.abspath(__file__))
    make_logo(256).save(os.path.join(root, "icon.png"))
    make_logo(256).save(os.path.join(root, "icon.ico"),
                        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
    print("icon.png e icon.ico generados")


# ------------------------------------------------------------------ fuentes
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
            if not os.path.isdir(d):
                continue
            for r, _, fs in os.walk(d):
                for f in fs:
                    if f.lower().endswith((".ttf", ".otf")):
                        _fonts.append((os.path.join(r, f),
                                       re.sub(r"[-_ ]", "", os.path.splitext(f)[0].lower())))
    return _fonts


def find_font(name, bold, italic, px):
    for n in (name, "DejaVu Sans", "Liberation Sans", "Arial"):
        key = (n or "").lower().replace(" ", "")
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
    try:
        return ImageFont.load_default(px)
    except TypeError:
        return ImageFont.load_default()


# ------------------------------------------------------------------ marca de agua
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
                    lines.append(cur)
                    cur = w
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
    if len(c) != 6:
        c = "800000"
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
    # Ángulo negativo = el texto asciende hacia la derecha (en PIL: rotate(-angle))
    layer = layer.rotate(-wm["angle"], expand=True, resample=Image.BICUBIC)
    m = 6
    x = {"Left": m, "Center": (base.width - layer.width) // 2,
         "Right": base.width - layer.width - m}[wm["halign"]]
    y = {"Top": m, "Middle": (base.height - layer.height) // 2,
         "Bottom": base.height - layer.height - m}[wm["valign"]]
    base.paste(layer, (x, y), layer)
    return base


def draw_cursor(img, x, y):
    pts = [(0, 0), (0, 17), (4, 13), (8, 20), (11, 19), (7, 12), (12, 12)]
    ImageDraw.Draw(img).polygon([(x + a, y + b) for a, b in pts], fill="white", outline="black")


def mouse_pos():
    try:
        return mouse.Controller().position
    except Exception:
        pass
    if not IS_WIN and shutil.which("xdotool"):
        try:
            out = subprocess.check_output(["xdotool", "getmouselocation", "--shell"],
                                          timeout=2, stderr=subprocess.DEVNULL).decode()
            d = dict(line.split("=", 1) for line in out.splitlines() if "=" in line)
            return (int(d["X"]), int(d["Y"]))
        except Exception:
            pass
    return None


# ------------------------------------------------------------------ captura de pantalla
DESKTOP_TOOLS = []


def _init_desktop_tools():
    if IS_WIN:
        return
    DESKTOP_TOOLS.extend([
        ("grim", lambda out: ["grim", out]),
        ("spectacle", lambda out: ["spectacle", "-b", "-n", "-f", "-o", out]),
        ("gnome-screenshot", lambda out: ["gnome-screenshot", "-f", out]),
        ("scrot", lambda out: ["scrot", "-o", out]),
        ("import", lambda out: ["import", "-window", "root", out]),
    ])


_init_desktop_tools()


def grab_desktop():
    """Pide la captura a una herramienta del escritorio. Devuelve (img, error)."""
    errs = []
    fd, path = tempfile.mkstemp(prefix="pantallazo_", suffix=".png")
    os.close(fd)
    try:
        for name, mkcmd in DESKTOP_TOOLS:
            if not shutil.which(name):
                continue
            try:
                if os.path.exists(path):
                    os.remove(path)
                r = subprocess.run(mkcmd(path), stdout=subprocess.DEVNULL,
                                   stderr=subprocess.PIPE, timeout=20)
                if r.returncode != 0 or not os.path.exists(path):
                    errs.append(f"{name}: {r.stderr.decode(errors='replace').strip()[:100]}")
                    continue
                img = Image.open(path).convert("RGB")
                if img.getbbox() is None:
                    errs.append(f"{name}: imagen negra")
                    continue
                return img, None
            except Exception as e:
                errs.append(f"{name}: {e}")
        return None, "; ".join(errs) or "sin herramienta de captura disponible"
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


def grab_screen():
    """Devuelve (img RGB, error). En Wayland NO usa mss (X11)."""
    errs = []
    if not WAYLAND and not IS_WIN:
        try:
            with mss.MSS() as sct:
                mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
                raw = sct.grab(mon)
                img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            if img.getbbox() is not None:
                return img, None
            errs.append("mss devolvió una imagen negra")
        except Exception as e:
            errs.append(f"mss: {e}")
    elif WAYLAND:
        errs.append("Wayland: mss (X11) no puede capturar")
    if IS_WIN:
        try:
            with mss.MSS() as sct:
                mon = sct.monitors[1] if len(sct.monitors) > 1 else sct.monitors[0]
                raw = sct.grab(mon)
                img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")
            if img.getbbox() is not None:
                return img, None
            errs.append("mss devolvió una imagen negra")
        except Exception as e:
            errs.append(f"mss: {e}")
    else:
        img, derr = grab_desktop()
        if img is not None:
            return img, None
        errs.append(derr)
    return None, "; ".join(errs)


def grab_window_wayland():
    """Spectacle espera un clic sobre la ventana. Devuelve la imagen o None."""
    fd, path = tempfile.mkstemp(prefix="pantallazo_wm_", suffix=".png")
    os.close(fd)
    try:
        cmd = ["spectacle", "-b", "-n", "-w", "-u", "-o", path]
        # sin la sombra de la ventana, si esta versión de Spectacle lo permite
        try:
            if b"--no-shadow" in subprocess.run(["spectacle", "-h"], capture_output=True, timeout=5).stdout:
                cmd.insert(1, "--no-shadow")
        except Exception:
            pass
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        return Image.open(path).convert("RGB")
    except Exception:
        return None
    finally:
        try:
            os.remove(path)
        except OSError:
            pass


# ------------------------------------------------------------------ ventanas (X11 / Windows)
def list_windows():
    """Lista (rect, tag) en orden z de arriba abajo. Windows: DWM; X11: EWMH."""
    if IS_WIN:
        return list_windows_win()
    return list_windows_x11()


def list_windows_win():
    import ctypes
    from ctypes import wintypes
    u, dw = ctypes.windll.user32, ctypes.windll.dwmapi
    out = []

    def cb(hwnd, _):
        if not u.IsWindowVisible(hwnd) or u.IsIconic(hwnd):
            return True
        cloaked = ctypes.c_int(0)
        dw.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(cloaked), ctypes.sizeof(cloaked))
        if cloaked.value:
            return True
        # capas invisibles (overlays de gráficas, juegos...) y el escritorio:
        # suelen ocupar toda la pantalla y se "comían" el clic
        ex = u.GetWindowLongW(hwnd, -20)  # GWL_EXSTYLE
        if ex & (0x20 | 0x80 | 0x08000000):  # transparente al ratón, herramienta, sin foco
            return True
        clase = ctypes.create_unicode_buffer(64)
        u.GetClassNameW(hwnd, clase, 64)
        if clase.value in ("Progman", "WorkerW"):
            return True
        r = wintypes.RECT()
        if dw.DwmGetWindowAttribute(hwnd, 9, ctypes.byref(r), ctypes.sizeof(r)) != 0:
            u.GetWindowRect(hwnd, ctypes.byref(r))
        box = (r.left, r.top, r.right, r.bottom)
        if box[2] > box[0] + 2 and box[3] > box[1] + 2:
            out.append((box, hwnd))
        return True

    WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, wintypes.HWND, wintypes.LPARAM)
    u.EnumWindows(WNDENUMPROC(cb), 0)
    return out  # EnumWindows ya devuelve orden z: primero la superior


def list_windows_x11():
    try:
        from Xlib import X, display
    except ImportError:
        return []
    d = display.Display()
    root = d.screen().root
    a_stack = d.intern_atom("_NET_CLIENT_LIST_STACKING")
    a_ext = d.intern_atom("_NET_FRAME_EXTENTS")
    a_state = d.intern_atom("_NET_WM_STATE")
    a_hidden = d.intern_atom("_NET_WM_STATE_HIDDEN")
    prop = root.get_full_property(a_stack, X.AnyPropertyType)
    out = []
    if prop:
        for wid in reversed(prop.value):  # el stacking va de abajo arriba
            try:
                w = d.create_resource_object("window", wid)
                st = w.get_full_property(a_state, X.AnyPropertyType)
                if st and a_hidden in list(st.value):
                    continue
                if w.get_attributes().map_state != X.IsViewable:
                    continue
                g = w.get_geometry()
                c = w.translate_coords(root, 0, 0)
                l, t, r, b = c.x, c.y, c.x + g.width, c.y + g.height
                ext = w.get_full_property(a_ext, X.AnyPropertyType)
                if ext and len(ext.value) >= 4:
                    left, right, top, bottom = ext.value[:4]
                    l -= left
                    t -= top
                    r += right
                    b += bottom
                if r > l + 2 and b > t + 2:
                    out.append(((l, t, r, b), wid))
            except Exception:
                continue
    d.close()
    return out


# ------------------------------------------------------------------ portapapeles y notificaciones
def to_clipboard(img):
    try:
        if IS_WIN:
            import ctypes
            buf = io.BytesIO()
            img.convert("RGB").save(buf, "BMP")
            data = buf.getvalue()[14:]  # CF_DIB = BITMAPINFOHEADER + píxeles
            k, u = ctypes.windll.kernel32, ctypes.windll.user32
            k.GlobalAlloc.restype = ctypes.c_void_p
            k.GlobalAlloc.argtypes = [ctypes.c_uint, ctypes.c_size_t]
            k.GlobalLock.restype = ctypes.c_void_p
            k.GlobalLock.argtypes = [ctypes.c_void_p]
            k.GlobalUnlock.argtypes = [ctypes.c_void_p]
            u.SetClipboardData.argtypes = [ctypes.c_uint, ctypes.c_void_p]
            h = k.GlobalAlloc(0x42, len(data))
            p = k.GlobalLock(h)
            ctypes.memmove(p, data, len(data))
            k.GlobalUnlock(h)
            u.OpenClipboard(None)
            u.EmptyClipboard()
            u.SetClipboardData(8, h)
            u.CloseClipboard()
            return True
        buf = io.BytesIO()
        img.save(buf, "PNG")
        for cmd in (["wl-copy", "--type", "image/png"],
                    ["xclip", "-selection", "clipboard", "-t", "image/png", "-i"]):
            if shutil.which(cmd[0]):
                subprocess.run(cmd, input=buf.getvalue(), timeout=5,
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                return True
    except Exception:
        pass
    return False


def notify_desktop(msg, title=APP):
    if shutil.which("notify-send"):
        try:
            subprocess.Popen(["notify-send", title, msg],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception:
            pass


def open_file(path):
    try:
        if IS_WIN:
            os.startfile(path)
        elif shutil.which("xdg-open"):
            subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    except Exception:
        pass


def unique_path(folder, name, ext):
    path = os.path.join(folder, f"{name}.{ext}")
    if not os.path.exists(path):
        return path
    i = 1
    while True:
        p = os.path.join(folder, f"{name}_{i}.{ext}")
        if not os.path.exists(p):
            return p
        i += 1


def process_image(img, cfg):
    if cfg["resize"] and cfg["resize_pct"] != 100:
        f = cfg["resize_pct"] / 100
        img = img.resize((max(1, int(img.width * f)), max(1, int(img.height * f))), Image.LANCZOS)
    if cfg["wm_on"]:
        img = render_wm(img, cfg["wm"], fmt_time(cfg["wm"]["text"]))
    return img

def save_result(img, cfg, notify_fn):
    parts, path = [], None
    if cfg["save"]:
        try:
            os.makedirs(cfg["folder"], exist_ok=True)
            path = unique_path(cfg["folder"], fmt_time(cfg["pattern"]), cfg["fmt"])
            save_img = img
            if cfg["fmt"] == "jpg":
                save_img = img.convert("RGB")
            save_img.save(path)
            parts.append(os.path.basename(path))
            if cfg["open"]:
                open_file(path)
        except Exception as e:
            parts.append(f"{tr('error')}: {e}")
    if cfg["clip"]:
        parts.append(tr("clipboard_ok") if to_clipboard(img) else tr("clipboard_fail"))
    text = (tr("saved") + ", ".join(parts)) if parts else tr("captured")
    notify_fn(text, tr("saved_title"))
    return text, path


# ------------------------------------------------------------------ overlays de selección
class BaseOverlay:
    """Toplevel a pantalla completa con la captura atenuada y un recuadro rojo."""

    def __init__(self, parent, shot, on_done, on_cancel, title=None):
        self.shot, self.on_done, self.on_cancel = shot, on_done, on_cancel
        self.top = tk.Toplevel(parent)
        self.top.withdraw()
        self.top.attributes("-fullscreen", True)
        self.top.attributes("-topmost", True)
        self.top.config(cursor="crosshair")
        self.top.title(title or APP)
        try:
            self.top.tk.call("wm", "class", self.top._w, "pantallazo", "Pantallazo")
        except tk.TclError:
            pass
        self.top.update_idletasks()
        self.cw, self.ch = self.top.winfo_screenwidth(), self.top.winfo_screenheight()
        self.sx, self.sy = shot.width / self.cw, shot.height / self.ch
        dim = ImageEnhance.Brightness(shot).enhance(0.55).resize((self.cw, self.ch), Image.LANCZOS)
        self.tkimg = ImageTk.PhotoImage(dim)
        self.cv = tk.Canvas(self.top, width=self.cw, height=self.ch, highlightthickness=0,
                            borderwidth=0, bg="black")
        self.cv.pack()
        self.cv.create_image(0, 0, anchor="nw", image=self.tkimg)
        self.rect = self.cv.create_rectangle(0, 0, 0, 0, outline=RED, width=2, state="hidden")
        self.tag = self.cv.create_text(0, 0, anchor="sw", text="", fill="white",
                                       font=("TkDefaultFont", 9, "bold"), state="hidden")
        self.top.bind("<Escape>", lambda e: self.cancel())
        self.top.deiconify()
        self.top.update_idletasks()
        self.top.focus_force()

    def show_box(self, box):
        x0, y0, x1, y1 = box
        self.cv.coords(self.rect, x0, y0, x1, y1)
        self.cv.itemconfig(self.rect, state="normal")
        w, h = max(0, round(abs(x1 - x0) * self.sx)), max(0, round(abs(y1 - y0) * self.sy))
        self.cv.coords(self.tag, x0, max(14, y0 - 4))
        self.cv.itemconfig(self.tag, text=f"{w} x {h}", state="normal")

    def hide_box(self):
        self.cv.itemconfig(self.rect, state="hidden")
        self.cv.itemconfig(self.tag, state="hidden")

    def close(self):
        try:
            self.top.destroy()
        except tk.TclError:
            pass

    def cancel(self):
        self.close()
        self.on_cancel()

    def done(self, box):
        self.close()
        x0, y0, x1, y1 = box
        sx, sy = self.shot.width / self.cw, self.shot.height / self.ch
        sbox = (int(min(x0, x1) * sx), int(min(y0, y1) * sy),
                int(max(x0, x1) * sx), int(max(y0, y1) * sy))
        sbox = (max(0, sbox[0]), max(0, sbox[1]),
                min(self.shot.width, sbox[2]), min(self.shot.height, sbox[3]))
        if sbox[2] - sbox[0] > 2 and sbox[3] - sbox[1] > 2:
            self.on_done(self.shot.crop(sbox), (x0, y0, x1, y1))
        else:
            self.on_cancel()


class RegionOverlay(BaseOverlay):
    def __init__(self, parent, shot, on_done, on_cancel):
        super().__init__(parent, shot, on_done, on_cancel, f"{APP} - Región")
        st = {}

        def down(e):
            st["a"] = (e.x, e.y)
            self.show_box((e.x, e.y, e.x, e.y))

        def move(e):
            if "a" in st:
                self.show_box((st["a"][0], st["a"][1], e.x, e.y))

        def up(e):
            if "a" in st:
                self.done((st["a"][0], st["a"][1], e.x, e.y))

        self.cv.bind("<ButtonPress-1>", down)
        self.cv.bind("<B1-Motion>", move)
        self.cv.bind("<ButtonRelease-1>", up)


class WindowOverlay(BaseOverlay):
    def __init__(self, parent, shot, wins, on_done, on_cancel):
        super().__init__(parent, shot, on_done, on_cancel, f"{APP} - Ventana")
        self.wins, self.hover = wins, None
        self.cv.bind("<Motion>", self.on_motion)
        self.cv.bind("<ButtonPress-1>", self.on_click)

    def window_at(self, cx, cy):
        x, y = cx * self.sx, cy * self.sy
        for box, tag in self.wins:  # orden z: el primero es el de arriba
            if box[0] <= x < box[2] and box[1] <= y < box[3]:
                return box
        return None

    def on_motion(self, e):
        box = self.window_at(e.x, e.y)
        if box:
            bx0, by0 = box[0] / self.sx, box[1] / self.sy
            bx1, by1 = box[2] / self.sx, box[3] / self.sy
            self.hover = (box, (bx0, by0, bx1, by1))
            self.show_box((bx0, by0, bx1, by1))
        else:
            self.hover = None
            self.hide_box()

    def on_click(self, e):
        if self.hover:
            box, canvas_box = self.hover
            self.close()
            sbox = (max(0, box[0]), max(0, box[1]),
                    min(self.shot.width, box[2]), min(self.shot.height, box[3]))
            self.on_done(self.shot.crop(sbox), canvas_box)
        else:
            self.cancel()


# ------------------------------------------------------------------ diálogo Watermark Format
class WatermarkDialog(tk.Toplevel):
    def __init__(self, parent, wm, on_ok, lang="es"):
        super().__init__(parent)
        def t(key):
            return STRINGS.get(lang, STRINGS["es"]).get(key, key)
        self.t = t
        self.title(t("wm_title"))
        self.resizable(False, False)
        self.transient(parent)
        self.on_ok = on_ok
        self.color = wm["color"]
        self.grid_var = tk.BooleanVar(value=False)
        self.v = {
            "text": tk.StringVar(value=wm["text"]), "font": tk.StringVar(value=wm["font"]),
            "wrap": tk.BooleanVar(value=wm["wrap"]), "size": tk.IntVar(value=wm["size"]),
            "style": tk.StringVar(value=wm["style"]), "weight": tk.StringVar(value=wm["weight"]),
            "underline": tk.BooleanVar(value=wm["underline"]), "strike": tk.BooleanVar(value=wm["strike"]),
            "halign": tk.StringVar(value=wm["halign"]), "valign": tk.StringVar(value=wm["valign"]),
            "angle": tk.IntVar(value=wm["angle"]), "opacity": tk.IntVar(value=wm["opacity"]),
        }
        p = dict(padx=6, pady=4, sticky="w")
        ttk.Label(self, text=self.t("wm_text")).grid(row=0, column=0, **p)
        ttk.Entry(self, textvariable=self.v["text"], width=52).grid(row=0, column=1, columnspan=4, padx=6, pady=4, sticky="we")
        ttk.Label(self, text=self.t("wm_font")).grid(row=1, column=0, **p)
        ttk.Combobox(self, textvariable=self.v["font"], width=26,
                     values=sorted(set(tkfont.families(parent)))).grid(row=1, column=1, columnspan=2, **p)
        ttk.Checkbutton(self, text=self.t("wm_wrap"), variable=self.v["wrap"]).grid(row=1, column=3, **p)
        ttk.Label(self, text=self.t("wm_size")).grid(row=2, column=0, **p)
        ttk.Spinbox(self, from_=4, to=200, textvariable=self.v["size"], width=7).grid(row=2, column=1, **p)
        ttk.Label(self, text=self.t("wm_halign")).grid(row=2, column=2, **p)
        ttk.Combobox(self, textvariable=self.v["halign"], values=["Left", "Center", "Right"],
                     state="readonly", width=10).grid(row=2, column=3, **p)
        ttk.Label(self, text=self.t("wm_style")).grid(row=3, column=0, **p)
        ttk.Combobox(self, textvariable=self.v["style"], values=["Normal", "Italic"],
                     state="readonly", width=8).grid(row=3, column=1, **p)
        ttk.Label(self, text=self.t("wm_valign")).grid(row=3, column=2, **p)
        ttk.Combobox(self, textvariable=self.v["valign"], values=["Top", "Middle", "Bottom"],
                     state="readonly", width=10).grid(row=3, column=3, **p)
        ttk.Label(self, text=self.t("wm_weight")).grid(row=4, column=0, **p)
        ttk.Combobox(self, textvariable=self.v["weight"], values=["Normal", "Bold"],
                     state="readonly", width=8).grid(row=4, column=1, **p)
        ttk.Label(self, text=self.t("wm_angle")).grid(row=4, column=2, **p)
        ttk.Spinbox(self, from_=-180, to=180, textvariable=self.v["angle"], width=7).grid(row=4, column=3, **p)
        ttk.Checkbutton(self, text=self.t("wm_underline"), variable=self.v["underline"]).grid(row=5, column=1, **p)
        ttk.Label(self, text=self.t("wm_color")).grid(row=5, column=2, **p)
        self.cbtn = tk.Button(self, width=10, bg=self.color, activebackground=self.color,
                              relief="groove", command=self.pick_color)
        self.cbtn.grid(row=5, column=3, **p)
        ttk.Checkbutton(self, text=self.t("wm_strike"), variable=self.v["strike"]).grid(row=6, column=1, **p)
        ttk.Label(self, text=self.t("wm_opacity")).grid(row=6, column=2, **p)
        ttk.Scale(self, from_=0, to=100, variable=self.v["opacity"], length=120,
                  command=lambda _=None: self.preview()).grid(row=6, column=3, **p)
        self.canvas = tk.Canvas(self, width=200, height=170, bg="white", highlightthickness=1,
                                highlightbackground="#cccccc")
        self.canvas.grid(row=1, column=4, rowspan=6, padx=10, pady=4)
        ttk.Separator(self).grid(row=7, column=0, columnspan=5, sticky="we", pady=8, padx=6)
        ttk.Checkbutton(self, text=self.t("wm_grid"), variable=self.grid_var,
                        command=self.preview).grid(row=8, column=0, columnspan=3, **p)
        ttk.Button(self, text=self.t("ok"), command=self.ok).grid(row=8, column=3, sticky="e", padx=6)
        ttk.Button(self, text=self.t("cancel"), command=self.destroy).grid(row=8, column=4, padx=6, pady=4)
        for k, var in self.v.items():
            if k != "text":
                var.trace_add("write", lambda *_: self.preview())
        self.preview()
        self.grab_set()

    def pick_color(self):
        c = colorchooser.askcolor(self.color, parent=self)[1]
        if c:
            self.color = c
            self.cbtn.config(bg=c, activebackground=c)
            self.preview()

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
        W, H = 200, 170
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
        self.on_ok(self.get())
        self.destroy()


# ------------------------------------------------------------------ autostart
def set_autostart(enabled):
    frozen = getattr(sys, "frozen", False)
    try:
        if IS_WIN:
            import winreg
            pythonw = os.path.join(sys.prefix, "pythonw.exe")
            if not os.path.exists(pythonw):
                pythonw = sys.executable
            if frozen:
                cmd = f'"{sys.executable}" --hidden'
            else:
                cmd = f'"{pythonw}" "{os.path.abspath(__file__)}" --hidden'
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER,
                                r"Software\Microsoft\Windows\CurrentVersion\Run",
                                0, winreg.KEY_WRITE) as key:
                if enabled:
                    winreg.SetValueEx(key, APP, 0, winreg.REG_SZ, cmd)
                else:
                    try:
                        winreg.DeleteValue(key, APP)
                    except FileNotFoundError:
                        pass
        else:
            path = os.path.expanduser("~/.config/autostart/pantallazo.desktop")
            if enabled:
                os.makedirs(os.path.dirname(path), exist_ok=True)
                icon = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icon.png")
                cmd = f'"{sys.executable}"'
                if not frozen:
                    cmd += f' "{os.path.abspath(__file__)}"'
                with open(path, "w", encoding="utf-8") as f:
                    f.write("[Desktop Entry]\nType=Application\nName=Pantallazo\n"
                            f"Exec={cmd} --hidden\n"
                            f"Icon={icon}\nTerminal=false\nX-GNOME-Autostart-enabled=true\n")
            else:
                try:
                    os.remove(path)
                except FileNotFoundError:
                    pass
    except Exception:
        pass


# ------------------------------------------------------------------ grabación de atajos
MOD_KEYS = {"ctrl": "<ctrl>", "shift": "<shift>", "alt": "<alt>", "super": "<super>"}
SPECIAL_KEYS = {
    "print": "print_screen", "sys_req": "print_screen", "snapshot": "print_screen",
    "return": "enter", "kp_enter": "enter", "tab": "tab", "space": "space",
    "backspace": "backspace", "delete": "delete", "insert": "insert",
    "home": "home", "end": "end", "prior": "page_up", "next": "page_down",
    "escape": "escape", "caps_lock": "caps_lock", "num_lock": "num_lock",
    "period": ".", "comma": ",", "minus": "-", "equal": "=", "slash": "/",
    "backslash": "\\", "bracketleft": "[", "bracketright": "]",
    "semicolon": ";", "apostrophe": "'", "grave": "`",
}
MOD_STATE = {"shift": 1, "lock": 2, "ctrl": 4, "alt": 8, "super": 64}


def keysym_to_pynput(keysym):
    ks = (keysym or "").lower()
    if ks in ("control_l", "control_r", "shift_l", "shift_r", "alt_l", "alt_r",
              "super_l", "super_r", "meta_l", "meta_r", "iso_level3_shift"):
        return None  # modificador solo
    if ks.startswith("f") and ks[1:].isdigit() and 1 <= int(ks[1:]) <= 35:
        return f"<{ks}>"
    if ks in SPECIAL_KEYS:
        v = SPECIAL_KEYS[ks]
        return v if len(v) == 1 else f"<{v}>"
    if len(ks) == 1 and ks.isalnum():
        return ks  # letra minúscula o dígito, sin <>
    if len(ks) == 1:
        return ks
    return f"<{ks}>"


def combo_from_event(e):
    parts = []
    for name in ("ctrl", "shift", "alt", "super"):
        if e.state & MOD_STATE[name]:
            parts.append(MOD_KEYS[name])
    key = keysym_to_pynput(e.keysym)
    if key:
        parts.append(key)
    return "+".join(parts)


# ------------------------------------------------------------------ actualizaciones
def version_tuple(v):
    return tuple(int(x) for x in v.split("."))


def remote_version():
    """Versión publicada en GitHub, o None si no se puede comprobar."""
    try:
        with urllib.request.urlopen(RAW_URL, timeout=10) as r:
            m = re.search(r'^VERSION = "([\d.]+)"', r.read().decode("utf-8"), re.M)
        return m.group(1) if m else None
    except Exception:
        return None


# ------------------------------------------------------------------ atajos globales
HOTKEY_MODS = frozenset((keyboard.Key.ctrl, keyboard.Key.shift, keyboard.Key.alt, keyboard.Key.cmd))


class ExactHotKeys(keyboard.Listener):
    """Como GlobalHotKeys, pero los modificadores deben coincidir exactamente:
    <ctrl>+<print_screen> no dispara también <print_screen>."""

    def __init__(self, mapping):
        self._combos = [(frozenset(keyboard.HotKey.parse(k)), fn) for k, fn in mapping.items()]
        self._held = set()
        super().__init__(on_press=self._press, on_release=self._release)

    def _press(self, key):
        key = self.canonical(key)
        if key in self._held:  # autorrepetición
            return
        self._held.add(key)
        for combo, fn in self._combos:
            if key in combo and combo <= self._held and self._held & HOTKEY_MODS == combo & HOTKEY_MODS:
                fn()

    def _release(self, key):
        self._held.discard(self.canonical(key))


# ------------------------------------------------------------------ aplicación principal
class App:
    PAGES = ("prefs", "hotkeys", "image", "post", "about")

    def __init__(self, hidden=False, config_only=False):
        global LANG
        # config_only: abierta desde el círculo, sin bandeja ni atajos
        self.config_only = config_only
        self.cfg = load_cfg()
        LANG = self.cfg["lang"]
        self.q = queue.Queue()
        self.listener = None
        self.tray = None
        self.tray_ready = threading.Event()
        self.capturing = False
        self.hidden = False
        self.page = "image"
        self.root = tk.Tk()
        self.root.title(APP)
        self.root.geometry("720x480")
        self.root.minsize(640, 420)
        try:
            self.root.tk.call("wm", "class", self.root._w, "pantallazo", "Pantallazo")
        except tk.TclError:
            pass
        try:
            self.root.iconphoto(True, ImageTk.PhotoImage(make_logo(32)))
        except Exception:
            pass
        self.status = tk.StringVar(value=tr("status_ready"))
        self.build_ui()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

        tray_ok = not config_only and self.start_tray()
        if hidden and tray_ok:
            self.hidden = True
            self.root.withdraw()
        self.start_hotkeys()
        self.after_id = self.root.after(100, self.poll)
        self.root.mainloop()

    # -------------------- interfaz
    def build_ui(self):
        for w in self.root.winfo_children():
            w.destroy()
        self.logo_img = ImageTk.PhotoImage(make_logo(44))
        side = tk.Frame(self.root, bg="#f0f0f0", width=175)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        tk.Label(side, image=self.logo_img, bg="#f0f0f0").pack(pady=(14, 6))
        tk.Label(side, text=APP, bg="#f0f0f0", font=("TkDefaultFont", 13, "bold")).pack(pady=(0, 14))
        self.body = tk.Frame(self.root, bg="white")
        self.body.pack(side="left", fill="both", expand=True)

        bar = tk.Frame(self.body, bg="#f0f0f0")
        bar.pack(side="bottom", fill="x")
        for key, mode in (("cap_full", "full"), ("cap_region", "region"), ("cap_window", "window")):
            ttk.Button(bar, text=tr(key), command=lambda m=mode: self.q.put(m)).pack(side="left", padx=6, pady=7)
        ttk.Label(bar, textvariable=self.status).pack(side="right", padx=10)

        self.pages, self.tabs = {}, {}
        for key in self.PAGES:
            t = tk.Label(side, text=tr(key), anchor="w", padx=14, pady=13, bg="#f0f0f0",
                         fg="#222", font=("TkDefaultFont", 10, "bold"), cursor="hand2")
            t.pack(fill="x")
            t.bind("<Button-1>", lambda e, k=key: self.show(k))
            self.tabs[key] = t
            self.pages[key] = tk.Frame(self.body, bg="white", padx=18, pady=14)
        ttk.Button(side, text=tr("lang_btn"), command=self.toggle_lang).pack(side="bottom", fill="x", padx=12, pady=12)
        tk.Label(side, text=f"{tr('version')} {VERSION}", bg="#f0f0f0", fg="#888").pack(side="bottom")

        self.build_prefs()
        self.build_hotkeys()
        self.build_image()
        self.build_post()
        self.build_about()
        self.show(self.page)

    def show(self, name):
        self.page = name
        for n, f in self.pages.items():
            f.pack_forget()
            self.tabs[n].config(bg="#f0f0f0", fg="#222")
        self.pages[name].pack(fill="both", expand=True)
        self.tabs[name].config(bg=GRAPHITE, fg="white")

    def set(self, key, val):
        self.cfg[key] = val
        save_cfg(self.cfg)

    def check(self, page, text, key, row, indent=0, on_change=None):
        v = tk.BooleanVar(value=bool(self.cfg[key]))

        def changed():
            self.set(key, v.get())
            if on_change:
                on_change(v.get())

        ttk.Checkbutton(self.pages[page], text=text, variable=v, command=changed).grid(
            row=row, column=0, columnspan=2, sticky="w", padx=indent, pady=5)

    def build_prefs(self):
        P = "prefs"
        self.check(P, tr("hide"), "hide", 0)
        self.check(P, tr("tray_close"), "tray_close", 1)
        self.check(P, tr("autostart"), "autostart", 2, on_change=set_autostart)
        self.check(P, tr("thumb"), "thumb", 3)
        self.check(P, tr("fade"), "fade", 4)

    def build_hotkeys(self):
        P = "hotkeys"
        p = self.pages[P]
        info = tr("wayland_hk_info") if WAYLAND else tr("hk_info")
        ttk.Label(p, text=info, foreground="#666", justify="left").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 10))
        self.hk = {}
        labels = (("hk_full", "hk_full"), ("hk_region", "hk_region"), ("hk_window", "hk_window"))
        for i, (key, lbl) in enumerate(labels, 1):
            ttk.Label(p, text=tr(lbl)).grid(row=i, column=0, sticky="w", pady=7)
            var = tk.StringVar(value=self.cfg[key])
            entry = tk.Entry(p, textvariable=var, width=32, state="readonly",
                             readonlybackground="#fafafa", relief="groove")
            entry.grid(row=i, column=1, sticky="w", padx=10)
            entry.bind("<FocusIn>", lambda e, k=key, v=var: self.start_record(k, v, e.widget))
            entry.bind("<KeyPress>", lambda e, k=key, v=var: self.on_record(k, v, e))
            self.hk[key] = var
        ttk.Button(p, text=tr("hk_reset"), command=self.reset_hotkeys).grid(
            row=4, column=1, sticky="w", padx=10, pady=12)

    def start_record(self, key, var, widget):
        widget.config(readonlybackground="#fff3f0", relief="solid")

    def stop_record(self, key, widget):
        widget.config(readonlybackground="#fafafa", relief="groove")

    def on_record(self, key, var, e):
        widget = e.widget
        if e.keysym == "Escape":
            var.set(self.cfg[key])
            self.stop_record(key, widget)
            widget.selection_clear()
            return "break"
        if e.keysym in ("Tab", "ISO_Left_Tab"):
            self.stop_record(key, widget)
            return  # permite cambiar el foco con Tab
        combo = combo_from_event(e)
        if not combo or not valid_hotkey(combo):
            return "break"
        vals = {k: (combo if k == key else self.hk[k].get()) for k in HOTKEY_KEYS}
        if list(vals.values()).count(combo) > 1:
            self.status.set(tr("hk_dup"))
            messagebox.showwarning(tr("hotkeys_title"), tr("hk_dup"), parent=self.root)
            var.set(self.cfg[key])
            self.stop_record(key, widget)
            return "break"
        var.set(combo)
        self.set(key, combo)
        self.stop_record(key, widget)
        self.start_hotkeys()
        self.status.set(combo)
        return "break"

    def reset_hotkeys(self):
        for k in HOTKEY_KEYS:
            self.set(k, DEFAULT[k])
            self.hk[k].set(DEFAULT[k])
        self.start_hotkeys()
        self.status.set(tr("hk_reset"))

    def build_image(self):
        P = "image"
        p = self.pages[P]
        self.check(P, tr("cursor"), "cursor", 0)
        self.check(P, tr("resize"), "resize", 1)
        r = tk.Frame(p, bg="white")
        r.grid(row=2, column=0, sticky="w", padx=24)
        ttk.Label(r, text=tr("size_pct")).pack(side="left")
        pct = tk.IntVar(value=self.cfg["resize_pct"])
        pct.trace_add("write", lambda *_: self._safe(pct, "resize_pct"))
        ttk.Spinbox(r, from_=1, to=400, textvariable=pct, width=6).pack(side="left", padx=6)
        self.check(P, tr("wm_on"), "wm_on", 3)
        tk.Button(p, text="...", bg=RED, fg="white", activebackground="#c94430",
                  relief="flat", width=4, command=self.open_wm_dialog).grid(row=3, column=1, padx=10, pady=4, sticky="w")
        # Vista previa de la marca de agua sobre una imagen de ejemplo
        self.wm_preview = tk.Label(p, bg="white")
        self.wm_preview.grid(row=4, column=0, columnspan=2, sticky="w", pady=(12, 0))
        self.update_wm_preview()

    def update_wm_preview(self):
        sample = Image.new("RGB", (440, 120), "#dfe5ec")
        d = ImageDraw.Draw(sample)
        for y in range(0, 120, 12):
            d.line((0, y, 440, y), fill="#cdd6e0")
        d.rectangle((10, 10, 430, 110), outline="#9aa7b5", width=1)
        if self.cfg["wm_on"]:
            sample = render_wm(sample, self.cfg["wm"], fmt_time(self.cfg["wm"]["text"]))
        self.wm_prev_img = ImageTk.PhotoImage(sample)
        self.wm_preview.config(image=self.wm_prev_img)

    def open_wm_dialog(self):
        WatermarkDialog(self.root, self.cfg["wm"], self.set_wm, self.cfg["lang"])

    def set_wm(self, wm):
        self.cfg["wm"] = wm
        save_cfg(self.cfg)
        self.update_wm_preview()

    def build_post(self):
        P = "post"
        p = self.pages[P]
        self.check(P, tr("save"), "save", 0)
        r = tk.Frame(p, bg="white")
        r.grid(row=1, column=0, sticky="w", padx=24)
        ttk.Label(r, text=tr("folder")).pack(side="left")
        folder = tk.StringVar(value=self.cfg["folder"])
        folder.trace_add("write", lambda *_: self.set("folder", folder.get()))
        ttk.Entry(r, textvariable=folder, width=36).pack(side="left", padx=6)
        tk.Button(r, text="...", bg=RED, fg="white", relief="flat", width=3,
                  command=lambda: folder.set(filedialog.askdirectory(initialdir=folder.get()) or folder.get())).pack(side="left")
        r2 = tk.Frame(p, bg="white")
        r2.grid(row=2, column=0, sticky="w", padx=24, pady=6)
        ttk.Label(r2, text=tr("fmt")).pack(side="left")
        fmt = tk.StringVar(value=self.cfg["fmt"])
        fmt.trace_add("write", lambda *_: self.set("fmt", fmt.get()))
        ttk.Combobox(r2, textvariable=fmt, values=["png", "jpg", "bmp"], state="readonly", width=6).pack(side="left", padx=6)
        ttk.Label(r2, text=tr("pattern")).pack(side="left", padx=(12, 0))
        pat = tk.StringVar(value=self.cfg["pattern"])
        pat.trace_add("write", lambda *_: self.set("pattern", pat.get()))
        ttk.Entry(r2, textvariable=pat, width=24).pack(side="left", padx=6)
        self.check(P, tr("clip"), "clip", 3)
        self.check(P, tr("open"), "open", 4)

    def build_about(self):
        p = self.pages["about"]
        tk.Label(p, text=f"{APP} {VERSION}", bg="white", font=("TkDefaultFont", 14, "bold")).pack(anchor="w")
        link = tk.Label(p, text=REPO_URL, bg="white", fg="#1a5fb4", cursor="hand2")
        link.pack(anchor="w", pady=10)
        link.bind("<Button-1>", lambda e: webbrowser.open(REPO_URL))
        self.upd_msg = tk.StringVar()
        ttk.Button(p, text=tr("check_upd"), command=self.check_update).pack(anchor="w", pady=6)
        ttk.Label(p, textvariable=self.upd_msg).pack(anchor="w")

    def check_update(self):
        self.upd_msg.set(tr("checking"))
        # en otro hilo para no congelar la ventana
        threading.Thread(target=lambda: self.q.put(("update", remote_version())), daemon=True).start()

    def show_update(self, remote):
        if not remote:
            self.upd_msg.set(tr("upd_fail"))
        elif version_tuple(remote) > version_tuple(VERSION):
            self.upd_msg.set(tr("upd_new").format(remote))
        else:
            self.upd_msg.set(tr("upd_ok"))

    def _safe(self, var, key):
        try:
            self.set(key, max(1, min(400, int(var.get()))))
        except (tk.TclError, ValueError):
            pass

    def toggle_lang(self):
        self.cfg["lang"] = "en" if self.cfg["lang"] == "es" else "es"
        global LANG
        LANG = self.cfg["lang"]
        save_cfg(self.cfg)
        self.build_ui()
        self.refresh_tray()

    # -------------------- bandeja
    def make_tray_menu(self):
        return pystray.Menu(
            pystray.MenuItem(tr("show_window"), lambda *_: self.q.put("show")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tr("cap_full"), lambda *_: self.q.put("full")),
            pystray.MenuItem(tr("cap_region"), lambda *_: self.q.put("region")),
            pystray.MenuItem(tr("cap_window"), lambda *_: self.q.put("window")),
            pystray.Menu.SEPARATOR,
            pystray.MenuItem(tr("exit"), lambda *_: self.q.put("quit")),
        )

    def _tray_run(self, icon):
        try:
            icon.run(setup=lambda _i: (setattr(_i, "visible", True), self.tray_ready.set()))
        except Exception:
            self.tray_ready.clear()
            self.q.put(("tray_error", tr("tray_fail")))

    def start_tray(self):
        if pystray is None:
            return False
        try:
            icon = pystray.Icon(APP, make_logo(64), APP, self.make_tray_menu())
            threading.Thread(target=self._tray_run, args=(icon,), daemon=True).start()
            self.tray_ready.wait(3)
            if not self.tray_ready.is_set():
                return False
            self.tray = icon
            return True
        except Exception:
            return False

    def refresh_tray(self):
        if self.tray:
            try:
                self.tray.menu = self.make_tray_menu()
                self.tray.update_menu()
            except Exception:
                pass

    def notify(self, msg, title=APP):
        if self.tray and self.tray_ready.is_set():
            try:
                self.tray.notify(msg, title)
                return
            except Exception:
                pass
        notify_desktop(msg, title)

    # -------------------- atajos globales
    def start_hotkeys(self):
        if self.listener:
            try:
                self.listener.stop()
            except Exception:
                pass
            self.listener = None
        if WAYLAND or self.config_only:
            return  # en Wayland el sistema no permite atajos globales
        try:
            mapping = {
                normalize_hotkey(self.cfg[k]): (lambda m=m: self.q.put(m))
                for k, m in zip(HOTKEY_KEYS, ("full", "region", "window"))
            }
            self.listener = ExactHotKeys(mapping)
            self.listener.start()
        except Exception as e:
            self.listener = None
            self.status.set(tr("hk_invalid"))
            messagebox.showwarning(tr("hotkeys_title"), f"{tr('hotkeys_err')}:\n{e}", parent=self.root)

    # -------------------- bucle de eventos (Tk thread-safe)
    def poll(self):
        try:
            while True:
                item = self.q.get_nowait()
                if isinstance(item, tuple):
                    kind = item[0]
                    if kind == "tray_error":
                        self.notify(item[1], tr("error"))
                    elif kind == "update":
                        self.show_update(item[1])
                    continue
                if item == "quit":
                    self.quit()
                    return
                elif item == "show":
                    self.hidden = False
                    self.root.deiconify()
                    self.root.lift()
                else:
                    self.do_capture(item)
        except queue.Empty:
            pass
        self.after_id = self.root.after(100, self.poll)

    # -------------------- captura
    def do_capture(self, mode):
        if self.capturing:
            return
        self.capturing = True
        was_visible = bool(self.root.winfo_viewable()) and not self.hidden
        if was_visible and self.cfg["hide"]:
            self.root.withdraw()
            self.root.after(300, lambda: self.capture_step(mode, was_visible))
        else:
            self.capture_step(mode, was_visible)

    def capture_step(self, mode, was_visible):
        try:
            if mode == "window" and WAYLAND:
                img = grab_window_wayland()
                if img is None:
                    self.notify(tr("spectacle_fail"), tr("error"))
                    self.status.set(tr("error") + ": " + tr("spectacle_fail"))
                    self.finish_capture(was_visible)
                    return
                self.save_and_show(img, was_visible)
                return
            img, err = grab_screen()
            if img is None:
                self.notify(err or tr("grab_fail"), tr("error"))
                self.status.set(f"{tr('error')}: {tr('grab_fail')}")
                self.finish_capture(was_visible)
                return

            def done(crop, click_box=None):
                self.save_and_show(crop, was_visible)

            def cancel():
                self.notify(tr("cancel_msg"), tr("cancel_title"))
                self.finish_capture(was_visible, True)

            if self.cfg["cursor"]:
                p = mouse_pos()
                if p:
                    draw_cursor(img, p[0], p[1])

            if mode == "full":
                self.save_and_show(img, was_visible)
            elif mode == "region":
                RegionOverlay(self.root, img, done, cancel)
            elif mode == "window":
                wins = list_windows()
                if not wins:
                    self.notify(tr("no_windows"), tr("error"))
                    self.finish_capture(was_visible)
                    return
                WindowOverlay(self.root, img, wins, done, cancel)
        except Exception as e:
            self.notify(str(e), tr("error"))
            self.status.set(f"{tr('error')}: {e}")
            self.finish_capture(was_visible)

    def save_and_show(self, img, was_visible):
        try:
            img = process_image(img, self.cfg)
            text, _ = save_result(img, self.cfg, self.notify)
            self.status.set(text)
        except Exception as e:
            self.notify(str(e), tr("error"))
            self.status.set(f"{tr('error')}: {e}")
        self.finish_capture(was_visible)

    def finish_capture(self, was_visible, cancelled=False):
        self.capturing = False
        if was_visible and not self.hidden:
            self.root.deiconify()

    # -------------------- cierre
    def on_close(self):
        if self.cfg["tray_close"] and self.tray:
            self.hidden = True
            self.root.withdraw()
        else:
            self.quit()

    def quit(self):
        if self.listener:
            try:
                self.listener.stop()
            except Exception:
                pass
        if self.tray:
            try:
                self.tray.stop()
            except Exception:
                pass
        save_cfg(self.cfg)
        try:
            self.root.after_cancel(self.after_id)
        except Exception:
            pass
        self.root.destroy()


# ------------------------------------------------------------------ modo CLI de una captura
def cli_capture(mode, info=None):
    cfg = load_cfg()
    if mode == "window" and WAYLAND:
        img, err = grab_window_wayland(), tr("spectacle_fail")
        mode = "full"  # ya está recortada: solo falta procesar y guardar
        cfg["cursor"] = False
    else:
        img, err = grab_screen()
    if img is None:
        notify_desktop(err or tr("grab_fail"), tr("error"))
        print(err or tr("grab_fail"), file=sys.stderr)
        return 1
    if cfg["cursor"]:
        p = mouse_pos()
        if p:
            draw_cursor(img, p[0], p[1])
    if mode in ("region", "window"):
        root = tk.Tk()
        root.withdraw()
        result = {}

        def done(crop, click_box=None):
            result["img"] = crop
            root.quit()

        def cancel():
            result["cancel"] = True
            root.quit()

        if mode == "region":
            RegionOverlay(root, img, done, cancel)
        else:
            wins = list_windows()
            if not wins:
                root.destroy()
                notify_desktop(tr("no_windows"), tr("error"))
                return 1
            WindowOverlay(root, img, wins, done, cancel)
        root.mainloop()
        try:
            root.destroy()
        except tk.TclError:
            pass
        img = result.get("img")
        if img is None:
            notify_desktop(tr("cancel_msg"), tr("cancel_title"))
            return 0
    try:
        img = process_image(img, cfg)
        text, path = save_result(img, cfg, notify_desktop)
        print(text)
        if info is not None:
            info.update(img=img, path=path)
        return 0
    except Exception as e:
        notify_desktop(str(e), tr("error"))
        print(f"{tr('error')}: {e}", file=sys.stderr)
        return 1


# ------------------------------------------------------------------ menú redondo
MENU_SIZE = 220  # medidas del dibujo
MENU_PX = 160    # tamaño en pantalla: cambia este para agrandar o encoger
MENU_ALPHA = 0.55    # opacidad en reposo (1.0 = sin transparencia)
THUMB_MS = 4000      # cuánto dura la miniatura
# modo, texto, ángulo inicial del sector (grados, sentido antihorario)
MENU_SECTORS = (("full", "m_full", 30), ("window", "m_window", 150), ("region", "m_region", 270))


def menu_hit(x, y, d=MENU_SIZE):
    """Qué hay bajo el punto: "full", "region", "window", "close" o None."""
    x, y = x * MENU_SIZE / d, y * MENU_SIZE / d
    c = MENU_SIZE / 2
    dx, dy = x - c, c - y
    r = math.hypot(dx, dy)
    if r > c:
        return None
    if r <= 34:
        return "close"
    ang = (math.degrees(math.atan2(dy, dx)) - 30) % 360
    return ("full", "window", "region")[int(ang // 120)]


def make_round(win):
    """Recorta la ventana en círculo."""
    d = win.winfo_reqwidth()
    if IS_WIN:
        win.attributes("-transparentcolor", "#ff00ff")
        return
    try:
        from Xlib import X, display
        from Xlib.ext import shape
        dpy = display.Display()
        frame = dpy.create_resource_object("window", win.winfo_id())
        # Tk envuelve la ventana: hay que recortar la de nivel superior
        while True:
            tree = frame.query_tree()
            if tree.parent.id == tree.root.id:
                break
            frame = tree.parent
        rects = []
        for y in range(d):
            half = int(math.sqrt(max(0, (d / 2) ** 2 - (y + 0.5 - d / 2) ** 2)))
            rects.append((d // 2 - half, y, 2 * half, 1))
        frame.shape_rectangles(shape.SO.Set, shape.SK.Bounding, X.Unsorted, 0, 0, rects)
        dpy.sync()
        dpy.close()
    except Exception:
        pass  # sin la extensión Shape se ve cuadrado, pero funciona


def draw_menu(d, over=None):
    """Dibuja el círculo a 4x y lo reduce, para que no se vean dientes de sierra."""
    k = d * 4 / MENU_SIZE  # las medidas van sobre un círculo de 220
    img = Image.new("RGB", (d * 4, d * 4), "#15181c")
    g = ImageDraw.Draw(img)

    def box(x0, y0, x1, y1):
        return [x0 * k, y0 * k, x1 * k, y1 * k]

    def line(pts, color="white", w=2):
        g.line([(x * k, y * k) for x, y in pts], fill=color, width=round(w * k), joint="curve")

    for mode, label, start in MENU_SECTORS:
        # Pillow cuenta los ángulos en sentido horario
        g.pieslice(box(4, 4, 216, 216), -(start + 120), -start,
                   fill="#414957" if mode == over else GRAPHITE)
    for _, _, start in MENU_SECTORS:
        a = math.radians(start)
        line([(110, 110), (110 + 107 * math.cos(a), 110 - 107 * math.sin(a))], "#15181c", 4)
    font = find_font("Segoe UI", True, False, round(15 * k))
    for mode, label, start in MENU_SECTORS:
        a = math.radians(start + 60)
        x, y = 110 + 71 * math.cos(a), 110 - 71 * math.sin(a)
        if mode == "full":  # monitor
            g.rounded_rectangle(box(x - 13, y - 22, x + 13, y - 4), 3 * k, outline="white", width=round(2 * k))
            line([(x, y - 4), (x, y + 1)])
            line([(x - 7, y + 1), (x + 7, y + 1)])
        elif mode == "region":  # esquinas de selección
            for sx in (-1, 1):
                for sy in (-1, 1):
                    cx, cy = x + 13 * sx, y - 10 + 11 * sy
                    line([(cx - 7 * sx, cy), (cx, cy), (cx, cy - 7 * sy)])
        else:  # ventana
            g.rounded_rectangle(box(x - 13, y - 21, x + 13, y + 1), 3 * k, outline="white", width=round(2 * k))
            line([(x - 13, y - 14), (x + 13, y - 14)])
        g.text((x * k, (y + 14) * k), tr(label), font=font, fill="white", anchor="mm")
    g.ellipse(box(75, 75, 145, 145), fill="#15181c")
    g.ellipse(box(80, 80, 140, 140), fill="#f0705a" if over == "close" else RED)
    line([(100, 100), (120, 120)], w=3.5)
    line([(120, 100), (100, 120)], w=3.5)
    img = img.resize((d, d), Image.LANCZOS)
    # fuera del círculo: magenta (transparente en Windows; en Linux se recorta)
    mask = Image.new("L", (d, d), 0)
    ImageDraw.Draw(mask).ellipse([0, 0, d - 1, d - 1], fill=255)
    out = Image.new("RGB", (d, d), "#ff00ff")
    out.paste(img, (0, 0), mask)
    return out


TEMP_PIN = "pantallazo_pin_"


def pin_capture(img, path, x, y):
    """Fija la captura en un proceso aparte: sigue ahí aunque se cierre el círculo."""
    try:
        if not path:  # no se guardó en archivo: copia temporal
            fd, path = tempfile.mkstemp(prefix=TEMP_PIN, suffix=".png")
            os.close(fd)
            img.save(path)
        cmd = [sys.executable]
        if not getattr(sys, "frozen", False):
            cmd.append(os.path.abspath(__file__))
        cmd += ["--pin", path, "--pos", str(x), str(y)]
        subprocess.Popen(cmd, start_new_session=True)
    except Exception as e:
        notify_desktop(str(e), tr("error"))


def pinned_window(path, pos=None):
    """Captura flotante: arrastrar mueve, la rueda cambia el tamaño, doble clic cierra."""
    load_cfg()  # idioma
    img = Image.open(path).convert("RGB")
    temporal = os.path.basename(path).startswith(TEMP_PIN)
    if temporal:
        os.remove(path)
    root = tk.Tk(className="pantallazo")
    root.withdraw()
    root.overrideredirect(True)
    root.configure(bg=RED)
    sw, sh = root.winfo_screenwidth(), root.winfo_screenheight()
    scale = [min(1.0, sw * 0.4 / img.width, sh * 0.4 / img.height)]
    lbl = tk.Label(root, bd=0, padx=0, pady=0, highlightthickness=0, cursor="fleur")
    lbl.pack(padx=2, pady=2)

    def render():
        w, h = max(1, round(img.width * scale[0])), max(1, round(img.height * scale[0]))
        lbl.image = ImageTk.PhotoImage(img.resize((w, h), Image.LANCZOS), master=root)
        lbl.config(image=lbl.image)
        root.geometry(f"{w + 4}x{h + 4}")

    def zoom(up):
        new = scale[0] * (1.15 if up else 1 / 1.15)
        # ni diminuta ni más grande que el doble
        if up and new > 2.0 or not up and max(img.size) * new < 80:
            return
        scale[0] = new
        render()

    start = {}
    lbl.bind("<ButtonPress-1>", lambda e: start.update(x=e.x_root - root.winfo_x(), y=e.y_root - root.winfo_y()))
    lbl.bind("<B1-Motion>", lambda e: root.geometry(f"+{e.x_root - start['x']}+{e.y_root - start['y']}"))
    lbl.bind("<Double-Button-1>", lambda e: root.destroy())
    lbl.bind("<MouseWheel>", lambda e: zoom(e.delta > 0))  # Windows
    lbl.bind("<Button-4>", lambda e: zoom(True))  # Linux
    lbl.bind("<Button-5>", lambda e: zoom(False))
    menu = tk.Menu(root, tearoff=0)
    menu.add_command(label=tr("m_copy"), command=lambda: to_clipboard(img))
    if not temporal:
        menu.add_command(label=tr("m_open"), command=lambda: open_file(path))
    menu.add_command(label=tr("m_close"), command=root.destroy)
    lbl.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
    render()
    if pos:
        x = max(0, min(pos[0], sw - round(img.width * scale[0]) - 4))
        y = max(0, min(pos[1], sh - round(img.height * scale[0]) - 4))
        root.geometry(f"+{x}+{y}")
    root.deiconify()
    root.attributes("-topmost", True)
    root.mainloop()


def show_thumbnail(root, img, path):
    """Miniatura abajo a la derecha. Un clic abre la captura."""
    small = img.copy()
    small.thumbnail((240, 160))
    win = tk.Toplevel(root)
    win.overrideredirect(True)
    photo = ImageTk.PhotoImage(small, master=win)
    win.configure(bg="white")
    lbl = tk.Label(win, image=photo, bd=0, padx=0, pady=0, highlightthickness=0, cursor="hand2")
    lbl.image = photo
    lbl.pack(padx=3, pady=3)
    w, h = small.width + 6, small.height + 6
    win.geometry(f"{w}x{h}+{win.winfo_screenwidth() - w - 24}+{win.winfo_screenheight() - h - 72}")
    win.attributes("-topmost", True)

    # clic: abre el archivo; arrastrar: fija la captura en pantalla
    drag = {}
    timer = [win.after(THUMB_MS, win.destroy)]

    def press(e):
        win.after_cancel(timer[0])
        drag.update(x=e.x_root, y=e.y_root, wx=win.winfo_x(), wy=win.winfo_y(), moved=False)

    def move(e):
        if not drag:
            return
        dx, dy = e.x_root - drag["x"], e.y_root - drag["y"]
        if drag["moved"] or abs(dx) + abs(dy) > 6:
            drag["moved"] = True
            win.geometry(f"+{drag['wx'] + dx}+{drag['wy'] + dy}")

    def release(e):
        if not drag:
            return
        if drag["moved"]:
            pin_capture(img, path, drag["wx"] + e.x_root - drag["x"], drag["wy"] + e.y_root - drag["y"])
        elif path:
            open_file(path)
        win.destroy()

    lbl.bind("<ButtonPress-1>", press)
    lbl.bind("<B1-Motion>", move)
    lbl.bind("<ButtonRelease-1>", release)
    return win


def radial_menu(pos, thumb=None):
    """Muestra el círculo y devuelve el modo elegido, o None si se cierra.
    pos guarda dónde lo ha dejado el usuario."""
    cfg = load_cfg()  # idioma y opciones del círculo
    idle = MENU_ALPHA if cfg["fade"] else 1.0
    chosen = []
    root = tk.Tk(className="pantallazo")
    root.withdraw()
    root.overrideredirect(True)
    d = MENU_PX
    if IS_WIN:  # respetar la escala de pantalla (125 %, 150 %...)
        d = round(d * max(1.0, root.winfo_fpixels("1i") / 96))
    x, y = pos or ((root.winfo_screenwidth() - d) // 2, (root.winfo_screenheight() - d) // 2)
    root.geometry(f"{d}x{d}+{x}+{y}")
    cv = tk.Canvas(root, width=d, height=d, highlightthickness=0, bg="#ff00ff" if IS_WIN else GRAPHITE)
    cv.pack()
    frames = {m: ImageTk.PhotoImage(draw_menu(d, m), master=root)
              for m in (None, "full", "region", "window", "close")}
    item = cv.create_image(0, 0, anchor="nw", image=frames[None])

    def hover(e):
        cv.itemconfig(item, image=frames[menu_hit(e.x, e.y, d)])

    cv.bind("<Leave>", lambda e: cv.itemconfig(item, image=frames[None]))

    drag = {}

    def press(e):
        drag.update(x=e.x_root, y=e.y_root, wx=root.winfo_x(), wy=root.winfo_y(), moved=False)

    def move(e):
        if not drag:
            return
        dx, dy = e.x_root - drag["x"], e.y_root - drag["y"]
        if drag["moved"] or abs(dx) + abs(dy) > 6:  # arrastrar, no clic
            drag["moved"] = True
            root.geometry(f"+{drag['wx'] + dx}+{drag['wy'] + dy}")

    def click(e):
        if drag.get("moved"):
            drag.clear()
            return
        hit = menu_hit(e.x, e.y, d)
        if hit:
            if hit != "close":
                chosen.append(hit)
            pos[:] = root.winfo_x(), root.winfo_y()
            root.destroy()

    def choose(mode):
        if mode:
            chosen.append(mode)
        pos[:] = root.winfo_x(), root.winfo_y()
        root.destroy()

    def open_folder():
        try:
            os.makedirs(cfg["folder"], exist_ok=True)
            open_file(cfg["folder"])
        except Exception as e:
            notify_desktop(str(e), tr("error"))

    popup = tk.Menu(root, tearoff=0)
    popup.add_command(label=tr("m_folder"), command=open_folder)
    popup.add_command(label=tr("m_config"), command=lambda: choose("config"))
    popup.add_command(label=tr("m_close"), command=lambda: choose(None))
    cv.bind("<Button-3>", lambda e: popup.tk_popup(e.x_root, e.y_root))
    cv.bind("<Motion>", hover)
    cv.bind("<ButtonPress-1>", press)
    cv.bind("<B1-Motion>", move)
    cv.bind("<ButtonRelease-1>", click)
    root.bind("<Escape>", lambda e: root.destroy())
    root.deiconify()
    root.update_idletasks()
    make_round(root)
    root.attributes("-topmost", True)
    root.focus_force()
    # tenue en reposo, sólido al acercar el ratón
    root.attributes("-alpha", idle)
    cv.bind("<Enter>", lambda e: root.attributes("-alpha", 1.0))
    cv.bind("<Leave>", lambda e: root.attributes("-alpha", idle), add="+")
    if thumb and cfg["thumb"]:
        show_thumbnail(root, *thumb)
    root.mainloop()
    return chosen[0] if chosen else None


def main():
    ap = argparse.ArgumentParser(description="Pantallazo - capturas con marca de agua")
    ap.add_argument("--full", action="store_true", help="captura de pantalla completa y sale")
    ap.add_argument("--region", action="store_true", help="captura de región y sale")
    ap.add_argument("--window", action="store_true", help="captura de ventana y sale")
    ap.add_argument("--menu", action="store_true", help="círculo flotante con las tres capturas")
    ap.add_argument("--pin", metavar="IMAGEN", help="fija una imagen en pantalla")
    ap.add_argument("--pos", nargs=2, type=int, help=argparse.SUPPRESS)
    ap.add_argument("--hidden", action="store_true", help="arranca oculta en la bandeja")
    ap.add_argument("--export-icons", action="store_true", help="genera icon.png e icon.ico")
    args = ap.parse_args()
    if args.export_icons:
        export_icons()
        return 0
    if args.pin:
        pinned_window(args.pin, args.pos)
        return 0
    if args.menu or not (args.hidden or args.full or args.region or args.window):
        pos, thumb = [], None
        while True:  # tras cada captura vuelve a salir, hasta pulsar la X
            mode = radial_menu(pos, thumb)
            thumb = None
            if mode is None:
                return 0
            if mode == "config":
                App(config_only=True)  # al cerrar esa ventana vuelve el círculo
                continue
            time.sleep(0.4)  # que el círculo desaparezca antes de capturar
            info = {}
            cli_capture(mode, info)
            if info:
                thumb = (info["img"], info["path"])
    for mode in ("full", "region", "window"):
        if getattr(args, mode):
            return cli_capture(mode)
    App(hidden=True)  # solo --hidden llega aquí: bandeja y atajos
    return 0


if __name__ == "__main__":
    sys.exit(main())
