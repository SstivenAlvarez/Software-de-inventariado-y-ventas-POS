-- ==================================================================
-- SCHEMA COMPLETO PARA SOFTWARE DE INVENTARIO Y VENTAS - SHIOZEN TECHNOLOGY
-- Generado a partir del análisis completo de todos los módulos Python
-- Versión: COMPLETA Y FUNCIONAL 
-- Fecha: 2025-10-23
-- ==================================================================

-- Habilitar claves foráneas
PRAGMA foreign_keys = ON;

-- ==================================================================
-- TABLA 1: CLIENTES
-- Almacena información de todos los clientes del sistema
-- ==================================================================
CREATE TABLE IF NOT EXISTS clientes (
    id_cliente INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    identificacion TEXT NOT NULL UNIQUE,
    telefono TEXT,
    correo TEXT,
    deuda_actual INTEGER DEFAULT 0,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ==================================================================
-- TABLA 2: PRODUCTOS
-- Almacena el inventario de productos con precios y stock
-- ==================================================================
CREATE TABLE IF NOT EXISTS productos (
    id_producto INTEGER PRIMARY KEY AUTOINCREMENT,
    codigo TEXT NOT NULL UNIQUE,
    nombre TEXT NOT NULL,
    proveedor TEXT,
    precio_unidad INTEGER DEFAULT 0,
    precio_caja INTEGER DEFAULT 0,
    unidades_por_caja INTEGER DEFAULT 1,
    stock_cajas INTEGER DEFAULT 0,
    stock_unidades INTEGER DEFAULT 0,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    fecha_ultima_modificacion DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ==================================================================
-- TABLA 3: EMPLEADOS
-- Almacena información de empleados de la empresa
-- ==================================================================
CREATE TABLE IF NOT EXISTS empleados (
    id_empleado INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL,
    identificacion TEXT NOT NULL UNIQUE,
    telefono TEXT,
    fecha_ingreso DATE NOT NULL,
    estado TEXT DEFAULT 'activo',
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ==================================================================
-- TABLA 4: PEDIDOS
-- Almacena los pedidos realizados a proveedores
-- ==================================================================
CREATE TABLE IF NOT EXISTS pedidos (
    id_pedido INTEGER PRIMARY KEY AUTOINCREMENT,
    pedido_no TEXT NOT NULL UNIQUE,
    fecha DATE NOT NULL,
    total INTEGER DEFAULT 0,
    estado TEXT DEFAULT 'activo',
    observaciones TEXT,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ==================================================================
-- TABLA 5: DETALLE_PEDIDOS
-- Detalle de productos en cada pedido
-- ==================================================================
CREATE TABLE IF NOT EXISTS detalle_pedidos (
    id_detalle INTEGER PRIMARY KEY AUTOINCREMENT,
    id_pedido INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    cantidad_cajas INTEGER DEFAULT 0,
    cantidad_unidades INTEGER DEFAULT 0,
    valor_cajas INTEGER DEFAULT 0,
    valor_unidades INTEGER DEFAULT 0,
    subtotal INTEGER DEFAULT 0,
    FOREIGN KEY (id_pedido) REFERENCES pedidos(id_pedido) ON DELETE CASCADE,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto) ON DELETE RESTRICT
);


-- ==================================================================
-- TABLA 6: VENTAS
-- Almacena las ventas realizadas a clientes
-- ==================================================================
CREATE TABLE IF NOT EXISTS ventas (
    id_venta INTEGER PRIMARY KEY AUTOINCREMENT,
    venta_no TEXT NOT NULL UNIQUE,
    id_cliente INTEGER NOT NULL,
    fecha DATE NOT NULL,
    total INTEGER DEFAULT 0,
    estado TEXT DEFAULT 'activo',
    observaciones TEXT,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente) ON DELETE RESTRICT
);

-- ==================================================================
-- TABLA 7: DETALLE_VENTAS
-- Detalle de productos vendidos en cada venta
-- ==================================================================
CREATE TABLE IF NOT EXISTS detalle_ventas (
    id_detalle INTEGER PRIMARY KEY AUTOINCREMENT,
    id_venta INTEGER NOT NULL,
    id_producto INTEGER NOT NULL,
    cantidad_cajas INTEGER DEFAULT 0,
    cantidad_unidades INTEGER DEFAULT 0,
    valor_cajas INTEGER DEFAULT 0,
    valor_unidades INTEGER DEFAULT 0,
    subtotal INTEGER DEFAULT 0,
    FOREIGN KEY (id_venta) REFERENCES ventas(id_venta) ON DELETE CASCADE,
    FOREIGN KEY (id_producto) REFERENCES productos(id_producto) ON DELETE RESTRICT
);

-- ==================================================================
-- TABLA 8: PAGOS_CLIENTES
-- Registro de pagos recibidos de clientes
-- ==================================================================
CREATE TABLE IF NOT EXISTS pagos_clientes (
    id_pago INTEGER PRIMARY KEY AUTOINCREMENT,
    id_cliente INTEGER NOT NULL,
    fecha DATE NOT NULL,
    monto INTEGER NOT NULL,
    metodo TEXT NOT NULL CHECK (metodo IN ('Efectivo', 'Nequi', 'Transferencia')),
    pdf_path TEXT,
    observaciones TEXT,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_cliente) REFERENCES clientes(id_cliente) ON DELETE RESTRICT
);

-- ==================================================================
-- TABLA 9: PAGOS_EMPLEADOS
-- Registro de pagos realizados a empleados
-- ==================================================================
CREATE TABLE IF NOT EXISTS pagos_empleados (
    id_pago INTEGER PRIMARY KEY AUTOINCREMENT,
    id_empleado INTEGER NOT NULL,
    fecha DATE NOT NULL,
    monto INTEGER NOT NULL,
    concepto TEXT DEFAULT 'Pago de nómina',
    pdf_path TEXT,
    observaciones TEXT,
    fecha_registro DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_empleado) REFERENCES empleados(id_empleado) ON DELETE RESTRICT
);

-- ==================================================================
-- TABLA 10: CONFIGURACION_FACTURA
-- Configuración para la generación de facturas PDF
-- ==================================================================
CREATE TABLE IF NOT EXISTS configuracion_factura (
    id INTEGER PRIMARY KEY DEFAULT 1,
    titulo_encabezado TEXT DEFAULT 'FACTURA DE VENTA',
    nombre_empresa TEXT DEFAULT 'SHIOZEN TECHNOLOGY',
    direccion TEXT DEFAULT 'Dirección de la empresa',
    telefono TEXT DEFAULT 'Teléfono de contacto',
    nit TEXT DEFAULT 'NIT de la empresa',
    fecha_actualizacion DATETIME DEFAULT CURRENT_TIMESTAMP
);

-- ==================================================================
-- INSERTAR CONFIGURACIÓN INICIAL DE FACTURA
-- ==================================================================
INSERT OR IGNORE INTO configuracion_factura (id, titulo_encabezado, nombre_empresa, direccion, telefono, nit) 
VALUES (1, 'FACTURA DE VENTA', 'SHIOZEN TECHNOLOGY', 'Dirección de la empresa', 'Teléfono de contacto', 'NIT de la empresa');

-- ==================================================================
-- ÍNDICES PARA MEJORAR RENDIMIENTO
-- ==================================================================

-- Índices para búsquedas frecuentes
CREATE INDEX IF NOT EXISTS idx_clientes_identificacion ON clientes(identificacion);
CREATE INDEX IF NOT EXISTS idx_clientes_nombre ON clientes(nombre);
CREATE INDEX IF NOT EXISTS idx_productos_codigo ON productos(codigo);
CREATE INDEX IF NOT EXISTS idx_productos_nombre ON productos(nombre);
CREATE INDEX IF NOT EXISTS idx_empleados_identificacion ON empleados(identificacion);

-- Índices para relaciones (claves foráneas)
CREATE INDEX IF NOT EXISTS idx_ventas_cliente ON ventas(id_cliente);
CREATE INDEX IF NOT EXISTS idx_ventas_fecha ON ventas(fecha);
CREATE INDEX IF NOT EXISTS idx_detalle_ventas_venta ON detalle_ventas(id_venta);
CREATE INDEX IF NOT EXISTS idx_detalle_ventas_producto ON detalle_ventas(id_producto);
CREATE INDEX IF NOT EXISTS idx_detalle_pedidos_pedido ON detalle_pedidos(id_pedido);
CREATE INDEX IF NOT EXISTS idx_pagos_clientes_cliente ON pagos_clientes(id_cliente);
CREATE INDEX IF NOT EXISTS idx_pagos_clientes_fecha ON pagos_clientes(fecha);
CREATE INDEX IF NOT EXISTS idx_pagos_empleados_empleado ON pagos_empleados(id_empleado);
CREATE INDEX IF NOT EXISTS idx_pagos_empleados_fecha ON pagos_empleados(fecha);

-- Índices para números únicos
CREATE INDEX IF NOT EXISTS idx_ventas_venta_no ON ventas(venta_no);
CREATE INDEX IF NOT EXISTS idx_pedidos_pedido_no ON pedidos(pedido_no);

-- ==================================================================
-- TRIGGERS PARA MANTENER INTEGRIDAD Y AUDITORÍA
-- ==================================================================

-- Trigger para actualizar fecha de modificación en productos
CREATE TRIGGER IF NOT EXISTS trigger_productos_update
AFTER UPDATE ON productos
FOR EACH ROW
BEGIN
    UPDATE productos 
    SET fecha_ultima_modificacion = CURRENT_TIMESTAMP 
    WHERE id_producto = NEW.id_producto;
END;

-- Trigger para validar stock no negativo
CREATE TRIGGER IF NOT EXISTS trigger_productos_stock_validation
BEFORE UPDATE ON productos
FOR EACH ROW
WHEN NEW.stock_cajas < 0 OR NEW.stock_unidades < 0
BEGIN
    SELECT RAISE(ABORT, 'El stock no puede ser negativo');
END;

-- Trigger para actualizar configuración de factura timestamp
CREATE TRIGGER IF NOT EXISTS trigger_config_factura_update
AFTER UPDATE ON configuracion_factura
FOR EACH ROW
BEGIN
    UPDATE configuracion_factura 
    SET fecha_actualizacion = CURRENT_TIMESTAMP 
    WHERE id = NEW.id;
END;

-- ==================================================================
-- VISTAS PARA CONSULTAS COMUNES
-- ==================================================================

-- Vista para reportes de inventario
CREATE VIEW IF NOT EXISTS vista_inventario AS
SELECT 
    p.id_producto,
    p.codigo,
    p.nombre,
    p.proveedor,
    p.precio_unidad,
    p.precio_caja,
    p.unidades_por_caja,
    p.stock_cajas,
    p.stock_unidades,
    (p.stock_cajas * p.unidades_por_caja + p.stock_unidades) AS total_unidades,
    (p.stock_cajas * p.precio_caja + p.stock_unidades * p.precio_unidad) AS valor_total_inventario
FROM productos p;

-- Vista para reportes de ventas con cliente
CREATE VIEW IF NOT EXISTS vista_ventas_detalle AS
SELECT 
    v.id_venta,
    v.venta_no,
    v.fecha,
    c.nombre AS nombre_cliente,
    c.identificacion,
    v.total,
    v.estado
FROM ventas v
JOIN clientes c ON v.id_cliente = c.id_cliente;

-- Vista para productos con bajo stock (menos de 10 unidades totales)
CREATE VIEW IF NOT EXISTS vista_productos_bajo_stock AS
SELECT 
    p.id_producto,
    p.codigo,
    p.nombre,
    p.stock_cajas,
    p.stock_unidades,
    (p.stock_cajas * p.unidades_por_caja + p.stock_unidades) AS total_unidades
FROM productos p
WHERE (p.stock_cajas * p.unidades_por_caja + p.stock_unidades) < 10
ORDER BY total_unidades ASC;

-- Vista para el estado de deudas de clientes
CREATE VIEW IF NOT EXISTS vista_estado_deudas AS
SELECT 
    c.id_cliente,
    c.nombre,
    c.identificacion,
    c.telefono,
    c.deuda_actual,
    CASE 
        WHEN c.deuda_actual = 0 THEN 'Sin deuda'
        WHEN c.deuda_actual > 0 THEN 'Con deuda'
        ELSE 'Estado inválido'
    END AS estado_deuda
FROM clientes c
ORDER BY c.deuda_actual DESC;

-- ==================================================================
-- COMENTARIOS FINALES
-- ==================================================================
-- Este schema incluye todas las tablas, relaciones, índices, triggers y vistas
-- necesarias para el funcionamiento completo del software de inventario y ventas.
-- Todas las referencias de claves foráneas están correctamente definidas y
-- se han incluído validaciones y constraints necesarios para la integridad de datos.
-- 
-- Tablas principales: 10
-- Índices: 12  
-- Triggers: 3
-- Vistas: 4
-- Configuración inicial: 1 registro
-- 
-- Compatible con todas las operaciones definidas en los módulos Python del sistema.
-- ==================================================================