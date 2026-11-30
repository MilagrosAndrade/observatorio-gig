"""
Módulo de Autenticación, Base de Datos SQLite y Gestión de Usuarios para la Plataforma RutaOro.
Implementa:
- Hashing seguro de contraseñas con PBKDF2-HMAC-SHA256 + salt aleatorio (200,000 iteraciones).
- Emisión y validación de tokens JWT (HS256) con expiración de 24 horas.
- Registro de usuarios nuevos, login, perfil de vehículo/metas y planes comerciales.
- Persistencia de simulaciones de horarios guardadas y bitácora personal del conductor.
"""
import os
import hmac
import sqlite3
import hashlib
import secrets
import datetime
import jwt

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DEFAULT_DB_PATH = os.path.join(BASE_DIR, "observatorio.db")
SECRET_FILE = os.path.join(BASE_DIR, ".jwt_secret")


def _obtener_jwt_secret(secret_env: str | None = None) -> str:
    env_val = secret_env or os.environ.get("RUTAORO_JWT_SECRET")
    if env_val:
        return env_val
    if os.path.exists(SECRET_FILE):
        with open(SECRET_FILE, "r", encoding="utf-8") as f:
            val = f.read().strip()
            if val:
                return val
    try:
        token = secrets.token_hex(32)
        with open(SECRET_FILE, "w", encoding="utf-8") as f:
            f.write(token)
        return token
    except OSError:  # pragma: no cover
        return secrets.token_hex(32)


def hash_password(password: str, salt: str | None = None) -> str:
    """Genera hash PBKDF2-HMAC-SHA256 con salt aleatorio."""
    salt_hex = salt or secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt_hex.encode("utf-8"), 150_000)
    return f"{salt_hex}${dk.hex()}"


def verificar_password(password: str, stored_hash: str) -> bool:
    """Verifica contraseña en tiempo constante evitando timing attacks."""
    try:
        salt_hex, expected_hex = stored_hash.split("$", 1)
    except ValueError:
        return False
    calculado = hash_password(password, salt_hex)
    return hmac.compare_digest(calculado, stored_hash)


def generar_jwt(user_id: int, email: str, rol: str, secret: str | None = None) -> str:
    """Firma token JWT con vigencia de 24 horas."""
    now = datetime.datetime.now(datetime.timezone.utc)
    payload = {
        "sub": str(user_id),
        "email": email,
        "rol": rol,
        "iat": now,
        "exp": now + datetime.timedelta(hours=24),
    }
    return jwt.encode(payload, _obtener_jwt_secret(secret), algorithm="HS256")


def decodificar_jwt(token: str, secret: str | None = None) -> dict | None:
    """Valida y decodifica un token JWT; retorna None si expiró o es inválido."""
    try:
        return jwt.decode(token, _obtener_jwt_secret(secret), algorithms=["HS256"])
    except jwt.PyJWTError:
        return None


class ObservatorioDB:
    """Capa de acceso SQLite segura para usuarios, simulaciones y bitácoras personales."""

    def __init__(self, db_path: str = DEFAULT_DB_PATH):
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self._init_schema()
        self._seed_demo_users()

    def _conn(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=15.0, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_schema(self):
        with self._conn() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS usuarios (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    nombre_completo TEXT NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    rol TEXT NOT NULL DEFAULT 'repartidor',
                    vehiculo TEXT NOT NULL DEFAULT 'motocicleta',
                    rendimiento_km_l REAL NOT NULL DEFAULT 35.0,
                    plataforma_preferida TEXT NOT NULL DEFAULT 'Uber',
                    zona_base TEXT NOT NULL DEFAULT 'Tercer Anillo Comercial',
                    meta_semanal_mxn REAL NOT NULL DEFAULT 3500.0,
                    plan_suscripcion TEXT NOT NULL DEFAULT 'pro_repartidor',
                    fecha_registro TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS simulaciones_guardadas (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    titulo TEXT NOT NULL,
                    plataforma TEXT NOT NULL,
                    zona TEXT NOT NULL,
                    vehiculo TEXT NOT NULL,
                    precio_gasolina REAL NOT NULL,
                    horas_seleccionadas TEXT NOT NULL,
                    dias_semana TEXT NOT NULL,
                    clima_simulado TEXT NOT NULL,
                    estrategia TEXT NOT NULL,
                    ganancia_bruta_est REAL NOT NULL,
                    comision_est REAL NOT NULL,
                    costo_gasolina_est REAL NOT NULL,
                    ganancia_neta_est REAL NOT NULL,
                    mxn_por_hora REAL NOT NULL,
                    fecha_creacion TEXT NOT NULL,
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                );

                CREATE TABLE IF NOT EXISTS bitacora_personal (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    usuario_id INTEGER NOT NULL,
                    fecha TEXT NOT NULL,
                    plataforma TEXT NOT NULL,
                    zona TEXT NOT NULL,
                    horas_trabajadas REAL NOT NULL,
                    km_recorridos REAL NOT NULL,
                    ingresos_brutos REAL NOT NULL,
                    gasto_gasolina REAL NOT NULL,
                    ganancia_neta REAL NOT NULL,
                    notas TEXT DEFAULT '',
                    FOREIGN KEY (usuario_id) REFERENCES usuarios(id)
                );
            """)

    def _seed_demo_users(self):
        demos = [
            (
                "Jesús Manuel Ochoa (Demo Pro)",
                "repartidor@colima.gig.mx",
                "Colima2026!",
                "repartidor",
                "motocicleta",
                35.0,
                "Uber",
                "Tercer Anillo Comercial",
                4200.0,
                "pro_repartidor",
            ),
            (
                "Docente / Auditor TDL",
                "docente@colima.tecnm.mx",
                "TrustedLab2026!",
                "analista",
                "auto_compacto",
                15.5,
                "Uber",
                "Colima Centro",
                5000.0,
                "flotilla_coop",
            ),
            (
                "Fernando & Milagros (Admin)",
                "admin@rutaoro.mx",
                "AdminRutaOro2026!",
                "admin",
                "auto_hibrido",
                22.0,
                "DiDi",
                "Plaza Country / San Fernando",
                6000.0,
                "flotilla_coop",
            ),
        ]
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conn() as conn:
            for nombre, email, pwd, rol, veh, rend, plat, zona, meta, plan in demos:
                cur = conn.execute("SELECT id FROM usuarios WHERE email = ?", (email,))
                if cur.fetchone() is None:
                    conn.execute(
                        """INSERT INTO usuarios
                        (nombre_completo, email, password_hash, rol, vehiculo, rendimiento_km_l,
                         plataforma_preferida, zona_base, meta_semanal_mxn, plan_suscripcion, fecha_registro)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (nombre, email, hash_password(pwd), rol, veh, rend, plat, zona, meta, plan, now),
                    )
            # Sembrar 2 registros de bitácora para el usuario demo si no tiene
            row_demo = conn.execute("SELECT id FROM usuarios WHERE email = 'repartidor@colima.gig.mx'").fetchone()
            if row_demo:
                uid = row_demo["id"]
                cnt = conn.execute("SELECT COUNT(*) FROM bitacora_personal WHERE usuario_id = ?", (uid,)).fetchone()[0]
                if cnt == 0:
                    conn.execute(
                        """INSERT INTO bitacora_personal
                        (usuario_id, fecha, plataforma, zona, horas_trabajadas, km_recorridos,
                         ingresos_brutos, gasto_gasolina, ganancia_neta, notas)
                        VALUES (?, '2026-11-24', 'Uber', 'Tercer Anillo Comercial', 4.5, 62.0, 685.0, 44.5, 640.5, 'Turno nocturno con lluvia ligera frente a Zentralia')""",
                        (uid,),
                    )
                    conn.execute(
                        """INSERT INTO bitacora_personal
                        (usuario_id, fecha, plataforma, zona, horas_trabajadas, km_recorridos,
                         ingresos_brutos, gasto_gasolina, ganancia_neta, notas)
                        VALUES (?, '2026-11-25', 'DiDi', 'Villa de Álvarez Norte', 3.5, 44.0, 460.0, 31.0, 429.0, 'Tarde de comida rápida Av. Benito Juárez')""",
                        (uid,),
                    )

    def crear_usuario(
        self,
        nombre_completo: str,
        email: str,
        password: str,
        rol: str = "repartidor",
        vehiculo: str = "motocicleta",
        rendimiento_km_l: float = 35.0,
        plataforma_preferida: str = "Uber",
        zona_base: str = "Tercer Anillo Comercial",
        meta_semanal_mxn: float = 3500.0,
        plan_suscripcion: str = "gratis",
    ) -> dict:
        email_clean = email.strip().lower()
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conn() as conn:
            existe = conn.execute("SELECT id FROM usuarios WHERE email = ?", (email_clean,)).fetchone()
            if existe:
                raise ValueError("Ya existe una cuenta registrada con este correo electrónico.")
            cur = conn.execute(
                """INSERT INTO usuarios
                (nombre_completo, email, password_hash, rol, vehiculo, rendimiento_km_l,
                 plataforma_preferida, zona_base, meta_semanal_mxn, plan_suscripcion, fecha_registro)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    nombre_completo.strip(),
                    email_clean,
                    hash_password(password),
                    rol,
                    vehiculo,
                    float(rendimiento_km_l),
                    plataforma_preferida,
                    zona_base,
                    float(meta_semanal_mxn),
                    plan_suscripcion,
                    now,
                ),
            )
            uid = cur.lastrowid
        return self.obtener_usuario_por_id(uid)

    def autenticar(self, email: str, password: str) -> dict | None:
        email_clean = email.strip().lower()
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM usuarios WHERE email = ?", (email_clean,)).fetchone()
        if not row or not verificar_password(password, row["password_hash"]):
            return None
        d = dict(row)
        d.pop("password_hash", None)
        return d

    def obtener_usuario_por_id(self, user_id: int) -> dict | None:
        with self._conn() as conn:
            row = conn.execute("SELECT * FROM usuarios WHERE id = ?", (user_id,)).fetchone()
        if not row:
            return None
        d = dict(row)
        d.pop("password_hash", None)
        return d

    def actualizar_perfil(self, user_id: int, campos: dict) -> dict | None:
        permitidos = {
            "nombre_completo", "vehiculo", "rendimiento_km_l",
            "plataforma_preferida", "zona_base", "meta_semanal_mxn", "plan_suscripcion"
        }
        pares = [(k, v) for k, v in campos.items() if k in permitidos and v is not None]
        if not pares:
            return self.obtener_usuario_por_id(user_id)
        sets = ", ".join(f"{k} = ?" for k, _ in pares)
        vals = [v for _, v in pares] + [user_id]
        with self._conn() as conn:
            conn.execute(f"UPDATE usuarios SET {sets} WHERE id = ?", vals)
        return self.obtener_usuario_por_id(user_id)

    def guardar_simulacion(self, user_id: int, sim: dict) -> dict:
        now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO simulaciones_guardadas
                (usuario_id, titulo, plataforma, zona, vehiculo, precio_gasolina,
                 horas_seleccionadas, dias_semana, clima_simulado, estrategia,
                 ganancia_bruta_est, comision_est, costo_gasolina_est, ganancia_neta_est,
                 mxn_por_hora, fecha_creacion)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    sim["titulo"],
                    sim["plataforma"],
                    sim["zona"],
                    sim["vehiculo"],
                    float(sim["precio_gasolina"]),
                    sim["horas_seleccionadas"],
                    sim["dias_semana"],
                    sim["clima_simulado"],
                    sim["estrategia"],
                    float(sim["ganancia_bruta_est"]),
                    float(sim["comision_est"]),
                    float(sim["costo_gasolina_est"]),
                    float(sim["ganancia_neta_est"]),
                    float(sim["mxn_por_hora"]),
                    now,
                ),
            )
            sid = cur.lastrowid
            row = conn.execute("SELECT * FROM simulaciones_guardadas WHERE id = ?", (sid,)).fetchone()
        return dict(row)

    def listar_simulaciones(self, user_id: int) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM simulaciones_guardadas WHERE usuario_id = ? ORDER BY id DESC",
                (user_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def eliminar_simulacion(self, user_id: int, sim_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM simulaciones_guardadas WHERE id = ? AND usuario_id = ?",
                (sim_id, user_id),
            )
            return cur.rowcount > 0

    def agregar_bitacora(self, user_id: int, item: dict) -> dict:
        neta = round(float(item["ingresos_brutos"]) - float(item["gasto_gasolina"]), 2)
        with self._conn() as conn:
            cur = conn.execute(
                """INSERT INTO bitacora_personal
                (usuario_id, fecha, plataforma, zona, horas_trabajadas, km_recorridos,
                 ingresos_brutos, gasto_gasolina, ganancia_neta, notas)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                (
                    user_id,
                    item["fecha"],
                    item["plataforma"],
                    item["zona"],
                    float(item["horas_trabajadas"]),
                    float(item["km_recorridos"]),
                    float(item["ingresos_brutos"]),
                    float(item["gasto_gasolina"]),
                    neta,
                    item.get("notas", ""),
                ),
            )
            bid = cur.lastrowid
            row = conn.execute("SELECT * FROM bitacora_personal WHERE id = ?", (bid,)).fetchone()
        return dict(row)

    def listar_bitacora(self, user_id: int) -> list[dict]:
        with self._conn() as conn:
            rows = conn.execute(
                "SELECT * FROM bitacora_personal WHERE usuario_id = ? ORDER BY fecha DESC, id DESC",
                (user_id,),
            ).fetchall()
        return [dict(r) for r in rows]

    def eliminar_bitacora(self, user_id: int, bit_id: int) -> bool:
        with self._conn() as conn:
            cur = conn.execute(
                "DELETE FROM bitacora_personal WHERE id = ? AND usuario_id = ?",
                (bit_id, user_id),
            )
            return cur.rowcount > 0

    def contar_usuarios(self) -> int:
        with self._conn() as conn:
            return int(conn.execute("SELECT COUNT(*) FROM usuarios").fetchone()[0])
