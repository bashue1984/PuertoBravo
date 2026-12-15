"""Lo que se juega en línea de lo que hay sin conexión, por perfiles (issues 154 y 155). Es parte de Servidor (nucleo.py),
como mixin.

Quien lleva el servidor elige un perfil (opción perfil_contenido) o, con «a_medida», cada una de las quince capacidades
(opciones cn_<capacidad>): no, como siempre; privado, lo simula el juego de cada uno y el servidor justifica el dinero al
momento, lo audita cada hora y lo recorta con sus techos; comun, además lo aloja o lo arbitra el servidor (las fiestas,
las reglas del mundo, la lonja de la pesca, la demanda de los negocios, el bote de las tragaperras, las heridas de un golpe
ya arbitrado, los robos en grupo en su instancia).

- El juego dice en el saludo («sabe» con «contenido» y el campo «cn») qué capacidades conoce y hasta dónde las quiere su
  jugador; el servidor contesta en ok["servidor"]["contenido"] con su perfil. Un juego anterior no dice nada: juega en
  básico y solo recibe avisos de texto. Un servidor anterior no contesta nada: el juego nuevo deja todo en no.
- Un cambio de perfil con el servidor en marcha llega al momento a quien lo entiende, y a todos un aviso de texto.
- La consulta sin entrar: {"t": "consulta"} como primera línea devuelve lo público y cierra.
- Las órdenes de consola contenido, liquidaciones, liberar, revertir e instancias; la telemetría, en la orden contenido,
  en estado y en el panel.

La liquidación del dinero está en liquidacion.py; las instancias, en instancias.py; lo que arbitra del combate, el azar de
los caballos y el botín que valora, en arbitro.py; el taller y el armero de las bandas, en arsenal_bandas.py; los golpes
grandes en grupo, en golpes_grandes.py. Solo la biblioteca de serie.
"""
import hashlib
import json
import time

from .arbitro import Arbitro
from .arsenal_bandas import ArsenalBandas
from .golpes_grandes import GolpesGrandes
from .idioma import es, tr
from .instancias import Instancias
from .liquidacion import Liquidacion

MODOS = ("no", "privado", "comun")
ORDEN = {"no": 0, "privado": 1, "comun": 2}
# Las quince capacidades, como en juego/contenido.py, y la oleada en que se abre cada una (issue 155, R5).
CAPACIDADES = ("vida", "oficios", "negocios", "clientela", "pesca", "delitos", "historias", "azar", "ciudad", "fiestas", "reglas", "banda",
               "epocas", "vehiculos", "heridas")
OLEADAS = {"vida": 1, "oficios": 1, "negocios": 2, "clientela": 2, "pesca": 2, "delitos": 2, "historias": 2, "azar": 2, "ciudad": 3, "fiestas": 3,
           "reglas": 3, "banda": 3, "epocas": 4, "vehiculos": 5, "heridas": 5}
CON_COMUN = ("negocios", "pesca", "reglas", "fiestas", "azar", "heridas", "delitos")      # las demás no tienen nada que alojar
# Las opciones de cada capacidad en servidor.conf, con el perfil a medida (opciones.py).
CLAVES_CN = ("cn_vida", "cn_oficios", "cn_negocios", "cn_clientela", "cn_pesca", "cn_delitos", "cn_historias", "cn_azar", "cn_ciudad", "cn_fiestas",
             "cn_reglas", "cn_banda", "cn_epocas", "cn_vehiculos", "cn_heridas")
ALIAS_MODO = {"off": "no", "private": "privado", "shared": "comun", "privada": "privado", "común": "comun"}
_TODO = {c: "privado" for c in CAPACIDADES}
PREAJUSTES = {
    "basico": {c: "no" for c in CAPACIDADES},
    "rol_completo": dict(_TODO, heridas="no", reglas="comun", fiestas="comun", pesca="comun"),
    "pve_realista": dict(_TODO, heridas="privado", reglas="comun", fiestas="comun", pesca="comun"),
    "amigos": dict(_TODO, heridas="comun"),
}
ALIAS_PERFIL = {"core": "basico", "full": "rol_completo", "pve": "pve_realista", "friends": "amigos", "custom": "a_medida"}
MAX_ESTADO = 64 * 1024            # lo más que ocupa el estado de lo privado dentro del personaje
CLAVES_ESTADO = ("cn_esquema", "cn_seq", "cn_hora", "cn_pend", "cn_ins", "cn_activos")
TELEMETRIA = ("liquidaciones", "duplicadas", "rechazadas", "recortado", "anomalias", "marcas", "retenido", "ingresos", "ingresos_no", "instancias",
              "instancias_activas", "cortes_liquidando", "azar_ok", "azar_mal", "estado_malo", "consultas", "golpes", "destrozos", "destrozos_mal",
              "guerras", "guerras_mal", "botin_valorado")
# Los juegos de azar cuyas jugadas repite el servidor antes de pagar (juego/contenido.REPITE).
REPITE = ("tragaperras", "caballos")
ORDENES_EN_CONTENIDO = {"content": "contenido", "settlements": "liquidaciones", "release": "liberar", "revert": "revertir", "instances": "instancias"}
AYUDA_CONTENIDO = (
    ("contenido", tr("lo que se juega en línea: el perfil, cada capacidad y las cifras de la liquidación; contenido preajuste y el nombre lo cambia "
                     "(basico, rol_completo, pve_realista, amigos); contenido oleada y un número enciende en privado las capacidades hasta esa oleada")),
    ("liquidaciones", tr("las últimas liquidaciones de dinero, y las cuentas marcadas; con un nombre detrás, las suyas")),
    ("liberar " + tr("nombre"), tr("le devuelve lo que el servidor le tenía retenido por ganancias raras y le quita la marca")),
    ("revertir " + tr("nombre euros"), tr("le quita esos euros de lo que lleva, como mucho lo que tenga; nunca toca casas, negocios ni vehículos")),
    ("instancias", tr("las escenas privadas en marcha y las que se pueden recuperar")),
)


def modo_valido(v):
    v = ALIAS_MODO.get(str(v).strip().lower(), str(v).strip().lower())
    return v if v in ORDEN else "no"


def matriz_de(cfg):
    """El modo de cada capacidad que da una configuración: el del perfil, o el de cada opción con «a_medida»."""
    perfil = ALIAS_PERFIL.get(str(cfg.get("perfil_contenido", "basico")), str(cfg.get("perfil_contenido", "basico")))
    if perfil in PREAJUSTES:
        m = dict(PREAJUSTES[perfil])
    else:
        m = {c: modo_valido(cfg.get(k, "no")) for c, k in zip(CAPACIDADES, CLAVES_CN)}
    return {c: ("privado" if v == "comun" and c not in CON_COMUN else v) for c, v in m.items()}


def nivel_de(m):
    """básico si todo está apagado; mixto si solo hay privado; ampliado si algo está en común."""
    if any(v == "comun" for v in m.values()):
        return "ampliado"
    return "mixto" if any(v == "privado" for v in m.values()) else "basico"


def suma_estado(jd):
    """La suma de lo privado que va en el personaje: si no cuadra, alguien lo ha tocado a mano."""
    crudo = json.dumps({k: jd.get(k) for k in CLAVES_ESTADO}, sort_keys=True, separators=(",", ":"), ensure_ascii=False, default=str)
    return hashlib.sha256(crudo.encode("utf-8")).hexdigest()[:12]


class CnJugador:
    """Lo de cada jugador en esta sesión: lo que su juego dice entender y querer, y lo que se le ha visto gastar."""

    def __init__(self, techo, caps):
        self.techo = techo                     # {capacidad: modo}: lo más que quiere su jugador
        self.caps = caps                       # las capacidades que conoce su juego
        self.gastado = 0                       # lo que se le ha visto gastar en esta sesión (economia._cuadrar_saldo)
        self.gastado_liq = 0                   # lo que llevaba gastado en la última liquidación
        self.azar = {}                         # las semillas de azar que se le han dado: sid -> {...}
        self.t_cn = 0.0
        self.fin = False                       # ha mandado ya la última liquidación al salir
        self.repite = ()                       # los juegos de azar que su juego sabe jugar con la semilla del servidor
        self.apuestas = {}                     # las últimas apuestas a los caballos: bid -> {...} (arbitro.py)
        self.guerra = None                     # la pelea con una banda que lleva en marcha (arbitro.py)


class Contenido(Liquidacion, Instancias, Arbitro, ArsenalBandas, GolpesGrandes):
    """Mixin de Servidor, con la liquidación, las escenas privadas, lo que arbitra del combate y del azar, el armero de las
    bandas y los golpes grandes."""

    def contenido_iniciar(self):
        self.cn_tel = {k: 0 for k in TELEMETRIA}
        self.cn_tic = [0.0, 0, 0.0]            # milisegundos de _tic: suma, vueltas y el máximo
        self.cn_boletin = []                   # lo que se contará en el próximo boletín de la ciudad
        self._cn_mat = None
        self.liquidacion_iniciar()
        self.instancias_iniciar()
        self.arbitro_iniciar()
        self.arsenal_iniciar()
        self.golpes_iniciar()

    # ------------------------------------------------------------------ el perfil
    def cn_matriz(self):
        clave = tuple(str(self.cfg.get(k, "")) for k in ("perfil_contenido",) + CLAVES_CN)
        if self._cn_mat is None or self._cn_mat[0] != clave:
            self._cn_mat = (clave, matriz_de(self.cfg))
        return self._cn_mat[1]

    def cn_nivel(self):
        return nivel_de(self.cn_matriz())

    def cn_modo(self, j, cap):
        """El modo que vale para un jugador: lo más bajo entre el servidor y lo que quiere él. Un juego que no lo entiende, no."""
        cn = getattr(j, "cn", None)
        if cn is None or cap not in cn.caps:
            return "no"
        a, b = self.cn_matriz().get(cap, "no"), cn.techo.get(cap, "no")
        return a if ORDEN[a] <= ORDEN.get(b, 0) else b

    def cn_limites(self):
        return {k: int(self.cfg[k]) for k in ("techo_pct", "privado_euros_hora", "instancias_max", "instancia_minutos", "instancia_grupo_max")}

    def contenido_publico(self, j=None):
        return {"v": 1, "perfil": str(self.cfg.get("perfil_contenido", "basico")), "nivel": self.cn_nivel(), "sis": dict(self.cn_matriz()),
                "limites": self.cn_limites(), "agregados": self.cn_agregados(), "arbitra": self.cn_arbitra(), "bandas": self.golpes_publico(),
                "repite": [x for x in REPITE if x != "caballos" or self.cn_caballos() is not None]}

    def contenido_ok(self, j):
        """Lo que va en ok["servidor"]: solo a quien lo entiende."""
        return {"contenido": self.contenido_publico(j)} if "contenido" in j.sabe else {}

    def contenido_hola(self, j, m):
        """El saludo: qué capacidades conoce su juego y hasta dónde las quiere. Un juego anterior no manda «cn»."""
        cn = m.get("cn")
        if "contenido" not in j.sabe or not isinstance(cn, dict):
            j.cn = None
            return
        caps = {str(c) for c in (cn.get("caps") or [])[:40] if str(c) in OLEADAS}
        techo = {}
        for c, v in (cn.get("techo") or {}).items() if isinstance(cn.get("techo"), dict) else ():
            if str(c) in OLEADAS:
                techo[str(c)] = modo_valido(v)
        j.cn = CnJugador(techo, caps)
        j.cn.repite = tuple(str(x) for x in (cn.get("repite") or [])[:8] if str(x) in REPITE)

    def contenido_entra(self, j):
        """Ya dentro: lo que el servidor le guardaba (lo liberado, lo revertido) y la escena privada que se quedó a medias."""
        if j.cn is None or j.cuenta is None:
            return
        libro = self.alm.privado(j.cuenta)
        if int(libro.get("liberar", 0) or 0) > 0:
            self._cn_dar_liberado(j, int(libro["liberar"]))
            libro["liberar"] = 0
        if int(libro.get("revertir", 0) or 0) > 0:
            n = min(int(libro["revertir"]), max(0, int(j.dinero)))
            if n > 0:
                self._cobrar(j, n, es("lo que el servidor ha revertido de tus ganancias"))
            libro["revertir"] = 0
        self.alm.poner_privado(j.cuenta, libro)
        self.instancias_entra(j)
        self.arsenal_entra(j)
        self.golpes_entra(j)

    def contenido_sale(self, j):
        if j.cn is None:
            return
        if not j.cn.fin and self.cn_modo_algo(j):
            self.cn_tel["cortes_liquidando"] += 1             # se ha ido sin la última liquidación: vale la última aceptada (R11)
        self.golpes_sale(j)
        self.instancias_sale(j)

    def cn_modo_algo(self, j):
        return any(self.cn_modo(j, c) != "no" for c in CAPACIDADES)

    def contenido_cambia(self, antes):
        """Quien administra ha cambiado el perfil con el servidor en marcha: a quien lo entiende le llega el perfil nuevo; a
        todos, un aviso. Se apunta para el boletín. Volver a básico lo apaga todo sin borrar nada."""
        despues = self.cn_matriz()
        if antes == despues:
            return
        texto = es("Quien lleva el servidor ha cambiado lo que se juega en línea. Ahora el contenido es %s.") % {
            "basico": es("básico, lo de siempre"), "mixto": es("mixto: lo de tu juego, con el dinero justificado"),
            "ampliado": es("ampliado: algunas cosas las lleva el servidor para todos")}[nivel_de(despues)]
        self.cn_boletin.append(texto)
        for j in list(self.jugadores.values()):
            if not j.dentro or j.bot:
                continue
            if "contenido" in j.sabe:
                self._enviar(j, {"t": "cn", "que": "perfil", "c": self.contenido_publico(j)})
            self._aviso(j, texto, "notificacion")
        self.log(tr("Contenido en línea: %s.") % ", ".join("%s %s" % (c, despues[c]) for c in CAPACIDADES))

    def contenido_consulta(self, j):
        """Una consulta sin entrar: lo público del servidor, y se cierra. Devuelve False para que la conexión se cierre."""
        self.cn_tel["consultas"] += 1
        self._enviar(j, {"t": "consulta", "nombre": self.cfg["nombre"], "jugadores": self._cuantos(), "max_jugadores": int(self.cfg["max_jugadores"]),
                         "mundo": self.mundo.get("version"), "contenido": self.contenido_publico()})
        return False

    def contenido_partida(self, j, p, fila):
        """Lo privado que va dentro del personaje: si ocupa demasiado o su suma no cuadra, se queda lo de antes y se apunta."""
        jd = p.get("jugador") if isinstance(p, dict) else None
        if not isinstance(jd, dict) or not any(k in jd for k in CLAVES_ESTADO):
            return p
        crudo = json.dumps({k: jd.get(k) for k in CLAVES_ESTADO}, separators=(",", ":"), ensure_ascii=False, default=str)
        if len(crudo) <= MAX_ESTADO and jd.get("cn_suma") == suma_estado(jd):
            return p
        self.cn_tel["estado_malo"] += 1
        self.log(tr("Lo privado del personaje de %s no cuadra o es demasiado grande: se queda lo de antes.") % j.nombre)
        try:
            viejo = (json.loads(fila["partida"]) or {}).get("jugador") or {} if fila is not None and fila["partida"] else {}
        except (ValueError, TypeError, AttributeError):
            viejo = {}
        for k in CLAVES_ESTADO + ("cn_suma",):
            if k in viejo:
                jd[k] = viejo[k]
            else:
                jd.pop(k, None)
        return p

    # ------------------------------------------------------------------ cada vuelta
    def _tic_medido(self, k):
        """Una vuelta del servidor (_tic), midiendo lo que tarda: la telemetría de la issue 155 (R22)."""
        t0 = time.perf_counter()
        self._tic(1.0, k)
        self.contenido_paso(k, (time.perf_counter() - t0) * 1000.0)

    def contenido_paso(self, k, ms):
        """Desde _tic: lo que tarda cada vuelta (la telemetría) y, cada medio minuto, las instancias que caducan."""
        t = self.cn_tic
        t[0] += ms
        t[1] += 1
        t[2] = max(t[2], ms)
        if k % 30 == 0:
            self.instancias_paso()
            self.golpes_paso()
        hora = int(self.reloj // 60) % 24
        if hora != getattr(self, "_cn_hora", hora):
            self.cn_reglas_hora()
            self.arsenal_hora()
        self._cn_hora = hora

    def contenido_medianoche(self):
        """La poda de la auditoría, las fiestas del día y, cada lunes, el boletín de la ciudad."""
        self.liquidacion_podar()
        self.cn_fiestas_hoy()
        if (self.dia - 1) % 7 == 0:
            partes = list(self.cn_boletin)
            ag = self.cn_agregados()
            if any(abs(v - 1.0) > 0.01 for v in ag.values()):
                partes.append(es("La demanda de los negocios está al %d por ciento y el precio del pescado en la lonja al %d por ciento.") % (
                    round(ag.get("negocios", 1.0) * 100), round(ag.get("pesca", 1.0) * 100)))
            self.cn_boletin = []
            self.cn_semana = {"negocios": 0, "pesca": 0, "dia": self.dia}
            if partes:
                for j in self.jugadores.values():
                    if j.dentro and not j.bot:
                        self._aviso(j, es("Boletín de la ciudad: %s") % " ".join(partes), "notificacion")

    def contenido_estado_txt(self):
        """Lo que añade la orden estado: el perfil y cómo va la liquidación."""
        r = self.contenido_resumen()
        return " " + tr("Contenido en línea: perfil %s, nivel %s; %d liquidaciones, %d euros recortados, %d escenas privadas en marcha.") % (
            r["perfil"], r["nivel"], r["liquidaciones"], r["recortado"], r["instancias_activas"])

    def contenido_resumen(self):
        t = self.cn_tic
        return dict(self.cn_tel, perfil=str(self.cfg.get("perfil_contenido", "basico")), nivel=self.cn_nivel(), instancias_activas=self.instancias_cuantas(),
                    tic_ms_media=round(t[0] / t[1], 3) if t[1] else 0.0, tic_ms_max=round(t[2], 3))

    # ------------------------------------------------------------------ mensajes
    def _m_cn(self, j, m):
        que = m.get("que")
        if not isinstance(que, str) or not que.replace("_", "").isalnum() or j.cn is None:
            return
        f = getattr(self, "_cn_m_" + que, None)
        if f is not None:
            f(j, m)

    def _cn_enviar(self, j, que, **mas):
        self._enviar(j, dict(mas, t="cn", que=que))

    # ------------------------------------------------------------------ la consola
    def orden_contenido(self, que, resto):
        partes = resto.split()
        if que == "contenido":
            if len(partes) >= 2 and partes[0] in ("preajuste", "preset", "perfil", "profile"):
                nombre = ALIAS_PERFIL.get(partes[1].lower(), partes[1].lower())
                if nombre not in PREAJUSTES:
                    return tr("No conozco ese preajuste. Son: basico, rol_completo, pve_realista y amigos.")
                antes = self.cn_matriz()
                self.cfg["perfil_contenido"] = nombre
                self.contenido_cambia(antes)
                return tr("Perfil de contenido: %s, hasta que el servidor se reinicie. Para dejarlo fijo, ponlo en la configuración.") % nombre
            if len(partes) >= 2 and partes[0] in ("oleada", "wave"):
                try:
                    n = max(0, min(5, int(partes[1])))
                except ValueError:
                    return tr("Detrás de contenido oleada va un número, de 0 a 5.")
                antes = self.cn_matriz()
                self.cfg["perfil_contenido"] = "a_medida"
                for c in CAPACIDADES:
                    actual = antes.get(c, "no")
                    self.cfg["cn_" + c] = actual if OLEADAS[c] <= n and actual != "no" else ("privado" if OLEADAS[c] <= n else "no")
                self.contenido_cambia(antes)
                return tr("Encendidas en privado las capacidades de las oleadas 1 a %d, hasta que el servidor se reinicie.") % n
            r = self.contenido_resumen()
            m = self.cn_matriz()
            return (tr("Contenido en línea: perfil %s, nivel %s. ") % (r["perfil"], r["nivel"])
                    + "; ".join("%s %s" % (c, m[c]) for c in CAPACIDADES) + ". "
                    + tr("Liquidaciones %d, duplicadas %d, rechazadas %d, euros recortados %d, anomalías %d, marcas %d, retenido %d euros, "
                         "instancias activas %d, cortes en plena liquidación %d, azar comprobado %d y rechazado %d. "
                         "Cada vuelta del servidor tarda %.3f milisegundos de media y %.3f como mucho.") % (
                        r["liquidaciones"], r["duplicadas"], r["rechazadas"], r["recortado"], r["anomalias"], r["marcas"], r["retenido"],
                        r["instancias_activas"], r["cortes_liquidando"], r["azar_ok"], r["azar_mal"], r["tic_ms_media"], r["tic_ms_max"])
                    + " " + tr("Golpes con heridas arbitradas %d, destrozos validados %d y rechazados %d, peleas con bandas %d y no dadas por buenas %d, "
                               "botines valorados %d.") % (r["golpes"], r["destrozos"], r["destrozos_mal"], r["guerras"], r["guerras_mal"], r["botin_valorado"]))
        if que == "liquidaciones":
            return self.liquidacion_texto(resto.strip())
        if que == "liberar":
            return self.liquidacion_liberar(resto.strip())
        if que == "revertir":
            nombre, _, cifra = resto.strip().rpartition(" ")
            try:
                return self.liquidacion_revertir(nombre.strip(), int(cifra))
            except ValueError:
                return tr("Escribe revertir, el nombre del jugador y los euros.")
        if que == "instancias":
            return " ".join((self.instancias_texto(), self.golpes_texto(), self.arsenal_texto()))
        return ""
