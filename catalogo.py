from datos.base_datos import conectar
from logica_negocio.validaciones import (
    validar_nombre_producto, validar_codigo, validar_categoria, validar_tipo, validar_marca, validar_talla, validar_precios,
    entero_no_negativo
)

def importar_catalogo_excel(ruta):
    """Lee un catálogo .xlsx, valida cada fila y guarda productos nuevos en SQLite.

    Columnas requeridas: codigo, nombre, categoria, tipo, marca, talla,
    precio_compra y precio_venta. El stock inicial siempre es 0.
    """
    from pathlib import Path
    from openpyxl import load_workbook
    from decimal import Decimal
    from openpyxl.utils.exceptions import InvalidFileException

    archivo = Path(ruta).expanduser()
    if not archivo.is_file():
        raise ValueError("No se encontró el archivo indicado.")
    if archivo.suffix.lower() != ".xlsx":
        raise ValueError("Seleccione un archivo de Excel con extensión .xlsx.")

    try:
        libro = load_workbook(archivo, read_only=True, data_only=True)
    except (InvalidFileException, OSError, ValueError) as error:
        raise ValueError("No se pudo leer el Excel. Verifique que sea un archivo .xlsx válido.") from error

    hoja = libro.active
    filas = hoja.iter_rows(values_only=True)
    encabezados = next(filas, None)
    if not encabezados:
        libro.close()
        raise ValueError("El Excel está vacío o no contiene encabezados.")

    normalizar = lambda x: str(x or "").strip().casefold().replace(" ", "_")
    alias = {
        "codigo": "codigo", "código": "codigo", "codigo_de_barras": "codigo", "código_de_barras": "codigo",
        "nombre": "nombre", "modelo": "nombre", "categoria": "categoria", "categoría": "categoria",
        "tipo": "tipo", "marca": "marca", "talla": "talla",
        "precio_compra": "precio_compra", "precio_de_compra": "precio_compra",
        "precio_venta": "precio_venta", "precio_de_venta": "precio_venta",
        "stock_minimo": "stock_minimo", "stock_mínimo": "stock_minimo"
    }
    columnas = {alias.get(normalizar(valor), normalizar(valor)): i for i, valor in enumerate(encabezados)}
    requeridas = ("codigo", "nombre", "categoria", "tipo", "marca", "talla", "precio_compra", "precio_venta")
    faltantes = [campo for campo in requeridas if campo not in columnas]
    if faltantes:
        libro.close()
        raise ValueError("Faltan columnas obligatorias en el Excel: " + ", ".join(faltantes))

    importados = 0
    errores = []
    with conectar() as db:
        for numero_fila, fila in enumerate(filas, start=2):
            if not fila or all(valor is None or str(valor).strip() == "" for valor in fila):
                continue
            try:
                dato = lambda campo, defecto=None: fila[columnas[campo]] if campo in columnas and columnas[campo] < len(fila) else defecto
                codigo = validar_codigo(dato("codigo"))
                nombre = validar_nombre_producto(dato("nombre"))
                categoria = validar_categoria(dato("categoria"))
                tipo = validar_tipo(dato("tipo"), categoria)
                marca = validar_marca(dato("marca"), categoria)
                talla = validar_talla(dato("talla"), categoria)
                compra, venta = validar_precios(dato("precio_compra"), dato("precio_venta"), categoria)
                minimo = entero_no_negativo(dato("stock_minimo", 3) or 3, "Stock mínimo")
                existe = db.execute("SELECT 1 FROM productos WHERE codigo=?", (codigo,)).fetchone()
                if existe:
                    raise ValueError("El código ya existe en la base de datos.")
                db.execute("""INSERT INTO productos
                    (codigo,nombre,categoria,tipo,marca,color,talla,precio_compra,precio_venta,stock,stock_minimo)
                    VALUES(?,?,?,?,?,?,?,?,?,0,?)""",
                    (codigo,nombre,categoria,tipo,marca,"",talla,compra,venta,minimo))
                importados += 1
            except Exception as error:
                errores.append(f"Fila {numero_fila}: {error}")
    libro.close()
    return importados, errores

def buscar_producto(codigo):
    codigo = validar_codigo(codigo)
    with conectar() as db:
        return db.execute("SELECT * FROM productos WHERE codigo=? AND activo=1",
                          (codigo,)).fetchone()

def listar_productos(solo_activos=True):
    with conectar() as db:
        consulta = "SELECT * FROM productos"
        if solo_activos:
            consulta += " WHERE activo=1"
        consulta += " ORDER BY categoria,nombre,talla"
        return db.execute(consulta).fetchall()

def actualizar_precios(codigo, compra, venta):
    with conectar() as db:
        producto = db.execute("SELECT categoria FROM productos WHERE codigo=? AND activo=1", (codigo,)).fetchone()
        if producto is None:
            raise ValueError("Producto no encontrado.")
        compra, venta = validar_precios(compra, venta, producto["categoria"])
        db.execute("UPDATE productos SET precio_compra=?, precio_venta=? WHERE codigo=? AND activo=1",
                   (compra, venta, codigo))
