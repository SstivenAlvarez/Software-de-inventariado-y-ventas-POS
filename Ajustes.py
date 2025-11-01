import json
import os
import tkinter as tk
from tkinter import ttk, colorchooser, messagebox

CONFIG_PATH = "settings.json"

DEFAULT_CONFIG = {
    "fuente": {
        "size": 13,
        "family": "Segoe UI"
    },
    "tema": "claro",  # "oscuro" o "claro"
    "color_principal": "#4CAF50"
}

_config_cache = None

def cargar_config():
    global _config_cache
    if _config_cache:
        return _config_cache
    if os.path.exists(CONFIG_PATH):
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            _config_cache = json.load(f)
    else:
        _config_cache = DEFAULT_CONFIG.copy()
        guardar_config(_config_cache)
    return _config_cache

def guardar_config(cfg=None):
    global _config_cache
    if cfg is None:
        cfg = _config_cache
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
    _config_cache = cfg

def aplicar_tema(root, style, cfg=None):
    if cfg is None:
        cfg = cargar_config()
    fuente = (cfg["fuente"]["family"], cfg["fuente"]["size"])
    color_principal = cfg["color_principal"]
    if cfg["tema"] == "oscuro":
        fondo = "#22222b"
        detalles = "#292f36"
        contraste = "#fafaff"
        color_btn = "#774cfb"
        color_btn_fg = "#fafaff"
    else:
        fondo = "#F6F6F6"
        detalles = "#ececec"
        contraste = "#222"
        color_btn = color_principal
        color_btn_fg = "#000"
    root.configure(bg=fondo)
    style.theme_use("clam")
    style.configure('.', background=fondo)
    style.configure('TFrame', background=fondo)
    style.configure('TLabel', background=fondo, foreground=contraste, font=fuente)
    style.configure('TButton', background=color_btn, foreground=color_btn_fg, font=fuente, padding=6)
    style.configure('TEntry', font=fuente)
    style.configure('Treeview', font=fuente, rowheight=26)
    style.configure('TLabelframe', background=detalles, font=fuente)
    style.configure('TMenubutton', background=color_btn, font=fuente)
    root.option_add("*Font", fuente)

def set_fuente(size):
    cfg = cargar_config()
    cfg["fuente"]["size"] = int(size)
    guardar_config(cfg)

def set_tema(nombre):
    cfg = cargar_config()
    cfg["tema"] = nombre
    guardar_config(cfg)

def set_color_principal(color):
    cfg = cargar_config()
    cfg["color_principal"] = color
    guardar_config(cfg)

def show_ajustes(root, style):
    win = tk.Toplevel(root)
    win.title("Ajustes - SHIOZEN TECHNOLOGY")
    win.geometry("1915x1075")
    win.configure(bg="#ECECEC")
    win.resizable(True, True)

    ttk.Label(win, text="Panel de Ajustes Globales", font=("Segoe UI", 24, "bold")).pack(pady=48)

    # ========== Tamaño de fuente ==========
    fr_fuente = ttk.LabelFrame(win, text="Tamaño de fuente", padding=18)
    fr_fuente.pack(fill='x', pady=(10, 16), padx=36)
    valores_fuente = [10, 12, 14, 16, 18, 20, 22]
    valor_fuente = tk.IntVar(value=cargar_config()["fuente"]["size"])
    def aplicar_fuente():
        set_fuente(valor_fuente.get())
        aplicar_tema(root, style)
        messagebox.showinfo("Ajustes", "Tamaño de fuente actualizado. Reinicia ventanas para ver el cambio.")
    ttk.Combobox(fr_fuente, values=valores_fuente, state="readonly", textvariable=valor_fuente, width=7).pack(side="left", padx=12)
    ttk.Button(fr_fuente, text="Aplicar", command=aplicar_fuente).pack(side="left", padx=12)

    # ========== Tema claro/oscuro ==========
    fr_tema = ttk.LabelFrame(win, text="Tema visual", padding=18)
    fr_tema.pack(fill='x', pady=(10, 16), padx=36)
    valor_tema = tk.StringVar(value=cargar_config()["tema"])
    def aplicar_tema_click():
        set_tema(valor_tema.get())
        aplicar_tema(root, style)
        messagebox.showinfo("Ajustes", "Tema actualizado. Reinicia ventanas para ver el cambio.")
    ttk.Radiobutton(fr_tema, text="Claro", variable=valor_tema, value="claro").pack(side="left", padx=16)
    ttk.Radiobutton(fr_tema, text="Oscuro", variable=valor_tema, value="oscuro").pack(side="left", padx=16)
    ttk.Button(fr_tema, text="Aplicar", command=aplicar_tema_click).pack(side="left", padx=30)

    # ========== Color principal/acento ==========
    fr_color = ttk.LabelFrame(win, text="Color principal", padding=18)
    fr_color.pack(fill='x', pady=(10, 16), padx=36)
    valor_color = tk.StringVar(value=cargar_config()["color_principal"])
    def elegir_color():
        c = colorchooser.askcolor(initialcolor=valor_color.get())
        if c and c[1]:
            valor_color.set(c[1])
    def aplicar_color():
        set_color_principal(valor_color.get())
        aplicar_tema(root, style)
        messagebox.showinfo("Ajustes", "Color de acento actualizado. Reinicia ventanas para aplicar el cambio.")
    ttk.Entry(fr_color, textvariable=valor_color, width=12).pack(side="left", padx=8)
    ttk.Button(fr_color, text="Elegir...", command=elegir_color).pack(side="left", padx=8)
    ttk.Button(fr_color, text="Aplicar", command=aplicar_color).pack(side="left", padx=12)

    return win
