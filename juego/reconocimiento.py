"""Preparar el golpe escuchando (1.8.3). Opción «Reconocimiento antes de los golpes» (Opciones, Golpes, oficios y
encargos): no, que es lo de serie y deja los golpes preparados como siempre, o sí.

Con sí, en el menú de preparar un golpe (golpes.py) aparece el reconocimiento: sales a pasear cerca del objetivo con el
móvil grabando. Cada cosa importante del sitio suena desde donde está (el zumbido de una cámara, un perro detrás de la
valla, la charla de los guardias en el cambio de turno, la puerta de servicio del callejón, el cuadro eléctrico); al
acercarte a unos metros con el móvil grabando, queda grabada. Cada cosa grabada abre un plan de entrada en el menú del
golpe, con su efecto de verdad: menos alarmas antes de tiempo, nadie que se haga el héroe, la policía que tarda más o la
caja que se abre antes. Un uniforme que vale para ese sitio (disfraces.py) abre además el plan de entrar disfrazado.
Sin reconocimiento, solo se entra por la fuerza, como siempre. Lo grabado vale unos días. Igual para protagonistas
hombres y mujeres. En un servidor en línea los golpes no se preparan con la banda, así que tampoco hay reconocimiento.

Los números y las frases (sección reconocimiento_golpe), qué se puede grabar en cada clase de sitio (objetivos_golpe),
las cosas que se graban (puntos_golpe) y los planes de entrada con sus efectos (planes_golpe) están en
data/datos/golpes_oficios.json.
"""
import math
import random

from . import contenido
from .i18n import tr
from .ajustes import Ajustes, quien_es
from . import golpes_comun as C

AJ = Ajustes("reconocimiento_golpe", {
    "radio_min": 10, "radio_max": 32, "metros_grabar": 7, "dias_valido": 3, "minutos_max": 45, "lejos_metros": 140,
}, {
    "frases_empezar": [tr("Sacas el móvil y le das a grabar, como quien graba la calle. Pasea cerca de {lugar} y acércate a lo que oigas: cada cosa que grabes abre un plan de entrada."),
                       tr("El móvil graba. Date una vuelta por {lugar} sin prisa, como un turista más, y arrímate a lo que suene.")],
    "frases_grabado": [tr("Grabado: {cosa}. {desc}")],
    "frases_todo": [tr("Ya lo tienes todo grabado. Vuelve a preparar el golpe y elige por dónde entrar.")],
    "frases_fin": [tr("Dejas de grabar. Tienes {n} de {total} cosas grabadas de {lugar}.")],
    "frases_lejos": [tr("Te has alejado demasiado de {lugar}: el móvil deja de grabar.")],
    "frases_plan": [tr("Plan de entrada: {plan}. {frase}")],
}, cero=("dias_valido",))

# Lo que se graba: {"id", "nombre", "sonido" (suena en bucle donde está), "desc" (lo que se dice al grabarlo)}
PUNTOS_SERIE = [
    {"id": "camara", "nombre": tr("una cámara de seguridad"), "sonido": "go_camara",
     "desc": tr("Gira sobre la puerta y deja un punto muerto cuando mira a la calle.")},
    {"id": "puerta_servicio", "nombre": tr("la puerta de servicio"), "sonido": "go_puerta_servicio",
     "desc": tr("Una puerta metálica en el callejón de atrás. Chirría, pero nadie la vigila.")},
]
# Los planes: {"id", "nombre", "desc", "frase" (al empezar el golpe), "requiere" (una cosa grabada), "uniforme" (hace falta
# un uniforme que valga para el sitio), "alarma_pct", "heroe_pct" (por ciento de evitarlo), "policia_seg", "caja_pct"}
PLANES_SERIE = [
    {"id": "fuerza", "nombre": tr("Por la fuerza, por la puerta principal"), "desc": tr("Como siempre: de frente, y que pase lo que tenga que pasar."), "frase": ""},
    {"id": "puerta_servicio", "nombre": tr("Por la puerta de servicio"), "requiere": "puerta_servicio", "alarma_pct": 50, "heroe_pct": 30, "caja_pct": 10,
     "desc": tr("Entráis por detrás, sin que os vea la gente."), "frase": tr("Entráis por la puerta de servicio, en silencio.")},
]
# En qué sitios se graba qué: {"id", "nombre", "tipos" (de lugar), "lugares" (sueltos), "puntos" (ids)}
OBJETIVOS_SERIE = [{"id": "local", "nombre": tr("Un local con caja"), "tipos": ["banco", "tienda", "proveedor", "casino"], "lugares": [], "puntos": ["camara", "puerta_servicio"]}]
PUNTOS = [dict(x) for x in PUNTOS_SERIE]
PLANES = [dict(x) for x in PLANES_SERIE]
OBJETIVOS = [dict(x) for x in OBJETIVOS_SERIE]
EFECTOS = ("alarma_pct", "heroe_pct", "policia_seg", "caja_pct")


def configurar(d):
    v = [x for x in d.get("puntos_golpe", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    PUNTOS[:] = v or [dict(x) for x in PUNTOS_SERIE]
    v = [x for x in d.get("planes_golpe", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    PLANES[:] = v or [dict(x) for x in PLANES_SERIE]
    if not any(x["id"] == "fuerza" for x in PLANES):
        PLANES.insert(0, dict(PLANES_SERIE[0]))
    v = [x for x in d.get("objetivos_golpe", []) if isinstance(x, dict) and x.get("id") and isinstance(x.get("puntos"), list)]
    OBJETIVOS[:] = v or [dict(x) for x in OBJETIVOS_SERIE]


def activo(p):
    return p.cfg["golpe_reconocimiento"] == "si" and contenido.permite(p, "reconocimiento")


def objetivo_de(l):
    """Qué se puede grabar en ese lugar: la entrada de objetivos_golpe que le toca, o None."""
    if l is None:
        return None
    return next((o for o in OBJETIVOS if l.id in (o.get("lugares") or [])), None) or next((o for o in OBJETIVOS if l.tipo in (o.get("tipos") or [])), None)


def puntos_de(l):
    o = objetivo_de(l)
    return [x for x in (C.por_id(PUNTOS, i) for i in (o or {}).get("puntos", [])) if x]


class Reconocimiento:
    """Mixin de Partida."""

    def rec_estado(self):
        return C.estado(self, "reconocimiento", lugares={}, grabando=None)

    def rec_grabado(self, l):
        """Los ids de lo grabado de ese lugar que aún vale."""
        d = self.rec_estado()["lugares"].get(l.id) if l is not None else None
        if not isinstance(d, dict):
            return []
        if AJ("dias_valido") and self.dia - int(d.get("dia", self.dia)) > AJ.entero("dias_valido"):
            return []
        return list(d.get("puntos", []))

    def rec_planes(self, l):
        """Los planes de entrada que tienes para ese lugar: siempre por la fuerza, y los que abre lo grabado o el uniforme."""
        hecho = set(self.rec_grabado(l))
        vale_uniforme = self.dis_vale_en(l) if hasattr(self, "dis_vale_en") else False
        fuera = []
        for x in PLANES:
            if x["id"] == "fuerza":
                fuera.append(x)
            elif x.get("uniforme"):
                if vale_uniforme:
                    fuera.append(x)
            elif x.get("requiere") in hecho:
                fuera.append(x)
        return fuera

    # ------------------------------------------------------------------ grabar
    def rec_empezar(self, l):
        """Sales a grabar alrededor de l: cada cosa suena desde su sitio."""
        d = self.rec_estado()
        d["grabando"] = {"lugar": l.id, "hasta": C.ahora(self) + AJ("minutos_max"), "pos": {}}
        sitio = d["lugares"].setdefault(l.id, {"puntos": [], "dia": self.dia})
        if self.dia - int(sitio.get("dia", self.dia)) > AJ.entero("dias_valido"):
            sitio.update(puntos=[], dia=self.dia)
        self.son("go_grabar", cat="interfaz")
        self.decir(quien_es(AJ.frase("frases_empezar", lugar=l.nombre)), True)

    def rec_parar(self, motivo=""):
        d = self.rec_estado()
        g = d.get("grabando")
        d["grabando"] = None
        C.quitar(self, "punto_golpe")
        if not g:
            return
        l = self.lug(g["lugar"])
        if l is None:
            return
        total = len(puntos_de(l))
        if motivo:
            self.decir(motivo)
        self.decir(AJ.frase("frases_fin", n=len(self.rec_grabado(l)), total=total, lugar=l.nombre))

    def actualizar_reconocimiento(self, dt):
        d = self.rec_estado()
        g = d.get("grabando")
        if not g:
            return
        l = self.lug(g["lugar"])
        if l is None or not activo(self):
            self.rec_parar()
            return
        if C.ahora(self) > g.get("hasta", 0):
            self.rec_parar()
            return
        if l.mapa != self.mundo.id:
            return
        x, y = self.pos()
        if math.hypot(l.x - x, l.y - y) > AJ("lejos_metros"):
            self.rec_parar(AJ.frase("frases_lejos", lugar=l.nombre))
            return
        hechos = set(self.rec_grabado(l))
        for pt in puntos_de(l):
            if pt["id"] in hechos:
                continue
            o = next(iter(C.objetos(self, "punto_golpe", punto=pt["id"])), None)
            if o is None:
                pos = g["pos"].get(pt["id"])
                if not pos:
                    pos = g["pos"][pt["id"]] = list(C.punto_cerca(self, l.x, l.y, AJ("radio_min"), AJ("radio_max")))
                o = C.poner(self, "punto_golpe", pt["nombre"], pos[0], pos[1], pt.get("sonido") or "loc_objeto", punto=pt["id"], lugar=l.id)
            if o.dist(x, y) <= AJ("metros_grabar"):
                self.rec_grabar(l, pt, o)

    def rec_grabar(self, l, pt, o=None):
        sitio = self.rec_estado()["lugares"].setdefault(l.id, {"puntos": [], "dia": self.dia})
        if pt["id"] not in sitio["puntos"]:
            sitio["puntos"].append(pt["id"])
        sitio["dia"] = self.dia
        if o is not None:
            if o.canal:
                o.canal.parar()
                o.canal = None
            if o in self.objetos:
                self.objetos.remove(o)
        self.son("go_grabado", cat="interfaz")
        self.j.stats["reconocimientos"] = self.j.stats.get("reconocimientos", 0) + 1
        self.decir(AJ.frase("frases_grabado", cosa=pt["nombre"], desc=pt.get("desc", "")).strip(), True)
        if all(x["id"] in sitio["puntos"] for x in puntos_de(l)):
            self.decir(AJ.frase("frases_todo"))
            self.rec_parar()

    def rec_tocar(self, o):
        """Intro junto a una de las cosas: también la grabas, de cerca."""
        l = self.lug(o.tag.get("lugar"))
        pt = C.por_id(PUNTOS, o.tag.get("punto"))
        if l is not None and pt is not None:
            self.rec_grabar(l, pt, o)

    # ------------------------------------------------------------------ el golpe
    def rec_aplicar(self, g, plan_golpe=None):
        """Al empezar un golpe preparado: el plan de entrada elegido cambia lo que va a salir mal."""
        g["rec_seg"], g["rec_caja"] = 0.0, 0.0
        if not activo(self):
            return
        plan = C.por_id(PLANES, (plan_golpe or g.get("plan") or {}).get("entrada") or "fuerza")
        if not plan or plan["id"] == "fuerza":
            return
        if g.get("alarma_antes") is not None and random.random() * 100 < C.num(plan.get("alarma_pct")):
            g["alarma_antes"] = None
        if g.get("heroe") is not None and random.random() * 100 < C.num(plan.get("heroe_pct")):
            g["heroe"] = None
        g["rec_seg"] = C.num(plan.get("policia_seg"))
        g["rec_caja"] = C.num(plan.get("caja_pct"))
        self.j.stats["golpes_con_plan"] = self.j.stats.get("golpes_con_plan", 0) + 1
        if plan.get("frase"):
            self.decir(AJ.frase("frases_plan", plan=quien_es(plan["nombre"]), frase=quien_es(plan["frase"])))


# ====================================================================== en el menú de preparar el golpe
def opciones_preparar(p, l, plan, m):
    """Lo que añade al menú «Preparar el golpe»: salir a grabar y el plan de entrada."""
    from .menus import Opcion
    if not activo(p) or objetivo_de(l) is None:
        return []
    app = p.app
    total = len(puntos_de(l))

    def grabar():
        while app.pila and app.pila[-1] is not p:
            app.cerrar(app.pila[-1])
        p.rec_empezar(l)

    def planes():
        return p.rec_planes(l)

    def actual():
        ids = [x["id"] for x in planes()]
        if plan.get("entrada") not in ids:
            plan["entrada"] = "fuerza"
        return C.por_id(PLANES, plan["entrada"]) or PLANES[0]

    def cambiar():
        ps = planes()
        ids = [x["id"] for x in ps]
        k = ids.index(actual()["id"]) if actual()["id"] in ids else 0
        plan["entrada"] = ids[(k + 1) % len(ids)]
        x = actual()
        app.son("menu_ajuste" if len(ids) > 1 else "error")
        app.decir(tr("Plan de entrada: {n}. {d} Lo que cambia: {e}.").format(n=quien_es(x["nombre"]), d=quien_es(x.get("desc", "")), e=efectos_txt(x)) +
                  ("" if len(ids) > 1 else " " + tr("Sin reconocimiento, solo se puede entrar por la fuerza.")), True)
        (m() if callable(m) else m).refrescar(False)

    def efectos_txt(x):
        partes = []
        if C.num(x.get("alarma_pct")):
            partes.append(tr("{n} por ciento menos de alarmas antes de tiempo").format(n=int(C.num(x["alarma_pct"]))))
        if C.num(x.get("heroe_pct")):
            partes.append(tr("{n} por ciento menos de que alguien se haga el héroe").format(n=int(C.num(x["heroe_pct"]))))
        if C.num(x.get("policia_seg")):
            partes.append(tr("la policía tarda {n} segundos más").format(n=int(C.num(x["policia_seg"]))))
        if C.num(x.get("caja_pct")) > 0:
            partes.append(tr("la caja se abre un {n} por ciento antes").format(n=int(C.num(x["caja_pct"]))))
        elif C.num(x.get("caja_pct")) < 0:
            partes.append(tr("la caja tarda un {n} por ciento más").format(n=int(-C.num(x["caja_pct"]))))
        return C.lista_txt(partes) or tr("sin ventajas: lo de siempre")

    return [
        Opcion(lambda: tr("Reconocimiento: {n} de {t} cosas grabadas. Intro para salir a grabar").format(n=len(p.rec_grabado(l)), t=total), grabar,
               ayuda=tr("Sales a pasear cerca de {lugar} con el móvil grabando. Cada cosa importante suena desde su sitio: acércate a unos metros y queda grabada. "
                        "Cada cosa grabada abre un plan de entrada. Lo grabado vale {d} días.").format(lugar=l.nombre, d=AJ.entero("dias_valido"))),
        Opcion(lambda: tr("Plan de entrada: {n}. Intro para cambiarlo").format(n=quien_es(actual()["nombre"])), cambiar,
               ayuda=tr("Intro pasa al plan siguiente y dice qué cambia. Los planes que tienes salen de lo que has grabado; un uniforme que valga aquí abre "
                        "el de entrar disfrazado. Sin reconocimiento, solo por la fuerza, como siempre.")),
    ]
