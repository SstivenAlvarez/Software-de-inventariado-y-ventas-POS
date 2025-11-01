import os
import sqlite3
import threading
import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime
from fpdf import FPDF
from utils import setup_integer_entry, format_number

# Intentamos cargar win32api para impresión
try:
    import win32api
    HAS_PRINTER = True
except ImportError:
    HAS_PRINTER = False

# Configuración de base de datos y carpeta de PDFs
DB_PATH = 'inventario.db'
PDF_DIR = 'Pedidos'
os.makedirs(PDF_DIR, exist_ok=True)

def parse_int(s):
    try:
        return int(str(s).replace('.', '').replace(',', ''))
    except (ValueError, AttributeError, TypeError):
        return 0

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA journal_mode=WAL;')
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

def next_pedido_no():
    """Genera el siguiente pedido_no como cadena de 9 dígitos."""
    conn = connect_db()
    row = conn.execute(
        "SELECT pedido_no FROM pedidos ORDER BY id_pedido DESC LIMIT 1"
    ).fetchone()
    conn.close()
    if row and row['pedido_no'].isdigit():
        num = int(row['pedido_no']) + 1
    else:
        num = 1
    return str(num).zfill(9)

class PDF(FPDF):
    def header(self):
        self.set_font('Arial', 'B', 16)
        self.cell(0, 10, 'PEDIDO', ln=1, align='C')
        self.ln(5)

def generar_pdf(pedido_no, fecha, items, total):
    pdf = PDF()
    pdf.add_page()
    pdf.set_font('Arial', '', 12)
    pdf.cell(0, 8, f'Pedido No: {pedido_no}', ln=1)
    pdf.cell(0, 8, f'Fecha: {fecha}', ln=1)
    pdf.ln(5)
    headers = ['Nombre','Cajas','Unidades','Costo']
    widths = [80,30,30,40]
    pdf.set_font('Arial','B',12)
    for h,w in zip(headers,widths):
        pdf.cell(w,8,h,1,align='C')
    pdf.ln()
    pdf.set_font('Arial','',12)
    # items = [(nombre, cjs, uds, costo), ...]
    for nombre,cjs,uds,costo in items:
        pdf.cell(widths[0],8,nombre,1,align='C')
        pdf.cell(widths[1],8,str(cjs),1,align='C')
        pdf.cell(widths[2],8,str(uds),1,align='C')
        pdf.cell(widths[3],8,format_number(costo),1,align='C')
        pdf.ln()
    pdf.ln(5)
    pdf.set_font('Arial','B',14)
    pdf.cell(0,8,'Total del Pedido: '+format_number(total),ln=1,align='R')
    fname = pedido_no or f'{int(datetime.now().timestamp())}'
    path = os.path.join(PDF_DIR, f'{fname}.pdf')
    pdf.output(path)
    return path

def show_pedidos():
    win = tk.Toplevel()
    win.title('Gestión de Pedidos - SHIOZEN TECHNOLOGY')
    win.geometry('1915x1075')
    win.configure(padx=20, pady=20)
    lbl_font = ('Segoe UI',12)
    ent_font = ('Segoe UI',12)

    # Variables
    var_no = tk.StringVar(value=next_pedido_no())
    var_fecha = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    var_buscar = tk.StringVar()
    var_codigo = tk.StringVar()
    var_nombre = tk.StringVar()
    var_cajas = tk.StringVar()
    var_unidades = tk.StringVar()
    var_costo = tk.StringVar()
    var_total = tk.StringVar(value=format_number(0))
    items = [] # lista de (nombre, cjs, uds, costo) <-- 4 elementos
    selected_ix = None # índice de línea seleccionada para edición

    # Reset formulario
    def reset_new_form():
        nonlocal items, selected_ix
        items = []
        selected_ix = None
        var_no.set(next_pedido_no())
        var_fecha.set(datetime.now().strftime('%Y-%m-%d'))
        var_codigo.set('')
        var_nombre.set('')
        var_cajas.set('')
        var_unidades.set('')
        var_costo.set('')
        var_total.set(format_number(0))
        for row in tree_items.get_children():
            tree_items.delete(row)

    # Fecha picker
    def pick_date():
        top = tk.Toplevel(win)
        cal = Calendar(top, selectmode='day', date_pattern='yyyy-MM-dd')
        cal.pack(padx=10,pady=10)
        ttk.Button(top,text='OK',
            command=lambda:(var_fecha.set(cal.get_date()), top.destroy())
        ).pack(pady=5)

    # Buscar producto
    def buscar_producto():
        top = tk.Toplevel(win)
        top.title('Buscar Producto')
        top.geometry('500x400')
        frm = ttk.Frame(top,padding=10); frm.pack(fill='x')
        ttk.Label(frm,text='Filtrar:',font=lbl_font).pack(side='left')
        vf = tk.StringVar()
        ttk.Entry(frm,textvariable=vf,font=ent_font,width=20).pack(side='left',padx=5)
        tree = ttk.Treeview(top,columns=('ID','Código','Nombre'),
            show='headings')
        for c,w in (('ID',80),('Código',120),('Nombre',250)):
            tree.heading(c,text=c)
            tree.column(c,width=w,anchor='center')
        tree.pack(fill='both',expand=True,padx=10,pady=10)

        def load(f=''):
            for r in tree.get_children(): tree.delete(r)
            conn = connect_db()
            sql = 'SELECT id_producto,codigo,nombre FROM productos'
            params=()
            if f.strip():
                sql += ' WHERE codigo LIKE ? OR nombre LIKE ?'
                like=f'%{f}%'; params=(like,like)
            for r in conn.execute(sql,params):
                tree.insert('','end',values=(r['id_producto'],r['codigo'],r['nombre']))
            conn.close()

        ttk.Button(frm,text='Buscar',command=lambda:load(vf.get())).pack(side='left',padx=5)
        load()

        def on_select(evt):
            sel = tree.focus()
            if sel:
                _,cod,nm = tree.item(sel,'values')
                var_codigo.set(cod)
                var_nombre.set(nm)
                top.destroy()
        tree.bind('<<TreeviewSelect>>',on_select)

    # Inserta o actualiza fila en el Treeview
    def _insert_tree(ix, nombre,cjs,uds,costo):
        fmt = (nombre, format_number(cjs), format_number(uds), format_number(costo))
        if ix is None:
            tree_items.insert('','end',values=fmt)
        else:
            iid = tree_items.get_children()[ix]
            tree_items.item(iid,values=fmt)

    # Agregar o actualizar línea
    def agregar_item():
        nonlocal selected_ix
        if not var_nombre.get().strip():
            messagebox.showwarning('Validación','Selecciona un producto.')
            return
        cjs = parse_int(var_cajas.get())
        uds = parse_int(var_unidades.get())
        if cjs == 0 and uds == 0:
            messagebox.showwarning('Validación','Ingresa al menos una cantidad.')
            return
        costo = parse_int(var_costo.get())
        nombre = var_nombre.get().strip()

        if selected_ix is not None:
            # Modo edición: reemplazar en la misma posición
            items[selected_ix] = (nombre, cjs, uds, costo)
            _insert_tree(selected_ix, nombre, cjs, uds, costo)
            selected_ix = None
        else:
            # Modo agregar: añadir al final
            items.append((nombre, cjs, uds, costo))
            _insert_tree(None, nombre, cjs, uds, costo)

        tot = sum(i[3] for i in items)
        var_total.set(format_number(tot))
        var_codigo.set('')
        var_nombre.set('')
        var_cajas.set('')
        var_unidades.set('')
        var_costo.set('')

    # Capturar índice seleccionado
    def select_line():
        sel = tree_items.selection()
        return tree_items.index(sel[0]) if sel else None

    # Editar línea
    def editar_linea():
        nonlocal selected_ix
        ix = select_line()
        if ix is None:
            messagebox.showwarning('Validación','Selecciona una línea para editar.')
            return
        selected_ix = ix
        nombre,cjs,uds,costo = items[ix]
        var_nombre.set(nombre)
        var_cajas.set(str(cjs))
        var_unidades.set(str(uds))
        var_costo.set(str(costo))

    # Borrar línea
    def borrar_linea():
        nonlocal selected_ix
        ix = select_line()
        if ix is None:
            messagebox.showwarning('Validación','Selecciona una línea para borrar.')
            return
        items.pop(ix)
        iid = tree_items.get_children()[ix]
        tree_items.delete(iid)
        var_total.set(format_number(sum(i[3] for i in items)))
        selected_ix = None

    # Finalizar pedido
    def finalizar_pedido():
        if not items:
            messagebox.showwarning('Validación','No hay ítems a procesar.')
            return
        no = var_no.get().strip() or next_pedido_no()
        fecha = var_fecha.get()
        total = parse_int(var_total.get())
        
        conn = connect_db()
        cur = conn.cursor()
        try:
            cur.execute(
                'INSERT INTO pedidos(pedido_no, fecha, total) VALUES(?,?,?)',
                (no, fecha, total)
            )
            pid = cur.lastrowid
            for nombre, cjs, uds, costo in items:
                row = cur.execute(
                    'SELECT id_producto, unidades_por_caja, stock_unidades '
                    'FROM productos WHERE nombre=?',
                    (nombre,)
                ).fetchone()
                if not row:
                    raise Exception(f"Producto '{nombre}' no encontrado en base de datos")
                    
                pid_prod, upc, stock = row['id_producto'], row['unidades_por_caja'], row['stock_unidades']
                new_units = stock + cjs*upc + uds
                new_boxes = new_units // upc if upc else 0
                cur.execute(
                    'UPDATE productos SET stock_unidades=?, stock_cajas=? WHERE id_producto=?',
                    (new_units, new_boxes, pid_prod)
                )
                cur.execute(
                    '''INSERT INTO detalle_pedidos(
                    id_pedido, id_producto,
                    cantidad_cajas, cantidad_unidades,
                    valor_cajas, valor_unidades, subtotal
                    ) VALUES(?,?,?,?,?,?,?)''',
                    (pid, pid_prod, cjs, uds, 0, 0, costo)
                )
            conn.commit()
            
            # Generar PDF y abrirlo
            path = generar_pdf(no, fecha, items, total)
            try:
                os.startfile(path)  # Abrir automáticamente en Windows
            except:
                pass  # Si falla, no importa
            
            messagebox.showinfo('Éxito', f'Pedido registrado.\\nPDF guardado en:\\n{path}')
            reset_new_form()
            listar_pedidos()
            
        except Exception as e:
            conn.rollback()
            messagebox.showerror('Error', f'No se pudo finalizar el pedido:\\n{str(e)}')
        finally:
            conn.close()

    # Listar pedidos existentes
    def listar_pedidos():
        for r in tree_prev.get_children():
            tree_prev.delete(r)
        conn = connect_db()
        # Filtrar solo pedidos activos (no cancelados)
        sql = 'SELECT pedido_no, fecha, total, estado FROM pedidos WHERE estado = "activo"'
        params = ()
        if var_buscar.get().strip():
            sql += ' AND pedido_no LIKE ?'
            params = (f"%{var_buscar.get().strip()}%",)
        for r in conn.execute(sql, params):
            tree_prev.insert(
                '', 'end',
                values=(r['pedido_no'], r['fecha'], format_number(r['total']))
            )
        conn.close()


    # Ver PDF
    def ver_pedido():
        sel = tree_prev.selection()
        if not sel: return
        no = tree_prev.item(sel[0],'values')[0]
        path = os.path.join(PDF_DIR, f'{no}.pdf')
        if os.path.exists(path):
            os.startfile(path)
        else:
            messagebox.showerror('Error','PDF no encontrado.')

    def anular_pedido():
        sel = tree_prev.selection()
        if not sel:
            messagebox.showwarning('Validación', 'Selecciona un pedido para anular.')
            return
        
        no = tree_prev.item(sel[0], 'values')[0]
        
        # Confirmar acción
        confirmar = messagebox.askyesno(
            'Confirmar Anulación',
            f'¿Estás seguro de anular el pedido No. {no}?\n\n'
            'Esta acción:\n'
            '- Restará los productos del inventario\n'
            '- Marcará el pedido como cancelado'
        )
        
        if not confirmar:
            return
        
        conn = connect_db()
        cur = conn.cursor()
        
        try:
            # Verificar que el pedido existe y está activo
            pedido = cur.execute(
                'SELECT id_pedido, total, estado FROM pedidos WHERE pedido_no=?',
                (no,)
            ).fetchone()
            
            if not pedido:
                raise Exception('Pedido no encontrado')
            
            if pedido['estado'] == 'cancelado':
                raise Exception('Este pedido ya está cancelado')
            
            pid = pedido['id_pedido']
            
            # Obtener detalle del pedido
            detalles = cur.execute(
                '''SELECT id_producto, cantidad_cajas, cantidad_unidades 
                FROM detalle_pedidos WHERE id_pedido=?''',
                (pid,)
            ).fetchall()
            
            # Restar productos del inventario (reversar el agregado)
            for detalle in detalles:
                prod_id = detalle['id_producto']
                cjs = detalle['cantidad_cajas']
                uds = detalle['cantidad_unidades']
                
                # Obtener info del producto
                prod = cur.execute(
                    'SELECT unidades_por_caja, stock_unidades FROM productos WHERE id_producto=?',
                    (prod_id,)
                ).fetchone()
                
                upc = prod['unidades_por_caja']
                stock_actual = prod['stock_unidades']
                
                # Restar unidades (reversar suma del pedido)
                nuevas_unidades = stock_actual - (cjs * upc) - uds
                nuevas_cajas = nuevas_unidades // upc if upc else 0
                
                # Validar que no quede negativo
                if nuevas_unidades < 0:
                    raise Exception(f'No se puede anular: el stock quedaría negativo')
                
                cur.execute(
                    'UPDATE productos SET stock_unidades=?, stock_cajas=? WHERE id_producto=?',
                    (nuevas_unidades, nuevas_cajas, prod_id)
                )
            
            # Marcar pedido como cancelado
            cur.execute(
                "UPDATE pedidos SET estado='cancelado' WHERE id_pedido=?",
                (pid,)
            )
            
            conn.commit()
            messagebox.showinfo('Éxito', f'Pedido {no} anulado correctamente.\n\n'
                                        f'- Productos restados del inventario\n'
                                        f'- Pedido marcado como cancelado')
            listar_pedidos()
            
        except Exception as e:
            conn.rollback()
            messagebox.showerror('Error', f'No se pudo anular el pedido:\n{str(e)}')
        finally:
            conn.close()


    # --- Construcción de la UI ---
    # Historial
    frm_prev = ttk.LabelFrame(win, text='Pedidos Registrados', padding=10)
    frm_prev.pack(fill='x', pady=5)
    ttk.Label(frm_prev, text='Buscar No:', font=lbl_font).grid(row=0, column=0)
    ttk.Entry(frm_prev, textvariable=var_buscar,font=ent_font,width=15).grid(row=0, column=1)
    ttk.Button(frm_prev, text='Buscar', command=listar_pedidos).grid(row=0, column=2, padx=5)
    ttk.Button(frm_prev, text='Ver PDF', command=ver_pedido).grid(row=0, column=3)
    ttk.Button(frm_prev, text='Anular Pedido', command=anular_pedido).grid(row=0, column=4, padx=5)
    tree_prev = ttk.Treeview(
        frm_prev, columns=('No','Fecha','Total'), show='headings', height=9
    )
    for c in ('No','Fecha','Total'):
        tree_prev.heading(c, text=c)
        tree_prev.column(c, width=220, anchor='center')
    tree_prev.grid(row=1, column=0, columnspan=4, pady=5, sticky='nsew')
    frm_prev.rowconfigure(1, weight=1)

    # Nuevo Pedido
    frm_new = ttk.LabelFrame(win, text='Nuevo Pedido', padding=10)
    frm_new.pack(fill='x', pady=5)
    ttk.Label(frm_new, text='Pedido No:', font=lbl_font).grid(row=0, column=0, sticky='e')
    ttk.Entry(frm_new, textvariable=var_no,font=ent_font,width=12).grid(row=0, column=1, padx=5)
    ttk.Label(frm_new, text='Fecha:', font=lbl_font).grid(row=0, column=2, sticky='e')
    ttk.Entry(
        frm_new, textvariable=var_fecha,font=ent_font,
        width=12, state='readonly'
    ).grid(row=0, column=3)
    ttk.Button(frm_new, text='📅', command=pick_date).grid(row=0, column=4, padx=5)
    ttk.Button(frm_new, text='Buscar Producto', command=buscar_producto)\
        .grid(row=1, column=0, columnspan=2, pady=5)

    # Campos de detalle
    fields = [
        ('Código', var_codigo, 'readonly'),
        ('Nombre', var_nombre, 'readonly'),
        ('Cajas', var_cajas, 'normal'),
        ('Unidades', var_unidades, 'normal'),
        ('Costo', var_costo, 'normal'),
    ]
    for i,(lbl,var,st) in enumerate(fields):
        r,c = 2 + i//3, (i%3)*2
        ttk.Label(frm_new, text=lbl+':', font=lbl_font)\
            .grid(row=r, column=c, sticky='e', padx=5, pady=5)
        ent = ttk.Entry(frm_new, textvariable=var,
            font=ent_font, width=15, state=st)
        ent.grid(row=r, column=c+1, padx=5, pady=5)
        if st == 'normal':
            setup_integer_entry(ent)

    # Botones Agregar/Editar/Borrar
    ttk.Button(frm_new, text='Agregar Línea',
        command=agregar_item).grid(row=4, column=5, padx=10)
    ttk.Button(frm_new, text='Editar Línea',
        command=editar_linea).grid(row=4, column=6, padx=5)
    ttk.Button(frm_new, text='Borrar Línea',
        command=borrar_linea).grid(row=4, column=7, padx=5)

    # Tabla de ítems
    tree_items = ttk.Treeview(
        win, columns=('Nombre','Cajas','Unidades','Costo'),
        show='headings', height=7
    )
    for c in ('Nombre','Cajas','Unidades','Costo'):
        tree_items.heading(c, text=c)
        tree_items.column(c, width=120, anchor='center')
    tree_items.pack(fill='x', pady=5)

    # Total y Finalizar
    frm_tot = ttk.Frame(win); frm_tot.pack(fill='x', pady=5)
    ttk.Label(frm_tot, text='Total del Pedido:', font=lbl_font).pack(side='left', padx=5)
    ttk.Entry(frm_tot, textvariable=var_total,font=ent_font,
        width=15, state='readonly').pack(side='left')
    ttk.Button(win, text='Finalizar Pedido', command=finalizar_pedido).pack(pady=10)

    # Carga inicial
    listar_pedidos()
    return win
