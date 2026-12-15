"""Lo que el servidor guarda en disco: cuentas, personajes, bandas, territorios, vehículos aparcados y el reloj.

Un único archivo SQLite. No se guarda ningún dato personal: de cada jugador, su clave pública, el nombre que eligió
y su personaje. Ni direcciones IP, ni correo, ni contraseñas.
"""
import json
import os
import sqlite3
import time

MAX_APUNTES = 200                 # apuntes que se conservan de la caja de cada banda

ESQUEMA = """
CREATE TABLE IF NOT EXISTS meta (clave TEXT PRIMARY KEY, valor TEXT);
CREATE TABLE IF NOT EXISTS cuentas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, pub TEXT UNIQUE NOT NULL, nombre TEXT UNIQUE NOT NULL,
    creada REAL, visto REAL, partida TEXT, recompensa INTEGER DEFAULT 0, bajas INTEGER DEFAULT 0, caidas INTEGER DEFAULT 0,
    vetado INTEGER DEFAULT 0, admin INTEGER DEFAULT 0, pendiente TEXT DEFAULT '[]', dia_salida INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS invitaciones (codigo TEXT PRIMARY KEY, creada REAL, usada_por INTEGER);
CREATE TABLE IF NOT EXISTS bandas (
    id INTEGER PRIMARY KEY AUTOINCREMENT, nombre TEXT UNIQUE NOT NULL, jefe INTEGER, caja INTEGER DEFAULT 0,
    fuego INTEGER DEFAULT 0, creada REAL);
CREATE TABLE IF NOT EXISTS miembros (cuenta INTEGER PRIMARY KEY, banda INTEGER, rango TEXT);
CREATE TABLE IF NOT EXISTS apuntes (id INTEGER PRIMARY KEY AUTOINCREMENT, banda INTEGER, momento REAL, nombre TEXT, cantidad INTEGER, motivo TEXT);
CREATE TABLE IF NOT EXISTS alianzas (a INTEGER, b INTEGER, PRIMARY KEY (a, b));
CREATE TABLE IF NOT EXISTS territorios (mapa TEXT, barrio TEXT, banda INTEGER, desde REAL, PRIMARY KEY (mapa, barrio));
CREATE TABLE IF NOT EXISTS vehiculos (id INTEGER PRIMARY KEY, datos TEXT, momento REAL);
CREATE TABLE IF NOT EXISTS propiedades (lugar TEXT PRIMARY KEY, cuenta INTEGER, desde REAL, robado_dia INTEGER DEFAULT 0, pendiente INTEGER DEFAULT 0, oferta INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS liquidaciones (id TEXT, cuenta INTEGER, momento REAL, fuente TEXT, bruto INTEGER, gastos INTEGER, aceptado INTEGER, tope INTEGER,
    recortado INTEGER, anomalia REAL, marca INTEGER);
CREATE INDEX IF NOT EXISTS liquidaciones_cuenta ON liquidaciones (cuenta, momento);
CREATE TABLE IF NOT EXISTS clasif_cuentas (cuenta INTEGER PRIMARY KEY, permiso TEXT DEFAULT '', huella_ok INTEGER DEFAULT 1, grupo INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS clasif_puntos (cuenta INTEGER, tabla TEXT, valor TEXT, fecha REAL, PRIMARY KEY (cuenta, tabla));
CREATE TABLE IF NOT EXISTS clasif_base (temporada INTEGER, cuenta INTEGER, tabla TEXT, valor TEXT, PRIMARY KEY (temporada, cuenta, tabla));
CREATE TABLE IF NOT EXISTS clasif_marcas (cuenta INTEGER, tabla TEXT, que TEXT, momento REAL, PRIMARY KEY (cuenta, tabla));
CREATE TABLE IF NOT EXISTS clasif_temporadas (numero INTEGER PRIMARY KEY, inicio REAL, fin REAL, foto TEXT);
"""


class Almacen:
    def __init__(self, ruta):
        carpeta = os.path.dirname(os.path.abspath(ruta))
        if carpeta:
            os.makedirs(carpeta, exist_ok=True)
        self.ruta = ruta
        self.db = sqlite3.connect(ruta)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(ESQUEMA)
        # añadidos después: se ponen si faltan. La ficha es la frase de rol del jugador; el margen, lo que aún puede ganar por su cuenta.
        # partida_juego es la versión más nueva del juego que ha guardado ese personaje: lo que una anterior no sabe guardar se
        # conserva. contrato es el contrato fijo del jugador como lo lleva el servidor, para pagarle la nómina. apuestas, las
        # que tiene hechas al fútbol y aún no se han jugado (1.8.1). privado, el libro de lo que se juega en línea por su cuenta
        # (contenido en línea): sus negocios propios, la anomalía, la marca y lo retenido.
        # Se mira antes qué columnas hay: un error al añadir una que falta (la base bloqueada, el disco) no se esconde (issue 123, B9d).
        for columna in ("saldo INTEGER", "misiones TEXT DEFAULT '[]'", "juego TEXT DEFAULT ''", "ficha TEXT DEFAULT ''", "margen REAL", "t_margen REAL",
                        "partida_juego TEXT DEFAULT ''", "contrato TEXT DEFAULT ''", "apuestas TEXT DEFAULT '[]'", "privado TEXT DEFAULT ''"):
            self._columna("cuentas", columna)
        # pagada: 1 si el servidor vio salir el dinero al comprarla. Las de antes de existir la marca cuentan como pagadas.
        self._columna("propiedades", "pagada INTEGER DEFAULT 1")
        for f in self.db.execute("SELECT DISTINCT banda FROM apuntes").fetchall():      # las cajas de antes, que crecían sin tope
            self._podar_apuntes(f["banda"])
        self.db.commit()

    def _columna(self, tabla, columna):
        """Añade una columna a una tabla si aún no la tiene."""
        hay = {f[1] for f in self.db.execute("PRAGMA table_info(%s)" % tabla).fetchall()}
        if columna.split()[0] not in hay:
            self.db.execute("ALTER TABLE %s ADD COLUMN %s" % (tabla, columna))

    def cerrar(self):
        self.db.commit()
        self.db.close()

    def guardar(self):
        self.db.commit()

    def copia(self, destino):
        """Copia de seguridad en caliente."""
        self.db.commit()
        otra = sqlite3.connect(destino)
        try:
            self.db.backup(otra)
        finally:
            otra.close()

    # ------------------------------------------------------------------ meta
    def meta(self, clave, defecto=None):
        f = self.db.execute("SELECT valor FROM meta WHERE clave=?", (clave,)).fetchone()
        return json.loads(f["valor"]) if f else defecto

    def poner_meta(self, clave, valor):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?,?)", (clave, json.dumps(valor)))

    # --------------------------------------------------------------- cuentas
    def cuenta_por_pub(self, pub):
        return self.db.execute("SELECT * FROM cuentas WHERE pub=?", (pub,)).fetchone()

    def cuenta_por_nombre(self, nombre):
        return self.db.execute("SELECT * FROM cuentas WHERE nombre=? COLLATE NOCASE", (nombre,)).fetchone()

    def cuenta(self, ident):
        return self.db.execute("SELECT * FROM cuentas WHERE id=?", (ident,)).fetchone()

    def cuentas(self):
        return self.db.execute("SELECT * FROM cuentas ORDER BY nombre").fetchall()

    def hay_cuentas(self):
        """¿Hay ya alguna cuenta? Sin traerse los personajes, que pesan."""
        return self.db.execute("SELECT 1 FROM cuentas LIMIT 1").fetchone() is not None

    def lista_cuentas(self):
        """Lo que hace falta para administrar las cuentas, sin los personajes: sirve igual con diez que con diez mil."""
        return self.db.execute("SELECT id, nombre, creada, visto, vetado, admin, recompensa, bajas, caidas, juego FROM cuentas ORDER BY nombre COLLATE NOCASE").fetchall()

    def invitaciones(self):
        """Todas las invitaciones, las más nuevas primero, con el nombre de quien usó cada una."""
        return self.db.execute("SELECT i.codigo, i.creada, i.usada_por, c.nombre FROM invitaciones i LEFT JOIN cuentas c ON c.id=i.usada_por "
                               "ORDER BY i.creada DESC").fetchall()

    def borrar_invitacion(self, codigo):
        """Anula una invitación que aún no ha usado nadie. Devuelve si la había."""
        c = self.db.execute("DELETE FROM invitaciones WHERE codigo=? AND usada_por IS NULL", (codigo,))
        self.db.commit()
        return c.rowcount > 0

    def borrar_cuenta(self, ident):
        """Borra una cuenta con todo lo suyo: su personaje, sus propiedades y su sitio en la banda. No se puede deshacer."""
        self.db.execute("DELETE FROM propiedades WHERE cuenta=?", (ident,))
        self.db.execute("DELETE FROM miembros WHERE cuenta=?", (ident,))
        self.db.execute("UPDATE invitaciones SET usada_por=0 WHERE usada_por=?", (ident,))
        for tabla in ("clasif_cuentas", "clasif_puntos", "clasif_base", "clasif_marcas"):      # lo suyo en las clasificaciones
            self.db.execute("DELETE FROM " + tabla + " WHERE cuenta=?", (ident,))
        self.db.execute("DELETE FROM cuentas WHERE id=?", (ident,))
        self.db.commit()

    def crear_cuenta(self, pub, nombre, admin=False):
        ahora = time.time()
        c = self.db.execute("INSERT INTO cuentas (pub, nombre, creada, visto, admin) VALUES (?,?,?,?,?)", (pub, nombre, ahora, ahora, int(admin)))
        self.db.commit()
        return self.cuenta(c.lastrowid)

    def poner(self, ident, **campos):
        if not campos:
            return
        sets = ", ".join(k + "=?" for k in campos)
        self.db.execute("UPDATE cuentas SET " + sets + " WHERE id=?", list(campos.values()) + [ident])

    def sumar(self, ident, campo, n):
        if campo not in ("recompensa", "bajas", "caidas"):          # el nombre va en la orden SQL: solo estos (sin assert)
            raise ValueError(campo)
        self.db.execute("UPDATE cuentas SET " + campo + "=MAX(0, " + campo + "+?) WHERE id=?", (n, ident))

    def pendientes(self, ident, vaciar=True):
        f = self.cuenta(ident)
        lista = json.loads(f["pendiente"] or "[]") if f else []
        if vaciar and lista:
            self.poner(ident, pendiente="[]")
        return lista

    def dejar_pendiente(self, ident, cosa):
        """Lo que se le dirá al volver. Se guardan los últimos 30 avisos, pero lo que lleva dinero no se tira nunca: es suyo."""
        lista = self.pendientes(ident, vaciar=False)
        lista.append(cosa)
        if len(lista) > 30:
            con_dinero = [c for c in lista if isinstance(c, dict) and c.get("n")]
            sin = [c for c in lista if not (isinstance(c, dict) and c.get("n"))]
            quedan = set(map(id, con_dinero[-200:] + sin[-max(0, 30 - len(con_dinero)):]))
            lista = [c for c in lista if id(c) in quedan]
        self.poner(ident, pendiente=json.dumps(lista, ensure_ascii=False))
        self.db.commit()                                     # es dinero de alguien: no espera al próximo guardado

    # ------------------------------------------------- contenido en línea: el libro y la auditoría
    def privado(self, ident):
        """El libro de lo privado de una cuenta: {"activos": {lugar: precio}, "anom", "marca", "retener", "retenido", ...}."""
        f = self.db.execute("SELECT privado FROM cuentas WHERE id=?", (ident,)).fetchone()
        try:
            d = json.loads(f["privado"]) if f is not None and f["privado"] else {}
        except (ValueError, TypeError):
            d = {}
        return d if isinstance(d, dict) else {}

    def poner_privado(self, ident, libro):
        self.db.execute("UPDATE cuentas SET privado=? WHERE id=?", (json.dumps(libro, ensure_ascii=False, separators=(",", ":")), ident))

    def apuntar_liquidacion(self, ident, cuenta, momento, fuente, bruto, gastos, aceptado, tope, recortado, anomalia, marca):
        self.db.execute("INSERT INTO liquidaciones VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                        (str(ident), cuenta, float(momento), str(fuente), int(bruto), int(gastos), int(aceptado), int(tope), int(recortado), float(anomalia), int(marca)))

    def liquidaciones(self, cuenta=None, n=20):
        sql = "SELECT l.*, c.nombre FROM liquidaciones l LEFT JOIN cuentas c ON c.id=l.cuenta"
        if cuenta is None:
            return self.db.execute(sql + " ORDER BY l.rowid DESC LIMIT ?", (n,)).fetchall()
        return self.db.execute(sql + " WHERE l.cuenta=? ORDER BY l.momento DESC, l.rowid DESC LIMIT ?", (cuenta, n)).fetchall()

    def podar_liquidaciones(self, antes_de):
        self.db.execute("DELETE FROM liquidaciones WHERE momento < ?", (float(antes_de),))

    def marcadas(self):
        """Las cuentas marcadas por ganancias raras: [(nombre, euros retenidos)]."""
        out = []
        for f in self.db.execute("SELECT nombre, privado FROM cuentas WHERE privado LIKE '%\"marca\":true%'").fetchall():
            try:
                out.append((f["nombre"], int(json.loads(f["privado"]).get("retenido", 0) or 0)))
            except (ValueError, TypeError):
                continue
        return out

    # ----------------------------------------------------------- invitaciones
    def crear_invitacion(self, codigo):
        self.db.execute("INSERT INTO invitaciones VALUES (?,?,NULL)", (codigo, time.time()))
        self.db.commit()

    def usar_invitacion(self, codigo, cuenta):
        f = self.db.execute("SELECT * FROM invitaciones WHERE codigo=? AND usada_por IS NULL", (codigo,)).fetchone()
        if not f:
            return False
        self.db.execute("UPDATE invitaciones SET usada_por=? WHERE codigo=?", (cuenta, codigo))
        return True

    def invitacion_libre(self, codigo):
        return self.db.execute("SELECT 1 FROM invitaciones WHERE codigo=? AND usada_por IS NULL", (codigo,)).fetchone() is not None

    # ---------------------------------------------------------------- bandas
    def banda(self, ident):
        return self.db.execute("SELECT * FROM bandas WHERE id=?", (ident,)).fetchone()

    def banda_por_nombre(self, nombre):
        return self.db.execute("SELECT * FROM bandas WHERE nombre=? COLLATE NOCASE", (nombre,)).fetchone()

    def bandas(self):
        return self.db.execute("SELECT * FROM bandas ORDER BY nombre").fetchall()

    def crear_banda(self, nombre, jefe):
        c = self.db.execute("INSERT INTO bandas (nombre, jefe, creada) VALUES (?,?,?)", (nombre, jefe, time.time()))
        self.db.execute("INSERT OR REPLACE INTO miembros VALUES (?,?,?)", (jefe, c.lastrowid, "jefe"))
        self.db.commit()
        return c.lastrowid

    def borrar_banda(self, ident):
        for tabla, campo in (("miembros", "banda"), ("territorios", "banda"), ("apuntes", "banda")):
            self.db.execute("DELETE FROM " + tabla + " WHERE " + campo + "=?", (ident,))
        self.db.execute("DELETE FROM alianzas WHERE a=? OR b=?", (ident, ident))
        self.db.execute("DELETE FROM bandas WHERE id=?", (ident,))
        self.db.commit()

    def poner_banda(self, ident, **campos):
        sets = ", ".join(k + "=?" for k in campos)
        self.db.execute("UPDATE bandas SET " + sets + " WHERE id=?", list(campos.values()) + [ident])

    def miembro(self, cuenta):
        return self.db.execute("SELECT * FROM miembros WHERE cuenta=?", (cuenta,)).fetchone()

    def miembros(self, banda):
        return self.db.execute("SELECT m.cuenta, m.rango, c.nombre FROM miembros m JOIN cuentas c ON c.id=m.cuenta WHERE m.banda=? "
                               "ORDER BY CASE m.rango WHEN 'jefe' THEN 0 WHEN 'mano' THEN 1 ELSE 2 END, c.nombre", (banda,)).fetchall()

    def meter_miembro(self, cuenta, banda, rango="miembro"):
        self.db.execute("INSERT OR REPLACE INTO miembros VALUES (?,?,?)", (cuenta, banda, rango))
        self.db.commit()

    def sacar_miembro(self, cuenta):
        self.db.execute("DELETE FROM miembros WHERE cuenta=?", (cuenta,))
        self.db.commit()

    def apunte(self, banda, nombre, cantidad, motivo):
        self.db.execute("INSERT INTO apuntes (banda, momento, nombre, cantidad, motivo) VALUES (?,?,?,?,?)", (banda, time.time(), nombre, cantidad, motivo))
        self.db.execute("UPDATE bandas SET caja=MAX(0, caja+?) WHERE id=?", (cantidad, banda))
        self._podar_apuntes(banda)
        self.db.commit()

    def _podar_apuntes(self, banda):
        """De cada caja se guardan los últimos apuntes, no todos: si no, la lista crece sin fin. La caja no cambia."""
        self.db.execute("DELETE FROM apuntes WHERE banda=? AND id NOT IN (SELECT id FROM apuntes WHERE banda=? ORDER BY id DESC LIMIT ?)",
                        (banda, banda, MAX_APUNTES))

    def apuntes(self, banda, n=12):
        return self.db.execute("SELECT * FROM apuntes WHERE banda=? ORDER BY id DESC LIMIT ?", (banda, n)).fetchall()

    def aliadas(self, banda):
        filas = self.db.execute("SELECT a, b FROM alianzas WHERE a=? OR b=?", (banda, banda)).fetchall()
        return {f["a"] if f["b"] == banda else f["b"] for f in filas}

    def aliar(self, a, b, si=True):
        a, b = min(a, b), max(a, b)
        if si:
            self.db.execute("INSERT OR IGNORE INTO alianzas VALUES (?,?)", (a, b))
        else:
            self.db.execute("DELETE FROM alianzas WHERE a=? AND b=?", (a, b))
        self.db.commit()

    # ------------------------------------------------------------ territorios
    def territorios(self):
        return self.db.execute("SELECT * FROM territorios").fetchall()

    def territorio(self, mapa, barrio):
        return self.db.execute("SELECT * FROM territorios WHERE mapa=? AND barrio=?", (mapa, barrio)).fetchone()

    def poner_territorio(self, mapa, barrio, banda):
        if banda is None:
            self.db.execute("DELETE FROM territorios WHERE mapa=? AND barrio=?", (mapa, barrio))
        else:
            self.db.execute("INSERT OR REPLACE INTO territorios VALUES (?,?,?,?)", (mapa, barrio, banda, time.time()))
        self.db.commit()

    # ------------------------------------------------------------ propiedades
    def propiedades(self):
        return self.db.execute("SELECT p.*, c.nombre FROM propiedades p JOIN cuentas c ON c.id=p.cuenta").fetchall()

    def propiedad(self, lugar):
        return self.db.execute("SELECT p.*, c.nombre FROM propiedades p JOIN cuentas c ON c.id=p.cuenta WHERE p.lugar=?", (lugar,)).fetchone()

    def poner_propiedad(self, lugar, cuenta, pagada=False):
        self.db.execute("INSERT OR REPLACE INTO propiedades (lugar, cuenta, desde, pagada) VALUES (?,?,?,?)", (lugar, cuenta, time.time(), 1 if pagada else 0))
        self.db.commit()

    def marcar_pagada(self, lugar, cuenta):
        self.db.execute("UPDATE propiedades SET pagada=1 WHERE lugar=? AND cuenta=?", (lugar, cuenta))
        self.db.commit()

    def quitar_propiedad(self, lugar):
        self.db.execute("DELETE FROM propiedades WHERE lugar=?", (lugar,))
        self.db.commit()

    def poner_oferta(self, lugar, precio):
        self.db.execute("UPDATE propiedades SET oferta=? WHERE lugar=?", (precio, lugar))
        self.db.commit()

    def propiedades_abandonadas(self, antes_de):
        return self.db.execute("SELECT p.lugar, p.cuenta, p.pagada FROM propiedades p JOIN cuentas c ON c.id=p.cuenta WHERE c.visto < ?", (antes_de,)).fetchall()

    def robo_en(self, lugar, dia, cantidad):
        self.db.execute("UPDATE propiedades SET robado_dia=?, pendiente=pendiente+? WHERE lugar=?", (dia, cantidad, lugar))
        self.db.commit()

    def cobrar_robos(self, cuenta):
        """Lo que les han robado a los negocios de una cuenta y aún no se le ha descontado. Lo deja a cero."""
        f = self.db.execute("SELECT COALESCE(SUM(pendiente), 0) AS t FROM propiedades WHERE cuenta=?", (cuenta,)).fetchone()
        total = int(f["t"] or 0)
        if total:
            self.db.execute("UPDATE propiedades SET pendiente=0 WHERE cuenta=?", (cuenta,))
            self.db.commit()
        return total

    # -------------------------------------------------------------- vehículos
    def vehiculos(self):
        return [json.loads(f["datos"]) for f in self.db.execute("SELECT datos FROM vehiculos").fetchall()]

    def guardar_vehiculos(self, lista):
        self.db.execute("DELETE FROM vehiculos")
        ahora = time.time()
        self.db.executemany("INSERT INTO vehiculos VALUES (?,?,?)", [(v["id"], json.dumps(v, ensure_ascii=False), ahora) for v in lista])
        self.db.commit()
