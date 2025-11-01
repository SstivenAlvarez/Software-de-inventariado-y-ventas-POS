import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime
from fpdf import FPDF
from utils import format_number

DB_PATH = "inventario.db"
METODOS_PAGO = ["Efectivo", "Nequi", "Transferencia"]
PDF_DIR = 'Reportes_PDF'
os.makedirs(PDF_DIR, exist_ok=True)

def connect_db():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def show_reportes():
    win = tk.Toplevel()
    win.title("Reportes Completos - SHIOZEN TECHNOLOGY")
    win.geometry("1915x1075")
    
    lb_font = ("Segoe UI", 12, "bold")
    normal_font = ("Segoe UI", 11)
    
    # Variables para fechas
    var_fecha_ini = tk.StringVar(value=datetime.now().strftime('%Y-%m-01'))
    var_fecha_fin = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    
    # Frame principal con scroll
    main_canvas = tk.Canvas(win, bg='#f0f0f0')
    scrollbar = ttk.Scrollbar(win, orient="vertical", command=main_canvas.yview)
    scrollable_frame = ttk.Frame(main_canvas)
    
    scrollable_frame.bind(
        "<Configure>",
        lambda e: main_canvas.configure(scrollregion=main_canvas.bbox("all"))
    )
    
    main_canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
    main_canvas.configure(yscrollcommand=scrollbar.set)
    
    main_canvas.pack(side="left", fill="both", expand=True, padx=10, pady=10)
    scrollbar.pack(side="right", fill="y")
    
    # FILTRO DE FECHAS
    frm_filtro = ttk.LabelFrame(scrollable_frame, text="Filtro de Fechas", padding=10)
    frm_filtro.grid(row=0, column=0, columnspan=2, sticky='ew', padx=10, pady=10)
    
    ttk.Label(frm_filtro, text="Desde:", font=lb_font).grid(row=0, column=0, padx=5)
    ttk.Entry(frm_filtro, textvariable=var_fecha_ini, width=15, font=normal_font).grid(row=0, column=1, padx=5)
    ttk.Button(frm_filtro, text="📅", width=3, command=lambda: calendario(var_fecha_ini)).grid(row=0, column=2, padx=5)
    
    ttk.Label(frm_filtro, text="Hasta:", font=lb_font).grid(row=0, column=3, padx=5)
    ttk.Entry(frm_filtro, textvariable=var_fecha_fin, width=15, font=normal_font).grid(row=0, column=4, padx=5)
    ttk.Button(frm_filtro, text="📅", width=3, command=lambda: calendario(var_fecha_fin)).grid(row=0, column=5, padx=5)
    
    ttk.Button(frm_filtro, text="Generar Reportes", command=lambda: generar_todos()).grid(row=0, column=6, padx=20)
    ttk.Button(frm_filtro, text="Exportar PDF", command=lambda: exportar_pdf()).grid(row=0, column=7, padx=5)
    
    # SECCIÓN 1: REPORTE DE CAJA
    frm_caja = ttk.LabelFrame(scrollable_frame, text="📊 Reporte de Caja", padding=10)
    frm_caja.grid(row=1, column=0, sticky='ew', padx=10, pady=5)
    
    caja_vars = {
        "invertido": tk.StringVar(value="$0"),
        "vendido": tk.StringVar(value="$0"),
        "nequi": tk.StringVar(value="$0"),
        "transferencia": tk.StringVar(value="$0"),
        "efectivo": tk.StringVar(value="$0"),
        "deuda": tk.StringVar(value="$0"),
        "ganancia": tk.StringVar(value="$0")
    }
    
    caja_labels = [
        ("💰 Dinero invertido en pedidos:", "invertido"),
        ("💵 Total vendido:", "vendido"),
        ("📱 Pagos Nequi:", "nequi"),
        ("🏦 Pagos Transferencia:", "transferencia"),
        ("💵 Pagos Efectivo:", "efectivo"),
        ("⚠️ Deuda total actual:", "deuda"),
        ("✅ Ganancia bruta:", "ganancia")
    ]
    
    for i, (label, var) in enumerate(caja_labels):
        ttk.Label(frm_caja, text=label, font=normal_font).grid(row=i, column=0, sticky='w', padx=5, pady=2)
        ttk.Label(frm_caja, textvariable=caja_vars[var], font=lb_font, foreground='#2E7D32').grid(row=i, column=1, sticky='e', padx=5, pady=2)
    
    # SECCIÓN 2: REPORTE DE INVENTARIO
    frm_inv = ttk.LabelFrame(scrollable_frame, text="📦 Reporte de Inventario", padding=10)
    frm_inv.grid(row=1, column=1, sticky='ew', padx=10, pady=5)
    
    inv_vars = {
        "cajas": tk.StringVar(value="0"),
        "unidades": tk.StringVar(value="0"),
        "valor_total": tk.StringVar(value="$0"),
        "productos_total": tk.StringVar(value="0")
    }
    
    inv_labels = [
        ("📦 Total cajas en inventario:", "cajas"),
        ("📊 Total unidades en inventario:", "unidades"),
        ("💰 Valor total del inventario:", "valor_total"),
        ("🏷️ Cantidad de productos:", "productos_total")
    ]
    
    for i, (label, var) in enumerate(inv_labels):
        ttk.Label(frm_inv, text=label, font=normal_font).grid(row=i, column=0, sticky='w', padx=5, pady=2)
        ttk.Label(frm_inv, textvariable=inv_vars[var], font=lb_font, foreground='#1565C0').grid(row=i, column=1, sticky='e', padx=5, pady=2)
    
    # SECCIÓN 3: TOP PRODUCTOS MÁS VENDIDOS
    frm_top_prod = ttk.LabelFrame(scrollable_frame, text="🏆 Top 10 Productos Más Vendidos", padding=10)
    frm_top_prod.grid(row=2, column=0, sticky='nsew', padx=10, pady=5)
    
    tree_top_prod = ttk.Treeview(frm_top_prod, columns=('Producto', 'Cajas', 'Unidades', 'Total'), show='headings', height=10)
    tree_top_prod.heading('Producto', text='Producto')
    tree_top_prod.heading('Cajas', text='Cajas')
    tree_top_prod.heading('Unidades', text='Unidades')
    tree_top_prod.heading('Total', text='Total Ventas')
    tree_top_prod.column('Producto', width=220)
    tree_top_prod.column('Cajas', width=80, anchor='center')
    tree_top_prod.column('Unidades', width=80, anchor='center')
    tree_top_prod.column('Total', width=110, anchor='center')
    tree_top_prod.pack(fill='both', expand=True)
    
    # SECCIÓN 4: TOP CLIENTES
    frm_top_cli = ttk.LabelFrame(scrollable_frame, text="👥 Top 10 Clientes por Compras", padding=10)
    frm_top_cli.grid(row=2, column=1, sticky='nsew', padx=10, pady=5)
    
    tree_top_cli = ttk.Treeview(frm_top_cli, columns=('Cliente', 'Compras', 'Total'), show='headings', height=10)
    tree_top_cli.heading('Cliente', text='Cliente')
    tree_top_cli.heading('Compras', text='# Compras')
    tree_top_cli.heading('Total', text='Total Comprado')
    tree_top_cli.column('Cliente', width=250)
    tree_top_cli.column('Compras', width=100, anchor='center')
    tree_top_cli.column('Total', width=130, anchor='center')
    tree_top_cli.pack(fill='both', expand=True)
    
    # SECCIÓN 5: CLIENTES CON MÁS DEUDA
    frm_deuda = ttk.LabelFrame(scrollable_frame, text="💳 Top 10 Clientes con Mayor Deuda", padding=10)
    frm_deuda.grid(row=3, column=0, sticky='nsew', padx=10, pady=5)
    
    tree_deuda = ttk.Treeview(frm_deuda, columns=('Cliente', 'Deuda'), show='headings', height=10)
    tree_deuda.heading('Cliente', text='Cliente')
    tree_deuda.heading('Deuda', text='Deuda Actual')
    tree_deuda.column('Cliente', width=300)
    tree_deuda.column('Deuda', width=150, anchor='center')
    tree_deuda.pack(fill='both', expand=True)
    
    # SECCIÓN 6: PAGOS A EMPLEADOS
    frm_emp = ttk.LabelFrame(scrollable_frame, text="👔 Pagos a Empleados (Periodo)", padding=10)
    frm_emp.grid(row=3, column=1, sticky='nsew', padx=10, pady=5)
    
    tree_emp = ttk.Treeview(frm_emp, columns=('Empleado', 'Pagos', 'Total'), show='headings', height=10)
    tree_emp.heading('Empleado', text='Empleado')
    tree_emp.heading('Pagos', text='# Pagos')
    tree_emp.heading('Total', text='Total Pagado')
    tree_emp.column('Empleado', width=250)
    tree_emp.column('Pagos', width=100, anchor='center')
    tree_emp.column('Total', width=130, anchor='center')
    tree_emp.pack(fill='both', expand=True)
    
    # SECCIÓN 7: PRODUCTOS CON BAJO STOCK
    frm_stock = ttk.LabelFrame(scrollable_frame, text="⚠️ Productos con Bajo Stock (< menos de 10 cajas)", padding=10)
    frm_stock.grid(row=4, column=0, columnspan=2, sticky='nsew', padx=10, pady=5)
    
    tree_stock = ttk.Treeview(frm_stock, columns=('Código', 'Producto', 'Stock_Cajas', 'Stock_Unidades', 'Total_Unidades'), show='headings', height=8)
    tree_stock.heading('Código', text='Código')
    tree_stock.heading('Producto', text='Producto')
    tree_stock.heading('Stock_Cajas', text='Cajas')
    tree_stock.heading('Stock_Unidades', text='Unidades Sueltas')
    tree_stock.heading('Total_Unidades', text='Total Unidades')
    tree_stock.column('Código', width=100, anchor='center')
    tree_stock.column('Producto', width=300)
    tree_stock.column('Stock_Cajas', width=100, anchor='center')
    tree_stock.column('Stock_Unidades', width=150, anchor='center')
    tree_stock.column('Total_Unidades', width=150, anchor='center')
    tree_stock.pack(fill='both', expand=True)
    
    # FUNCIONES
    def calendario(var):
        top = tk.Toplevel(win)
        top.title("Seleccionar fecha")
        cal = Calendar(top, selectmode='day', date_pattern="yyyy-MM-dd")
        cal.pack(padx=10, pady=10)
        ttk.Button(top, text="OK", command=lambda: set_fecha(var, cal, top)).pack(pady=5)
    
    def set_fecha(var, cal, top):
        var.set(str(cal.selection_get()))
        top.destroy()
    
    def generar_todos():
        fecha_ini = var_fecha_ini.get()
        fecha_fin = var_fecha_fin.get()
        
        if not fecha_ini or not fecha_fin:
            messagebox.showwarning("Validación", "Selecciona ambas fechas")
            return
        
        try:
            conn = connect_db()
            
            # REPORTE DE CAJA
            inv = conn.execute(
                "SELECT SUM(total) FROM pedidos WHERE fecha BETWEEN ? AND ? AND estado='activo'",
                (fecha_ini, fecha_fin)).fetchone()[0] or 0
            caja_vars["invertido"].set(f"${format_number(inv)}")
            
            ven = conn.execute(
                "SELECT SUM(total) FROM ventas WHERE fecha BETWEEN ? AND ? AND estado='activo'",
                (fecha_ini, fecha_fin)).fetchone()[0] or 0
            caja_vars["vendido"].set(f"${format_number(ven)}")
            
            ganancia = ven - inv
            caja_vars["ganancia"].set(f"${format_number(ganancia)}")
            
            pagos = conn.execute("""
                SELECT metodo, SUM(monto) as total
                FROM pagos_clientes
                WHERE fecha BETWEEN ? AND ?
                GROUP BY metodo
            """, (fecha_ini, fecha_fin)).fetchall()
            
            pagos_map = {p['metodo']: p['total'] for p in pagos}
            for metodo in METODOS_PAGO:
                caja_vars[metodo.lower()].set(f"${format_number(pagos_map.get(metodo, 0))}")
            
            deuda = conn.execute("SELECT SUM(deuda_actual) FROM clientes").fetchone()[0] or 0
            caja_vars["deuda"].set(f"${format_number(deuda)}")
            
            # REPORTE DE INVENTARIO
            inv_row = conn.execute("""
                SELECT
                    COUNT(*) as productos,
                    SUM(stock_cajas) as cajas,
                    SUM(stock_unidades) as unidades,
                    SUM(stock_unidades * precio_unidad) as valor
                FROM productos
            """).fetchone()
            
            inv_vars["productos_total"].set(f"{inv_row['productos'] or 0}")
            inv_vars["cajas"].set(f"{inv_row['cajas'] or 0:,}")
            inv_vars["unidades"].set(f"{inv_row['unidades'] or 0:,}")
            inv_vars["valor_total"].set(f"${format_number(inv_row['valor'] or 0)}")
            
            # TOP PRODUCTOS MÁS VENDIDOS
            tree_top_prod.delete(*tree_top_prod.get_children())
            top_prod = conn.execute("""
                SELECT p.nombre, 
                    SUM(dv.cantidad_cajas) as total_cajas,        
                    SUM(dv.cantidad_unidades) as total_unidades,  
                    SUM(dv.subtotal) as total
                FROM detalle_ventas dv
                JOIN ventas v ON dv.id_venta = v.id_venta
                JOIN productos p ON dv.id_producto = p.id_producto
                WHERE v.fecha BETWEEN ? AND ? AND v.estado='activo' 
                GROUP BY p.id_producto
                ORDER BY total DESC
                LIMIT 10
            """, (fecha_ini, fecha_fin)).fetchall()
            
            for prod in top_prod:
                tree_top_prod.insert('', 'end', values=(
                    prod['nombre'],
                    f"{prod['total_cajas']:,}",   
                    f"{prod['total_unidades']:,}",   
                    f"${format_number(prod['total'])}"
                ))

            
            # TOP CLIENTES
            tree_top_cli.delete(*tree_top_cli.get_children())
            top_cli = conn.execute("""
                SELECT c.nombre, 
                       COUNT(v.id_venta) as compras,
                       SUM(v.total) as total
                FROM ventas v
                JOIN clientes c ON v.id_cliente = c.id_cliente
                WHERE v.fecha BETWEEN ? AND ? AND v.estado='activo'
                GROUP BY c.id_cliente
                ORDER BY total DESC
                LIMIT 10
            """, (fecha_ini, fecha_fin)).fetchall()
            
            for cli in top_cli:
                tree_top_cli.insert('', 'end', values=(
                    cli['nombre'],
                    cli['compras'],
                    f"${format_number(cli['total'])}"
                ))
            
            # CLIENTES CON MÁS DEUDA
            tree_deuda.delete(*tree_deuda.get_children())
            top_deuda = conn.execute("""
                SELECT nombre, deuda_actual
                FROM clientes
                WHERE deuda_actual > 0
                ORDER BY deuda_actual DESC
                LIMIT 10
            """).fetchall()
            
            for cli in top_deuda:
                tree_deuda.insert('', 'end', values=(
                    cli['nombre'],
                    f"${format_number(cli['deuda_actual'])}"
                ))
            
            # PAGOS A EMPLEADOS
            tree_emp.delete(*tree_emp.get_children())
            pagos_emp = conn.execute("""
                SELECT e.nombre,
                       COUNT(pe.id_pago) as num_pagos,
                       SUM(pe.monto) as total
                FROM pagos_empleados pe
                JOIN empleados e ON pe.id_empleado = e.id_empleado
                WHERE pe.fecha BETWEEN ? AND ?
                GROUP BY e.id_empleado
                ORDER BY total DESC
            """, (fecha_ini, fecha_fin)).fetchall()
            
            for emp in pagos_emp:
                tree_emp.insert('', 'end', values=(
                    emp['nombre'],
                    emp['num_pagos'],
                    f"${format_number(emp['total'])}"
                ))
            
            # PRODUCTOS CON BAJO STOCK
            tree_stock.delete(*tree_stock.get_children())
            bajo_stock = conn.execute("""
                SELECT codigo, nombre, stock_cajas, stock_unidades,
                       (stock_cajas * unidades_por_caja) as total_unidades
                FROM productos
                WHERE (stock_unidades) < 85
                ORDER BY total_unidades ASC
            """).fetchall()
            
            for prod in bajo_stock:
                tree_stock.insert('', 'end', values=(
                    prod['codigo'],
                    prod['nombre'],
                    prod['stock_cajas'],
                    prod['stock_unidades'],
                    prod['total_unidades']
                ))
            
            conn.close()
            messagebox.showinfo("Éxito", "Reportes generados correctamente")
            
        except Exception as e:
            messagebox.showerror("Error", f"Error al generar reportes:\n{str(e)}")
    
    def exportar_pdf():
        fecha_ini = var_fecha_ini.get()
        fecha_fin = var_fecha_fin.get()
        
        pdf = FPDF()
        pdf.add_page()
        
        # Título
        pdf.set_font('Arial', 'B', 18)
        pdf.cell(0, 10, 'REPORTE COMPLETO DE GESTIÓN', ln=1, align='C')
        pdf.set_font('Arial', '', 11)
        pdf.cell(0, 8, f'Periodo: {fecha_ini} a {fecha_fin}', ln=1, align='C')
        pdf.ln(10)
        
        # Reporte de Caja
        pdf.set_font('Arial', 'B', 14)
        pdf.cell(0, 8, 'Reporte de Caja', ln=1)
        pdf.set_font('Arial', '', 11)
        pdf.cell(100, 6, 'Dinero invertido en pedidos:', 0, 0)
        pdf.cell(0, 6, caja_vars["invertido"].get(), ln=1)
        pdf.cell(100, 6, 'Total vendido:', 0, 0)
        pdf.cell(0, 6, caja_vars["vendido"].get(), ln=1)
        pdf.cell(100, 6, 'Ganancia bruta:', 0, 0)
        pdf.cell(0, 6, caja_vars["ganancia"].get(), ln=1)
        pdf.cell(100, 6, 'Pagos Nequi:', 0, 0)
        pdf.cell(0, 6, caja_vars["nequi"].get(), ln=1)
        pdf.cell(100, 6, 'Pagos Transferencia:', 0, 0)
        pdf.cell(0, 6, caja_vars["transferencia"].get(), ln=1)
        pdf.cell(100, 6, 'Pagos Efectivo:', 0, 0)
        pdf.cell(0, 6, caja_vars["efectivo"].get(), ln=1)
        pdf.cell(100, 6, 'Deuda total actual:', 0, 0)
        pdf.cell(0, 6, caja_vars["deuda"].get(), ln=1)
        pdf.ln(8)
        
        # Reporte de Inventario
        pdf.set_font('Arial', 'B', 14)
        pdf.cell(0, 8, 'Reporte de Inventario', ln=1)
        pdf.set_font('Arial', '', 11)
        pdf.cell(100, 6, 'Cantidad de productos:', 0, 0)
        pdf.cell(0, 6, inv_vars["productos_total"].get(), ln=1)
        pdf.cell(100, 6, 'Total cajas:', 0, 0)
        pdf.cell(0, 6, inv_vars["cajas"].get(), ln=1)
        pdf.cell(100, 6, 'Total unidades:', 0, 0)
        pdf.cell(0, 6, inv_vars["unidades"].get(), ln=1)
        pdf.cell(100, 6, 'Valor total inventario:', 0, 0)
        pdf.cell(0, 6, inv_vars["valor_total"].get(), ln=1)
        
        filename = f'reporte_completo_{datetime.now().strftime("%Y%m%d_%H%M%S")}.pdf'
        path = os.path.join(PDF_DIR, filename)
        pdf.output(path)
        
        try:
            os.startfile(path)
        except:
            pass
        
        messagebox.showinfo("Éxito", f"Reporte exportado a:\n{path}")
    
    # Generar reportes al abrir
    generar_todos()
    
    return win
