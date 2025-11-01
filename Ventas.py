import os
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from tkcalendar import Calendar
from datetime import datetime
from fpdf import FPDF
import threading
from utils import setup_integer_entry, format_number

# Detectar impresora
try:
    import win32print
    import win32api
    printers = win32print.EnumPrinters(
        win32print.PRINTER_ENUM_LOCAL | win32print.PRINTER_ENUM_CONNECTIONS
    )
    HAS_PRINTER = len(printers) > 0
except Exception:
    HAS_PRINTER = False

DB_PATH = 'inventario.db'
PDF_DIR = 'Facturas'
os.makedirs(PDF_DIR, exist_ok=True)

def parse_int(s):
    try:
        return int(str(s).replace('.', '').replace(',', ''))
    except (ValueError, AttributeError, TypeError):
        return 0

def connect_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute('PRAGMA foreign_keys = ON;')
    return conn

def get_config():
    conn = connect_db()
    cfg = conn.execute('SELECT * FROM configuracion_factura WHERE id=1').fetchone()
    conn.close()
    return cfg

class InvoicePDF(FPDF):
    def header(self):
        cfg = get_config()
        self.set_font('Arial', 'B', 12)
        self.cell(0, 4, cfg['titulo_encabezado'], ln=1, align='C')
        self.cell(0,4,f" ", ln=1, align='C')
        self.set_font('Arial', '', 10)
        self.cell(0, 4, cfg['nombre_empresa'], ln=1, align='C')
        self.cell(0, 4, f"Direccion: {cfg['direccion']}", ln=1, align='C')
        self.cell(0, 4, f"Telefono: {cfg['telefono']}", ln=1, align='C')
        self.cell(0, 4, f"NIT: {cfg['nit']}", ln=1, align='C')
        self.cell(0,4,f" ", ln=1, align='C')
        self.ln(1)

class ConfigDialog(tk.Toplevel):
    def __init__(self, master):
        super().__init__(master)
        self.title('Configuración de Factura')
        self.resizable(False, False)
        cfg = get_config()
        labels = ['Título Encabezado', 'Nombre Empresa', 'Dirección', 'Teléfono', 'NIT']
        keys = ['titulo_encabezado', 'nombre_empresa', 'direccion', 'telefono', 'nit']
        self.vars = {}
        for i, (lbl, key) in enumerate(zip(labels, keys)):
            ttk.Label(self, text=lbl+':').grid(row=i, column=0, sticky='e', padx=5, pady=3)
            v = tk.StringVar(value=cfg[key])
            ttk.Entry(self, textvariable=v, width=30).grid(row=i, column=1, padx=5, pady=3)
            self.vars[key] = v
        ttk.Button(self, text='Guardar', command=self.save).grid(
            row=len(labels), column=0, columnspan=2, pady=10
        )

    def save(self):
        data = [self.vars[k].get() for k in self.vars]
        conn = connect_db()
        cur = conn.cursor()
        cur.execute(
            'UPDATE configuracion_factura SET '
            'titulo_encabezado=?, nombre_empresa=?, direccion=?, telefono=?, nit=? WHERE id=1',
            data
        )
        conn.commit()
        conn.close()
        self.destroy()

def show_ventas():
    win = tk.Toplevel()
    win.title('Gestión de Ventas - SHIOZEN TECHNOLOGY')
    win.geometry('1915x1075')
    win.configure(padx=10, pady=10)
    lbl_font = ('Segoe UI', 11)
    ent_font = ('Segoe UI', 11)

    # Variables
    var_buscar = tk.StringVar()
    var_venta_no = tk.StringVar()
    var_fecha = tk.StringVar(value=datetime.now().strftime('%Y-%m-%d'))
    var_cli_id = tk.StringVar()
    var_cli_nom = tk.StringVar()
    var_cli_ident = tk.StringVar()
    var_cli_tel = tk.StringVar()
    var_cli_email = tk.StringVar()
    var_deuda_ant = tk.StringVar(value=format_number(0))
    var_prod_id = tk.StringVar()
    var_codigo = tk.StringVar()
    var_nom_prod = tk.StringVar()
    var_pcaja = tk.StringVar()
    var_punidad = tk.StringVar()
    var_cajas = tk.StringVar()
    var_unidades = tk.StringVar()
    var_vcajas = tk.StringVar()
    var_vunid = tk.StringVar()
    var_subtotal = tk.StringVar()
    var_total = tk.StringVar(value=format_number(0))
    items = [] # lista de (prod_id,nombre,cjs,uds,pc,pu,sub) - 7 elementos

    def next_venta_no():
        conn = connect_db()
        row = conn.execute(
            "SELECT venta_no FROM ventas ORDER BY id_venta DESC LIMIT 1"
        ).fetchone()
        conn.close()
        num = int(row['venta_no'])+1 if row else 1
        return str(num).zfill(9)

    def pick_date():
        top = tk.Toplevel(win)
        cal = Calendar(top, selectmode='day', date_pattern='yyyy-MM-dd')
        cal.pack(padx=10, pady=10)
        ttk.Button(top, text='OK',
            command=lambda: (var_fecha.set(cal.get_date()), top.destroy())
        ).pack(pady=5)

    def config_factura():
        ConfigDialog(win)

    def buscar_cliente():
        d = tk.Toplevel(win)
        d.title('Buscar Cliente'); d.geometry('500x400')
        vf = tk.StringVar()
        frm = ttk.Frame(d, padding=10); frm.pack(fill='x')
        ttk.Label(frm, text='Filtrar:', font=lbl_font).pack(side='left')
        ttk.Entry(frm, textvariable=vf, font=ent_font, width=20).pack(side='left', padx=5)
        tree_c = ttk.Treeview(d, columns=('ID','Nombre','Ident','Deuda'), show='headings')
        for c,w in zip(('ID','Nombre','Ident','Deuda'),(50,200,100,80)):
            tree_c.heading(c, text=c); tree_c.column(c, width=w, anchor='center')
        tree_c.pack(fill='both', expand=True, padx=10, pady=10)

        def load_c(text=''):
            tree_c.delete(*tree_c.get_children())
            conn = connect_db()
            sql = 'SELECT id_cliente,nombre,identificacion,deuda_actual FROM clientes'
            params = ()
            if text.strip():
                sql += ' WHERE nombre LIKE ? OR identificacion LIKE ?'
                like = f'%{text}%'; params = (like,like)
            for r in conn.execute(sql, params):
                tree_c.insert('', tk.END,
                    values=(r['id_cliente'], r['nombre'],
                    r['identificacion'],
                    format_number(r['deuda_actual'])))
            conn.close()

        ttk.Button(frm, text='Buscar', command=lambda: load_c(vf.get())).pack(side='left', padx=5)
        load_c()

        def sel(evt):
            s = tree_c.focus()
            if not s: return
            id_, nm, idt, deuda = tree_c.item(s, 'values')
            var_cli_id.set(id_); var_cli_nom.set(nm)
            var_cli_ident.set(idt); var_deuda_ant.set(deuda)
            conn = connect_db()
            row = conn.execute(
                'SELECT telefono, correo FROM clientes WHERE id_cliente=?',
                (id_,)
            ).fetchone()
            conn.close()
            var_cli_tel.set(row['telefono'] or '')
            var_cli_email.set(row['correo'] or '')
            d.destroy()
        tree_c.bind('<<TreeviewSelect>>', sel)

    def buscar_producto():
        d = tk.Toplevel(win)
        d.title('Buscar Producto'); d.geometry('500x400')
        vf = tk.StringVar()
        frm = ttk.Frame(d, padding=10); frm.pack(fill='x')
        ttk.Label(frm, text='Filtrar:', font=lbl_font).pack(side='left')
        ttk.Entry(frm, textvariable=vf, font=ent_font, width=20).pack(side='left', padx=5)
        tree_p = ttk.Treeview(d, columns=('ID','Código','Nombre','P.Caja','P.Uni'), show='headings')
        for c,w in zip(('ID','Código','Nombre','P.Caja','P.Uni'),(50,80,200,80,80)):
            tree_p.heading(c, text=c); tree_p.column(c, width=w, anchor='center')
        tree_p.pack(fill='both', expand=True, padx=10, pady=10)

        def load_p(text=''):
            tree_p.delete(*tree_p.get_children())
            conn = connect_db()
            sql = 'SELECT id_producto,codigo,nombre,precio_caja,precio_unidad FROM productos'
            params = ()
            if text.strip():
                sql += ' WHERE codigo LIKE ? OR nombre LIKE ?'
                like=f'%{text}%'; params=(like,like)
            for r in conn.execute(sql, params):
                tree_p.insert('', tk.END, values=(
                r['id_producto'], r['codigo'], r['nombre'],
                format_number(r['precio_caja']), format_number(r['precio_unidad'])
                ))
            conn.close()

        ttk.Button(frm, text='Buscar', command=lambda: load_p(vf.get())).pack(side='left', padx=5)
        load_p()

        def sel(evt):
            s = tree_p.focus()
            if not s: return
            pid, cd, nm, pc, pu = tree_p.item(s, 'values')
            var_prod_id.set(pid); var_codigo.set(cd); var_nom_prod.set(nm)
            var_pcaja.set(pc); var_punidad.set(pu)
            d.destroy()
        tree_p.bind('<<TreeviewSelect>>', sel)

    def calc_line():
        cjs = parse_int(var_cajas.get()); uds = parse_int(var_unidades.get())
        pc = parse_int(var_pcaja.get()); pu = parse_int(var_punidad.get())
        valc = cjs * pc; valu = uds * pu; sub = valc + valu
        var_vcajas.set(format_number(valc))
        var_vunid.set(format_number(valu))
        var_subtotal.set(format_number(sub))

    def agregar_linea():
        if not var_nom_prod.get().strip():
            messagebox.showwarning('Validación','Selecciona un producto.')
            return
        
        prod_id_actual = var_prod_id.get()
        for item in items:
            if item[0] == prod_id_actual:
                messagebox.showwarning("Producto duplicado", "Ya agregaste este producto.")
                return

        calc_line()
        cjs, uds = parse_int(var_cajas.get()), parse_int(var_unidades.get())
        pc = parse_int(var_pcaja.get())
        pu = parse_int(var_punidad.get())
        valc = cjs * pc
        valu = uds * pu
        sub = parse_int(var_subtotal.get())
        nombre = var_nom_prod.get().strip()

        items.append((prod_id_actual, nombre, cjs, uds, pc, pu, sub))
        row = [nombre, format_number(cjs), format_number(uds),
            format_number(valc), format_number(valu), format_number(sub)]
        tree_items.insert('', tk.END, values=row)
        total = sum(i[6] for i in items)
        var_total.set(format_number(total))

        var_prod_id.set(''); var_codigo.set(''); var_nom_prod.set('')
        var_pcaja.set(''); var_punidad.set('')
        var_cajas.set(''); var_unidades.set('')
        var_vcajas.set(''); var_vunid.set(''); var_subtotal.set('')

    def borrar_linea():
        sel = tree_items.selection()
        if not sel:
            messagebox.showwarning('Validación','Selecciona una línea para borrar.')
            return
        ix = tree_items.index(sel[0])
        items.pop(ix)
        tree_items.delete(sel[0])
        total = sum(i[6] for i in items)
        var_total.set(format_number(total))

    def editar_linea():
        sel = tree_items.selection()
        if not sel:
            messagebox.showwarning('Validación','Selecciona una línea para editar.')
            return
        ix = tree_items.index(sel[0])
        prod_id, nombre, cjs, uds, pc, pu, sub = items[ix]
        
        var_prod_id.set(prod_id)
        var_nom_prod.set(nombre)
        var_cajas.set(str(cjs))
        var_unidades.set(str(uds))
        var_pcaja.set(str(pc))
        var_punidad.set(str(pu))
        valc = pc * cjs
        valu = pu * uds
        var_vcajas.set(str(valc))
        var_vunid.set(str(valu))
        var_subtotal.set(str(sub))

        items.pop(ix)
        tree_items.delete(sel[0])
        total = sum(i[6] for i in items)
        var_total.set(format_number(total))

    def listar_ventas():
        tree_prev.delete(*tree_prev.get_children())
        conn = connect_db()
        # Filtrar solo ventas activas (no canceladas)
        sql = '''SELECT v.venta_no, c.nombre, v.fecha, v.total, v.estado 
                FROM ventas v 
                JOIN clientes c ON v.id_cliente = c.id_cliente
                WHERE v.estado = 'activo' '''
        params = ()
        filtro = var_buscar.get().strip()
        if filtro:
            sql += ' AND (v.venta_no LIKE ? OR c.nombre LIKE ?)'
            like = f'%{filtro}%'
            params = (like, like)
        
        for r in conn.execute(sql, params):
            tree_prev.insert('', tk.END, values=(r[0], r[1], r[2], format_number(r[3])))
        conn.close()


    def ver_factura():
        sel = tree_prev.focus()
        if not sel: return
        vno = tree_prev.item(sel,'values')[0]
        path = os.path.join(PDF_DIR, f'{vno}.pdf')
        if os.path.exists(path):
            os.startfile(path)
        else:
            messagebox.showerror('Error','Factura no encontrada.')

    def anular_venta():
        sel = tree_prev.selection()
        if not sel:
            messagebox.showwarning('Validación', 'Selecciona una venta para anular.')
            return
        
        vno = tree_prev.item(sel[0], 'values')[0]
        
        # Confirmar acción
        confirmar = messagebox.askyesno(
            'Confirmar Anulación',
            f'¿Estás seguro de anular la venta No. {vno}?\n\n'
            'Esta acción:\n'
            '- Devolverá los productos al inventario\n'
            '- Restará la deuda del cliente\n'
            '- Marcará la venta como cancelada'
        )
        
        if not confirmar:
            return
        
        conn = connect_db()
        cur = conn.cursor()
        
        try:
            # Verificar que la venta existe y está activa
            venta = cur.execute(
                'SELECT id_venta, id_cliente, total, estado FROM ventas WHERE venta_no=?',
                (vno,)
            ).fetchone()
            
            if not venta:
                raise Exception('Venta no encontrada')
            
            if venta['estado'] == 'cancelado':
                raise Exception('Esta venta ya está cancelada')
            
            vid = venta['id_venta']
            cliente_id = venta['id_cliente']
            total_venta = venta['total']
            
            # Obtener detalle de la venta
            detalles = cur.execute(
                '''SELECT id_producto, cantidad_cajas, cantidad_unidades 
                FROM detalle_ventas WHERE id_venta=?''',
                (vid,)
            ).fetchall()
            
            # Devolver productos al inventario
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
                
                # Devolver unidades
                nuevas_unidades = stock_actual + (cjs * upc) + uds
                nuevas_cajas = nuevas_unidades // upc if upc else 0
                
                cur.execute(
                    'UPDATE productos SET stock_unidades=?, stock_cajas=? WHERE id_producto=?',
                    (nuevas_unidades, nuevas_cajas, prod_id)
                )
            
            # Restar deuda del cliente
            cur.execute(
                'UPDATE clientes SET deuda_actual = deuda_actual - ? WHERE id_cliente=?',
                (total_venta, cliente_id)
            )
            
            # Marcar venta como cancelada
            cur.execute(
                "UPDATE ventas SET estado='cancelado' WHERE id_venta=?",
                (vid,)
            )
            
            conn.commit()
            messagebox.showinfo('Éxito', f'Venta {vno} anulada correctamente.\n\n'
                                        f'- Productos devueltos al inventario\n'
                                        f'- Deuda del cliente actualizada')
            listar_ventas()
            
        except Exception as e:
            conn.rollback()
            messagebox.showerror('Error', f'No se pudo anular la venta:\n{str(e)}')
        finally:
            conn.close()



    def finalizar_venta():
        if not var_cli_id.get():
            messagebox.showwarning('Validación','Selecciona un cliente.'); return
        if not items:
            messagebox.showwarning('Validación','No hay ítems.'); return

        vno = var_venta_no.get()
        fecha = var_fecha.get()
        total = parse_int(var_total.get())
        
        conn = connect_db()
        cur = conn.cursor()
        try:
            for pid, nombre, cjs, uds, pc, pu, sub in items:
                row = cur.execute(
                    'SELECT unidades_por_caja, stock_unidades FROM productos WHERE id_producto=?',
                    (pid,)
                ).fetchone()
                upc, stock = row['unidades_por_caja'], row['stock_unidades']
                requerido = cjs*upc + uds
                if requerido > stock:
                    raise Exception(f"NO TIENES STOCK DE {nombre} ")
            
            cur.execute(
                'INSERT INTO ventas(venta_no,id_cliente,fecha,total) VALUES(?,?,?,?)',
                (vno, var_cli_id.get(), fecha, total)
            )
            vid = cur.lastrowid
            
            for pid, nombre, cjs, uds, pc, pu, sub in items:
                row = cur.execute(
                    'SELECT unidades_por_caja,stock_unidades FROM productos WHERE id_producto=?',
                    (pid,)
                ).fetchone()
                upc, stock = row['unidades_por_caja'], row['stock_unidades']
                new_units = stock - (cjs*upc + uds)
                new_boxes = new_units // upc if upc else 0
                cur.execute(
                    'UPDATE productos SET stock_unidades=?,stock_cajas=? WHERE id_producto=?',
                    (new_units, new_boxes, pid)
                )
                valc = cjs * pc
                valu = uds * pu
                cur.execute(
                    '''INSERT INTO detalle_ventas(
                    id_venta, id_producto, cantidad_cajas, cantidad_unidades,
                    valor_cajas, valor_unidades, subtotal
                    ) VALUES (?,?,?,?,?,?,?)''',
                    (vid, pid, cjs, uds, valc, valu, sub)
                )
            
            cur.execute(
                'UPDATE clientes SET deuda_actual = deuda_actual + ? WHERE id_cliente=?',
                (total, var_cli_id.get())
            )
            conn.commit()

            path = os.path.join(PDF_DIR, f'{vno}.pdf')
            pdf = InvoicePDF(orientation='P', unit='mm', format=(90,210))
            pdf.add_page()
            pdf.set_font('Arial','B',10)
            pdf.cell(0,4,"--------------------------------------------------------", ln=1, align='C')
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.cell(0,4,"Detalles Del Cliente", ln=1, align='C')
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.set_font('Arial','',9)
            pdf.cell(0,4,f'Venta No: {vno}', ln=1, align='C')
            pdf.cell(0,4,f'Fecha: {fecha}', ln=1, align='C')
            pdf.cell(0,4,f'Cliente: {var_cli_nom.get()}', ln=1, align='C')
            pdf.cell(0,4,f'ID: {var_cli_ident.get()}', ln=1, align='C')
            pdf.cell(0,4,f'Tel: {var_cli_tel.get()}', ln=1, align='C')
            pdf.cell(0,4,f'Email: {var_cli_email.get()}', ln=1, align='C')
            pdf.cell(0,4,"--------------------------------------------------------", ln=1, align='C')
            pdf.set_font('Arial','B',12)
            pdf.cell(0,4,f'Deudas Anteriores: {var_deuda_ant.get()}', ln=1, align='C')
            pdf.cell(0,4,"--------------------------------------------------------", ln=1, align='C')
            pdf.set_font('Arial','B',12)
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.cell(0,4,'Detalles Del Pedido:', ln=1, align='C')
            pdf.ln(2)
            
            # Tabla de productos con anchos ajustados
            pdf.set_font('Arial','B',7)
            pdf.cell(25,4,'Producto',1,align='C')
            pdf.cell(6,4,'Cj',1,align='C')
            pdf.cell(6,4,'Un',1,align='C')
            pdf.cell(11,4,'P.Caj',1,align='C')
            pdf.cell(11,4,'P.Uni',1,align='C')
            pdf.cell(14,4,'Subto',1,align='C')
            pdf.ln()

            pdf.set_font('Arial','',7)
            for _, nombre, cjs, uds, pc, pu, sub in items:
                # Recortar nombre si es muy largo
                nombre_corto = nombre[:20] if len(nombre) > 20 else nombre
                pdf.cell(25,4,nombre_corto,1, align='C')
                pdf.cell(6,4,str(cjs),1,align='C')
                pdf.cell(6,4,str(uds),1,align='C')
                pdf.cell(11,4,format_number(pc),1,align='C')
                pdf.cell(11,4,format_number(pu),1,align='C')
                pdf.cell(14,4,format_number(sub),1,align='C')
                pdf.ln()
            
            pdf.ln(2)
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.set_font('Arial','B',14)
            pdf.cell(0,4,f'TOTAL: {format_number(total)}', ln=1, align='R')
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.cell(0,4," ", ln=1, align='C')
            pdf.cell(0,4,"--------------------------------------------------------", ln=1, align='C')
            pdf.output(path)
            
            try:
                os.startfile(path)
            except:
                pass
            
            messagebox.showinfo('Éxito',f'Venta registrada\\nFactura: {path}')
            reset_form()
            listar_ventas()
            
        except Exception as e:
            conn.rollback()
            messagebox.showerror('Error', f'ALERTA!! {str(e)}')
        finally:
            conn.close()

    def reset_form():
        nonlocal items
        items.clear()
        var_venta_no.set(next_venta_no())
        var_cli_id.set(''); var_cli_nom.set(''); var_cli_ident.set('')
        var_cli_tel.set(''); var_cli_email.set(''); var_deuda_ant.set(format_number(0))
        var_codigo.set(''); var_nom_prod.set(''); var_pcaja.set(''); var_punidad.set('')
        var_cajas.set(''); var_unidades.set('')
        var_vcajas.set(''); var_vunid.set(''); var_subtotal.set('')
        var_total.set(format_number(0))
        for r in tree_items.get_children():
            tree_items.delete(r)

    # UI
    frm_prev = ttk.LabelFrame(win, text='Ventas Registradas', padding=8)
    frm_prev.pack(fill='x', pady=5)
    ttk.Label(frm_prev, text='Buscar:', font=lbl_font).grid(row=0,column=0)
    ttk.Entry(frm_prev, textvariable=var_buscar, font=ent_font, width=15).grid(row=0,column=1)
    ttk.Button(frm_prev, text='Buscar', command=listar_ventas).grid(row=0,column=2)
    ttk.Button(frm_prev, text='Ver Factura', command=ver_factura).grid(row=0,column=3)
    ttk.Button(frm_prev, text='Anular Venta', command=anular_venta).grid(row=0,column=4, padx=5)  # ← NUEVO
    cols_prev = ('No','Cliente','Fecha','Total')
    tree_prev = ttk.Treeview(frm_prev, columns=cols_prev, show='headings', height=7)
    for c in cols_prev:
        tree_prev.heading(c,text=c)
        tree_prev.column(c,width=170,anchor='center')
    tree_prev.grid(row=1,column=0,columnspan=4,sticky='nsew', pady=5)
    frm_prev.rowconfigure(1, weight=1)

    frm_new = ttk.LabelFrame(win, text='Nueva Venta', padding=5)
    frm_new.pack(fill='x', pady=5)
    ttk.Button(frm_new, text='Configurar', command=config_factura).grid(row=0,column=0,padx=5)
    ttk.Label(frm_new,text='No:',font=lbl_font).grid(row=1,column=0,sticky='e')
    ttk.Entry(frm_new,textvariable=var_venta_no,font=ent_font,width=12,state='readonly').grid(row=1,column=1,padx=5)
    var_venta_no.set(next_venta_no())
    ttk.Label(frm_new,text='Fecha:',font=lbl_font).grid(row=1,column=2,sticky='e')
    ttk.Entry(frm_new,textvariable=var_fecha,font=ent_font,width=12,state='readonly').grid(row=1,column=3)
    ttk.Button(frm_new,text='📅',command=pick_date).grid(row=1,column=4,padx=5)
    ttk.Button(frm_new,text='Buscar Cliente',command=buscar_cliente).grid(row=2,column=0,columnspan=2,pady=5)
    

    # Cliente, ID y Tel en una fila
    ttk.Label(frm_new,text='Cliente:',font=lbl_font).grid(row=3,column=0,sticky='e',padx=2)
    ttk.Entry(frm_new,textvariable=var_cli_nom,font=ent_font,width=15,state='readonly').grid(row=3,column=1,pady=2)

    ttk.Label(frm_new,text='ID:',font=lbl_font).grid(row=3,column=2,sticky='e',padx=2)
    ttk.Entry(frm_new,textvariable=var_cli_ident,font=ent_font,width=15,state='readonly').grid(row=3,column=3,pady=2)

    ttk.Label(frm_new,text='Tel:',font=lbl_font).grid(row=3,column=4,sticky='e',padx=2)
    ttk.Entry(frm_new,textvariable=var_cli_tel,font=ent_font,width=15,state='readonly').grid(row=3,column=5,pady=2)

    # Email y Deuda Ant en una fila
    ttk.Label(frm_new,text='Email:',font=lbl_font).grid(row=4,column=0,sticky='e',padx=2)
    ttk.Entry(frm_new,textvariable=var_cli_email,font=ent_font,width=15,state='readonly').grid(row=4,column=1,pady=2)

    ttk.Label(frm_new,text='Deuda Ant:',font=lbl_font).grid(row=4,column=2,sticky='e',padx=2)
    ttk.Entry(frm_new,textvariable=var_deuda_ant,font=ent_font,width=15,state='readonly').grid(row=4,column=3,pady=2)

    
    ttk.Button(frm_new,text='Buscar Producto',command=buscar_producto).grid(row=5,column=0,columnspan=2,pady=5)

    
    fields = [
        ('Código',var_codigo,'readonly'),('Producto',var_nom_prod,'readonly'),
        ('P.Caja',var_pcaja,'normal'),('P.Uni',var_punidad,'normal'),  # ← AHORA EDITABLES
        ('Cajas',var_cajas,'normal'),('Unidades',var_unidades,'normal'),
        ('V.Caja',var_vcajas,'readonly'),('V.Uni',var_vunid,'readonly'),
        ('Subtotal',var_subtotal,'readonly')
    ]

    for i,(lbl,var,state) in enumerate(fields):
        r,c = 6 + i//3, (i%3)*2
        ttk.Label(frm_new,text=lbl+':',font=lbl_font).grid(row=r,column=c,sticky='e',padx=5,pady=2)
        ent = ttk.Entry(frm_new,textvariable=var,font=ent_font,width=15,state=state)
        ent.grid(row=r,column=c+1,padx=5,pady=2)
        if state=='normal':
            setup_integer_entry(ent)
            ent.bind('<KeyRelease>', lambda e: calc_line())


    
    ttk.Button(frm_new,text='Agregar', command=agregar_linea).grid(row=12,column=5,padx=5)
    ttk.Button(frm_new,text='Editar', command=editar_linea).grid(row=12,column=7,padx=5)
    ttk.Button(frm_new,text='Borrar', command=borrar_linea).grid(row=12,column=6,padx=5)

    tree_items = ttk.Treeview(win,
        columns=('Producto','Cajas','Unidades','Valor Caja','Valor Unidad','Subtotal'),
        show='headings', height=5
    )
    for col in ('Producto','Cajas','Unidades','Valor Caja','Valor Unidad','Subtotal'):
        tree_items.heading(col,text=col)
        tree_items.column(col,width=120,anchor='center')
    tree_items.pack(fill='x', pady=5)

    frm_tot = ttk.Frame(win); frm_tot.pack(fill='x', pady=5)
    ttk.Label(frm_tot,text='TOTAL:',font=lbl_font).pack(side='left',padx=5)
    ttk.Entry(frm_tot,textvariable=var_total,font=ent_font,width=15,state='readonly').pack(side='left')
    ttk.Button(win,text='Finalizar Venta',command=finalizar_venta).pack(pady=5)

    listar_ventas()
    return win
