from datetime import date, datetime, timedelta
from functools import wraps
import json
import os
import re
import uuid

import mysql.connector
from dotenv import load_dotenv
from flask import Flask, request, render_template, jsonify
from database import conectar_bd
from flask_cors import CORS
from werkzeug.security import (generate_password_hash, check_password_hash)
from werkzeug.utils import secure_filename
from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    jwt_required,
    get_jwt_identity,
    get_jwt
)
 
# Carga las variables del archivo .env (JWT_SECRET_KEY)
load_dotenv(os.path.join(os.path.dirname(__file__), ".env"))

app = Flask(__name__)
CORS(app)
app.json.ensure_ascii = False

app.config["JWT_SECRET_KEY"] = os.getenv("JWT_SECRET_KEY")
if not app.config["JWT_SECRET_KEY"]:
    raise RuntimeError("NO SE ENCONTRO LA LLAVE JWT")
app.config["JWT_ACCESS_TOKEN_EXPIRES"] = timedelta(hours=8)   # el token dura 8 horas
jwt = JWTManager(app)

# Fotos de las hojas de vida: se guardan en static/fotos y se ven en
# http://127.0.0.1:5000/static/fotos/<nombre_del_archivo>
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024   # máximo 5 MB por envío
CARPETA_FOTOS = os.path.join(app.root_path, "static", "fotos")
EXTENSIONES_FOTO = {"png", "jpg", "jpeg", "gif", "webp"}


@app.errorhandler(413)
def archivo_muy_grande(error):
    return jsonify({"error": "La foto es muy pesada. El máximo es 5 MB"}), 413


# ---------------------------------------------------------
# Funciones de apoyo para validar
# ---------------------------------------------------------

def texto(valor):
    """Convierte cualquier valor a texto sin espacios a los lados ('' si viene vacío)."""
    return str(valor if valor is not None else "").strip()


def correo_valido(correo):
    return re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", correo) is not None


def calcular_edad(fecha):
    hoy = date.today()
    return hoy.year - fecha.year - ((hoy.month, hoy.day) < (fecha.month, fecha.day))
 
# Decorador: solo deja entrar a quien tenga ese rol dentro del token
def rol_requerido(rol):
    def decorador(funcion):
        @wraps(funcion)
        @jwt_required()
        def wrapper(*args, **kwargs):
            claims = get_jwt()
            if claims.get("rol", "").lower() != rol.lower():
                return jsonify({"mensaje": "No tiene permiso para acceder"}), 403
            return funcion(*args, **kwargs)
        return wrapper
    return decorador

@app.route("/probar")
def probar_data():
    conec = conectar_bd()
    if conec.is_connected():
        conec.close()
    return {"mensaje": "conexion ok"}

# =========================================================
# USUARIOS (tabla: usuarios)
# =========================================================

COLUMNAS_USUARIO = "id_usuario, nombre_usuario, correo, rol, estado, fecha_nacimiento, fecha_creacion"
ROLES = ("Administrador", "Instructor", "Aprendiz", "Reclutador")

def formatear_usuario(usuario):
    """Convierte las fechas a texto (AAAA-MM-DD) para que se vean bien en el JSON."""
    for campo, valor in usuario.items():
        if isinstance(valor, datetime):
            usuario[campo] = valor.strftime("%Y-%m-%d %H:%M:%S")
        elif isinstance(valor, date):
            usuario[campo] = valor.isoformat()
    return usuario

def listar_usuarios_bd():
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute(f"SELECT {COLUMNAS_USUARIO} FROM usuarios ORDER BY id_usuario DESC")
    usuarios = [formatear_usuario(u) for u in cursor.fetchall()]
    cursor.close()
    conec.close()
    return usuarios

@app.route("/api/registro-usuario", methods=["POST"])
def registro_usuario():
    datos = request.get_json(silent=True) or {}

    nombre_usuario = texto(datos.get("nombre_usuario"))
    correo = texto(datos.get("correo")).lower()
    password = datos.get("password") or ""
    fecha_nacimiento = texto(datos.get("fecha_nacimiento"))

    # La fecha de nacimiento es obligatoria porque en la tabla usuarios es NOT NULL
    faltantes = [campo for campo, valor in {
        "nombre_usuario": nombre_usuario,
        "correo": correo,
        "password": password,
        "fecha_nacimiento": fecha_nacimiento,
    }.items() if not valor]
    if faltantes:
        return {"error": "Faltan campos obligatorios", "campos": faltantes}, 400
    if not re.fullmatch(r"[A-Za-z0-9._-]{3,50}", nombre_usuario):
        return {"error": "El nombre de usuario debe tener de 3 a 50 caracteres, sin espacios (letras, números, punto, guion o guion bajo)"}, 400
    if len(correo) > 150 or not correo_valido(correo):
        return {"error": "El correo no es válido"}, 400
    if len(password) < 6:
        return {"error": "La contraseña debe tener mínimo 6 caracteres"}, 400
    try:
        nacimiento = datetime.strptime(fecha_nacimiento, "%Y-%m-%d").date()
    except ValueError:
        return {"error": "fecha_nacimiento debe tener el formato AAAA-MM-DD"}, 400
    if nacimiento > date.today():
        return {"error": "La fecha de nacimiento no puede ser futura"}, 400
    if calcular_edad(nacimiento) < 14:
        return {"error": "Debes tener mínimo 14 años para registrarte"}, 400

    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    
    try:
        cursor.execute("SELECT id_usuario FROM usuarios WHERE correo = %s", (correo,))
        if cursor.fetchone():
            return {"error": "Ese correo ya está registrado"}, 409

        cursor.execute("SELECT id_usuario FROM usuarios WHERE nombre_usuario = %s", (nombre_usuario,))
        if cursor.fetchone():
            return {"error": "Ese nombre de usuario ya existe"}, 409

        sql = """INSERT INTO usuarios(nombre_usuario, correo, password, fecha_nacimiento)
                 VALUES(%s, %s, %s, %s)"""
        cursor.execute(sql, (nombre_usuario, correo, generate_password_hash(password), fecha_nacimiento))
        conec.commit()
        id_generado = cursor.lastrowid

    except mysql.connector.IntegrityError as error:
        conec.rollback()
        if error.errno == 1062:
            return {"error": "El correo o el nombre de usuario ya están registrados"}, 409
        return {"error": "Error en la base de datos", "detalle": error.msg}, 400
    finally:
        cursor.close()
        conec.close()

    return {
        "mensaje": "Usuario registrado correctamente",
        "usuario": {
            "id_usuario": id_generado,
            "nombre_usuario": nombre_usuario,
            "correo": correo,
            "rol": "Aprendiz",
            "estado": "Activo",
            "fecha_nacimiento": fecha_nacimiento,
        },
    }, 201

@app.route("/api/login", methods=["POST"])
def login():
    datos = request.get_json(silent=True) or {}
    correo = (datos.get("correo") or "").strip().lower()
    password = datos.get("password") or ""

    if not correo or not password:
        return {"error": "Debes enviar correo y password"}, 400

    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    cursor.execute(f"SELECT {COLUMNAS_USUARIO}, password FROM usuarios WHERE correo = %s", (correo,))
    usuario = cursor.fetchone()
    cursor.close()
    conec.close()

    if usuario is None or not password_correcto(usuario["password"], password):
        return jsonify({"error": "Correo o contraseña incorrectos"}), 401
    if usuario["estado"] != "Activo":
        return jsonify({"error": "El usuario está inactivo"}), 403

    usuario.pop("password", None)

    token = create_access_token(
        identity=str(usuario["id_usuario"]),
        additional_claims={"rol": usuario["rol"], "correo": usuario["correo"]}
    )

    return {
        "mensaje": "Inicio de sesión exitoso",
        "access_token": token,
        "usuario": formatear_usuario(usuario)
    }, 200

@app.route("/api/perfil", methods=["GET"])
@jwt_required()
def perfil():
    id_usuario = get_jwt_identity()

    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute(f"SELECT {COLUMNAS_USUARIO} FROM usuarios WHERE id_usuario = %s", (id_usuario,))
    usuario = cursor.fetchone()
    cursor.close()
    conec.close()

    if not usuario:
        return {"mensaje": "Usuario no encontrado"}, 404
    return {"usuario": formatear_usuario(usuario)}

# Ruta protegida para Reclutadores: Ver lista de usuarios
@app.route("/api/reclutador/usuarios", methods=["GET"])
@rol_requerido("Reclutador")
def reclutador_usuarios():
    return {"usuarios": listar_usuarios_bd()}

# Ruta protegida para Reclutadores: Ver TODAS las hojas de vida
@app.route("/api/hojas-vida", methods=["GET"])
@rol_requerido("Reclutador")
def obtener_todas_hojas_vida():
    conec = conectar_bd()
    if not conec:
        return jsonify({"error": "error de conexion"}), 500

    cursor = conec.cursor(dictionary=True)
    try:
        cursor.execute("SELECT * FROM aprendices")
        hojas_vida = cursor.fetchall()
        return {"hojas_de_vida": hojas_vida}, 200
    finally:
        cursor.close()
        conec.close()

def password_correcto(hash_guardado, password):
    if "$" not in hash_guardado:
        import hashlib
        return hashlib.sha256(password.encode()).hexdigest() == hash_guardado
    return check_password_hash(hash_guardado, password)

@app.route("/api/usuarios", methods=["GET"])
def listar_usuarios():
    return {"usuarios": listar_usuarios_bd()}

@app.route("/api/usuarios/<int:id_usuario>", methods=["GET"])
def obtener_usuario(id_usuario):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute(f"SELECT {COLUMNAS_USUARIO} FROM usuarios WHERE id_usuario = %s", (id_usuario,))
    usuario = cursor.fetchone()
    cursor.close()
    conec.close()
    if not usuario:
        return {"mensaje": "Usuario no encontrado"}, 404
    return formatear_usuario(usuario)

# =========================================================
# APRENDICES (HOJAS DE VIDA)
# =========================================================

@app.route("/api/registrohv", methods=["POST"])
@jwt_required()
def registrohvida():
    """
    Guarda la hoja de vida COMPLETA en un solo paso:
    aprendices + informacion_academica + cursos + experiencias + habilidades + funciones.

    Acepta dos formatos:
      - multipart/form-data (lo que manda React): campo "datos" con el JSON y campo "foto" con la imagen
      - application/json (para probar en Postman sin foto)

    Si algo falla, se hace rollback y NO queda nada guardado a medias.
    """
    id_usuario = int(get_jwt_identity())
    claims = get_jwt()

    if claims.get("rol", "").lower() != "aprendiz":
        return {"error": "Solo los aprendices pueden registrar hoja de vida"}, 403

    # 1. Leer los datos
    foto = None
    if "datos" in request.form:
        try:
            datos = json.loads(request.form.get("datos") or "{}")
        except ValueError:
            return {"error": "El campo 'datos' no es un JSON válido"}, 400
        foto = request.files.get("foto")
        if foto is not None and foto.filename == "":
            foto = None
    else:
        datos = request.get_json(silent=True) or {}

    if not isinstance(datos, dict):
        return {"error": "Formato de datos no válido"}, 400

    # 2. Validar
    hoja, errores = validar_hoja_vida(datos)
    extension = ""
    if foto is not None:
        extension = foto.filename.rsplit(".", 1)[-1].lower() if "." in foto.filename else ""
        if extension not in EXTENSIONES_FOTO:
            errores.append("La foto debe ser una imagen (png, jpg, jpeg, gif o webp)")
    if errores:
        return {"error": errores[0], "errores": errores}, 400

    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    ruta_foto_disco = None
    try:
        # 3. Un usuario solo puede tener una hoja de vida
        cursor.execute("SELECT id_aprendiz FROM aprendices WHERE id_usuario = %s", (id_usuario,))
        if cursor.fetchone():
            return {"error": "Ya registraste tu hoja de vida"}, 409

        cursor.execute("SELECT id_aprendiz FROM aprendices WHERE correo = %s", (hoja["correo"],))
        if cursor.fetchone():
            return {"error": "Ese correo ya está registrado en otra hoja de vida"}, 409

        # 4. Guardar la foto en static/fotos con un nombre único
        nombre_foto = None
        if foto is not None:
            os.makedirs(CARPETA_FOTOS, exist_ok=True)
            base = secure_filename(foto.filename.rsplit(".", 1)[0]) or "foto"
            nombre_archivo = f"{id_usuario}_{uuid.uuid4().hex[:8]}_{base[:40]}.{extension}"
            ruta_foto_disco = os.path.join(CARPETA_FOTOS, nombre_archivo)
            foto.save(ruta_foto_disco)
            nombre_foto = f"fotos/{nombre_archivo}"

        # 5. Datos personales (tabla aprendices)
        cursor.execute(
            """INSERT INTO aprendices(nombre, edad, ciudad, correo, foto, programa, ficha, jornada, id_usuario)
               VALUES(%s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (hoja["nombre"], hoja["edad"], hoja["ciudad"], hoja["correo"], nombre_foto,
             hoja["programa"], hoja["ficha"], hoja["jornada"], id_usuario)
        )
        id_aprendiz = cursor.lastrowid

        # 6. Información académica + cursos
        cursor.execute(
            """INSERT INTO informacion_academica(id_aprendiz, nivel, titulo, institucion, graduacion)
               VALUES(%s, %s, %s, %s, %s)""",
            (id_aprendiz, hoja["nivel"], hoja["titulo"], hoja["institucion"], hoja["graduacion"])
        )
        id_academico = cursor.lastrowid
        for curso in hoja["cursos"]:
            cursor.execute("INSERT INTO cursos(id_academico, nombre_curso) VALUES(%s, %s)",
                           (id_academico, curso))

        # 7. Experiencias + habilidades + funciones
        for exp in hoja["experiencias"]:
            cursor.execute(
                "INSERT INTO experiencias(id_aprendiz, empresa, cargo, tiempo) VALUES(%s, %s, %s, %s)",
                (id_aprendiz, exp["empresa"], exp["cargo"], exp["tiempo"])
            )
            id_experiencia = cursor.lastrowid
            for habilidad in exp["habilidades"]:
                cursor.execute("INSERT INTO habilidades(id_experiencia, nombre_habilidad) VALUES(%s, %s)",
                               (id_experiencia, habilidad))
            for funcion in exp["funciones"]:
                cursor.execute("INSERT INTO funciones(id_experiencia, nombre_funcion) VALUES(%s, %s)",
                               (id_experiencia, funcion))

        conec.commit()

    except mysql.connector.Error as error:
        conec.rollback()
        if ruta_foto_disco and os.path.exists(ruta_foto_disco):
            os.remove(ruta_foto_disco)
        if error.errno == 1062:
            return {"error": "Ya existe una hoja de vida con esos datos (correo o usuario repetido)"}, 409
        return {"error": "Error en la base de datos", "detalle": error.msg}, 500
    finally:
        cursor.close()
        conec.close()

    return {"mensaje": "Hoja de vida guardada correctamente", "id_aprendiz": id_aprendiz}, 201


def validar_hoja_vida(datos):
    """Revisa todos los campos y devuelve (datos_limpios, lista_de_errores)."""
    errores = []

    def obligatorio(campo, nombre_bonito, maximo):
        valor = texto(datos.get(campo))
        if not valor:
            errores.append(f"El campo '{nombre_bonito}' es obligatorio")
        elif len(valor) > maximo:
            errores.append(f"El campo '{nombre_bonito}' admite máximo {maximo} caracteres")
        return valor

    def lista_de_textos(valor, nombre_bonito, maximo):
        if valor is None:
            return []
        if not isinstance(valor, list):
            errores.append(f"'{nombre_bonito}' debe ser una lista")
            return []
        limpios = [texto(v) for v in valor if texto(v)]
        for v in limpios:
            if len(v) > maximo:
                errores.append(f"Cada elemento de '{nombre_bonito}' admite máximo {maximo} caracteres")
                break
        return limpios

    hoja = {
        "nombre": obligatorio("nombre", "Nombre completo", 150),
        "ciudad": obligatorio("ciudad", "Ciudad", 100),
        "correo": obligatorio("correo", "Correo", 150).lower(),
        "programa": obligatorio("programa", "Programa de formación", 150),
        "nivel": obligatorio("nivel", "Nivel educativo", 100),
        "titulo": obligatorio("titulo", "Título", 150),
        "institucion": obligatorio("institucion", "Institución", 150),
        "jornada": texto(datos.get("jornada")) or "Mañana",
    }

    if hoja["correo"] and not correo_valido(hoja["correo"]):
        errores.append("El correo no es válido")

    edad = texto(datos.get("edad"))
    if not edad.isdigit() or not 14 <= int(edad) <= 100:
        errores.append("La edad debe ser un número entre 14 y 100")
    hoja["edad"] = int(edad) if edad.isdigit() else None

    ficha = texto(datos.get("ficha"))
    if not ficha.isdigit() or len(ficha) > 10 or int(ficha) > 2147483647:
        errores.append("La ficha debe ser un número (máximo 10 dígitos)")
    hoja["ficha"] = int(ficha) if ficha.isdigit() else None

    if hoja["jornada"] not in ("Mañana", "Tarde", "Noche", "Mixta"):
        errores.append("La jornada debe ser Mañana, Tarde, Noche o Mixta")

    graduacion = texto(datos.get("graduacion"))
    if not re.fullmatch(r"\d{4}", graduacion) or not 1950 <= int(graduacion) <= date.today().year + 6:
        errores.append("El año de graduación debe ser un año válido (4 dígitos)")
    hoja["graduacion"] = graduacion

    hoja["cursos"] = lista_de_textos(datos.get("cursos"), "Cursos", 150)
    if not hoja["cursos"]:
        errores.append("Debes agregar al menos un curso")

    hoja["experiencias"] = []
    experiencias = datos.get("experiencias") or []
    if not isinstance(experiencias, list):
        errores.append("'experiencias' debe ser una lista")
        experiencias = []
    for numero, exp in enumerate(experiencias, start=1):
        if not isinstance(exp, dict):
            errores.append(f"La experiencia {numero} no tiene un formato válido")
            continue
        empresa, cargo, tiempo = texto(exp.get("empresa")), texto(exp.get("cargo")), texto(exp.get("tiempo"))
        if not empresa or not cargo:
            errores.append(f"La experiencia {numero} necesita empresa y cargo")
        if len(empresa) > 150 or len(cargo) > 150 or len(tiempo) > 50:
            errores.append(f"La experiencia {numero} tiene textos demasiado largos")
        hoja["experiencias"].append({
            "empresa": empresa,
            "cargo": cargo,
            "tiempo": tiempo or None,
            "habilidades": lista_de_textos(exp.get("habilidades"), "Habilidades", 100),
            "funciones": lista_de_textos(exp.get("funciones"), "Funciones", 150),
        })

    return hoja, errores

# Ruta para que el aprendiz consulte su propia hoja de vida completa
@app.route("/api/mi-hoja-vida", methods=["GET"])
@jwt_required()
def mi_hoja_vida():
    id_usuario = get_jwt_identity()
    claims = get_jwt()

    if claims.get("rol", "").lower() != "aprendiz":
        return {"mensaje": "Consulta exclusiva para aprendices"}, 403

    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    cursor.execute("SELECT * FROM aprendices WHERE id_usuario = %s", (id_usuario,))
    aprendiz = cursor.fetchone()
    if not aprendiz:
        cursor.close()
        conec.close()
        return {"mensaje": "No se encontró la hoja de vida para este usuario"}, 404

    id_aprendiz = aprendiz["id_aprendiz"]

    cursor.execute("SELECT * FROM informacion_academica WHERE id_aprendiz = %s", (id_aprendiz,))
    estudio = cursor.fetchone()

    if estudio:
        cursor.execute("SELECT * FROM cursos WHERE id_academico = %s", (estudio["id_academico"],))
        estudio["cursos"] = cursor.fetchall()

    cursor.execute("SELECT * FROM experiencias WHERE id_aprendiz = %s", (id_aprendiz,))
    experiencias = cursor.fetchall()

    for exp in experiencias:
        cursor.execute("SELECT * FROM habilidades WHERE id_experiencia = %s", (exp["id_experiencia"],))
        exp["habilidades"] = cursor.fetchall()
        
        cursor.execute("SELECT * FROM funciones WHERE id_experiencia = %s", (exp["id_experiencia"],))
        exp["funciones"] = cursor.fetchall()

    cursor.close()
    conec.close()

    aprendiz["informacion_academica"] = estudio
    aprendiz["experiencias"] = experiencias

    return aprendiz, 200

# =========================================================
# INFORMACIÓN ACADÉMICA (tabla: informacion_academica)
# =========================================================

@app.route("/api/aprendices/<int:id_aprendiz>/estudios", methods=["GET"])
def listar_estudios(id_aprendiz):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM informacion_academica WHERE id_aprendiz = %s", (id_aprendiz,))
    estudio = cursor.fetchone()
    cursor.close()
    conec.close()
    if not estudio:
        return {"mensaje": "Información académica no encontrada"}, 404
    return estudio

@app.route("/api/aprendices/<int:id_aprendiz>/estudios", methods=["POST"])
def registrar_estudio(id_aprendiz):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = """INSERT INTO informacion_academica(id_aprendiz, nivel, titulo, institucion, graduacion) 
             VALUES(%s, %s, %s, %s, %s)"""
    valor = (
        id_aprendiz,
        datos["nivel"],
        datos["titulo"],
        datos["institucion"],
        datos["graduacion"]
    )

    try:
        cursor.execute(sql, valor)
        conec.commit()
        id_generado = cursor.lastrowid
        cursor.close()
        conec.close()
        return {"mensaje": "Estudio registrado", "id": id_generado}, 201
    except Exception as e:
        cursor.close()
        conec.close()
        return {"error": str(e)}, 400

@app.route("/api/estudios/<int:id_academico>", methods=["GET"])
def obtener_estudio(id_academico):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM informacion_academica WHERE id_academico = %s", (id_academico,))
    estudio = cursor.fetchone()
    cursor.close()
    conec.close()
    if not estudio:
        return {"mensaje": "Estudio no encontrado"}, 404
    return estudio

@app.route("/api/estudios/<int:id_academico>", methods=["PUT"])
def actualizar_estudio(id_academico):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = """UPDATE informacion_academica 
             SET nivel=%s, titulo=%s, institucion=%s, graduacion=%s 
             WHERE id_academico=%s"""
    valor = (datos["nivel"], datos["titulo"], datos["institucion"], datos["graduacion"], id_academico)

    cursor.execute(sql, valor)
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Estudio no encontrado"}, 404
    return {"mensaje": "Estudio actualizado"}

@app.route("/api/estudios/<int:id_academico>", methods=["DELETE"])
def eliminar_estudio(id_academico):
    conec = conectar_bd()
    cursor = conec.cursor()
    cursor.execute("DELETE FROM informacion_academica WHERE id_academico=%s", (id_academico,))
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Estudio no encontrado"}, 404
    return {"mensaje": "Estudio eliminado"}

# =========================================================
# CURSOS (tabla: cursos)
# =========================================================

@app.route("/api/estudios/<int:id_academico>/cursos", methods=["GET"])
def listar_cursos(id_academico):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM cursos WHERE id_academico = %s", (id_academico,))
    cursos = cursor.fetchall()
    cursor.close()
    conec.close()
    return {"cursos": cursos}

@app.route("/api/estudios/<int:id_academico>/cursos", methods=["POST"])
def registrar_curso(id_academico):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "INSERT INTO cursos(id_academico, nombre_curso) VALUES(%s, %s)"
    cursor.execute(sql, (id_academico, datos["nombre_curso"]))
    conec.commit()
    id_generado = cursor.lastrowid
    cursor.close()
    conec.close()
    return {"mensaje": "Curso registrado", "id": id_generado}, 201

@app.route("/api/cursos/<int:id_curso>", methods=["GET"])
def obtener_curso(id_curso):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM cursos WHERE id_curso = %s", (id_curso,))
    curso = cursor.fetchone()
    cursor.close()
    conec.close()
    if not curso:
        return {"mensaje": "Curso no encontrado"}, 404
    return curso

@app.route("/api/cursos/<int:id_curso>", methods=["PUT"])
def actualizar_curso(id_curso):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "UPDATE cursos SET nombre_curso=%s WHERE id_curso=%s"
    cursor.execute(sql, (datos["nombre_curso"], id_curso))
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Curso no encontrado"}, 404
    return {"mensaje": "Curso actualizado"}

@app.route("/api/cursos/<int:id_curso>", methods=["DELETE"])
def eliminar_curso(id_curso):
    conec = conectar_bd()
    cursor = conec.cursor()
    cursor.execute("DELETE FROM cursos WHERE id_curso=%s", (id_curso,))
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Curso no encontrado"}, 404
    return {"mensaje": "Curso eliminado"}

# =========================================================
# EXPERIENCIA LABORAL (tabla: experiencias)
# =========================================================

@app.route("/api/aprendices/<int:id_aprendiz>/experiencias", methods=["GET"])
def listar_experiencias(id_aprendiz):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM experiencias WHERE id_aprendiz = %s", (id_aprendiz,))
    experiencias = cursor.fetchall()
    cursor.close()
    conec.close()
    return {"experiencias": experiencias}

@app.route("/api/aprendices/<int:id_aprendiz>/experiencias", methods=["POST"])
def registrar_experiencia(id_aprendiz):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "INSERT INTO experiencias(id_aprendiz, empresa, cargo, tiempo) VALUES(%s, %s, %s, %s)"
    valor = (id_aprendiz, datos["empresa"], datos["cargo"], datos.get("tiempo"))

    cursor.execute(sql, valor)
    conec.commit()
    id_generado = cursor.lastrowid
    cursor.close()
    conec.close()
    return {"mensaje": "Experiencia registrada", "id": id_generado}, 201

@app.route("/api/experiencias/<int:id_experiencia>", methods=["GET"])
def obtener_experiencia(id_experiencia):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM experiencias WHERE id_experiencia = %s", (id_experiencia,))
    experiencia = cursor.fetchone()
    cursor.close()
    conec.close()
    if not experiencia:
        return {"mensaje": "Experiencia no encontrada"}, 404
    return experiencia

@app.route("/api/experiencias/<int:id_experiencia>", methods=["PUT"])
def actualizar_experiencia(id_experiencia):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "UPDATE experiencias SET empresa=%s, cargo=%s, tiempo=%s WHERE id_experiencia=%s"
    valor = (datos["empresa"], datos["cargo"], datos.get("tiempo"), id_experiencia)

    cursor.execute(sql, valor)
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Experiencia no encontrada"}, 404
    return {"mensaje": "Experiencia actualizada"}

@app.route("/api/experiencias/<int:id_experiencia>", methods=["DELETE"])
def eliminar_experiencia(id_experiencia):
    conec = conectar_bd()
    cursor = conec.cursor()
    cursor.execute("DELETE FROM experiencias WHERE id_experiencia=%s", (id_experiencia,))
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Experiencia no encontrada"}, 404
    return {"mensaje": "Experiencia eliminada"}

# =========================================================
# HABILIDADES (tabla: habilidades)
# =========================================================

@app.route("/api/experiencias/<int:id_experiencia>/habilidades", methods=["GET"])
def listar_habilidades(id_experiencia):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)
    cursor.execute("SELECT * FROM habilidades WHERE id_experiencia = %s", (id_experiencia,))
    habilidades = cursor.fetchall()
    cursor.close()
    conec.close()
    return {"habilidades": habilidades}

@app.route("/api/experiencias/<int:id_experiencia>/habilidades", methods=["POST"])
def registrar_habilidad(id_experiencia):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "INSERT INTO habilidades(id_experiencia, nombre_habilidad) VALUES(%s, %s)"
    cursor.execute(sql, (id_experiencia, datos["nombre_habilidad"]))
    conec.commit()
    id_generado = cursor.lastrowid
    cursor.close()
    conec.close()
    return {"mensaje": "Habilidad registrada", "id": id_generado}, 201

@app.route("/api/habilidades/<int:id_habilidad>", methods=["PUT"])
def actualizar_habilidad(id_habilidad):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "UPDATE habilidades SET nombre_habilidad=%s WHERE id_habilidad=%s"
    cursor.execute(sql, (datos["nombre_habilidad"], id_habilidad))
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Habilidad no encontrada"}, 404
    return {"mensaje": "Habilidad actualizada"}

@app.route("/api/habilidades/<int:id_habilidad>", methods=["DELETE"])
def eliminar_habilidad(id_habilidad):
    conec = conectar_bd()
    cursor = conec.cursor()
    cursor.execute("DELETE FROM habilidades WHERE id_habilidad=%s", (id_habilidad,))
    conec.commit()
    filas = cursor.rowcount
    cursor.close()
    conec.close()
    if filas == 0:
        return {"mensaje": "Habilidad no encontrada"}, 404
    return {"mensaje": "Habilidad eliminada"}

# =========================================================
# FUNCIONES DE EXPERIENCIA (tabla: funciones)
# =========================================================

@app.route("/api/experiencias/<int:id_experiencia>/funciones", methods=["POST"])
def registrar_funcion(id_experiencia):
    conec = conectar_bd()
    cursor = conec.cursor()
    datos = request.json

    sql = "INSERT INTO funciones(id_experiencia, nombre_funcion) VALUES(%s, %s)"
    cursor.execute(sql, (id_experiencia, datos["nombre_funcion"]))
    conec.commit()
    id_generado = cursor.lastrowid
    cursor.close()
    conec.close()
    return {"mensaje": "Función registrada", "id": id_generado}, 201

# =========================================================
# CONSULTA COMPLETA DE HOJA DE VIDA POR ID
# =========================================================

@app.route("/api/aprendices/<int:id_aprendiz>/completo", methods=["GET"])
def hoja_vida_completa(id_aprendiz):
    conec = conectar_bd()
    cursor = conec.cursor(dictionary=True)

    cursor.execute("SELECT * FROM aprendices WHERE id_aprendiz = %s", (id_aprendiz,))
    aprendiz = cursor.fetchone()
    if not aprendiz:
        cursor.close()
        conec.close()
        return {"mensaje": "Aprendiz no encontrado"}, 404

    cursor.execute("SELECT * FROM informacion_academica WHERE id_aprendiz = %s", (id_aprendiz,))
    estudio = cursor.fetchone()

    if estudio:
        cursor.execute("SELECT * FROM cursos WHERE id_academico = %s", (estudio["id_academico"],))
        estudio["cursos"] = cursor.fetchall()

    cursor.execute("SELECT * FROM experiencias WHERE id_aprendiz = %s", (id_aprendiz,))
    experiencias = cursor.fetchall()

    for exp in experiencias:
        cursor.execute("SELECT * FROM habilidades WHERE id_experiencia = %s", (exp["id_experiencia"],))
        exp["habilidades"] = cursor.fetchall()
        
        cursor.execute("SELECT * FROM funciones WHERE id_experiencia = %s", (exp["id_experiencia"],))
        exp["funciones"] = cursor.fetchall()

    cursor.close()
    conec.close()

    aprendiz["informacion_academica"] = estudio
    aprendiz["experiencias"] = experiencias

    return aprendiz

@app.route("/")
def inicio():
    return render_template("index.html", usuarios=listar_usuarios_bd())

if __name__ == '__main__':
    app.run(debug=True, port=5000)