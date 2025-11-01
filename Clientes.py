
import sqlite3
import tkinter as tk

from tkinter import ttk, messagebox
from utils import setup_integer_entry, format_number
# Ruta de la base de datos
DB_PATH = 'inventario.db'

def connect_db():
    """
    Conecta a la base de datos SQLite y habilita claves foráneas.
    """
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

def parse_int(s):
    """
    Convierte una cadena con separadores de miles en un entero.
    Ejemplo: '4.000' -> 4000. Devuelve 0 si la conversión falla.
    """
    try:
        return int(s.replace('.', ''))
    except (ValueError, AttributeError):
        return 0
    


def show_clientes():
    win = tk.Toplevel()
    win.title("Gestión de Clientes - SHIOZEN TECHNOLOGY")

    # Marco de formulario
    frm = ttk.Frame(win)
    win.geometry('1915x1075')
    frm.pack(padx=10, pady=10)

    lbl_font = ('Segoe UI', 13)
    ent_font = ('Segoe UI', 13)

    # Variables
    var_id = tk.StringVar()
    var_buscar = tk.StringVar()
    var_nombre = tk.StringVar()
    var_ident = tk.StringVar()
    var_telefono = tk.StringVar()
    var_correo = tk.StringVar()
    var_deuda = tk.StringVar(value=format_number(0))

    # Campos (etiqueta, variable, estado)
    fields = [
        ("ID", var_id, 'readonly'),
        ("Nombre", var_nombre, 'normal'),
        ("Identificación", var_ident, 'normal'),
        ("Teléfono", var_telefono, 'normal'),
        ("Correo", var_correo, 'normal'),
        ("Deuda Actual", var_deuda, 'normal'),  # Ahora editable
    ]

    # Creación de campos
    for i, (label, var, state) in enumerate(fields):
        ttk.Label(frm, text=label, font=lbl_font).grid(row=i, column=0, sticky='e', padx=5, pady=5)
        entry = ttk.Entry(frm, textvariable=var, font=ent_font, state=state, width=30)
        entry.grid(row=i, column=1, sticky='w', padx=5, pady=5)
        # Si es un campo numérico, aplicar validación y formateo
        if var == var_deuda:
            setup_integer_entry(entry)
            entry.bind("<FocusOut>", lambda e, v=var: v.set(format_number(v.get())))

    # -------- Funciones CRUD y utilidades --------
    def limpiar_campos():
        for v in (var_id, var_nombre, var_ident, var_telefono, var_correo):
            v.set("")
        var_deuda.set(format_number(0))
        tree.selection_remove(tree.selection())

    def listar_clientes():
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id_cliente, nombre, identificacion, telefono, correo, deuda_actual FROM clientes"
        )
        rows = cur.fetchall()
        tree.delete(*tree.get_children())
        for cli in rows:
            tree.insert(
                "", tk.END,
                values=[
                    cli['id_cliente'], cli['nombre'], cli['identificacion'],
                    cli['telefono'], cli['correo'], format_number(cli['deuda_actual'])
                ]
            )
        conn.close()


    def on_select(event):
        sel = tree.focus()
        if not sel:
            return
        vals = tree.item(sel, 'values')
        var_id.set(vals[0])
        var_nombre.set(vals[1])
        var_ident.set(vals[2])
        var_telefono.set(vals[3])
        var_correo.set(vals[4])
        var_deuda.set(vals[5])

    def agregar_cliente():
        if not var_nombre.get().strip() or not var_ident.get().strip():
            messagebox.showwarning("Validación", "Nombre e Identificación son obligatorios.")
            return
        deuda = parse_int(var_deuda.get())
        conn = connect_db()
        cur = conn.cursor()
        try:
            # Verifica si ya existe un cliente con esa identificación
            cur.execute("SELECT id_cliente FROM clientes WHERE identificacion = ?", (var_ident.get().strip(),))
            if cur.fetchone():
                messagebox.showwarning(
                    "Cliente existente",
                    "Este cliente ya ha sido agregado. Para modificar los datos, usa el botón EDITAR."
                )
                return
            cur.execute(
                "INSERT INTO clientes (nombre, identificacion, telefono, correo, deuda_actual) VALUES (?, ?, ?, ?, ?)",
                (
                    var_nombre.get().strip(),
                    var_ident.get().strip(),
                    var_telefono.get().strip(),
                    var_correo.get().strip(),
                    deuda
                )
            )
            conn.commit()
            listar_clientes()
            limpiar_campos()
        except Exception as e:
            messagebox.showerror("Error al agregar cliente", str(e))
        finally:
            conn.close()


    def editar_cliente():
        try:
            idc = int(var_id.get())
        except ValueError:
            messagebox.showwarning("Validación", "Selecciona un cliente para editar.")
            return
        deuda = parse_int(var_deuda.get())
        conn = connect_db()
        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE clientes SET nombre=?, identificacion=?, telefono=?, correo=?, deuda_actual=? WHERE id_cliente=?",
                (
                    var_nombre.get().strip(),
                    var_ident.get().strip(),
                    var_telefono.get().strip(),
                    var_correo.get().strip(),
                    deuda,
                    idc
                )
            )
            conn.commit()
            listar_clientes()
            limpiar_campos()
        except Exception as e:
            messagebox.showerror("Error al editar cliente", str(e))
        finally:
            conn.close()

    def buscar_clientes(texto):
        texto = texto.strip().lower()
        conn = connect_db()
        cur = conn.cursor()
        if not texto:
            cur.execute("SELECT id_cliente, nombre, identificacion, telefono, correo, deuda_actual FROM clientes")
        else:
            cur.execute(
                "SELECT id_cliente, nombre, identificacion, telefono, correo, deuda_actual FROM clientes WHERE LOWER(nombre) LIKE ?",
                ('%' + texto + '%',)
            )
        rows = cur.fetchall()
        tree.delete(*tree.get_children())
        for cli in rows:
            tree.insert(
                "", tk.END,
                values=[
                    cli['id_cliente'], cli['nombre'], cli['identificacion'],
                    cli['telefono'], cli['correo'], format_number(cli['deuda_actual'])
                ]
            )
        conn.close()



    # -------- Botones de acción --------
    frm_btn = ttk.Frame(win)
    frm_btn.pack(pady=12)
    ttk.Button(frm_btn, text="Agregar", command=agregar_cliente).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Editar", command=editar_cliente).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Limpiar", command=limpiar_campos).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Buscar cliente", command=lambda: buscar_clientes(var_buscar.get())).pack(side='left', padx=12)
    ttk.Entry(frm_btn, textvariable=var_buscar, width=30, font=("Segoe UI", 13)).pack(side='left', padx=12)



    # -------- Tabla de listado --------
    cols = ("ID", "Nombre", "Identificación", "Teléfono", "Correo", "Deuda Actual")
    tree = ttk.Treeview(win, columns=cols, show='headings', height=14)
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=120, anchor='center')
    tree.pack(fill='both', expand=True, pady=12)
    tree.bind('<<TreeviewSelect>>', on_select)

    listar_clientes()
    return win