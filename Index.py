import sqlite3
import tkinter as tk
from tkinter import messagebox, ttk
import Ajustes
import sys
import os
from tkinter.font import Font
from tkcalendar import Calendar
from datetime import datetime
from utils import format_number

# Importar módulos del sistema
import Clientes
import Inventario
import Pedidos
import Ventas
import Pago_Clientes
import Empleados
import Reportes
import Ajustes

DB_PATH = 'inventario.db'
SCHEMA_PATH = 'schema.sql'

def init_db(db_path=DB_PATH, schema_path=SCHEMA_PATH):
    """Inicializa la base de datos desde schema.sql"""
    conn = sqlite3.connect(db_path)
    conn.execute('PRAGMA foreign_keys = ON;')
    with open(schema_path, 'r', encoding='utf-8') as f:
        conn.executescript(f.read())
    conn.commit()
    conn.close()

def connect_db(db_path=DB_PATH):
    """Conecta a la base de datos"""
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

def main():
    # ============================================================
    # VERIFICACIÓN Y CREACIÓN AUTOMÁTICA DE BASE DE DATOS
    # ============================================================
    if not os.path.exists(DB_PATH):
        try:
            print(f"⚠️  Base de datos no encontrada. Creando {DB_PATH}...")
            init_db()
            print("✅ Base de datos creada exitosamente!")
        except FileNotFoundError:
            messagebox.showerror(
                'Error Crítico',
                f'No se encontró el archivo {SCHEMA_PATH}.\n\n'
                f'Asegúrate de que schema.sql esté en la misma carpeta que Index.py'
            )
            sys.exit(1)
        except Exception as e:
            messagebox.showerror(
                'Error Crítico',
                f'No se pudo crear la base de datos:\n\n{str(e)}\n\n'
                f'Contacta al desarrollador si el problema persiste.'
            )
            sys.exit(1)
    
    # ============================================================
    # INICIO DE LA APLICACIÓN
    # ============================================================
    root = tk.Tk()
    root.title('SOFTWARE DE INVENTARIADO Y VENTAS - SHIOZEN TECHNOLOGY')
    root.geometry('1915x1075')
    style = ttk.Style(root)
    style.theme_use('clam')
    style.configure('TButton', font=('Segoe UI', 12), padding=6)
    style.configure('TLabel', font=('Segoe UI', 10))
    style.configure('Treeview', rowheight=24, font=('Segoe UI', 9))
    style.map('TButton',
        foreground=[('active', 'white')],
        background=[('active', '#4CAF50')]
    )
    
    Ajustes.aplicar_tema(root, style)
    
    # --------- SECCIÓN DE REPORTES (CAJA + INVENTARIO) ---------
    caja_outer = tk.Frame(root, bg="#ECECEC", bd=2, relief="ridge")
    caja_outer.pack(pady=(38,22), fill='x', padx=20)
    caja_frame = tk.Frame(caja_outer, bg="#ECECEC")
    caja_frame.pack(padx=30, pady=26)
    
    lb_font = ("Segoe UI", 12, "bold")
    normal_font = ("Segoe UI", 11)
    METODOS_PAGO = ["Efectivo", "Nequi", "Transferencia"]
    
    # Variables
    var_fecha_ini = tk.StringVar(value=datetime.now().strftime('%Y-%m-01'))
    var_fecha_fin = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    
    # Variables del reporte de caja
    caja_vars = {
        "invertido": tk.StringVar(value="$0"),
        "vendido": tk.StringVar(value="$0"),
        "nequi": tk.StringVar(value="$0"),
        "transferencia": tk.StringVar(value="$0"),
        "efectivo": tk.StringVar(value="$0"),
        "deuda": tk.StringVar(value="$0"),
        "ganancia": tk.StringVar(value="$0")
    }
    
    # Variables del reporte de inventario
    inv_vars = {
        "cajas": tk.StringVar(value="0"),
        "unidades": tk.StringVar(value="0"),
        "valor_total": tk.StringVar(value="$0"),
        "productos_total": tk.StringVar(value="0")
    }
    
    # Calendario popup
    def calendario(var):
        top = tk.Toplevel(root)
        top.title("Seleccionar fecha")
        cal = Calendar(top, selectmode='day', date_pattern="yyyy-MM-dd")
        cal.pack(padx=10, pady=10)
        ttk.Button(top, text="OK", command=lambda: set_fecha(var, cal, top)).pack(pady=8)
    
    def set_fecha(var, cal, top):
        var.set(str(cal.selection_get()))
        top.destroy()
    
    # FILTRO DE FECHAS
    filtro_frame = tk.Frame(caja_frame, bg="#ECECEC")
    filtro_frame.pack()
    
    tk.Label(filtro_frame, text="Desde:", font=lb_font, bg="#ECECEC").pack(side="left", padx=5)
    tk.Entry(filtro_frame, textvariable=var_fecha_ini, width=13, font=normal_font).pack(side="left", padx=3)
    tk.Button(filtro_frame, text="📅", font=lb_font, width=3, command=lambda: calendario(var_fecha_ini)).pack(side="left", padx=5)
    
    tk.Label(filtro_frame, text="Hasta:", font=lb_font, bg="#ECECEC").pack(side="left", padx=5)
    tk.Entry(filtro_frame, textvariable=var_fecha_fin, width=13, font=normal_font).pack(side="left", padx=3)
    tk.Button(filtro_frame, text="📅", font=lb_font, width=3, command=lambda: calendario(var_fecha_fin)).pack(side="left", padx=5)
    
    tk.Button(filtro_frame, text="Generar Reportes", font=lb_font, bg="#dee7ef",
              relief="groove", command=lambda: generar_reporte()).pack(side="left", padx=26)
    
    # FRAME PARA LOS DOS REPORTES (LADO A LADO)
    reportes_container = tk.Frame(caja_frame, bg="#ECECEC")
    reportes_container.pack(pady=20, fill='x')
    
    # REPORTE DE CAJA (IZQUIERDA)
    reporte_caja = tk.Frame(reportes_container, bg="#EFEFF3", bd=2, relief="groove")
    reporte_caja.pack(side='left', padx=(0,10), ipadx=14, ipady=5, fill='both', expand=True)
    
    tk.Label(reporte_caja, text="📊 Reporte de Caja", font=("Segoe UI", 12, "bold"), 
             bg="#EFEFF3", anchor="w").grid(row=0, column=0, columnspan=2, sticky="w", padx=7, pady=(7,2))
    
    caja_labels = [
        ("💰 Dinero invertido en pedidos:", "invertido"),
        ("💵 Total vendido:", "vendido"),
        ("📱 Pagos Nequi:", "nequi"),
        ("🏦 Pagos Transferencia:", "transferencia"),
        ("💵 Pagos Efectivo:", "efectivo"),
        ("⚠️ Deuda total actual:", "deuda"),
        ("✅ Ganancia bruta:", "ganancia")
    ]
    
    for i, (titulo, var) in enumerate(caja_labels, 1):
        tk.Label(reporte_caja, text=titulo, font=normal_font, bg="#EFEFF3").grid(
            row=i, column=0, sticky="w", padx=12, pady=3)
        tk.Label(reporte_caja, textvariable=caja_vars[var], font=lb_font, 
                 bg="#EFEFF3", foreground='#2E7D32').grid(row=i, column=1, sticky="e", padx=18, pady=3)
    
    # REPORTE DE INVENTARIO (DERECHA)
    reporte_inv = tk.Frame(reportes_container, bg="#EFEFF3", bd=2, relief="groove")
    reporte_inv.pack(side='right', padx=(10,0), ipadx=14, ipady=5, fill='both', expand=True)
    
    tk.Label(reporte_inv, text="📦 Reporte de Inventario", font=("Segoe UI", 12, "bold"), 
             bg="#EFEFF3", anchor="w").grid(row=0, column=0, columnspan=2, sticky="w", padx=7, pady=(7,2))
    
    inv_labels = [
        ("📦 Total cajas en inventario:", "cajas"),
        ("📊 Total unidades en inventario:", "unidades"),
        ("💰 Valor total del inventario:", "valor_total"),
        ("🏷️ Cantidad de productos:", "productos_total")
    ]
    
    for i, (titulo, var) in enumerate(inv_labels, 1):
        tk.Label(reporte_inv, text=titulo, font=normal_font, bg="#EFEFF3").grid(
            row=i, column=0, sticky="w", padx=12, pady=3)
        tk.Label(reporte_inv, textvariable=inv_vars[var], font=lb_font, 
                 bg="#EFEFF3", foreground='#1565C0').grid(row=i, column=1, sticky="e", padx=18, pady=3)
    
    # FUNCIÓN GENERAR REPORTE
    def generar_reporte():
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
                    SUM( stock_unidades * precio_unidad) as valor
                FROM productos
            """).fetchone()
            
            inv_vars["productos_total"].set(f"{inv_row['productos'] or 0}")
            inv_vars["cajas"].set(f"{inv_row['cajas'] or 0:,}")
            inv_vars["unidades"].set(f"{inv_row['unidades'] or 0:,}")
            inv_vars["valor_total"].set(f"${format_number(inv_row['valor'] or 0)}")
            
            conn.close()
            messagebox.showinfo("Éxito", "Reportes generados correctamente")
            
        except Exception as e:
            for v in caja_vars.values():
                v.set("Error")
            for v in inv_vars.values():
                v.set("Error")
            messagebox.showerror("Error reporte", str(e))
    
    # ----------- PANEL DE BOTONES -----------
    menu_outer = tk.Frame(root, bg="#ECECEC", bd=2, relief="ridge")
    menu_outer.pack(pady=(5,20))
    menu_frame = tk.Frame(menu_outer, bg="#ECECEC")
    menu_frame.pack(padx=45, pady=38)
    
    big_font = Font(family="Segoe UI", size=14, weight="bold")
    subsample_ico = 4
    
    icon_clientes = tk.PhotoImage(file="img/clientes.png").subsample(subsample_ico, subsample_ico)
    icon_inventario = tk.PhotoImage(file="img/inventario.png").subsample(subsample_ico, subsample_ico)
    icon_pedidos = tk.PhotoImage(file="img/pedidos.png").subsample(subsample_ico, subsample_ico)
    icon_ventas = tk.PhotoImage(file="img/ventas.png").subsample(subsample_ico, subsample_ico)
    icon_pago = tk.PhotoImage(file="img/pago_clientes.png").subsample(subsample_ico, subsample_ico)
    icon_empleados = tk.PhotoImage(file="img/empleados.png").subsample(subsample_ico, subsample_ico)
    icon_reportes = tk.PhotoImage(file="img/reportes.png").subsample(subsample_ico, subsample_ico)
    icon_ajustes = tk.PhotoImage(file="img/ajustes.png").subsample(subsample_ico, subsample_ico)
    
    # Funciones abrir ventanas
    def open_clientes():
        root.withdraw()
        win = Clientes.show_clientes()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_inventario():
        root.withdraw()
        win = Inventario.show_inventario()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_pedidos():
        root.withdraw()
        win = Pedidos.show_pedidos()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_ventas():
        root.withdraw()
        win = Ventas.show_ventas()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_pago_clientes():
        root.withdraw()
        win = Pago_Clientes.show_pago_clientes()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_empleados():
        root.withdraw()
        win = Empleados.show_empleados()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_reportes():
        root.withdraw()
        win = Reportes.show_reportes()
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    def open_ajustes():
        root.withdraw()
        win = Ajustes.show_ajustes(root, style)
        win.protocol('WM_DELETE_WINDOW', lambda: (win.destroy(), root.deiconify()))
    
    # GRID DE BOTONES
    menu_frame.grid_columnconfigure((0,1,2,3), minsize=280, weight=1)
    
    btn_clientes = tk.Button(menu_frame, text="Clientes", image=icon_clientes, compound="top", 
                             font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                             cursor="hand2", command=open_clientes)
    btn_inventario = tk.Button(menu_frame, text="Inventario", image=icon_inventario, compound="top", 
                               font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                               cursor="hand2", command=open_inventario)
    btn_pedidos = tk.Button(menu_frame, text="Pedidos", image=icon_pedidos, compound="top", 
                            font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                            cursor="hand2", command=open_pedidos)
    btn_pago = tk.Button(menu_frame, text="Pago Clientes", image=icon_pago, compound="top", 
                         font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                         cursor="hand2", command=open_pago_clientes)
    btn_ventas = tk.Button(menu_frame, text="Ventas", image=icon_ventas, compound="top", 
                           font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                           cursor="hand2", command=open_ventas)
    btn_reportes = tk.Button(menu_frame, text="Reportes", image=icon_reportes, compound="top", 
                             font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                             cursor="hand2", command=open_reportes)
    btn_empleados = tk.Button(menu_frame, text="Empleados", image=icon_empleados, compound="top", 
                              font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                              cursor="hand2", command=open_empleados)
    btn_ajustes = tk.Button(menu_frame, text="Ajustes", image=icon_ajustes, compound="top", 
                            font=big_font, bg="#e6e9f0", fg="#000000", relief="raised", 
                            cursor="hand2", command=open_ajustes)
    
    # Posicionamiento
    btn_clientes.grid(row=0, column=0, padx=26, pady=18)
    btn_inventario.grid(row=0, column=1, padx=26, pady=18)
    btn_pedidos.grid(row=0, column=2, padx=26, pady=18)
    btn_reportes.grid(row=1, column=2, padx=26, pady=18)
    btn_pago.grid(row=1, column=0, padx=26, pady=18)
    btn_ventas.grid(row=0, column=3, padx=26, pady=18)
    btn_empleados.grid(row=1, column=1, padx=26, pady=18)
    btn_ajustes.grid(row=1, column=3, padx=26, pady=18)
    
    # Mantener referencias imágenes
    menu_frame.icons = [icon_clientes, icon_inventario, icon_pedidos, icon_ventas, 
                        icon_pago, icon_empleados, icon_reportes, icon_ajustes]
    
    root.mainloop()

if __name__ == '__main__':
    main()
