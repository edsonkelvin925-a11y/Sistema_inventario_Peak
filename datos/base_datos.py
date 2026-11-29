import sqlite3
from pathlib import Path

RUTA_DB = Path(__file__).resolve().parent / "peak.db"

def conectar():
    conexion = sqlite3.connect(RUTA_DB)
    conexion.row_factory = sqlite3.Row
    conexion.execute("PRAGMA foreign_keys = ON")
    return conexion

def inicializar_base_datos():
    with conectar() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario TEXT NOT NULL UNIQUE COLLATE NOCASE,
            clave_hash TEXT NOT NULL,
            salt TEXT NOT NULL,
            rol TEXT NOT NULL CHECK(rol IN ('admin','empleado')),
            activo INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            codigo TEXT NOT NULL UNIQUE,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL CHECK(categoria IN
                ('Torso superior','Torso inferior','Calzado','Accesorios')),
            tipo TEXT NOT NULL,
            marca TEXT NOT NULL,
            color TEXT NOT NULL,
            talla TEXT NOT NULL,
            precio_compra REAL NOT NULL CHECK(precio_compra > 0),
            precio_venta REAL NOT NULL CHECK(precio_venta > precio_compra),
            stock INTEGER NOT NULL DEFAULT 0 CHECK(stock BETWEEN 0 AND 200),
            stock_minimo INTEGER NOT NULL DEFAULT 3 CHECK(stock_minimo BETWEEN 0 AND 200),
            activo INTEGER NOT NULL DEFAULT 1
        );

        CREATE TABLE IF NOT EXISTS ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            usuario_id INTEGER NOT NULL,
            total REAL NOT NULL,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS detalle_ventas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            venta_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            cantidad INTEGER NOT NULL CHECK(cantidad > 0),
            precio_unitario REAL NOT NULL CHECK(precio_unitario > 0),
            subtotal REAL NOT NULL,
            FOREIGN KEY(venta_id) REFERENCES ventas(id),
            FOREIGN KEY(producto_id) REFERENCES productos(id)
        );

        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            producto_id INTEGER NOT NULL,
            usuario_id INTEGER NOT NULL,
            tipo TEXT NOT NULL CHECK(tipo IN ('ENTRADA','SALIDA','AJUSTE')),
            cantidad INTEGER NOT NULL CHECK(cantidad > 0),
            stock_resultante INTEGER NOT NULL CHECK(stock_resultante BETWEEN 0 AND 200),
            detalle TEXT NOT NULL,
            FOREIGN KEY(producto_id) REFERENCES productos(id),
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        );

        CREATE TABLE IF NOT EXISTS reportes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha_generacion TEXT NOT NULL,
            fecha_inicio TEXT NOT NULL,
            fecha_fin TEXT NOT NULL,
            observacion TEXT NOT NULL DEFAULT ''
        );

        CREATE TABLE IF NOT EXISTS detalle_reportes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            reporte_id INTEGER NOT NULL,
            producto_id INTEGER NOT NULL,
            codigo TEXT NOT NULL,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL,
            stock INTEGER NOT NULL,
            entradas INTEGER NOT NULL,
            salidas INTEGER NOT NULL,
            FOREIGN KEY(reporte_id) REFERENCES reportes(id),
            FOREIGN KEY(producto_id) REFERENCES productos(id)
        );
        """)
