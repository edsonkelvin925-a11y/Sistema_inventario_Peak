import re
from decimal import Decimal, InvalidOperation

MAX_RECEPCION = 100
MAX_STOCK = 200
LIMITES_PRECIO = {
    "Torso superior": (Decimal("20.00"), Decimal("250.00")),
    "Torso inferior": (Decimal("20.00"), Decimal("250.00")),
    "Calzado": (Decimal("120.00"), Decimal("500.00")),
    "Accesorios": (Decimal("5.00"), Decimal("150.00")),
}
TALLAS_ROPA = ("XS", "S", "M", "L", "XL", "XXL")
TALLAS_CALZADO = tuple(str(n) for n in range(34, 43))
TALLAS_ACCESORIOS = ("Única",)
CATEGORIAS = ("Torso superior", "Torso inferior", "Calzado", "Accesorios")
MARCAS_PEAK = ("PEAK",)
MARCAS_CALZADO = ("PEAK", "Adidas", "Jordan", "Nike")
MARCAS_POR_CATEGORIA = {
    "Torso superior": MARCAS_PEAK,
    "Torso inferior": MARCAS_PEAK,
    "Calzado": MARCAS_CALZADO,
    "Accesorios": MARCAS_PEAK,
}
TIPOS_POR_CATEGORIA = {
    "Torso superior": ("Polo", "Camiseta", "Casaca", "Sudadera"),
    "Torso inferior": ("Short", "Pantalón", "Jogger"),
    "Calzado": ("Zapatillas" ,),
    "Accesorios": ("Gorra", "Medias", "Muñequeras", "Rodilleras", "Balón"),
}


def texto_obligatorio(valor, campo, maximo=50):
    valor = str(valor).strip()
    if not valor:
        raise ValueError(f"El campo {campo} es obligatorio.")
    if len(valor) > maximo:
        raise ValueError(f"El campo {campo} no puede superar {maximo} caracteres.")
    return valor


def validar_nombre_producto(nombre):
    nombre = str(nombre).strip()
    if not nombre:
        raise ValueError("El nombre/modelo es obligatorio.")
    if len(nombre) > 100:
        raise ValueError("El nombre del producto no puede superar 100 caracteres.")
    if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÜüÑñ0-9 ]+", nombre):
        raise ValueError("El nombre/modelo solo admite letras, números y espacios.")
    return nombre


def validar_talla(talla, categoria):
    recibida = str(talla).strip().upper()
    if categoria in ("Torso superior", "Torso inferior"):
        opciones = TALLAS_ROPA
    elif categoria == "Calzado":
        opciones = TALLAS_CALZADO
    else:
        opciones = TALLAS_ACCESORIOS
    for opcion in opciones:
        if recibida == opcion.upper():
            return opcion
    raise ValueError("Talla no válida. Opciones: " + ", ".join(opciones))


def validar_codigo(codigo):
    codigo = str(codigo).strip()
    if not re.fullmatch(r"\d{13}", codigo):
        raise ValueError("El código de barras debe tener exactamente 13 dígitos numéricos.")
    return codigo


def entero_positivo(valor, campo, maximo):
    try:
        numero = int(str(valor).strip())
    except (ValueError, TypeError):
        raise ValueError(f"{campo}: ingrese un número entero.")
    if numero < 1 or numero > maximo:
        raise ValueError(f"{campo}: debe estar entre 1 y {maximo}.")
    return numero


def entero_no_negativo(valor, campo, maximo=MAX_STOCK):
    try:
        numero = int(str(valor).strip())
    except (ValueError, TypeError):
        raise ValueError(f"{campo}: ingrese un número entero.")
    if numero < 0 or numero > maximo:
        raise ValueError(f"{campo}: debe estar entre 0 y {maximo}.")
    return numero


def validar_precios(compra, venta, categoria):
    try:
        compra = Decimal(str(compra).strip())
        venta = Decimal(str(venta).strip())
    except (InvalidOperation, ValueError):
        raise ValueError("Los precios deben ser números válidos.")
    if not compra.is_finite() or not venta.is_finite():
        raise ValueError("Los precios no son válidos.")
    categoria = validar_categoria(categoria)
    minimo, maximo = LIMITES_PRECIO[categoria]
    if compra < minimo or venta < minimo:
        raise ValueError(f"Para {categoria}, los precios deben ser como mínimo S/ {minimo}.")
    if compra > maximo or venta > maximo:
        raise ValueError(f"Para {categoria}, el precio máximo permitido es S/ {maximo}.")
    if compra.as_tuple().exponent < -2 or venta.as_tuple().exponent < -2:
        raise ValueError("Los precios admiten como máximo dos decimales.")
    if venta <= compra:
        raise ValueError("El precio de venta debe ser mayor que el precio de compra.")
    return float(compra), float(venta)


def validar_categoria(categoria):
    recibida = str(categoria).strip().casefold()
    for valida in CATEGORIAS:
        if recibida == valida.casefold():
            return valida
    raise ValueError("Categoría no válida. Use: " + ", ".join(CATEGORIAS))


def validar_tipo(tipo, categoria):
    categoria = validar_categoria(categoria)
    recibida = str(tipo).strip().casefold()
    for valido in TIPOS_POR_CATEGORIA[categoria]:
        if recibida == valido.casefold():
            return valido
    raise ValueError(f"Tipo no válido para {categoria}. Opciones: " + ", ".join(TIPOS_POR_CATEGORIA[categoria]))


def validar_marca(marca, categoria):
    categoria = validar_categoria(categoria)
    opciones = MARCAS_POR_CATEGORIA[categoria]
    recibida = str(marca).strip().casefold()
    for valida in opciones:
        if recibida == valida.casefold():
            return valida
    raise ValueError(f"Marca no válida para {categoria}. Opciones: " + ", ".join(opciones))


def formatear_fecha_peruana(fecha):
    """Convierte fechas ISO de SQLite a DD/MM/AAAA (y hora si existe)."""
    from datetime import datetime, date
    valor = str(fecha).strip()
    try:
        if "T" in valor or " " in valor:
            momento = datetime.fromisoformat(valor.replace(" ", "T"))
            return momento.strftime("%d/%m/%Y %H:%M")
        return date.fromisoformat(valor).strftime("%d/%m/%Y")
    except ValueError:
        return valor



def validar_nombre_archivo(nombre):
    nombre = str(nombre).strip()
    if not nombre:
        nombre = "inventario.xlsx"
    if len(nombre) > 40:
        raise ValueError("El nombre del archivo no puede superar 40 caracteres.")
    if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñ0-9 _-]+(?:\.xlsx)?", nombre):
        raise ValueError("Use solo letras, números, espacios, guion o guion bajo en el nombre del archivo.")
    if not nombre.lower().endswith(".xlsx"):
        nombre += ".xlsx"
    return nombre