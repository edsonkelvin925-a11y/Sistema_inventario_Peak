from datetime import date, datetime, timedelta
from pathlib import Path
from datos.base_datos import conectar
from logica_negocio.validaciones import formatear_fecha_peruana

def generar_reporte_semanal(fecha_inicio=None):
    if fecha_inicio is None:
        hoy = date.today()
        fecha_inicio = hoy - timedelta(days=hoy.weekday())
    elif isinstance(fecha_inicio, str):
        fecha_inicio = date.fromisoformat(fecha_inicio)
    fecha_fin = fecha_inicio + timedelta(days=6)
    inicio_dt = datetime.combine(fecha_inicio, datetime.min.time()).isoformat()
    fin_dt = datetime.combine(fecha_fin, datetime.max.time()).isoformat()
    with conectar() as db:
        cur = db.execute("""INSERT INTO reportes(fecha_generacion,fecha_inicio,fecha_fin)
                            VALUES(?,?,?)""",
                         (datetime.now().isoformat(timespec="seconds"),
                          fecha_inicio.isoformat(), fecha_fin.isoformat()))
        reporte_id = cur.lastrowid
        productos = db.execute("SELECT * FROM productos WHERE activo=1 ORDER BY nombre").fetchall()
        for p in productos:
            mov = db.execute("""SELECT
                COALESCE(SUM(CASE WHEN tipo='ENTRADA' THEN cantidad ELSE 0 END),0) entradas,
                COALESCE(SUM(CASE WHEN tipo='SALIDA' THEN cantidad ELSE 0 END),0) salidas
                FROM movimientos WHERE producto_id=? AND fecha BETWEEN ? AND ?""",
                (p["id"], inicio_dt, fin_dt)).fetchone()
            db.execute("""INSERT INTO detalle_reportes
                (reporte_id,producto_id,codigo,nombre,categoria,stock,entradas,salidas)
                VALUES(?,?,?,?,?,?,?,?)""",
                (reporte_id,p["id"],p["codigo"],p["nombre"],p["categoria"],p["stock"],
                 mov["entradas"],mov["salidas"]))
    return reporte_id, fecha_inicio.isoformat(), fecha_fin.isoformat()

def detalle_reporte(reporte_id):
    with conectar() as db:
        return db.execute("SELECT * FROM detalle_reportes WHERE reporte_id=? ORDER BY categoria,nombre",
                          (reporte_id,)).fetchall()

def exportar_excel(ruta):
    try:
        from openpyxl import Workbook
        from openpyxl.styles import Font
    except ImportError:
        raise RuntimeError("Falta openpyxl. Instale las dependencias con: pip install -r requirements.txt")
    with conectar() as db:
        productos = db.execute("""SELECT codigo,nombre,categoria,tipo,marca,color,talla,
            precio_compra,precio_venta,stock,stock_minimo FROM productos WHERE activo=1
            ORDER BY categoria,nombre""").fetchall()
        movimientos = db.execute("""SELECT m.fecha,p.codigo,p.nombre,m.tipo,m.cantidad,
            m.stock_resultante,m.detalle FROM movimientos m JOIN productos p ON p.id=m.producto_id
            ORDER BY m.id DESC""").fetchall()
    if not productos and not movimientos:
        raise ValueError("No hay información para exportar.")
    wb = Workbook()
    ws = wb.active
    ws.title = "Inventario"
    ws.append(["Código","Producto","Categoría","Tipo","Marca","Color","Talla",
               "Precio compra","Precio venta","Stock","Stock mínimo"])
    for fila in productos:
        ws.append(list(fila))
    for c in ws[1]:
        c.font = Font(bold=True)
    wm = wb.create_sheet("Movimientos")
    wm.append(["Fecha","Código","Producto","Tipo","Cantidad","Stock resultante","Detalle"])
    for fila in movimientos:
        valores = list(fila)
        valores[0] = formatear_fecha_peruana(valores[0])
        wm.append(valores)
    for c in wm[1]:
        c.font = Font(bold=True)
    destino = Path(ruta)
    destino.parent.mkdir(parents=True, exist_ok=True)
    wb.save(destino)
    return str(destino)
