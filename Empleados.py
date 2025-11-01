import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime
from fpdf import FPDF
from utils import format_number

DB_PATH = 'inventario.db'
PDF_DIR_EMPLEADOS = 'Comprobantes_Pagos_Empleados'
os.makedirs(PDF_DIR_EMPLEADOS, exist_ok=True)

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def parse_int(s):
    try:
        return int(str(s).replace('.', ''))
    except Exception:
        return 0

def generar_pdf_pago_empleado(id_pago, nombre_empleado, identificacion, monto, fecha):
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.add_page()
    
    pdf.set_font('Arial', 'B', 18)
    pdf.cell(0, 10, 'COMPROBANTE DE PAGO A EMPLEADO', ln=1, align='C')
    pdf.ln(5)
    
    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 6, f'Comprobante No: {str(id_pago).zfill(6)}', ln=1)
    pdf.cell(0, 6, f'Fecha de pago: {fecha}', ln=1)
    pdf.ln(5)
    
    pdf.set_draw_color(0, 0, 0)
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)
    
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'DATOS DEL EMPLEADO', ln=1)
    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 6, f'Nombre: {nombre_empleado}', ln=1)
    pdf.cell(0, 6, f'Identificación: {identificacion}', ln=1)
    pdf.ln(5)
    
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(5)
    
    pdf.set_font('Arial', 'B', 12)
    pdf.cell(0, 8, 'DETALLES DEL PAGO', ln=1)
    pdf.set_font('Arial', '', 11)
    pdf.cell(0, 6, f'Monto pagado: ${format_number(monto)}', ln=1)
    pdf.cell(0, 6, f'Concepto: Pago de nómina', ln=1)
    pdf.ln(10)
    
    pdf.line(10, pdf.get_y(), 200, pdf.get_y())
    pdf.ln(10)
    
    pdf.set_font('Arial', 'I', 10)
    pdf.cell(95, 6, 'Firma del empleado:', 0, 0, 'C')
    pdf.cell(95, 6, 'Firma del empleador:', 0, 1, 'C')
    pdf.cell(95, 10, '_______________________________', 0, 0, 'C')
    pdf.cell(95, 10, '_______________________________', 0, 1, 'C')
    pdf.ln(10)
    
    pdf.set_font('Arial', '', 9)
    pdf.cell(0, 5, 'Este comprobante certifica el pago realizado al empleado.', ln=1, align='C')
    
    filename = f'pago_empleado_{str(id_pago).zfill(6)}.pdf'
    path = os.path.join(PDF_DIR_EMPLEADOS, filename)
    pdf.output(path)
    return path

def show_empleados():
    win = tk.Toplevel()
    win.title("Gestión de Empleados - SHIOZEN TECHNOLOGY")
    win.geometry("1915x1075")
    lbl_font = ('Segoe UI', 12)
    ent_font = ('Segoe UI', 12)
    
    var_id = tk.StringVar()
    var_nombre = tk.StringVar()
    var_ident = tk.StringVar()
    var_telefono = tk.StringVar()
    var_fecha_ingreso = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    var_pago_monto = tk.StringVar()
    var_pago_fecha = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    var_buscar = tk.StringVar()
    
    calendario_window = {'win': None}
    
    def open_calendario(var_fecha):
        if calendario_window['win'] and tk.Toplevel.winfo_exists(calendario_window['win']):
            calendario_window['win'].lift()
            return
        
        def set_fecha():
            var_fecha.set(cal.selection_get())
            top.destroy()
            calendario_window['win'] = None
        
        top = tk.Toplevel(win)
        top.title("Seleccionar fecha")
        top.grab_set()
        cal = Calendar(top, selectmode='day', date_pattern='yyyy-mm-dd')
        cal.pack(padx=10, pady=5)
        ttk.Button(top, text="OK", command=set_fecha).pack(pady=3)
        calendario_window['win'] = top
    
    frm_sup = ttk.LabelFrame(win, text="Registro de Empleado")
    frm_sup.pack(fill='x', padx=10, pady=(8, 14), ipady=3)
    
    ttk.Label(frm_sup, text="ID:", font=lbl_font).grid(row=0, column=0, sticky='w', padx=(2,3))
    ttk.Entry(frm_sup, textvariable=var_id, font=ent_font, width=7, state='readonly').grid(row=0, column=1, sticky='w')
    
    ttk.Label(frm_sup, text="Nombre:", font=lbl_font).grid(row=0, column=2, sticky='w', padx=(16,2))
    ttk.Entry(frm_sup, textvariable=var_nombre, font=ent_font, width=17).grid(row=0, column=3)
    
    ttk.Label(frm_sup, text="Identificación:", font=lbl_font).grid(row=0, column=4, sticky='w', padx=(16,2))
    ttk.Entry(frm_sup, textvariable=var_ident, font=ent_font, width=15).grid(row=0, column=5)
    
    ttk.Label(frm_sup, text="Teléfono:", font=lbl_font).grid(row=0, column=6, sticky='w', padx=(16,2))
    ttk.Entry(frm_sup, textvariable=var_telefono, font=ent_font, width=13).grid(row=0, column=7)
    
    ttk.Label(frm_sup, text="Fecha ingreso:", font=lbl_font).grid(row=0, column=8, sticky='w', padx=(16,2))
    ttk.Entry(frm_sup, textvariable=var_fecha_ingreso, font=ent_font, width=11, state='readonly').grid(row=0, column=9)
    ttk.Button(frm_sup, text="📅", width=2, command=lambda: open_calendario(var_fecha_ingreso)).grid(row=0, column=10, padx=(5,0))
    
    frame_main = ttk.Frame(win)
    frame_main.pack(fill='both', expand=True, padx=10, pady=8)
    
    frame_emp = ttk.Frame(frame_main, width=450)
    frame_emp.pack(side='left', fill='both', expand=False, padx=(0,16))
    
    frame_pago_hist = ttk.Frame(frame_main)
    frame_pago_hist.pack(side='right', fill='both', expand=True)
    
    cols_emple = ('ID', 'Nombre', 'Identificación', 'Teléfono', 'Fecha Ingreso')
    tree_empleados = ttk.Treeview(frame_emp, columns=cols_emple, show='headings', height=11)
    for c in cols_emple:
        tree_empleados.heading(c, text=c)
        tree_empleados.column(c, width=110 if c != 'Nombre' else 190, anchor='center')
    tree_empleados.pack(fill='x', padx=2, pady=(0,6))
    
    frm_crud = ttk.Frame(frame_emp)
    frm_crud.pack(fill='x', pady=(3,23))
    ttk.Button(frm_crud, text="Agregar Empleado", command=lambda: agregar_empleado()).pack(side='left', padx=7)
    ttk.Button(frm_crud, text="Editar Empleado", command=lambda: editar_empleado()).pack(side='left', padx=7)
    ttk.Button(frm_crud, text="Borrar Empleado", command=lambda: borrar_empleado()).pack(side='left', padx=7)
    ttk.Button(frm_crud, text="Limpiar Campos", command=lambda: limpiar_campos()).pack(side='left', padx=7)
    
    ttk.Label(frame_emp, text="").pack(pady=6)
    
    frm_pago = ttk.LabelFrame(frame_pago_hist, text="Pago a Empleados", padding=10)
    frm_pago.pack(fill='x', pady=(0,14))
    
    frm_hist = ttk.LabelFrame(frame_pago_hist, text="Historial de pagos", padding=10)
    frm_hist.pack(fill='both', expand=True, pady=(0,0))
    
    ttk.Label(frm_pago, text="Monto a pagar:", font=lbl_font).grid(row=0, column=0, sticky='w', padx=7, pady=6)
    ttk.Entry(frm_pago, textvariable=var_pago_monto, font=ent_font, width=16, justify='center').grid(row=0, column=1, padx=3)
    
    ttk.Label(frm_pago, text="Fecha de pago:", font=lbl_font).grid(row=1, column=0, sticky='w', padx=7)
    ttk.Entry(frm_pago, textvariable=var_pago_fecha, font=ent_font, width=13, state='readonly', justify='center').grid(row=1, column=1, padx=3)
    ttk.Button(frm_pago, text="📅", width=2, command=lambda: open_calendario(var_pago_fecha)).grid(row=1, column=2, padx=(7,0))
    
    ttk.Button(frm_pago, text="Registrar Pago", command=lambda: agregar_pago()).grid(row=2, column=0, columnspan=3, pady=12, padx=3)
    
    frm_buscador = ttk.Frame(frm_hist)
    frm_buscador.pack(fill='x', pady=(0,4))
    ttk.Label(frm_buscador, text="Buscar:", font=lbl_font).pack(side='left', padx=9)
    ent_buscar = ttk.Entry(frm_buscador, textvariable=var_buscar, font=ent_font, width=24)
    ent_buscar.pack(side='left', padx=6)
    ttk.Button(frm_buscador, text="Buscar", command=lambda: listar_pagos(var_id.get(), var_buscar.get().strip())).pack(side='left', padx=4)
    
    def on_enterkey(event): 
        listar_pagos(var_id.get(), var_buscar.get().strip())
    ent_buscar.bind('<Return>', on_enterkey)
    
    ttk.Button(frm_buscador, text='Ver Comprobante PDF', command=lambda: ver_pdf_pago_empleado()).pack(side='left', padx=4)
    
    cols_pagos = ('ID', 'Nombre', 'Identificación', 'Fecha', 'Monto')
    tree_pagos = ttk.Treeview(frm_hist, columns=cols_pagos, show='headings', height=11)
    for i, c in enumerate(cols_pagos):
        ancho = 88 if c == 'ID' else 130
        if c == 'Monto': ancho = 110
        if c == 'Nombre': ancho = 170
        tree_pagos.heading(c, text=c)
        tree_pagos.column(c, width=ancho, anchor='center')
    tree_pagos.pack(fill='both', expand=True, pady=(10,2))
    
    def limpiar_campos():
        var_id.set("")
        var_nombre.set("")
        var_ident.set("")
        var_telefono.set("")
        var_fecha_ingreso.set(datetime.now().strftime('%Y-%m-%d'))
        var_pago_monto.set("")
        var_pago_fecha.set(datetime.now().strftime('%Y-%m-%d'))
        tree_empleados.selection_remove(tree_empleados.selection())
        listar_pagos(None, "")
    
    def listar_empleados():
        for row in tree_empleados.get_children():
            tree_empleados.delete(row)
        conn = connect_db()
        empleados = conn.execute("SELECT * FROM empleados").fetchall()
        conn.close()
        for e in empleados:
            tree_empleados.insert("", tk.END, values=(e['id_empleado'], e['nombre'], e['identificacion'], e['telefono'], e['fecha_ingreso']))
    
    def listar_pagos(id_empleado=None, filtro=""):
        tree_pagos.delete(*tree_pagos.get_children())
        conn = connect_db()
        if id_empleado:
            query = "SELECT p.id_pago, e.nombre, e.identificacion, p.fecha, p.monto FROM pagos_empleados p JOIN empleados e ON e.id_empleado = p.id_empleado WHERE p.id_empleado = ?"
            params = [id_empleado]
            if filtro:
                query += " AND (e.nombre LIKE ? OR e.identificacion LIKE ?)"
                s = f"%{filtro}%"
                params.extend([s, s])
        else:
            query = "SELECT p.id_pago, e.nombre, e.identificacion, p.fecha, p.monto FROM pagos_empleados p JOIN empleados e ON e.id_empleado = p.id_empleado"
            params = []
            if filtro:
                query += " WHERE e.nombre LIKE ? OR e.identificacion LIKE ?"
                s = f"%{filtro}%"
                params.extend([s, s])
        query += " ORDER BY p.fecha DESC"
        pagos = conn.execute(query, tuple(params)).fetchall()
        conn.close()
        for p in pagos:
            tree_pagos.insert('', tk.END, values=(p['id_pago'], p['nombre'], p['identificacion'], p['fecha'], format_number(p['monto'])))
    
    def on_select_empleado(event):
        sel = tree_empleados.selection()
        if sel:
            item = tree_empleados.item(sel[0])
            vals = item['values']
            var_id.set(vals[0])
            var_nombre.set(vals[1])
            var_ident.set(vals[2])
            var_telefono.set(vals[3])
            var_fecha_ingreso.set(vals[4])
            listar_pagos(vals[0], var_buscar.get().strip())
    
    def agregar_empleado():
        nombre = var_nombre.get().strip()
        ident = var_ident.get().strip()
        telefono = var_telefono.get().strip()
        fecha_ingreso = var_fecha_ingreso.get().strip()
        
        if not nombre or not ident:
            messagebox.showwarning("Validación", "Nombre e Identificación son obligatorios.")
            return
        
        try:
            conn = connect_db()
            conn.execute("INSERT INTO empleados(nombre, identificacion, telefono, fecha_ingreso) VALUES(?,?,?,?)",
                         (nombre, ident, telefono, fecha_ingreso))
            conn.commit()
            messagebox.showinfo("Éxito", "Empleado agregado correctamente.")
            limpiar_campos()
            listar_empleados()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "La identificación ya existe.")
        finally:
            conn.close()
    
    def editar_empleado():
        id_emp = var_id.get()
        if not id_emp:
            messagebox.showwarning("Validación", "Selecciona un empleado para editar.")
            return
        
        nombre = var_nombre.get().strip()
        ident = var_ident.get().strip()
        telefono = var_telefono.get().strip()
        fecha_ingreso = var_fecha_ingreso.get().strip()
        
        if not nombre or not ident:
            messagebox.showwarning("Validación", "Nombre e Identificación son obligatorios.")
            return
        
        try:
            conn = connect_db()
            conn.execute("UPDATE empleados SET nombre=?, identificacion=?, telefono=?, fecha_ingreso=? WHERE id_empleado=?",
                         (nombre, ident, telefono, fecha_ingreso, id_emp))
            conn.commit()
            messagebox.showinfo("Éxito", "Empleado actualizado correctamente.")
            limpiar_campos()
            listar_empleados()
            listar_pagos(id_emp, var_buscar.get().strip())
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "La identificación ya existe.")
        finally:
            conn.close()
    
    def borrar_empleado():
        id_emp = var_id.get()
        if not id_emp:
            messagebox.showwarning("Validación", "Selecciona un empleado para borrar.")
            return
        
        if not messagebox.askyesno("Confirmación", "¿Estás seguro de eliminar el empleado?"):
            return
        
        try:
            conn = connect_db()
            conn.execute("DELETE FROM empleados WHERE id_empleado=?", (id_emp,))
            conn.commit()
            messagebox.showinfo("Éxito", "Empleado eliminado correctamente.")
            limpiar_campos()
            listar_empleados()
            listar_pagos()
        except sqlite3.IntegrityError as e:
            messagebox.showerror("Error", f"No se puede eliminar el empleado: {e}")
        finally:
            conn.close()
    
    def agregar_pago():
        id_emp = var_id.get()
        if not id_emp:
            messagebox.showwarning("Validación", "Selecciona un empleado para pagar.")
            return
        
        monto = parse_int(var_pago_monto.get())
        if monto <= 0:
            messagebox.showwarning("Validación", "Monto debe ser mayor que cero.")
            return
        
        fecha = var_pago_fecha.get()
        
        try:
            conn = connect_db()
            cur = conn.cursor()
            
            empleado = cur.execute(
                'SELECT nombre, identificacion FROM empleados WHERE id_empleado=?',
                (id_emp,)
            ).fetchone()
            
            cur.execute(
                "INSERT INTO pagos_empleados(id_empleado, fecha, monto) VALUES(?,?,?)",
                (id_emp, fecha, monto)
            )
            id_pago = cur.lastrowid
            
            pdf_path = generar_pdf_pago_empleado(
                id_pago,
                empleado['nombre'],
                empleado['identificacion'],
                monto,
                fecha
            )
            
            cur.execute(
                'UPDATE pagos_empleados SET pdf_path=? WHERE id_pago=?',
                (pdf_path, id_pago)
            )
            
            conn.commit()
            
            try:
                os.startfile(pdf_path)
            except:
                pass
            
            messagebox.showinfo("Éxito", f"Pago registrado\nComprobante guardado en:\n{pdf_path}")
            var_pago_monto.set("")
            listar_pagos(id_emp, var_buscar.get().strip())
        finally:
            conn.close()
    
    def ver_pdf_pago_empleado():
        sel = tree_pagos.selection()
        if not sel:
            messagebox.showwarning('Validación', 'Selecciona un pago para ver el comprobante.')
            return
        
        values = tree_pagos.item(sel[0], 'values')
        if not values or len(values) < 2:
            messagebox.showwarning('Error', 'No se pudo obtener datos del pago.')
            return
        
        id_pago = values[0]
        
        conn = connect_db()
        try:
            pago = conn.execute(
                'SELECT pdf_path FROM pagos_empleados WHERE id_pago=? LIMIT 1',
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
    
    tree_empleados.bind('<<TreeviewSelect>>', on_select_empleado)
    limpiar_campos()
    listar_empleados()
    
    return win
