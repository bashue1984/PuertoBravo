"""El receptador también tiene sus días (1.8.3). Opción «Precios del receptador» (Opciones, Vida, reputación y
consecuencias, junto al mercado negro): fijos, como antes, o con su semana, que es lo de serie.

Cada receptador (cada desguace que compra coches y lo que se paga por la mercancía en cada barrio, tactica.py) sigue un
patrón semanal que no se dice: unas semanas paga al azar, otras va bajando, otras tiene un pico pequeño y otras un pico
grande a mitad de semana. El patrón de la semana siguiente depende del de esta (una cadena de Markov, con sus pesos en
los datos), así que se puede aprender. Se aprende por los rumores (la charla de la calle, la peluquería, el taxi, El
Muelle): «En el desguace pagan poco el lunes, pero el jueves se dispara». Lo que has oído de esta semana sale en el
móvil, en Mercado negro. Mientras una banda está en guerra de sucesión (conspiraciones.py), los receptadores de su
barrio pagan menos. En un servidor en línea no hay mercado negro.

Los patrones y sus pesos están en data/datos/crimen_memoria.json (secciones receptador_semana y patrones_receptador).
"""
from .i18n import tr
import random

from .ajustes import Ajustes
from .crimen_memoria import pares, activo_aqui

AJ = Ajustes("receptador_semana", {"pista_prob": 30}, {
    "frases_pista": [tr("Dicen que en {receptor} pagan poco el {bajo}, pero el {alto} se dispara.")],
    "frases_menu": [tr("Lo que has oído de esta semana: paga poco el {bajo} y mucho el {alto}.")],
}, cero=("pista_prob",))

DIAS = ("lunes", "martes", "miercoles", "jueves", "viernes", "sabado", "domingo")
PATRONES_SERIE = [
    {"id": "aleatorio", "nombre": tr("al azar"), "lunes": 1.0, "martes": 1.0, "miercoles": 1.0, "jueves": 1.0, "viernes": 1.0, "sabado": 1.0, "domingo": 1.0,
     "azar": 35, "siguiente": ["aleatorio=20", "baja=30", "pico_pequeno=35", "pico_grande=15"]},
    {"id": "baja", "nombre": tr("bajando"), "lunes": 1.1, "martes": 1.0, "miercoles": 0.9, "jueves": 0.8, "viernes": 0.7, "sabado": 0.65, "domingo": 0.6,
     "azar": 5, "siguiente": ["aleatorio=45", "baja=5", "pico_pequeno=25", "pico_grande=25"]},
    {"id": "pico_pequeno", "nombre": tr("con un pico pequeño"), "lunes": 0.85, "martes": 0.9, "miercoles": 1.25, "jueves": 1.45, "viernes": 1.2, "sabado": 0.9, "domingo": 0.85,
     "azar": 8, "siguiente": ["aleatorio=45", "baja=15", "pico_pequeno=15", "pico_grande=25"]},
    {"id": "pico_grande", "nombre": tr("con un pico grande"), "lunes": 0.7, "martes": 0.8, "miercoles": 0.9, "jueves": 2.2, "viernes": 1.3, "sabado": 0.75, "domingo": 0.7,
     "azar": 8, "siguiente": ["aleatorio=50", "baja=20", "pico_pequeno=25", "pico_grande=5"]},
]
PATRONES = {x["id"]: dict(x) for x in PATRONES_SERIE}


def _num(v, serie):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def configurar(datos):
    lista = [x for x in (datos.get("patrones_receptador") or []) if isinstance(x, dict) and x.get("id")]
    PATRONES.clear()
    for x in (lista or PATRONES_SERIE):
        p = {"id": str(x["id"]), "nombre": str(x.get("nombre") or x["id"]), "azar": max(0.0, min(90.0, _num(x.get("azar"), 0.0))),
             "siguiente": [str(s) for s in (x.get("siguiente") or []) if str(s).strip()]}
        for d in DIAS:
            p[d] = max(0.05, _num(x.get(d), 1.0))
        PATRONES[p["id"]] = p
    _MEMO.clear()


_MEMO = {}


def activo(p):
    return p.cfg["precios_receptador"] == "semana" and activo_aqui(p) and bool(p.cfg["mercado_negro"])


def nombre_dia(i):
    return (tr("lunes"), tr("martes"), tr("miércoles"), tr("jueves"), tr("viernes"), tr("sábado"), tr("domingo"))[i % 7]


class MercadoSemana:
    """Mixin de Partida."""

    def ms_semana(self, dia=None):
        dia = self.dia if dia is None else dia
        return max(0, (dia - 1) // 7)

    def ms_patron(self, rid, semana=None):
        """El patrón de un receptador en una semana: el de la semana anterior decide, con sus pesos, el de esta."""
        semana = self.ms_semana() if semana is None else semana
        semilla = getattr(self.j, "semilla", 0)
        ids = sorted(PATRONES)
        if not ids:
            return None
        clave = (semilla, rid, semana, tuple(ids))
        if clave in _MEMO:
            return PATRONES.get(_MEMO[clave])
        desde = max([k[2] for k in _MEMO if k[0] == semilla and k[1] == rid and k[3] == tuple(ids) and k[2] < semana] or [-1])
        if desde < 0:
            actual = random.Random(f"{semilla}-{rid}-semana-0").choice(ids)
            _MEMO[(semilla, rid, 0, tuple(ids))] = actual
            desde = 0
        else:
            actual = _MEMO[(semilla, rid, desde, tuple(ids))]
        for w in range(desde + 1, semana + 1):
            pesos = {k: v for k, v in pares(PATRONES.get(actual, {}).get("siguiente")).items() if k in PATRONES and v > 0}
            rng = random.Random(f"{semilla}-{rid}-semana-{w}")
            if pesos:
                actual = rng.choices(list(pesos), weights=list(pesos.values()))[0]
            else:
                actual = rng.choice(ids)
            _MEMO[(semilla, rid, w, tuple(ids))] = actual
        return PATRONES.get(actual)

    def ms_factor(self, rid, barrio_id=None):
        """Lo que multiplica hoy los precios de un receptador: su patrón de la semana y, si su barrio está en guerra de
        sucesión, algo menos."""
        f = 1.0
        if activo(self):
            from .encuentros import dia_semana
            pt = self.ms_patron(rid)
            if pt is not None:
                wd = dia_semana(self)
                rng = random.Random(f"{getattr(self.j, 'semilla', 0)}-{rid}-{self.dia}-azar")
                f = pt[DIAS[wd]] * (1 + rng.uniform(-pt["azar"], pt["azar"]) / 100.0)
        if barrio_id is not None and activo_aqui(self):
            f *= self.cs_factor_precio(barrio_id)
        return max(0.05, f)

    def ms_receptores(self):
        """Los receptadores que tienen semana: los desguaces y los barrios de esta localidad. [(id, nombre)]"""
        out = [("desguace:" + l.id, l.nombre) for l in self.mundo.lugares.values() if l.tipo == "desguace"]
        out += [("barrio:" + b["id"], tr("la calle de {barrio}").format(barrio=b["nombre"])) for b in getattr(self.mundo, "barrios", []) or []]
        return out

    def ms_bajo_alto(self, rid):
        """El día más bajo y el más alto que quedan de esta semana para un receptador: (bajo, alto) como índices."""
        from .encuentros import dia_semana
        pt = self.ms_patron(rid)
        if pt is None:
            return None
        hoy = dia_semana(self)
        dias = list(range(hoy, 7)) if hoy < 6 else list(range(7))
        if len(dias) < 2:
            dias = list(range(7))
        bajo = min(dias, key=lambda i: pt[DIAS[i]])
        alto = max(dias, key=lambda i: pt[DIAS[i]])
        return (bajo, alto) if bajo != alto else None

    def ms_pista_txt(self, rng=random):
        """Un rumor sobre la semana de un receptador. Al oírlo, lo aprendes para esta semana (sale en el móvil)."""
        if not activo(self) or not self.tac().get("receptadores") or rng.random() * 100 >= AJ("pista_prob"):
            return ""
        rec = self.ms_receptores()
        if not rec:
            return ""
        rid, nombre = rng.choice(rec)
        ba = self.ms_bajo_alto(rid)
        if ba is None:
            return ""
        self.cm()["sabidos"][rid] = self.ms_semana()
        return AJ.frase("frases_pista", rng, receptor=nombre, bajo=nombre_dia(ba[0]), alto=nombre_dia(ba[1]))

    def ms_sabido_txt(self, rid):
        """Lo que sabes de la semana de un receptador, o vacío si no lo has oído esta semana."""
        if not activo(self) or self.cm()["sabidos"].get(rid) != self.ms_semana():
            return ""
        ba = self.ms_bajo_alto(rid)
        return AJ.frase("frases_menu", bajo=nombre_dia(ba[0]), alto=nombre_dia(ba[1])) if ba else ""
