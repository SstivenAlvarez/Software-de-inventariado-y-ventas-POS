import sqlite3
import tkinter as tk

from tkinter import ttk, messagebox
from utils import setup_integer_entry, format_number

# Ruta de la base de datos
DB_PATH = 'inventario.db'

def connect_db():
    """
    Conecta a la base de datos SQLite y habilita el uso de filas como diccionarios.
    """
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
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

def verificar_inventario_bajo():
    conn = connect_db()
    productos_bajos = conn.execute("SELECT nombre, stock_cajas FROM productos WHERE stock_cajas < 3").fetchall()
    conn.close()
    if productos_bajos:
        mensaje = "¡Atención! Estos productos tienen menos de 3 cajas:\n\n"
        for p in productos_bajos:
            mensaje += f"- {p['nombre']}: {p['stock_cajas']} cajas\n"
        messagebox.showwarning("¡Inventario bajo!", mensaje)

# Llama a verificar_inventario_bajo() después de cualquier operación que cambie el stock,
# o al cargar la ventana principal de inventario.


def show_inventario():
    """
    Abre la ventana de gestión de inventario.
    """
    win = tk.Toplevel()
    win.title("Inventario - SHIOZEN TECHNOLOGY")

    # Marco principal
    frm_form = ttk.Frame(win)
    win.geometry('1915x1075')
    frm_form.pack(padx=10, pady=10)

    # Fuentes y estilos
    lbl_font = ('Segoe UI', 12)
    ent_font = ('Segoe UI', 12)

    # Variables de formulario
    var_id = tk.StringVar()
    var_codigo = tk.StringVar()
    var_nombre = tk.StringVar()
    var_buscar = tk.StringVar()
    var_proveedor = tk.StringVar()
    var_precio_unidad = tk.StringVar()
    var_precio_caja = tk.StringVar()
    var_unidades_por_caja = tk.StringVar()
    var_stock_cajas = tk.StringVar()
    var_stock_unidades = tk.StringVar()

    # Funciones de recálculo
    def on_stock_unidades_focus_out(event):
        units = parse_int(var_stock_unidades.get())
        box_size = parse_int(var_unidades_por_caja.get())
        boxes = units // box_size if box_size else 0
        var_stock_cajas.set(format_number(boxes))
        var_stock_unidades.set(format_number(units))

    def on_stock_cajas_focus_out(event):
        boxes = parse_int(var_stock_cajas.get())
        box_size = parse_int(var_unidades_por_caja.get())
        units = boxes * box_size
        var_stock_unidades.set(format_number(units))
        var_stock_cajas.set(format_number(boxes))

    # Listas para validación y formateo
    numeric_format_only = [var_precio_unidad, var_precio_caja, var_unidades_por_caja]
    numeric_with_recalc = [var_stock_cajas, var_stock_unidades]

    # Definición de campos de formulario
    left_fields = [
        ("ID", var_id, 'readonly'),
        ("Código", var_codigo, 'normal'),
        ("Nombre", var_nombre, 'normal'),
        ("Proveedor", var_proveedor, 'normal'),
        ("Precio Unidad", var_precio_unidad, 'normal'),
        ("Precio Caja", var_precio_caja, 'normal'),
    ]
    right_fields = [
        ("Unidades/Caja", var_unidades_por_caja, 'normal'),
        ("Stock Cajas", var_stock_cajas, 'normal'),
        ("Stock Unidades", var_stock_unidades, 'normal'),
    ]

    # Creación de etiquetas y entradas
    for i, (label, var, state) in enumerate(left_fields):
        ttk.Label(frm_form, text=label, font=lbl_font).grid(row=i, column=0, sticky='e', padx=5, pady=5)
        entry = ttk.Entry(frm_form, textvariable=var, font=ent_font, state=state, width=30)
        entry.grid(row=i, column=1, sticky='w', padx=5, pady=5)
        # Aplicar validación y formateo
        if var in numeric_format_only or var in numeric_with_recalc:
            setup_integer_entry(entry)
            if var in numeric_format_only:
                entry.bind("<FocusOut>", lambda e, v=var: v.set(format_number(v.get())))
            elif var in numeric_with_recalc:
                if var == var_stock_unidades:
                    entry.bind("<FocusOut>", on_stock_unidades_focus_out)
                else:
                    entry.bind("<FocusOut>", on_stock_cajas_focus_out)

    for i, (label, var, state) in enumerate(right_fields):
        ttk.Label(frm_form, text=label, font=lbl_font).grid(row=i, column=2, sticky='e', padx=15, pady=5)
        entry = ttk.Entry(frm_form, textvariable=var, font=ent_font, state=state, width=25)
        entry.grid(row=i, column=3, sticky='w', padx=5, pady=5)
        # Aplicar validación y formateo
        if var in numeric_format_only or var in numeric_with_recalc:
            setup_integer_entry(entry)
            if var in numeric_format_only:
                entry.bind("<FocusOut>", lambda e, v=var: v.set(format_number(v.get())))
            elif var in numeric_with_recalc:
                if var == var_stock_unidades:
                    entry.bind("<FocusOut>", on_stock_unidades_focus_out)
                else:
                    entry.bind("<FocusOut>", on_stock_cajas_focus_out)

    # Funciones CRUD
    def limpiar_campos():
        for _, v, _ in left_fields + right_fields:
            v.set("")
        tree.selection_remove(tree.selection())
    
    def get_next_producto_id():
        """
        Consulta la base de datos para obtener el siguiente ID autoincremental
        para la tabla de productos.
        """
        conn = None
        try:
            with connect_db() as conn:
                cur = conn.cursor()
                # Obtener el ID más alto actual
                cur.execute("SELECT MAX(id_producto) FROM productos")
                row = cur.fetchone()
                # Si la tabla está vacía, row[0] será None. En ese caso, el próximo ID es 1.
                next_id = (row[0] or 0) + 1
                return next_id
        except sqlite3.Error as e:
            messagebox.showerror("Error de Base de Datos", f"No se pudo obtener el siguiente ID: {e}")
            return 1 # Devuelve 1 como fallback en caso de error


    def listar_productos():
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(
            "SELECT id_producto, codigo, nombre, proveedor, precio_unidad, precio_caja, unidades_por_caja, stock_cajas, stock_unidades FROM productos"
        )
        rows = cur.fetchall()
        tree.delete(*tree.get_children())
        for prod in rows:
            data = [
                prod['id_producto'], prod['codigo'], prod['nombre'], prod['proveedor'],
                format_number(prod['precio_unidad']), format_number(prod['precio_caja']),
                format_number(prod['unidades_por_caja']), format_number(prod['stock_cajas']),
                format_number(prod['stock_unidades'])
            ]
            tree.insert("", tk.END, values=data)
        conn.close()

    def on_select(event):
        sel = tree.focus()
        if not sel:
            return
        vals = tree.item(sel, 'values')
        var_id.set(vals[0])
        var_codigo.set(vals[1])
        var_nombre.set(vals[2])
        var_proveedor.set(vals[3])
        var_precio_unidad.set(vals[4])
        var_precio_caja.set(vals[5])
        var_unidades_por_caja.set(vals[6])
        var_stock_cajas.set(vals[7])
        var_stock_unidades.set(vals[8])

    def agregar_producto():
        if not var_codigo.get().strip() or not var_nombre.get().strip():
            messagebox.showwarning("Validación", "Código y Nombre son obligatorios.")
            return

        pu = parse_int(var_precio_unidad.get())
        pc = parse_int(var_precio_caja.get())
        upc = parse_int(var_unidades_por_caja.get())
        sc = parse_int(var_stock_cajas.get())
        su = parse_int(var_stock_unidades.get())

        conn = connect_db()
        cur = conn.cursor()
        try:
            # Verificar si existe un producto con el mismo código
            cur.execute("SELECT id_producto FROM productos WHERE codigo = ?", (var_codigo.get().strip(),))
            if cur.fetchone():
                messagebox.showwarning(
                    "Producto existente",
                    "El producto con este código ya está registrado. Para modificar, usa el botón EDITAR."
                )
                return
            cur.execute(
                "INSERT INTO productos (codigo,nombre,proveedor,precio_unidad,precio_caja,unidades_por_caja,stock_cajas,stock_unidades) VALUES (?,?,?,?,?,?,?,?)",
                (
                    var_codigo.get().strip(),
                    var_nombre.get().strip(),
                    var_proveedor.get().strip(),
                    pu, pc, upc, sc, su
                )
            )
            conn.commit()
            listar_productos()
            limpiar_campos()
        except Exception as e:
            messagebox.showerror("Error al agregar producto", str(e))
        finally:
            conn.close()


    def editar_producto():
        idp = parse_int(var_id.get())
        if not idp:
            messagebox.showwarning("Validación", "Selecciona un producto para editar.")
            return

        pu = parse_int(var_precio_unidad.get())
        pc = parse_int(var_precio_caja.get())
        upc = parse_int(var_unidades_por_caja.get())
        sc = parse_int(var_stock_cajas.get())
        su = parse_int(var_stock_unidades.get())

        conn = connect_db()
        cur = conn.cursor()
        try:
            cur.execute(
                "UPDATE productos SET codigo=?,nombre=?,proveedor=?,precio_unidad=?,precio_caja=?,unidades_por_caja=?,stock_cajas=?,stock_unidades=? WHERE id_producto=?",
                (
                    var_codigo.get().strip(),
                    var_nombre.get().strip(),
                    var_proveedor.get().strip(),
                    pu, pc, upc, sc, su, idp
                )
            )
            conn.commit()
            listar_productos()
            limpiar_campos()
        except Exception as e:
            messagebox.showerror("Error al editar producto", str(e))
        finally:
            conn.close()


    def borrar_producto():
        idp = parse_int(var_id.get())
        if not idp:
            messagebox.showwarning("Validación", "Selecciona un producto para borrar.")
            return
        if messagebox.askyesno("Confirmar", "¿Deseas borrar este producto?"):
            conn = connect_db()
            cur = conn.cursor()
            cur.execute("DELETE FROM productos WHERE id_producto=?", (idp,))
            conn.commit()
            conn.close()
            listar_productos()
            limpiar_campos()

    def buscar_productos(texto):
        texto = texto.strip().lower()
        conn = connect_db()
        cur = conn.cursor()
        if not texto:
            cur.execute("""SELECT id_producto, codigo, nombre, proveedor, precio_unidad, 
                        precio_caja, unidades_por_caja, stock_cajas, stock_unidades 
                        FROM productos""")
        else:
            cur.execute("""SELECT id_producto, codigo, nombre, proveedor, precio_unidad, 
                                precio_caja, unidades_por_caja, stock_cajas, stock_unidades
                        FROM productos 
                        WHERE LOWER(nombre) LIKE ? OR LOWER(proveedor) LIKE ?""",
                        ('%' + texto + '%', '%' + texto + '%'))
        rows = cur.fetchall()
        tree.delete(*tree.get_children())
        for prod in rows:
            tree.insert(
                "", tk.END,
                values=[
                    prod['id_producto'], prod['codigo'], prod['nombre'], prod['proveedor'],
                    format_number(prod['precio_unidad']), format_number(prod['precio_caja']),
                    prod['unidades_por_caja'], prod['stock_cajas'], prod['stock_unidades']
                ]
            )
        conn.close()



    # Botones de acción
    frm_btn = ttk.Frame(win)
    frm_btn.pack(pady=10)
    ttk.Button(frm_btn, text="Agregar", command=agregar_producto).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Editar", command=editar_producto).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Borrar", command=borrar_producto).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Limpiar", command=limpiar_campos).pack(side='left', padx=10)
    ttk.Button(frm_btn, text="Buscar", command=lambda: buscar_productos(var_buscar.get())).pack(side='left', padx=6)
    ttk.Entry(frm_btn, textvariable=var_buscar, width=15).pack(side='left', padx=6)


    # Tabla de listado
    cols = ("ID","Código","Nombre","Proveedor","Precio Unidad","Precio Caja","Unidades/Caja","Stock Cajas","Stock Unidades")
    tree = ttk.Treeview(win, columns=cols, show='headings', height=10)
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=100, anchor='center')
    tree.pack(fill='both', expand=True, pady=10)
    tree.bind('<<TreeviewSelect>>', on_select)

    # Carga inicial de datos
    listar_productos()
    return win
