import hashlib
import hmac
import secrets
from datos.base_datos import conectar
from logica_negocio.validaciones import texto_obligatorio

def _crear_hash(clave, salt=None):
    salt = salt or secrets.token_hex(16)
    clave_hash = hashlib.pbkdf2_hmac(
        "sha256", clave.encode("utf-8"), salt.encode("utf-8"), 200_000
    ).hex()
    return clave_hash, salt

def crear_administrador_inicial():
    with conectar() as db:
        existe = db.execute("SELECT 1 FROM usuarios LIMIT 1").fetchone()
        if not existe:
            clave_hash, salt = _crear_hash("PeakAdmin2026!")
            db.execute(
                "INSERT INTO usuarios(usuario, clave_hash, salt, rol) VALUES(?,?,?,'admin')",
                ("admin", clave_hash, salt)
            )
            return True
    return False

def iniciar_sesion(usuario, clave):
    usuario = texto_obligatorio(usuario, "usuario", 20)
    with conectar() as db:
        fila = db.execute(
            "SELECT * FROM usuarios WHERE usuario=? AND activo=1", (usuario,)
        ).fetchone()
    if not fila:
        return None
    esperado, _ = _crear_hash(clave, fila["salt"])
    if hmac.compare_digest(esperado, fila["clave_hash"]):
        return dict(fila)
    return None

def crear_usuario(usuario, clave, rol="empleado"):
    usuario = texto_obligatorio(usuario, "usuario", 20)
    if len(usuario) < 4 or " " in usuario:
        raise ValueError("El usuario debe tener entre 4 y 20 caracteres y no contener espacios.")
    if len(clave) < 8 or len(clave) > 64 or not clave.strip():
        raise ValueError("La contraseña debe tener entre 8 y 64 caracteres.")
    if rol not in ("admin", "empleado"):
        raise ValueError("Rol no válido.")
    clave_hash, salt = _crear_hash(clave)
    with conectar() as db:
        db.execute(
            "INSERT INTO usuarios(usuario, clave_hash, salt, rol) VALUES(?,?,?,?)",
            (usuario, clave_hash, salt, rol)
        )

def cambiar_clave(usuario_id, clave_actual, clave_nueva):
    with conectar() as db:
        fila = db.execute("SELECT * FROM usuarios WHERE id=?", (usuario_id,)).fetchone()
        if not fila:
            raise ValueError("Usuario no encontrado.")
        actual, _ = _crear_hash(clave_actual, fila["salt"])
        if not hmac.compare_digest(actual, fila["clave_hash"]):
            raise ValueError("La contraseña actual no coincide.")
        if len(clave_nueva) < 8 or len(clave_nueva) > 64 or not clave_nueva.strip():
            raise ValueError("La nueva contraseña debe tener entre 8 y 64 caracteres.")
        nuevo_hash, salt = _crear_hash(clave_nueva)
        db.execute("UPDATE usuarios SET clave_hash=?, salt=? WHERE id=?",
                   (nuevo_hash, salt, usuario_id))
