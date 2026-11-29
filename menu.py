from pathlib import Path
from datos.base_datos import inicializar_base_datos
from logica_negocio.autenticacion import (
    crear_administrador_inicial, iniciar_sesion, crear_usuario, cambiar_clave
)
from logica_negocio.catalogo import importar_catalogo_excel, buscar_producto, listar_productos
from logica_negocio.inventario import recibir_mercaderia, registrar_venta, conteo_fisico, consultar_kardex
from logica_negocio.reportes import (
    generar_reporte_semanal, detalle_reporte, exportar_excel
)
from logica_negocio.validaciones import (
    CATEGORIAS, TIPOS_POR_CATEGORIA, MARCAS_POR_CATEGORIA, TALLAS_ROPA, TALLAS_CALZADO, TALLAS_ACCESORIOS, validar_nombre_archivo, validar_codigo, entero_positivo, formatear_fecha_peruana
)


def pedir(texto):
    return input(texto).strip()


def pedir_clave(texto):
    """Lee una contraseña mostrando un punto por cada carácter escrito."""
    import sys
    if not sys.stdin.isatty():
        return input(texto)
    print(texto, end="", flush=True)
    caracteres = []
    if sys.platform == "win32":
        import msvcrt
        while True:
            tecla = msvcrt.getwch()
            if tecla in ("\r", "\n"):
                print()
                break
            if tecla == "\003":
                raise KeyboardInterrupt
            if tecla == "\b":
                if caracteres:
                    caracteres.pop()
                    print("\b \b", end="", flush=True)
            elif tecla in ("\x00", "\xe0"):
                msvcrt.getwch()
            else:
                caracteres.append(tecla)
                print("•", end="", flush=True)
    else:
        import termios, tty
        fd = sys.stdin.fileno()
        anterior = termios.tcgetattr(fd)
        try:
            tty.setraw(fd)
            while True:
                tecla = sys.stdin.read(1)
                if tecla in ("\r", "\n"):
                    print()
                    break
                if tecla in ("\x7f", "\b"):
                    if caracteres:
                        caracteres.pop()
                        print("\b \b", end="", flush=True)
                elif tecla == "\x03":
                    raise KeyboardInterrupt
                else:
                    caracteres.append(tecla)
                    print("•", end="", flush=True)
        finally:
            termios.tcsetattr(fd, termios.TCSADRAIN, anterior)
    return "".join(caracteres)


def importar_catalogo_interactivo():
    print("\nIMPORTAR CATÁLOGO DESDE EXCEL")
    print("El archivo debe ser .xlsx y contener estas columnas:")
    print("codigo | nombre | categoria | tipo | marca | talla | precio_compra | precio_venta")
    print("También puede incluir stock_minimo. Los productos se importan con stock inicial 0.")
    ruta = pedir("Ruta del archivo Excel: ").strip().strip('"')
    importados, errores = importar_catalogo_excel(ruta)
    print(f"\nProductos importados correctamente: {importados}")
    print(f"Filas omitidas por errores o códigos repetidos: {len(errores)}")
    for error in errores:
        print("-", error)


def elegir_lista(titulo, opciones):
    print(f"\n{titulo}")
    for i, opcion in enumerate(opciones, 1):
        print(f"{i}. {opcion}")
    seleccion = pedir("Seleccione el número de la opción: ")
    if not seleccion.isdigit() or not 1 <= int(seleccion) <= len(opciones):
        raise ValueError("Selección no válida. Elija uno de los números mostrados.")
    return opciones[int(seleccion) - 1]


def mostrar_producto(p):
    print(f"\nCódigo: {p['codigo']} | {p['nombre']} | {p['categoria']} | {p['tipo']}")
    print(f"Marca: {p['marca']} | Talla: {p['talla']}")
    print(f"Compra: S/ {p['precio_compra']:.2f} | Venta: S/ {p['precio_venta']:.2f}")
    print(f"Stock: {p['stock']} | Stock mínimo: {p['stock_minimo']}")


def registrar_venta_interactiva(usuario_id):
    items = []
    print("\nREGISTRO DE VENTA")
    print("Ingrese el código de barras de 13 dígitos del producto que desea vender.")
    print("Después ingrese la cantidad. Puede agregar varios productos.")
    print("Presione ENTER sin escribir un código cuando haya terminado.")
    while True:
        codigo = pedir("\nCódigo de barras: ")
        if not codigo:
            break
        codigo = validar_codigo(codigo)
        producto = buscar_producto(codigo)
        if not producto:
            print("No se encontró ese producto. Verifique el código e inténtelo nuevamente.")
            continue
        mostrar_producto(producto)
        cantidad = pedir("¿Cuántas unidades desea vender? (1 a 200): ")
        cantidad = entero_positivo(cantidad, "Cantidad vendida", 200)
        if cantidad > producto["stock"]:
            print(f"Stock insuficiente. Solo hay {producto['stock']} unidades disponibles.")
            continue
        items.append((codigo, cantidad))
        print("Producto agregado a la venta.")
    if not items:
        print("No se agregó ningún producto. La venta no se registró.")
        return
    confirmar = pedir("¿Desea confirmar la venta? (S/N): ").upper()
    if confirmar == "S":
        venta_id, total = registrar_venta(items, usuario_id)
        print(f"Venta #{venta_id} registrada. Total: S/ {total:.2f}")
    else:
        print("Venta cancelada. No se descontó stock.")


def menu_admin(usuario):
    while True:
        print("""
========== ADMINISTRACIÓN PEAK ==========
1. Importar catálogo desde Excel
2. Consultar/buscar producto
3. Listar catálogo
4. Recibir mercadería
5. Registrar venta
6. Conteo físico y ajuste
7. Consultar kárdex
8. Generar reporte semanal
9. Exportar a Excel
10. Crear cuenta de empleado
11. Cambiar mi contraseña
0. Cerrar sesión
""")
        op = pedir("Seleccione: ")
        try:
            if op == "1":
                importar_catalogo_interactivo()
            elif op == "2":
                p = buscar_producto(pedir("Escanee o escriba el código de 13 dígitos: "))
                if p: mostrar_producto(p)
                else: print("No se encontró el producto.")
            elif op == "3":
                filas = listar_productos()
                for p in filas: mostrar_producto(p)
                print(f"\nTotal de variantes activas: {len(filas)}")
            elif op == "4":
                codigo = pedir("Escanee/escriba el código de 13 dígitos: ")
                p = buscar_producto(codigo)
                if not p: raise ValueError("Producto no registrado.")
                mostrar_producto(p)
                cantidad = pedir("Cantidad recibida (máximo 100): ")
                recibir_mercaderia(codigo, cantidad, usuario["id"])
                print("Recepción registrada correctamente.")
            elif op == "5":
                registrar_venta_interactiva(usuario["id"])
            elif op == "6":
                codigo = pedir("Código de barras (13 dígitos): ")
                p = buscar_producto(codigo)
                if not p: raise ValueError("Producto no registrado.")
                mostrar_producto(p)
                real = pedir("Cantidad contada físicamente (0 a 200): ")
                print(conteo_fisico(codigo, real, usuario["id"]))
            elif op == "7":
                codigo = pedir("Código específico de 13 dígitos (ENTER para ver todos): ") or None
                for m in consultar_kardex(codigo):
                    print(f"{formatear_fecha_peruana(m['fecha'])} | {m['codigo']} | {m['nombre']} | {m['tipo']} "
                          f"| Cant.: {m['cantidad']} | Stock: {m['stock_resultante']} "
                          f"| {m['detalle']} | Usuario: {m['usuario']}")
            elif op == "8":
                rid, ini, fin = generar_reporte_semanal()
                print(f"Reporte semanal N.º {rid} guardado para {ini} al {fin}.")
                for d in detalle_reporte(rid):
                    print(f"{d['codigo']} | {d['nombre']} | Stock: {d['stock']} "
                          f"| Entradas: {d['entradas']} | Salidas: {d['salidas']}")
            elif op == "9":
                nombre = validar_nombre_archivo(pedir("Nombre del archivo (máximo 40 caracteres, ej. inventario.xlsx): "))
                destino = Path(__file__).resolve().parent.parent / "exportaciones" / nombre
                if destino.exists() and pedir("El archivo existe. ¿Reemplazar? (S/N): ").upper() != "S":
                    print("Exportación cancelada.")
                else:
                    print("Archivo creado:", exportar_excel(destino))
            elif op == "10":
                usuario_nuevo = pedir("Nuevo usuario: ")
                clave = pedir_clave("Contraseña (8 a 64 caracteres): ")
                crear_usuario(usuario_nuevo, clave, "empleado")
                print("Cuenta de empleado creada.")
            elif op == "11":
                actual = pedir_clave("Contraseña actual (la misma que usa para iniciar sesión): ")
                nueva = pedir_clave("Nueva contraseña (8 a 64 caracteres): ")
                cambiar_clave(usuario["id"], actual, nueva)
                print("Contraseña actualizada.")
            elif op == "0":
                break
            else:
                print("Opción no válida.")
        except (ValueError, RuntimeError, OSError) as error:
            print("No se pudo completar la operación:", error)
        except Exception as error:
            print("Ocurrió un error inesperado. No se confirmó la operación:", error)


def menu_empleado(usuario):
    while True:
        print("""
============== PEAK ==============
1. Consultar producto
2. Listar inventario
3. Recibir mercadería
4. Registrar venta
5. Consultar kárdex
6. Cambiar contraseña
0. Cerrar sesión
""")
        op = pedir("Seleccione: ")
        try:
            if op == "1":
                p = buscar_producto(pedir("Código de barras (13 dígitos): "))
                if p: mostrar_producto(p)
                else: print("Producto no encontrado.")
            elif op == "2":
                for p in listar_productos(): mostrar_producto(p)
            elif op == "3":
                codigo = pedir("Código de barras (13 dígitos): ")
                cantidad = pedir("Cantidad (máximo 100): ")
                recibir_mercaderia(codigo, cantidad, usuario["id"])
                print("Recepción registrada.")
            elif op == "4":
                registrar_venta_interactiva(usuario["id"])
            elif op == "5":
                for m in consultar_kardex():
                    print(f"{formatear_fecha_peruana(m['fecha'])} | {m['codigo']} | {m['tipo']} | {m['cantidad']} | Stock {m['stock_resultante']}")
            elif op == "6":
                cambiar_clave(usuario["id"], pedir_clave("Contraseña actual (la misma del inicio de sesión): "), pedir_clave("Nueva contraseña (8 a 64 caracteres): "))
                print("Contraseña actualizada.")
            elif op == "0":
                break
            else: print("Opción no válida.")
        except (ValueError, RuntimeError, OSError) as error:
            print("No se pudo completar la operación:", error)


def ejecutar():
    inicializar_base_datos()
    administrador_creado = crear_administrador_inicial()
    print("========================================")
    print("       SISTEMA DE INVENTARIO PEAK")
    print("========================================")
    if administrador_creado:
        print("Cuenta inicial creada: usuario admin | contraseña temporal PeakAdmin2026!")
        print("Cambie esta contraseña desde el menú después de ingresar.")
    intentos = 0
    while intentos < 5:
        usuario = pedir("\nUsuario: ")
        clave = pedir_clave("Contraseña: ")
        cuenta = iniciar_sesion(usuario, clave)
        if cuenta:
            print(f"\nBienvenido/a, {cuenta['usuario']}.")
            if cuenta["rol"] == "admin": menu_admin(cuenta)
            else: menu_empleado(cuenta)
            return
        intentos += 1
        print(f"Credenciales incorrectas. Intento {intentos} de 5.")
    print("Se alcanzó el máximo de intentos. Cierre y vuelva a ejecutar el programa más tarde.")
