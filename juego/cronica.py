"""La crónica de Puerto Bravo (1.8.3). Opciones, El tiempo, las noticias y las fiestas: «La crónica de Puerto Bravo».

Una crónica que se escribe sola con lo importante de la partida, tuyo y del mundo: las misiones de la historia que
cierras, lo que llegas a ser (los hitos de tus estadísticas, en los datos), los temporales y las gotas frías, las fiestas,
la portada del periódico de cada día y lo que compras. Se lee por encabezados, año a año del calendario del juego (el de
las estaciones), en la biblioteca, en los museos y en el móvil. Además, un resumen de tu vida con un título que la
describe («[El buen vecino|La buena vecina]», «[El rey|La reina] del puerto»...), según tus estadísticas y lo que has
decidido: los títulos y sus condiciones están en los datos, con las marcas de género. Se consulta en cualquier momento,
y al dejar a un protagonista por otro queda escrito en la crónica.
En un servidor en línea la crónica no se escribe: lo que pasa allí lo arbitra el servidor.

Los números, las frases, los hitos y los títulos están en data/datos/mundo_cuenta.json (secciones cronica,
hitos_cronica y titulos_vida).
"""
from . import contenido
from .i18n import tr
import random

from .ajustes import Ajustes

AJ = Ajustes("cronica", {"maximo": 400, "portadas_ano": 12}, {
    "frases_mision": [tr("{titulo}.")],
    "frases_fiesta": [tr("Puerto Bravo celebra {nombre}.")],
    "frases_clima_temporal": [tr("Un temporal azota la costa y cierra el puerto.")],
    "frases_clima_gota_fria": [tr("La gota fría inunda las calles.")],
    "frases_portada": [tr("En portada del Diario: «{titular}»")],
    "frases_periodico_dueno": [tr("El Diario de Puerto Bravo cambia de manos: ahora es tuyo.")],
    "frases_fin_vida": [tr("Termina una vida en Puerto Bravo: {nombre}, «{titulo}».")],
    "frases_ano": [tr("Año {n}")],
    "frases_vacia": [tr("La crónica todavía está en blanco: Puerto Bravo espera a que pase algo que contar.")],
    "frases_resumen": [tr("{nombre}: {titulo}. {desc}")],
}, cero=("portadas_ano",))

# Hitos: {"id", "stat" (una estadística, o prestigio, fama, dinero, propiedades, misiones), "umbrales" (las cifras que se
# apuntan al pasarlas), "frases" ({n} es la cifra)}
HITOS_SERIE = [
    {"id": "abatidos", "stat": "enemigos", "umbrales": [10, 50, 200], "frases": [tr("Ya son {n} los enemigos que han caído a tus manos. En la calle se te teme.")]},
    {"id": "coches", "stat": "vehiculos_robados", "umbrales": [10, 50, 150], "frases": [tr("{n} vehículos robados: no hay cerradura que se te resista.")]},
    {"id": "dinero", "stat": "dinero", "umbrales": [10000, 100000, 1000000], "frases": [tr("Reúnes {n} euros entre el bolsillo y el banco.")]},
    {"id": "propiedades", "stat": "propiedades", "umbrales": [1, 5, 10], "frases": [tr("Ya tienes {n} propiedades en la comarca.")]},
    {"id": "buenas", "stat": "buenas_acciones", "umbrales": [5, 25], "frases": [tr("{n} buenas acciones: los vecinos hablan bien de ti.")]},
    {"id": "peces", "stat": "peces", "umbrales": [25, 100], "frases": [tr("{n} peces sacados del mar: los de la lonja ya te conocen.")]},
    {"id": "hijos", "stat": "hijos", "umbrales": [1, 3], "frases": [tr("La familia crece: ya son {n} los hijos.")]},
    {"id": "detenciones", "stat": "detenciones", "umbrales": [1, 10], "frases": [tr("Detenido {n} veces: la comisaría ya tiene tu ficha bien gorda.")]},
]
HITOS = [dict(h) for h in HITOS_SERIE]

# Títulos de una vida: {"id", "titulo" (con marcas de género), "desc", "condiciones" (como «prestigio>=70» o
# «enemigos>=50»; todas tienen que cumplirse), "prioridad" (gana el más alto que se cumpla)}
TITULOS_SERIE = [
    {"id": "dos_caras", "titulo": tr("Dos caras"), "prioridad": 95, "condiciones": ["prestigio>=60", "fama>=50"],
     "desc": tr("De día, gente de bien; de noche, alguien a quien temer. Nadie sabe del todo quién eres.")},
    {"id": "reina", "titulo": tr("[El rey|La reina] del puerto"), "prioridad": 90, "condiciones": ["fama>=70", "enemigos>=50"],
     "desc": tr("Nada se mueve en los muelles sin tu permiso.")},
    {"id": "magnate", "titulo": tr("[El magnate|La magnate] de la comarca"), "prioridad": 85, "condiciones": ["dinero>=250000"],
     "desc": tr("Tu nombre está en los carteles de media ciudad.")},
    {"id": "vecina", "titulo": tr("[El buen vecino|La buena vecina]"), "prioridad": 80, "condiciones": ["prestigio>=70", "buenas_acciones>=5"],
     "desc": tr("Siempre hay alguien que te da las gracias por la calle.")},
    {"id": "lobo_mar", "titulo": tr("[El lobo|La loba] de mar"), "prioridad": 60, "condiciones": ["peces>=50"],
     "desc": tr("Más horas en el agua que en tierra firme.")},
    {"id": "ladron", "titulo": tr("[El ladrón|La ladrona] de coches"), "prioridad": 50, "condiciones": ["vehiculos_robados>=30"],
     "desc": tr("Ningún coche aparcado está a salvo cuando pasas.")},
    {"id": "currante", "titulo": tr("[El trabajador incansable|La trabajadora incansable]"), "prioridad": 40, "condiciones": ["servicios>=50"],
     "desc": tr("Taxi, pizzas, repartos: la ciudad funciona un poco gracias a ti.")},
    {"id": "fiestas", "titulo": tr("[El alma|El alma] de la fiesta"), "prioridad": 30, "condiciones": ["puestos_fiesta>=3"],
     "desc": tr("No hay verbena sin tu puesto.")},
    {"id": "vecino_mas", "titulo": tr("[Un vecino|Una vecina] más de Puerto Bravo"), "prioridad": 0, "condiciones": [],
     "desc": tr("Una vida tranquila, de las que no salen en los periódicos.")},
]
TITULOS = [dict(t) for t in TITULOS_SERIE]


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _textos(v):
    return [str(x) for x in v if str(x).strip()] if isinstance(v, list) else []


def configurar(datos):
    lista = []
    for h in datos.get("hitos_cronica") or []:
        if isinstance(h, dict) and h.get("id") and h.get("stat") and _textos(h.get("frases")):
            lista.append({"id": str(h["id"]), "stat": str(h["stat"]), "umbrales": sorted(_num(x) for x in (h.get("umbrales") or []) if _num(x, -1) > 0),
                          "frases": _textos(h.get("frases"))})
    HITOS[:] = lista or [dict(h) for h in HITOS_SERIE]
    lista = []
    for t in datos.get("titulos_vida") or []:
        if isinstance(t, dict) and t.get("id") and t.get("titulo"):
            lista.append({"id": str(t["id"]), "titulo": str(t["titulo"]), "desc": str(t.get("desc") or ""), "prioridad": _num(t.get("prioridad"), 0),
                          "condiciones": _textos(t.get("condiciones"))})
    TITULOS[:] = lista or [dict(t) for t in TITULOS_SERIE]


def cumple(valor_de, cond):
    """«prestigio>=70», «enemigos<=0», «peces>5»: si se cumple con los valores de la partida."""
    for op in (">=", "<=", ">", "<", "="):
        if op in cond:
            k, v = cond.split(op, 1)
            a, b = valor_de(k.strip()), _num(v.strip().replace(",", "."), 0)
            return {">=": a >= b, "<=": a <= b, ">": a > b, "<": a < b, "=": a == b}[op]
    return False


class Cronica:
    """Mixin de Partida."""

    def cr_activa(self):
        return bool(self.cfg["cronica_ciudad"]) and contenido.permite(self, "cronica")

    def cr_ano(self, dia=None):
        from . import ocio
        dia = self.dia if dia is None else dia
        _, _, n = ocio.estacion(self, dia)
        return (int(dia) - 1) // max(1, n * max(1, len(ocio.AJ.lista("estaciones") or ["otoño"]))) + 1

    def cr_entradas(self):
        lista = self.mc().setdefault("cronica", [])
        return [e for e in lista if isinstance(e, dict) and e.get("texto")]

    def cr_escribir(self, texto):
        if not self.cr_activa() or not texto:
            return
        lista = self.mc().setdefault("cronica", [])
        if lista and lista[-1].get("texto") == texto and lista[-1].get("dia") == self.dia:
            return
        lista.append({"dia": self.dia, "ano": self.cr_ano(), "texto": texto})
        del lista[:-max(10, AJ.entero("maximo"))]
        if not self.transicion:
            self.son("cronica_pluma", cat="interfaz", vol=0.35)

    def cr_apuntar(self, tipo, **kw):
        """Algo del mundo que entra en la crónica: una fiesta, un temporal, una portada..."""
        if not self.cr_activa():
            return
        if tipo == "portada":
            n = sum(1 for e in self.cr_entradas() if e.get("ano") == self.cr_ano() and e.get("portada"))
            if n >= AJ.entero("portadas_ano") or not kw.get("titular"):
                return
            self.cr_escribir(AJ.frase("frases_portada", titular=str(kw["titular"]).rstrip(".")))
            self.mc()["cronica"][-1]["portada"] = True
            return
        clave = "frases_" + tipo
        if clave in AJ.l:
            self.cr_escribir(AJ.frase(clave, **kw))

    def cr_valor(self, k):
        j = self.j
        if k == "prestigio":
            return float(getattr(j, "ciudadania", 0) or 0)
        if k == "fama":
            return float(j.reputacion or 0)
        if k == "dinero":
            return float(j.dinero + j.banco)
        if k == "propiedades":
            return float(len(j.propiedades))
        if k == "misiones":
            return float(len(self.completadas))
        v = j.stats.get(k, 0)
        return float(len(v)) if isinstance(v, (list, dict)) else _num(v, 0)

    def cr_dia(self):
        """A medianoche: las misiones cerradas y los hitos que se han pasado entran en la crónica."""
        if not self.cr_activa():
            return
        dj = self.mcj()
        vistas = dj.setdefault("cr_misiones", None)
        if vistas is None:
            dj["cr_misiones"] = list(self.completadas)
        else:
            por_id = {m["id"]: m for m in self.datos.get("misiones") or [] if isinstance(m, dict) and m.get("id")}
            for ident in self.completadas:
                if ident not in vistas:
                    vistas.append(ident)
                    m = por_id.get(ident)
                    if m and not m.get("tutorial") and not m.get("explicacion"):
                        self.cr_escribir(AJ.frase("frases_mision", titulo=m.get("titulo", "")))
        hechos = dj.setdefault("cr_hitos", {})
        for h in HITOS:
            v = self.cr_valor(h["stat"])
            ya = _num(hechos.get(h["id"]), 0)
            pasados = [u for u in h["umbrales"] if u <= v and u > ya]
            if pasados:
                hechos[h["id"]] = max(pasados)
                if h["id"] in dj.get("cr_hitos_iniciados", []):
                    self.cr_escribir(random.choice(h["frases"]).replace("{n}", str(int(max(pasados)))))
            dj.setdefault("cr_hitos_iniciados", [])
            if h["id"] not in dj["cr_hitos_iniciados"]:
                dj["cr_hitos_iniciados"].append(h["id"])     # lo que ya traías al empezar la crónica no se apunta de golpe

    # ------------------------------------------------------------------ el título de tu vida
    def cr_titulo(self):
        """El título que mejor describe tu vida: {"titulo", "desc"} (el de más prioridad cuyas condiciones se cumplen)."""
        mejor = None
        for t in TITULOS:
            if all(cumple(self.cr_valor, c) for c in t["condiciones"]):
                if mejor is None or t["prioridad"] > mejor["prioridad"]:
                    mejor = t
        return mejor or {"titulo": tr("[Un vecino|Una vecina] más de Puerto Bravo"), "desc": "", "prioridad": 0}

    def cr_resumen(self):
        """El resumen de tu vida, con su título y unas cifras."""
        j = self.j
        t = self.cr_titulo()
        nombre = f"{j.nombre} {getattr(j, 'apellido', '')}".strip()
        cifras = tr("{dias} días en Puerto Bravo, {mis} misiones, {euros} euros, {ab} enemigos abatidos y {buenas} buenas acciones.").format(
            dias=self.dia, mis=len(self.completadas), euros=int(j.dinero + j.banco), ab=int(j.stats.get("enemigos", 0) or 0),
            buenas=int(j.stats.get("buenas_acciones", 0) or 0))
        return (AJ.frase("frases_resumen", nombre=nombre, titulo=t["titulo"], desc=t.get("desc", "")) + " " + cifras).strip()

    def cr_fin_vida(self):
        """Al dejar a este protagonista por otro: su vida queda escrita en la crónica con su título."""
        j = self.j
        self.cr_escribir(AJ.frase("frases_fin_vida", nombre=f"{j.nombre} {getattr(j, 'apellido', '')}".strip(), titulo=self.cr_titulo()["titulo"]))
