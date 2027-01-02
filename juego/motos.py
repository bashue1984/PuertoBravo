"""Caerse de la moto y el casco (1.8.3).

- Caerse: al chocar en moto, bici, quad o scooter por encima de cierta velocidad, contra un vehículo o contra una pared,
  sales despedid[o|a] unos metros hacia delante, caes al suelo fuera del vehículo y pierdes salud según la velocidad. Con
  los atropellos realistas puestos, también puedes romperte algo o hacerte una herida, como en un atropello
  (vehiculos_calle.py). Se oye la caída, el vehículo se queda en el suelo, de lado y parado, y para volver a subir te
  acercas y lo levantas con la F. Igual si conduce el piloto del GPS. Se ajusta en Opciones, Movimiento y conducción
  («Caerse de la moto al chocar»): normal, que es lo de serie; leve (menos daño, sin lesiones y hace falta ir más rápido);
  realista (más daño y más lesiones, y basta con menos velocidad); o sin caída, y un choque en moto es como en un coche.
- Las motos nuevas de la 1.8.3 se venden siempre en las tiendas de motos; con la opción «Las motos nuevas por la calle»
  también circulan y aparecen aparcadas.
- El casco: se vende en las tiendas de motos (los concesionarios que tienen motos). Si lo tienes, te lo pones al subir a
  una moto, una bici, un quad o un scooter (se oye el cierre) y te lo quitas al bajar. Con él, la caída hace menos daño y
  es más difícil lesionarse. Sin casco, la primera vez que subes a una moto se te avisa.
- Las motos y los demás vehículos de dos ruedas se reconocen por su motor o por la marca «dos_ruedas» del modelo.
- Los choques entre vehículos (Opciones, Movimiento y conducción, «Choques entre vehículos»): normal, lo de siempre;
  realista, el golpe se reparte según la masa de la clase de cada uno (en camión contra un coche, el coche se lleva casi
  todo y tú apenas lo notas) y a quien va en moto o en bici del tráfico le tiras al suelo, como en un atropello, y a veces
  te denuncia; suave, tu vehículo y tú os lleváis la mitad. Con cualquiera, una bici destrozada no arde: queda en chatarra.
  Solo con realista, también el tranvía y el tren (transporte.py): estrellarte contra el tranvía es como contra un camión,
  sin el tope de antes, y te haces daño o te caes de la moto; el tren destroza lo que pesa poco, deja muy tocado un
  camión, y te llevas un buen golpe dentro, o en moto y en bici te arrolla como a pie.

Los números y las frases están en data/datos/aliento_motos.json (sección caidas_moto), que un mod puede cambiar.
"""
from .i18n import tr
import math
import random

from .ajustes import Ajustes, quien_es
from . import caos, vehiculos_calle, vehiculos_electricos

AJ = Ajustes("caidas_moto", {
    "vel_minima": 9, "dano_base": 12, "dano_ms": 2.6, "casco_pct": 45, "metros_despedido": 6, "lesion_vel": 12, "lesion_pct": 45,
    "casco_lesion_pct": 50, "leve_dano": 0.5, "leve_vel": 1.3, "realista_dano": 1.5, "realista_vel": 0.8, "realista_lesion": 1.4,
    "peso_min": 0.25, "peso_max": 1.75, "otros_vel": 9, "otros_dano_base": 15, "otros_dano_ms": 3, "denuncia_pct": 33,
    "suave_dano": 0.5, "tranvia_dano": 6, "tren_dano": 0.075, "tren_dano_max": 1.5, "tren_cuerpo": 70,
}, {
    "modelos_nuevos": ["moto_rayo", "chopper", "trail", "ciclomotor", "moto_electrica"],
    "clases": ["moto", "bici"],
    "excluidos": ["buggy"],
    "sin_fuego": ["bici"],
    "objeto_casco": ["casco_moto"],
    "frases_caida": [tr("¡Te caes de {vehiculo}! Sales despedid[o|a] y ruedas por el asfalto.")],
    "frases_casco": [tr("El casco se lleva el golpe en la cabeza.")],
    "frases_sin_casco": [tr("Sin casco, el golpe es mucho peor.")],
    "frases_tumbada": [tr("{Vehiculo} se queda en el suelo, de lado. Acércate y pulsa F para levantar {vehiculo} y volver a subir.")],
    "frases_levantar": [tr("Levantas {vehiculo} del suelo.")],
    "frases_ponerse_casco": [tr("Te pones el casco.")],
    "frases_aviso_casco": [tr("Vas sin casco: si te caes, te harás mucho más daño. Se venden en las tiendas de motos.")],
    "frases_tiras": [tr("¡Le das a {vehiculo}: {quien} sale despedid{o} y cae rodando por el asfalto!")],
    "frases_chatarra": [tr("No queda nada de {vehiculo}: solo chatarra retorcida.")],
}, cero=("dano_base", "dano_ms", "casco_pct", "lesion_pct", "casco_lesion_pct", "metros_despedido", "peso_min", "otros_dano_base", "otros_dano_ms",
         "denuncia_pct", "suave_dano", "tranvia_dano", "tren_dano", "tren_cuerpo"))

# Los motores de los vehículos de dos ruedas: no tienen puerta ni cabina ni cinturón
MOTORES_DOS_RUEDAS = ("motor_moto", "motor_bici", "motor_chopper", "motor_electrico")


def dos_ruedas(modelo):
    """¿Es una moto, una bici, un quad o un scooter? Porque el modelo lo dice, o por su motor, salvo que su clase de masa
    lo ponga con los coches o los pesados (el taxi eléctrico lleva el zumbido de la moto eléctrica y es un coche)."""
    modelo = modelo or {}
    if modelo.get("dos_ruedas"):
        return True
    if modelo.get("motor", "") not in MOTORES_DOS_RUEDAS:
        return False
    return not any(modelo.get("id") in c["modelos"] for c in vehiculos_calle.CLASES if c["id"] not in ("moto", "bici"))


def puede_caer(modelo):
    """Los que te tiran al suelo al chocar: los de las clases de masa de la lista (moto y bici), salvo los excluidos."""
    modelo = modelo or {}
    if modelo.get("barco") or modelo.get("vuela") or modelo.get("id") in AJ.lista("excluidos"):
        return False
    return vehiculos_calle.clase_de(modelo)["id"] in AJ.lista("clases") or dos_ruedas(modelo)


def reparto(a, b, tope=True):
    """La parte del golpe que se lleva «a» al chocar con «b» según lo que pesan (sus clases de masa): 1 si pesan lo mismo,
    más si «b» pesa más y menos si pesa menos, entre peso_min y peso_max. Sin el tope de abajo es lo que se lleva quien va
    dentro de «a»: en un camión contra un coche, casi nada; contra otro camión, lo de siempre."""
    ma = float(vehiculos_calle.clase_de(a.modelo)["masa"])
    mb = float(vehiculos_calle.clase_de(b.modelo)["masa"])
    if ma <= 0 or mb <= 0:
        return 1.0
    return min(AJ("peso_max"), max(AJ("peso_min") if tope else 0.0, 2.0 * mb / (ma + mb)))


def sin_fuego(v):
    """¿Se queda en chatarra en vez de arder al quedarse sin vida? Las bicis: no llevan motor, ni gasolina, ni batería."""
    return vehiculos_calle.clase_de(v.modelo)["id"] in AJ.lista("sin_fuego")


def id_casco():
    lista = AJ.lista("objeto_casco")
    return lista[0] if lista else "casco_moto"


def _frase(k, **kw):
    extra = {c[:1].upper() + c[1:]: (str(v)[:1].upper() + str(v)[1:]) for c, v in kw.items()}
    return quien_es(AJ.frase(k, **kw, **extra))


def vende_cascos(p, l):
    """Una tienda de motos: un concesionario que vende algún vehículo de dos ruedas."""
    if l is None or l.tipo != "concesionario":
        return False
    marcas = l.get("modelos")
    return any(dos_ruedas(mo) and mo.get("precio") and not mo.get("barco") and (not marcas or mo["id"] in marcas) for mo in p.datos["vehiculos"])


def objeto_casco(p):
    return next((o for o in p.datos.get("objetos", []) if o.get("id") == id_casco()), None)


def opcion_casco(p, l, Opcion):
    """La compra del casco en una tienda de motos, o None si aquí no se venden."""
    o = objeto_casco(p)
    if o is None or not vende_cascos(p, l):
        return None

    def comprar():
        if p.j.objetos.get(o["id"], 0) > 0:
            p.app.son("error")
            p.decir(tr("Ya tienes casco: te lo pones solo al subir a una moto."), True)
            return
        if p.pagar(int(o.get("precio", 0))):
            p.j.objetos[o["id"]] = 1
            p.son("casco_moto", cat="interfaz")
            p.decir(tr('Compras {nombre}. Te lo pones solo al subir a una moto, una bici, un quad o un scooter, y te protege si te caes.').format(nombre=o["nombre"].lower()), True)
    return Opcion(lambda: tr('{nombre}: {precio} euros').format(nombre=o["nombre"], precio=o.get("precio", 0)) + (tr(", ya lo tienes") if p.j.objetos.get(o["id"], 0) > 0 else ""),
                  comprar, ayuda=o.get("desc") or "")


def preparar_caida(p, v, imp):
    """La misma caída física, antes de soltar al ocupante y detener su vehículo."""
    nivel = p.cfg["caidas_moto"]
    f_dano = AJ(nivel + "_dano") if nivel in ("leve", "realista") else 1.0
    f_vel = AJ(nivel + "_vel") if nivel in ("leve", "realista") else 1.0
    minima = AJ("vel_minima") * f_vel
    if (v is None or not isinstance(imp, (int, float)) or not math.isfinite(imp)
            or nivel == "sin" or imp < minima or not puede_caer(v.modelo)
            or getattr(v, "fase", None) not in (None, "tierra")):
        return None
    rad = math.radians(v.rumbo)
    sx, sy = math.sin(rad), math.cos(rad)
    if v.vel < 0:
        sx, sy = -sx, -sy
    lejos = AJ("metros_despedido") * min(1.5, imp / 20.0) + 1.0
    x, y = v.x, v.y
    for k in range(int(lejos * 2), 0, -1):
        px, py = v.x + sx * k * 0.5, v.y + sy * k * 0.5
        if p.mundo.transitable(px, py):
            x, y = px, py
            break
    if (x, y) == (v.x, v.y) or not p.mundo.transitable(x, y):
        x, y = p.mundo.punto_libre(v.x, v.y)
    return dict(nivel=nivel, f_dano=f_dano, f_vel=f_vel, minima=minima, x=x, y=y)


def dano_caida(imp, caida, casco):
    dano = (AJ("dano_base") + max(0.0, imp - caida["minima"]) * AJ("dano_ms")) * caida["f_dano"]
    return dano * max(0.0, 1.0 - AJ("casco_pct") / 100.0) if casco else dano


def lesion_caida(p, imp, caida, casco):
    """Sorteo nativo compartido; cada controlador aplica la lesión a su propio cuerpo."""
    if p.cfg["atropellos_realistas"] and caida["nivel"] != "leve" and imp >= AJ("lesion_vel") * caida["f_vel"]:
        from . import vehiculos_calle as VC
        prob = AJ("lesion_pct") * ((1.0 - AJ("casco_lesion_pct") / 100.0) if casco else 1.0) * (AJ("realista_lesion") if caida["nivel"] == "realista" else 1.0)
        if random.random() * 100 < prob:
            ops = [x for x in VC.LESIONES if x["fractura"] and x["peso"] > 0]
            if ops and random.random() < 0.6:
                return random.choices(ops, weights=[x["peso"] for x in ops])[0]["id"]
            if VC.lesion("herida"):
                return "herida"
    return None


class Motos:
    """Mixin de Partida."""

    def mt_en_calle(self, ident):
        """¿Puede salir este modelo en el tráfico o aparcado? Las motos nuevas y los eléctricos nuevos, solo con su opción."""
        return (self.cfg["motos_calle"] or ident not in AJ.lista("modelos_nuevos")) and vehiculos_electricos.en_calle(self, ident)

    def mt_tiene_casco(self):
        return self.j.objetos.get(id_casco(), 0) > 0

    def mt_al_subir(self, v, txt):
        """Al subir: si estaba en el suelo, lo levantas; en una moto, te pones el casco si lo tienes. Devuelve el texto."""
        antes = ""
        if getattr(v, "tumbada", False):
            v.tumbada = False
            self.son("levantarse", vol=0.8, tono=0.7)
            antes = _frase("frases_levantar", vehiculo=v.nombre) + " "
        self.mt_casco_puesto = False
        if not dos_ruedas(v.modelo) and not puede_caer(v.modelo):
            return antes + txt
        if self.mt_tiene_casco():
            self.mt_casco_puesto = True
            self.sis.peinado.al_subir_con_casco()               # al bajar, el pelo aplastado (peinado.py)
            self.son("casco_moto", vol=0.7)
            return antes + _frase("frases_ponerse_casco") + " " + txt
        if self.cfg["caidas_moto"] != "sin" and not getattr(self, "mt_avisado_casco", False):
            self.mt_avisado_casco = True
            return antes + txt + " " + _frase("frases_aviso_casco")
        return antes + txt

    def mt_al_bajar(self, v):
        if getattr(self, "mt_casco_puesto", False):
            self.mt_casco_puesto = False
            self.son("casco_moto", vol=0.45, tono=0.85)          # te lo quitas

    def mt_caida(self, v, imp, vehiculo=False):
        """Un choque en tu vehículo a imp metros por segundo. Si es de los que tiran al suelo y vas rápido, sales despedid[o|a].
        vehiculo: el choque es contra otro vehículo, y con «Choques entre vehículos» en suave nadie se cae por eso (contra
        una pared, sí). Devuelve True si te has caído (el daño al cuerpo ya está hecho)."""
        if vehiculo and self.cfg["choques"] == "suave":
            return False
        j = self.j
        if v is None or j.veh is not v or self.transicion or self.chofer_conduce():
            return False
        caida = preparar_caida(self, v, imp)
        if caida is None:
            return False
        casco = self.mt_tiene_casco()
        self.salir_vehiculo(forzado=True)
        self.pas_veh = None
        self.mt_casco_puesto = False
        v.vel, v.tumbada, v.en_marcha, v.motor_apagado = 0.0, True, False, True
        j.x, j.y = caida["x"], caida["y"]
        j.agachado = False
        self.son("caida_moto", xy=(v.x, v.y), ref=6, maxd=90, vol=1.0)
        self.app.vibrar(1.0, 1.0, 600)
        j.stats["caidas_moto"] = j.stats.get("caidas_moto", 0) + 1
        self.decir(_frase("frases_caida", vehiculo=v.nombre) + " " + _frase("frases_casco" if casco else "frases_sin_casco"), True)
        self.danar_jugador(dano_caida(imp, caida, casco), None)
        if self.transicion or j.salud <= 0:
            return True
        lesion = lesion_caida(self, imp, caida, casco)
        if lesion:
            self.vc_lesionar(lesion)
        self.decir(_frase("frases_tumbada", vehiculo=v.nombre))
        return True

    def mt_choque(self, v, o):
        """Lo que multiplica el daño de un choque de tu vehículo v contra o: (al tuyo, al otro, a ti). Según la opción
        «Choques entre vehículos»: normal, lo de siempre; realista, según lo que pesa cada uno; suave, a ti y a tu
        vehículo os duele menos. Con el vehículo de una misión, siempre lo de siempre."""
        modo = self.cfg["choques"]
        if o.tag == "objetivo" or modo not in ("realista", "suave"):
            return 1.0, 1.0, 1.0
        if modo == "suave":
            return AJ("suave_dano"), 1.0, AJ("suave_dano")
        return reparto(v, o), reparto(o, v), reparto(v, o, False)

    def mt_tirar(self, v, o, imp):
        """Le das con tu vehículo a una moto o una bici del tráfico a imp metros por segundo: desde la velocidad de las
        caídas, quien la lleva sale despedid{o} y queda en el suelo, como en un atropello (que lo es), y la moto se queda
        tumbada. Si sobrevive, a veces te denuncia al rato aunque nadie lo haya visto (caos.py). Devuelve True si cae."""
        if (self.cfg["choques"] != "realista" or self.cfg["caidas_moto"] == "sin" or o.ia != "trafico" or not o.ocupado or o.tag or getattr(self, "en_servidor", False)
                or imp < AJ("otros_vel") or not puede_caer(o.modelo)):
            return False
        o.ocupado = False
        o.ia = None
        o.vel = 0.0
        o.tumbada = True
        o.en_marcha = False
        o.motor_apagado = True
        rad = math.radians(v.rumbo)
        sx, sy = (math.sin(rad), math.cos(rad)) if v.vel >= 0 else (-math.sin(rad), -math.cos(rad))
        lejos = AJ("metros_despedido") * min(1.5, imp / 20.0) + 1.0
        x, y = o.x, o.y
        for k in range(int(lejos * 2), 0, -1):                   # por los aires hacia donde ibas tú, hasta donde no haya pared
            if self.mundo.transitable(o.x + sx * k * 0.5, o.y + sy * k * 0.5):
                x, y = o.x + sx * k * 0.5, o.y + sy * k * 0.5
                break
        q = caos._persona(self, x, y)
        self.son("caida_moto", xy=(o.x, o.y), ref=6, maxd=90, vol=1.0)
        self.decir(caos._huecos(AJ.frase("frases_tiras"), caos._g(q), quien=caos._quien(q), vehiculo=o.nombre), True)
        self.danar_persona(q, AJ("otros_dano_base") + max(0.0, imp - AJ("otros_vel")) * AJ("otros_dano_ms"), atropello=True)
        if q.muerto or getattr(q, "ko", 0) > 0:
            return True
        q.activo = False
        q.hostil = False
        if self.cfg["atropello_escena"]:                         # en el suelo un rato, gimiendo, y la ambulancia (vehiculos_calle.py)
            q.atrop_tras, q.estado = "huye", "atropellado"
            q.atrop_suelo = vehiculos_calle.AJ("suelo_max")
            q.t_gemido = self.t + vehiculos_calle.AJ("gemido_cada")
            self.aviso_ambulancia(q.x, q.y)
        else:
            q.estado, q.t_estado = "huye", 12
        if random.random() * 100 < AJ("denuncia_pct"):
            caos._denuncia_luego(self, caos.AJ("puntos_denuncia") * caos.factor(self), tr("atropello"), q)
        return True

    def mt_chatarra(self, v):
        """Una bici que se queda sin vida no arde ni explota: queda hecha chatarra y se quita. Si era tuya, cuenta como un
        siniestro para el seguro, como si hubiera explotado; si la llevaba alguien de la calle, se va a pie."""
        if not sin_fuego(v):
            return False
        v.salud = 0
        if v is self.j.veh:
            self.salir_vehiculo(forzado=True)
        elif v.ocupado and v.ia == "trafico":
            q = caos._persona(self, v.x + 1.5, v.y + 1.5)
            q.activo = False
            q.estado, q.t_estado = "huye", 12
        self.son("choque", xy=(v.x, v.y), ref=8, tono=1.3)
        self.decir(_frase("frases_chatarra", vehiculo=v.nombre))
        if self.es_mio(v):
            self.seguro_siniestro(v)
        if getattr(v, "plaza", None) is not None:
            self.plazas_usadas.add(v.plaza)
        self.quitar_vehiculo(v)
        return True

    def mt_tranvia(self, v, imp):
        """Con los choques realistas, te estrellas con tu vehículo contra el tranvía a imp metros por segundo: como contra
        un camión, pero el tuyo se lleva tranvia_dano veces el golpe, sin el tope de 16 de antes. Te haces daño, y en moto
        o en bici te caes. Devuelve False con normal o suave: lo de siempre (transporte.py)."""
        if self.cfg["choques"] != "realista" or v.modelo.get("vuela") or v.modelo.get("barco"):
            return False
        fg = self._golpe(v)
        self.danar_vehiculo(v, imp * 0.6 * AJ("tranvia_dano") * (1 - 0.03 * self.nivel("conduccion")) * (1 - self.sis.habilidades.extra("choques")) * fg)
        if v.muerto or self.mt_caida(v, imp, vehiculo=True):
            return True
        mt, mv = float(vehiculos_calle.clase("tranvia")["masa"]), float(vehiculos_calle.clase_de(v.modelo)["masa"])
        pj = min(AJ("peso_max"), 2.0 * mt / max(1.0, mt + mv))
        if imp * pj > 14:
            self.danar_jugador(imp * 0.4 * fg * pj, None)
        return True

    def mt_tren(self, v, ax, ay, origen, vel, texto):
        """Con los choques realistas, el tren embiste tu vehículo: le quita su vida entera por cada vez que el tren pesa
        más que él, por tren_dano, hasta tren_dano_max veces su vida (un coche o una moto quedan destrozados; un camión,
        muy tocado). Dentro te llevas un golpe de hasta tren_cuerpo; en moto o en bici, te arrolla como a pie. Devuelve
        False con normal o suave: lo de siempre (transporte.py)."""
        if self.cfg["choques"] != "realista" or v.modelo.get("vuela") or v.modelo.get("barco"):
            return False
        veces = float(vehiculos_calle.clase("tren")["masa"]) / max(1.0, float(vehiculos_calle.clase_de(v.modelo)["masa"]))
        parte = min(AJ("tren_dano_max"), veces * AJ("tren_dano"))
        v.vel = 0.0
        v.x, v.y = ax, ay
        if puede_caer(v.modelo):
            self.salir_vehiculo(forzado=True)
            self.danar_vehiculo(v, v.salud_max * parte)
            self.j.x, self.j.y = ax, ay
            self.vc_arrollado("tren", vel, origen, 60, texto)
            return True
        self.decir(tr("¡El tren embiste tu vehículo y lo saca de las vías!"))
        self.danar_vehiculo(v, v.salud_max * parte)
        self.danar_jugador(AJ("tren_cuerpo") * min(1.0, parte), origen)
        return True
