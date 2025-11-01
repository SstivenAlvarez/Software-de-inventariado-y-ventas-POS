import sqlite3
import tkinter as tk
import os
from fpdf import FPDF
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime
from utils import setup_integer_entry, format_number

DB_PATH = 'inventario.db'
PDF_DIR_PAGOS = 'Comprobantes_Pagos_Clientes'
os.makedirs(PDF_DIR_PAGOS, exist_ok=True)

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

def parse_int(s):
    try:
        return int(s.replace('.', ''))
    except (ValueError, AttributeError):
        return 0

def generar_pdf_pago_cliente(id_pago, nombre_cliente, identificacion, monto, fecha, metodo, saldo_restante):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.add_page()

    pdf.set_font('Arial', 'B', 18)
    pdf.cell(0, 10, 'COMPROBANTE DE PAGO', ln=1, align='C')
    pdf.ln(5)

    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 6, f'Comprobante No: {str(id_pago).zfill(6)}', ln=1)
    pdf.cell(0, 6, f'Fecha de pago: {fecha}', ln=1)
    pdf.ln(5)

    pdf.set_draw_color(0, 0, 0)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'DATOS DEL CLIENTE', ln=1)
    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 6, f'Nombre: {nombre_cliente}', ln=1)
    pdf.cell(0, 6, f'Identificación: {identificacion}', ln=1)
    pdf.ln(5)

    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)

    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'DETALLES DEL PAGO', ln=1)
    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 6, f'Monto pagado: ${format_number(monto)}', ln=1)
    pdf.cell(0, 6, f'Método de pago: {metodo}', ln=1)
    pdf.cell(0, 6, f'Saldo restante: ${format_number(saldo_restante)}', ln=1)
    pdf.ln(10)

    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(10)

    pdf.set_font('Arial', 'I', 10)
    pdf.cell(0, 6, 'Firma del cliente: _______________________________', ln=1)
    pdf.ln(10)
    pdf.set_font('Arial', '', 9)
    pdf.cell(0, 5, 'Este comprobante certifica el pago recibido.', ln=1, align='C')

    filename = f'pago_cliente_{str(id_pago).zfill(6)}.pdf'
    path = os.path.join(PDF_DIR_PAGOS, filename)
    pdf.output(path)
    return path

def show_pago_clientes():
    win = tk.Toplevel()
    win.title('Pago a Clientes - SHIOZEN TECHNOLOGY')
    win.geometry('1915x1075')
    lbl_font = ('Segoe UI', 12)
    ent_font = ('Segoe UI', 12)

    metodos_pago = ["Efectivo", "Nequi", "Transferencia"]

    var_buscar = tk.StringVar()
    var_id = tk.StringVar()
    var_nombre = tk.StringVar()
    var_ident = tk.StringVar()
    var_deuda = tk.StringVar()
    var_fecha = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    var_monto = tk.StringVar(value=format_number(0))
    var_metodo = tk.StringVar()

    def pick_date():
        top = tk.Toplevel(win)
        cal = Calendar(top, selectmode='day', date_pattern='yyyy-MM-dd')
        cal.pack(padx=10, pady=10)
        ttk.Button(top, text='OK', command=lambda: (var_fecha.set(cal.get_date()), top.destroy())).pack(pady=5)

    def limpiar_form():
        var_id.set('')
        var_nombre.set('')
        var_ident.set('')
        var_deuda.set('')
        var_fecha.set(datetime.now().strftime('%Y-%m-%d'))
        var_monto.set(format_number(0))
        var_metodo.set('')
        tree.selection_remove(tree.selection())
        combo_metodo.set(metodos_pago[0])

    def ver_pdf_pago():
        sel = tree.selection()
        if not sel:
            messagebox.showwarning('Validación', 'Selecciona un pago para ver el comprobante.')
            return

        values = tree.item(sel[0], 'values')
        if not values or not values[0]:
            messagebox.showwarning('Error', 'No se pudo obtener el ID del pago.')
            return

        id_pago = values[0]     # Columna ID (debería ser siempre la primera)
        conn = connect_db()
        try:
            pago = conn.execute(
                'SELECT pdf_path FROM pagos_clientes WHERE id_pago=? LIMIT 1',
                (id_pago,)
            ).fetchone()

            if not pago or not pago['pdf_path']:
                messagebox.showwarning('Sin PDF', 'Este pago no tiene comprobante PDF asociado.')
                return

            pdf_path = pago['pdf_path']
            if os.path.exists(pdf_path):
                os.startfile(pdf_path)
            else:
                messagebox.showerror('Error', f'Archivo no encontrado:\n{pdf_path}')
        finally:
            conn.close()


    def buscar_cliente():
        top = tk.Toplevel(win)
        top.title('Buscar Cliente')
        top.geometry('500x400')
        var_f = tk.StringVar()
        frm = ttk.Frame(top, padding=10)
        frm.pack(fill='x')
        ttk.Label(frm, text='Filtrar:', font=lbl_font).pack(side='left')
        ttk.Entry(frm, textvariable=var_f, font=ent_font, width=20).pack(side='left', padx=5)
        tree_c = ttk.Treeview(top, columns=('ID','Nombre','Ident','Deuda'), show='headings')
        for c,w in zip(('ID','Nombre','Ident','Deuda'), (50,200,100,100)):
            tree_c.heading(c, text=c)
            tree_c.column(c, width=w, anchor='center')
        tree_c.pack(fill='both', expand=True, padx=10, pady=10)

        def load_clients(filter_text=''):
            tree_c.delete(*tree_c.get_children())
            conn = connect_db()
            sql = 'SELECT id_cliente,nombre,identificacion,deuda_actual FROM clientes'
            params = ()
            if filter_text:
                sql += ' WHERE nombre LIKE ? OR identificacion LIKE ?'
                like = f'%{filter_text}%'
                params = (like, like)
            for r in conn.execute(sql, params):
                tree_c.insert('', tk.END, values=(r['id_cliente'], r['nombre'], r['identificacion'], format_number(r['deuda_actual'])))
            conn.close()

        ttk.Button(frm, text='Buscar', command=lambda: load_clients(var_f.get())).pack(side='left', padx=5)
        load_clients()

        def on_select(event):
            sel = tree_c.focus()
            if sel:
                v = tree_c.item(sel, 'values')
                var_id.set(v[0])
                var_nombre.set(v[1])
                var_ident.set(v[2])
                var_deuda.set(v[3])
                top.destroy()
        tree_c.bind('<<TreeviewSelect>>', on_select)

    def listar_pagos():
        tree.delete(*tree.get_children())
        conn = connect_db()
        sql = 'SELECT p.id_pago, c.nombre, p.fecha, p.monto, p.metodo FROM pagos_clientes p JOIN clientes c ON p.id_cliente=c.id_cliente'
        params = ()
        if var_buscar.get().strip():
            sql += ' WHERE c.nombre LIKE ? OR c.identificacion LIKE ?'
            like = f"%{var_buscar.get().strip()}%"
            params = (like, like)
        for r in conn.execute(sql, params):
            tree.insert('', tk.END, values=(r['id_pago'], r['nombre'], r['fecha'], format_number(r['monto']), r['metodo']))
        conn.close()

    def on_select(event):
        sel = tree.focus()
        if sel:
            v = tree.item(sel, 'values')
            var_id.set(v[0])
            var_nombre.set(v[1])
            var_fecha.set(v[2])
            var_monto.set(v[3])
            var_metodo.set(v[4])
            combo_metodo.set(v[4])

    def agregar_pago():
        if not var_id.get():
            messagebox.showwarning('Validación', 'Selecciona un cliente primero.')
            return

        monto = parse_int(var_monto.get())
        if monto <= 0:
            messagebox.showwarning('Validación', 'Ingresa un monto válido.')
            return

        metodo_pago = var_metodo.get()
        if metodo_pago not in metodos_pago:
            messagebox.showwarning('Validación', 'Selecciona un método de pago válido.')
            return

        conn = connect_db()
        cur = conn.cursor()

        try:
            cliente = cur.execute(
                'SELECT nombre, identificacion, deuda_actual FROM clientes WHERE id_cliente=?',
                (var_id.get(),)
            ).fetchone()

            cur.execute(
                'INSERT INTO pagos_clientes (id_cliente, fecha, monto, metodo) VALUES (?,?,?,?)',
                (var_id.get(), var_fecha.get(), monto, metodo_pago)
            )
            id_pago = cur.lastrowid

            saldo_restante = cliente['deuda_actual'] - monto
            cur.execute(
                'UPDATE clientes SET deuda_actual = deuda_actual - ? WHERE id_cliente=?',
                (monto, var_id.get())
            )

            pdf_path = generar_pdf_pago_cliente(
                id_pago,
                cliente['nombre'],
                cliente['identificacion'],
                monto,
                var_fecha.get(),
                metodo_pago,
                saldo_restante
            )

            cur.execute(
                'UPDATE pagos_clientes SET pdf_path=? WHERE id_pago=?',
                (pdf_path, id_pago)
            )

            conn.commit()

            try:
                os.startfile(pdf_path)
            except:
                pass

            messagebox.showinfo('Éxito', f'Pago registrado\nComprobante guardado en:\n{pdf_path}')
            listar_pagos()
            limpiar_form()

        except Exception as e:
            conn.rollback()
            messagebox.showerror('Error', f'No se pudo registrar el pago:\n{str(e)}')
        finally:
            conn.close()

    def eliminar_pago():
        try:
            pid = int(var_id.get())
        except ValueError:
            messagebox.showwarning('Validación', 'Selecciona un pago para eliminar.')
            return

        if messagebox.askyesno('Confirmar', '¿Deseas eliminar este pago?'):
            conn = connect_db()
            cur = conn.cursor()
            row = cur.execute('SELECT id_cliente, monto FROM pagos_clientes WHERE id_pago=?', (pid,)).fetchone()
            cur.execute('DELETE FROM pagos_clientes WHERE id_pago=?', (pid,))
            cur.execute('UPDATE clientes SET deuda_actual = deuda_actual + ? WHERE id_cliente=?', (row['monto'], row['id_cliente']))
            conn.commit()
            conn.close()
            listar_pagos()
            limpiar_form()

    frm_prev = ttk.LabelFrame(win, text='Pagos Registrados', padding=10)
    frm_prev.pack(fill='x', padx=10, pady=5)

    ttk.Label(frm_prev, text='Buscar:', font=lbl_font).grid(row=0, column=0, padx=5)
    ttk.Entry(frm_prev, textvariable=var_buscar, font=ent_font, width=20).grid(row=0, column=1)
    ttk.Button(frm_prev, text='Buscar', command=listar_pagos).grid(row=0, column=2, padx=5)

    cols = ('ID','Cliente','Fecha','Monto','Método')
    tree = ttk.Treeview(frm_prev, columns=cols, show='headings', height=10)
    for c in cols:
        tree.heading(c, text=c)
        tree.column(c, width=130, anchor='center')
    tree.grid(row=1, column=0, columnspan=3, pady=5, sticky='nsew')
    frm_prev.rowconfigure(1, weight=1)
    tree.bind('<<TreeviewSelect>>', on_select)

    ttk.Button(frm_prev, text='Ver Comprobante PDF', command=ver_pdf_pago).grid(row=2, column=0, columnspan=3, pady=5)

    frm_new = ttk.LabelFrame(win, text='Nuevo Pago', padding=10)
    frm_new.pack(fill='x', padx=10, pady=5)

    ttk.Button(frm_new, text='Buscar Cliente', command=buscar_cliente).grid(row=0, column=0, padx=5, pady=5)

    ttk.Label(frm_new, text='ID Cliente:', font=lbl_font).grid(row=1, column=0, sticky='e', padx=5, pady=3)
    ttk.Entry(frm_new, textvariable=var_id, font=ent_font, state='readonly').grid(row=1, column=1, padx=5, pady=3)

    ttk.Label(frm_new, text='Nombre:', font=lbl_font).grid(row=2, column=0, sticky='e', padx=5, pady=3)
    ttk.Entry(frm_new, textvariable=var_nombre, font=ent_font, state='readonly', width=40).grid(row=2, column=1, columnspan=2, padx=5, pady=3)

    ttk.Label(frm_new, text='Identificación:', font=lbl_font).grid(row=3, column=0, sticky='e', padx=5, pady=3)
    ttk.Entry(frm_new, textvariable=var_ident, font=ent_font, state='readonly').grid(row=3, column=1, padx=5, pady=3)

    ttk.Label(frm_new, text='Deuda Actual:', font=lbl_font).grid(row=4, column=0, sticky='e', padx=5, pady=3)
    ttk.Entry(frm_new, textvariable=var_deuda, font=ent_font, state='readonly').grid(row=4, column=1, padx=5, pady=3)

    ttk.Label(frm_new, text='Fecha:', font=lbl_font).grid(row=5, column=0, sticky='e', padx=5, pady=3)
    ttk.Entry(frm_new, textvariable=var_fecha, font=ent_font, state='readonly').grid(row=5, column=1, padx=5, pady=3)
    ttk.Button(frm_new, text='📅', command=pick_date).grid(row=5, column=2, padx=5)

    ttk.Label(frm_new, text='Monto:', font=lbl_font).grid(row=6, column=0, sticky='e', padx=5, pady=3)
    ent_monto = ttk.Entry(frm_new, textvariable=var_monto, font=ent_font)
    ent_monto.grid(row=6, column=1, padx=5, pady=3)
    setup_integer_entry(ent_monto)
    ent_monto.bind('<FocusOut>', lambda e: var_monto.set(format_number(var_monto.get())))

    ttk.Label(frm_new, text='Método de Pago:', font=lbl_font).grid(row=7, column=0, sticky='e', padx=5, pady=3)
    combo_metodo = ttk.Combobox(frm_new, textvariable=var_metodo, values=metodos_pago, state="readonly", font=ent_font)
    combo_metodo.grid(row=7, column=1, padx=5, pady=3)
    combo_metodo.set(metodos_pago[0])

    frm_btn = ttk.Frame(frm_new)
    frm_btn.grid(row=8, column=0, columnspan=3, pady=10)
    ttk.Button(frm_btn, text='Agregar', command=agregar_pago).pack(side='left', padx=5)
    ttk.Button(frm_btn, text='Eliminar', command=eliminar_pago).pack(side='left', padx=5)
    ttk.Button(frm_btn, text='Limpiar', command=limpiar_form).pack(side='left', padx=5)

    listar_pagos()
    return win
