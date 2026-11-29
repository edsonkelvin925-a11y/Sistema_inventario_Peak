from datetime import datetime
from datos.base_datos import conectar
from logica_negocio.validaciones import (
    entero_positivo, entero_no_negativo, validar_codigo, MAX_RECEPCION, MAX_STOCK
)

def recibir_mercaderia(codigo, cantidad, usuario_id):
    codigo = validar_codigo(codigo)
    cantidad = entero_positivo(cantidad, "Cantidad recibida", MAX_RECEPCION)
    with conectar() as db:
        producto = db.execute("SELECT * FROM productos WHERE codigo=? AND activo=1",
                              (codigo,)).fetchone()
        if not producto:
            raise ValueError("El código no está registrado.")
        nuevo = producto["stock"] + cantidad
        if nuevo > MAX_STOCK:
            raise ValueError(f"La recepción supera el límite. Stock actual: {producto['stock']}; máximo: {MAX_STOCK}.")
        db.execute("UPDATE productos SET stock=? WHERE id=?", (nuevo, producto["id"]))
        db.execute("""
            INSERT INTO movimientos(fecha,producto_id,usuario_id,tipo,cantidad,stock_resultante,detalle)
            VALUES(?,?,?,'ENTRADA',?,?,?)
        """, (datetime.now().isoformat(timespec="seconds"), producto["id"],
              usuario_id, cantidad, nuevo, "Recepción de mercadería"))

def registrar_venta(items, usuario_id):
    if not items:
        raise ValueError("La venta debe incluir al menos un producto.")
    fecha = datetime.now().isoformat(timespec="seconds")
    with conectar() as db:
        # Si el mismo producto se agrega varias veces al carrito, se suman
        # las cantidades antes de comprobar el stock disponible.
        cantidades_por_codigo = {}
        for codigo, cantidad_ingresada in items:
            codigo = validar_codigo(codigo)
            cantidad = entero_positivo(cantidad_ingresada, "Cantidad vendida", MAX_STOCK)
            cantidades_por_codigo[codigo] = cantidades_por_codigo.get(codigo, 0) + cantidad

        preparados = []
        total = 0.0
        for codigo, cantidad in cantidades_por_codigo.items():
            p = db.execute("SELECT * FROM productos WHERE codigo=? AND activo=1", (codigo,)).fetchone()
            if not p:
                raise ValueError(f"Producto no encontrado: {codigo}")
            if cantidad > p["stock"]:
                raise ValueError(f"Stock insuficiente para {p['nombre']}. Disponible: {p['stock']}.")
            subtotal = round(p["precio_venta"] * cantidad, 2)
            total += subtotal
            preparados.append((p, cantidad, subtotal))
        cur = db.execute("INSERT INTO ventas(fecha,usuario_id,total) VALUES(?,?,?)",
                         (fecha, usuario_id, round(total, 2)))
        venta_id = cur.lastrowid
        for p, cantidad, subtotal in preparados:
            nuevo = p["stock"] - cantidad
            db.execute("""INSERT INTO detalle_ventas
                (venta_id,producto_id,cantidad,precio_unitario,subtotal) VALUES(?,?,?,?,?)""",
                (venta_id, p["id"], cantidad, p["precio_venta"], subtotal))
            db.execute("UPDATE productos SET stock=? WHERE id=?", (nuevo, p["id"]))
            db.execute("""INSERT INTO movimientos
                (fecha,producto_id,usuario_id,tipo,cantidad,stock_resultante,detalle)
                VALUES(?,?,?,'SALIDA',?,?,?)""",
                (fecha, p["id"], usuario_id, cantidad, nuevo, f"Venta #{venta_id}"))
    return venta_id, round(total, 2)

def conteo_fisico(codigo, cantidad_real, usuario_id):
    codigo = validar_codigo(codigo)
    cantidad_real = entero_no_negativo(cantidad_real, "Cantidad física", MAX_STOCK)
    with conectar() as db:
        p = db.execute("SELECT * FROM productos WHERE codigo=? AND activo=1", (codigo,)).fetchone()
        if not p:
            raise ValueError("Producto no encontrado.")
        diferencia = cantidad_real - p["stock"]
        if diferencia == 0:
            return "El stock coincide. No se necesita ajuste."
        db.execute("UPDATE productos SET stock=? WHERE id=?", (cantidad_real, p["id"]))
        db.execute("""INSERT INTO movimientos
            (fecha,producto_id,usuario_id,tipo,cantidad,stock_resultante,detalle)
            VALUES(?,?,?,'AJUSTE',?,?,?)""",
            (datetime.now().isoformat(timespec="seconds"), p["id"], usuario_id,
             abs(diferencia), cantidad_real, "Ajuste por conteo físico"))
    return f"Ajuste registrado. Diferencia: {diferencia:+d} unidades."

def consultar_kardex(codigo=None, limite=100):
    if codigo:
        codigo = validar_codigo(codigo)
    with conectar() as db:
        sql = """SELECT m.fecha,p.codigo,p.nombre,m.tipo,m.cantidad,m.stock_resultante,m.detalle,u.usuario
                 FROM movimientos m JOIN productos p ON p.id=m.producto_id
                 JOIN usuarios u ON u.id=m.usuario_id"""
        parametros = []
        if codigo:
            sql += " WHERE p.codigo=?"
            parametros.append(codigo)
        sql += " ORDER BY m.id DESC LIMIT ?"
        parametros.append(limite)
        return db.execute(sql, parametros).fetchall()