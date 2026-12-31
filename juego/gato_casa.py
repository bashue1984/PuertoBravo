"""Tu gato, en su casa: la comida, los juegos, los trucos y sus arañazos (lo demás de tus animales, en mascotas_mas.py).

- Come una ración de comida de gato, que se compra donde hay pienso de perro: en las tiendas, en la protectora y por
  internet. Con la opción «gato_comida» en «siempre», en casa nunca falta y no hay que comprarla.
- Jugar con él: los juegos de los datos (juegos_gato). Los primeros de cada día le dan cariño y a ti ánimo.
- Enseñarle trucos (trucos_gato): unas lecciones al día. Es un gato: cada vez colabora o pasa de ti, según el cariño y el
  hambre, y cuando ya se lo sabe, lo hace si le apetece.
- Si está muy descuidado (con poco cariño o sin comer), al tocarle puede soltar un arañazo flojo, que quita muy poca salud
  y nunca tumba a nadie; con la opción «gato_aranazo» solo bufa, o nada.

Lo suyo se guarda en j.mascotas_mas.gato: «trucos» ({id: de 0 a 100}) y «hoy» (lo hecho ese día). Una partida de antes no
los tiene y empieza de cero. Los números y las frases, en la sección mascotas_mas de los datos.
"""
import random

from . import mascotas_hogar as H
from .ajustes import quien_es
from .formato import euros
from .i18n import tr
from .mascotas_aj import AJ
from .menus import Menu, Opcion

COMIDA = "comida_gato"                                           # el objeto de armas.json (objetos)
MODOS_COMIDA = ("racion", "siempre")
MODOS_TRUCOS = ("normal", "listo", "no")
MODOS_ARANAZO = ("normal", "bufa", "no")

_JUEGOS_SERIE = [
    {"id": "cuerda", "nombre": tr("Con una cuerda"), "sonido": "gato_juega",
     "frases": [tr("Arrastras la cuerda por el suelo. {gato} se agazapa, menea el trasero y salta encima. La cuerda no tenía nada que hacer.")],
     "frases_pasa": [tr("Mueves la cuerda un buen rato. {gato} mira la cuerda, te mira a ti y se lame una pata.")]},
]
_TRUCOS_SERIE = [
    {"id": "sentarse", "nombre": tr("Sentarse"), "leccion": 34, "sonido": "mascota_gato",
     "frases_leccion": [tr("Le enseñas un trocito de comida por encima de la cabeza. {gato} se sienta para no perderlo de vista.")],
     "frases_hace": [tr("{gato} se sienta, muy digno, como si se le hubiera ocurrido a él.")]},
]
JUEGOS = []
TRUCOS = []


def _lista(datos, clave, serie):
    return [dict(x) for x in datos.get(clave) or [] if isinstance(x, dict) and x.get("id") and x.get("nombre")] or [dict(x) for x in serie]


def configurar(datos):
    """Los juegos y los trucos de los datos; sin ellos, los de serie."""
    JUEGOS[:] = _lista(datos, "juegos_gato", _JUEGOS_SERIE)
    TRUCOS[:] = _lista(datos, "trucos_gato", _TRUCOS_SERIE)


configurar({})


def modo_comida(p):
    v = p.cfg["gato_comida"]
    return v if v in MODOS_COMIDA else "racion"


def modo_trucos(p):
    v = p.cfg["gato_trucos"]
    return v if v in MODOS_TRUCOS else "normal"


def modo_aranazo(p):
    v = p.cfg["gato_aranazo"]
    return v if v in MODOS_ARANAZO else "normal"


def _num(v, serie=0.0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


# ====================================================================== lo suyo
def hoy(p, g):
    """Lo hecho hoy con él: {"dia", "juegos", "lecciones", "hechos"}."""
    h = g.get("hoy")
    if not isinstance(h, dict) or h.get("dia") != p.dia:
        h = g["hoy"] = {"dia": p.dia, "juegos": 0, "lecciones": 0, "hechos": []}
    return h


def trucos(g):
    t = g.get("trucos")
    if not isinstance(t, dict):
        t = g["trucos"] = {}
    return t


def carino(g, n):
    g["vinculo"] = max(0, min(100, int(_num(g.get("vinculo")) + n)))


def raciones(p):
    return int(p.j.objetos.get(COMIDA, 0))


def raciones_txt(p):
    n = raciones(p)
    return tr("no te queda comida de gato") if n <= 0 else tr("te queda una ración") if n == 1 else tr("te quedan {n} raciones").format(n=n)


def _frase(clave, g, **kw):
    return H.frase(clave, g.get("sexo", "h"), gato=g.get("nombre", ""), **kw)


def _de(x, clave, g):
    """Una frase al azar de un juego o de un truco de los datos, con el nombre del gato."""
    fs = [str(f) for f in x.get(clave) or [] if str(f).strip()]
    if not fs:
        return ""
    return quien_es(random.choice(fs).replace("{gato}", g.get("nombre", ""))).replace("{o}", "a" if g.get("sexo") == "m" else "o")


def colabora_pct(g):
    """Las ganas que tiene de hacerte caso, de 0 a 100: más con cariño y menos con hambre."""
    return max(0.0, min(100.0, AJ("gato_ganas_base") + _num(g.get("vinculo")) * AJ("gato_ganas_carino") - _num(g.get("hambre")) * AJ("gato_ganas_hambre")))


def _ganas(g):
    return random.random() * 100 < colabora_pct(g)


# ====================================================================== si está muy descuidado
def descuidado(g):
    return _num(g.get("vinculo")) < AJ("aranazo_vinculo") or _num(g.get("hambre")) >= 100


def aranazo(p, g):
    """Al tocarle, si está muy descuidado: puede arañarte, o bufarte, según la opción. True si no se deja."""
    modo = modo_aranazo(p)
    if modo == "no" or not descuidado(g) or random.random() * 100 >= AJ("aranazo_pct"):
        return False
    p.son("gato_bufa", cat="interfaz")
    dano = min(AJ("aranazo_salud"), max(0.0, p.j.salud - 1))      # un arañazo nunca tumba a nadie
    if modo == "normal" and dano > 0:
        p.j.salud -= dano
        p.app.decir(_frase("frases_gato_arana", g), True)
    else:
        p.app.decir(_frase("frases_gato_bufa", g), True)
    return True


# ====================================================================== cuidarle
def acariciar(p, g):
    if aranazo(p, g):
        return
    carino(g, AJ("gato_vinculo_caricia"))
    p.son("gato_ronronea", cat="interfaz")
    p.app.decir(tr("{n} ronronea.").format(n=g["nombre"]), True)


def comer(p, g):
    """Le pones una ración. Devuelve si ha comido."""
    gasta = modo_comida(p) == "racion"
    if _num(g.get("hambre")) <= 0:
        p.app.decir(_frase("frases_gato_sin_hambre", g), True)
        return False
    if gasta and raciones(p) <= 0:
        p.app.son("error")
        p.app.decir(_frase("frases_gato_sin_comida", g), True)
        return False
    if gasta and not p.truco("consumibles_infinitos"):
        p.j.objetos[COMIDA] = raciones(p) - 1
    g["hambre"] = 0
    carino(g, AJ("gato_vinculo_comida"))
    p.son("mascota_gato", cat="interfaz")
    p.app.decir(tr("Le pones comida a {n}. Come despacio, mirándote de reojo.").format(n=g["nombre"]) + (" " + raciones_txt(p)[:1].upper() + raciones_txt(p)[1:] + "." if gasta else ""), True)
    return True


def jugar(p, g, x):
    """Un rato de juego. Los primeros del día cuentan; después sigue jugando, por gusto."""
    if aranazo(p, g):
        return
    h = hoy(p, g)
    if not _ganas(g):
        p.son("mascota_gato", cat="interfaz", vol=0.6)
        p.app.decir(_de(x, "frases_pasa", g) or _frase("frases_gato_pasa", g), True)
        return
    p.son(x.get("sonido") or "gato_juega", cat="interfaz")
    p.app.decir(_de(x, "frases", g), True)
    if h["juegos"] < AJ("gato_juegos_dia"):
        h["juegos"] += 1
        carino(g, AJ("gato_vinculo_juego"))
        p.cambiar_animo(AJ("gato_animo_juego"))
        p.pasar_horas(AJ("gato_juego_minutos") / 60.0)


# ====================================================================== los trucos
def sabe(g, x):
    return _num(trucos(g).get(x["id"])) >= 100


def ensenar(p, g, x):
    """Una lección de un truco: avanza si colabora. Con la opción en «listo», siempre colabora y aprende el doble."""
    h = hoy(p, g)
    if h["lecciones"] >= AJ("gato_lecciones_dia"):
        p.app.decir(_frase("frases_gato_harto", g), True)
        return
    if aranazo(p, g):
        return
    listo = modo_trucos(p) == "listo"
    h["lecciones"] += 1
    p.pasar_horas(AJ("gato_leccion_minutos") / 60.0)
    if not listo and not _ganas(g):
        p.son("mascota_gato", cat="interfaz", vol=0.6)
        p.app.decir(_frase("frases_gato_pasa", g), True)
        return
    t = trucos(g)
    t[x["id"]] = min(100.0, _num(t.get(x["id"])) + _num(x.get("leccion"), 34.0) * (2 if listo else 1))
    carino(g, AJ("gato_vinculo_leccion"))
    p.son("gato_juega", cat="interfaz")
    if sabe(g, x):
        p.son("mision_ok", cat="interfaz", vol=0.6)
        p.app.decir(_de(x, "frases_leccion", g) + " " + _frase("frases_gato_aprende", g, truco=x["nombre"]), True)
    else:
        p.app.decir(_de(x, "frases_leccion", g) + " " + tr("Lleva aprendido un {n} por ciento.").format(n=int(t[x["id"]])), True)


def pedir(p, g, x):
    """Pedirle un truco que ya sabe: lo hace si le apetece. La primera vez de cada día, te sube el ánimo."""
    if aranazo(p, g):
        return
    if not _ganas(g):
        p.son("mascota_gato", cat="interfaz", vol=0.6)
        p.app.decir(_frase("frases_gato_pasa", g), True)
        return
    p.son(x.get("sonido") or "mascota_gato", cat="interfaz")
    p.app.decir(_de(x, "frases_hace", g), True)
    h = hoy(p, g)
    if x["id"] not in h["hechos"]:
        h["hechos"].append(x["id"])
        p.cambiar_animo(AJ("gato_animo_truco"))


# ====================================================================== los menús
def _submenu(p, titulo, ops, refrescar):
    app = p.app
    m = Menu(app, titulo, lambda: ops(lambda: m.refrescar(False)) + [Opcion(tr("Volver"), lambda: (app.cerrar(m), refrescar() if refrescar else None))])
    app.abrir(m)


def _hacer(fn, refrescar):
    def f():
        fn()
        if refrescar:
            refrescar()
    return f


def opciones(p, g, refrescar=None):
    """Lo que se hace con él, en el menú de la casa donde vive (mascotas_mas.opciones_casa)."""
    n = g.get("nombre", "")
    gasta = modo_comida(p) == "racion"
    ops = [Opcion(tr("Acariciar a {n}").format(n=n), _hacer(lambda: acariciar(p, g), refrescar),
                  ayuda=tr("Le das cariño a tu mascota: se pone contenta y te hace más caso.")),
           Opcion((lambda: tr("Dar de comer a {n}: {r}").format(n=n, r=raciones_txt(p))) if gasta else tr("Dar de comer a {n}").format(n=n), _hacer(lambda: comer(p, g), refrescar),
                  ayuda=tr("Una ración le quita el hambre del todo y le da cariño. La comida de gato se compra en la protectora, en las tiendas donde hay pienso de perro y por internet.") if gasta
                  else tr("Le quita el hambre y le da cariño. En casa siempre hay comida: es lo que has puesto en Opciones."))]
    if JUEGOS:
        ops.append(Opcion(tr("Jugar con {n}").format(n=n), lambda: _submenu(p, tr("¿Cómo juegas con {n}?").format(n=n), lambda r: [
            Opcion(x["nombre"], _hacer(lambda x=x: jugar(p, g, x), r), ayuda=x.get("desc") or None) for x in JUEGOS], refrescar), callado=True,
            ayuda=tr("Los primeros juegos de cada día le dan cariño y te suben el ánimo. Juega si le apetece: con hambre o sin cariño, pasa de ti.")))
    if TRUCOS and modo_trucos(p) != "no":
        ops.append(Opcion(lambda: tr("Trucos de {n}: sabe {k} de {t}").format(n=n, k=sum(1 for x in TRUCOS if sabe(g, x)), t=len(TRUCOS)),
                          lambda: _submenu(p, tr("Los trucos de {n}").format(n=n), lambda r: _ops_trucos(p, g, r), refrescar), callado=True,
                          ayuda=tr("Unas lecciones al día. Aprende a su manera, que es un gato: cuanto más cariño te tiene y menos hambre pasa, más caso te hace. "
                                   "Los que ya sabe, se los pides, y los hace si le apetece.")))
    return ops


def _ops_trucos(p, g, refrescar):
    ops = []
    for x in TRUCOS:
        if sabe(g, x):
            ops.append(Opcion(tr("Pedirle: {t}").format(t=x["nombre"]), _hacer(lambda x=x: pedir(p, g, x), refrescar), ayuda=x.get("desc") or None))
        else:
            ops.append(Opcion(tr("Enseñarle: {t}, lleva un {n} por ciento").format(t=x["nombre"], n=int(_num(trucos(g).get(x["id"])))), _hacer(lambda x=x: ensenar(p, g, x), refrescar),
                              ayuda=x.get("desc") or None))
    return ops


def _objeto(p):
    return next((o for o in p.datos["objetos"] if o["id"] == COMIDA), None)


def opciones_compra(p, refrescar=None):
    """Comprar comida de gato, si tienes gato: en las tiendas donde hay pienso y en la protectora."""
    o = _objeto(p)
    if o is None or not H.activo(p) or not p.j.mascotas_mas.gato or modo_comida(p) != "racion":
        return []

    def comprar():
        if p.pagar(o["precio"]):
            p.j.objetos[COMIDA] = raciones(p) + 1
            p.son("dinero", cat="interfaz")
            p.app.decir(tr("Comprada. {r}.").format(r=raciones_txt(p)[:1].upper() + raciones_txt(p)[1:]), True)
            if refrescar:
                refrescar()
    return [Opcion(lambda: tr("{nombre}: {euros}, {r}").format(nombre=o["nombre"], euros=euros(o["precio"]), r=raciones_txt(p)), comprar, ayuda=o.get("desc") or None)]


def opciones_inventario(p):
    """Tu comida de gato, en el inventario del móvil."""
    o, g = _objeto(p), p.j.mascotas_mas.gato
    if o is None or not H.activo(p) or not (g or raciones(p)):
        return []
    return [Opcion(lambda: tr("{nombre}: {r}").format(nombre=o["nombre"], r=raciones_txt(p)), ayuda=o.get("desc") or None)]


def regalo(p):
    """Al adoptarlo, la protectora te da unas raciones para empezar. Devuelve la frase, o vacío."""
    n = AJ.entero("gato_raciones_regalo")
    if modo_comida(p) != "racion" or n <= 0:
        return ""
    p.j.objetos[COMIDA] = raciones(p) + n
    return tr("Te dan {n} raciones de su comida para empezar.").format(n=n)


def opciones_ajuste(lista_p, dep):
    """Las opciones del gato, con las de tus animales (mascotas_mas.opciones)."""
    return [lista_p("gato_comida", tr("La comida de tu gato"), {"racion": tr("hay que comprarla"), "siempre": tr("siempre hay en casa")},
                    tr("Con hay que comprarla, que es lo de serie, para dar de comer a tu gato gastas una ración de comida de gato, que venden la protectora, las tiendas donde "
                       "hay pienso de perro y las compras por internet. Con siempre hay en casa, no se gasta nada."), depende=dep),
            lista_p("gato_trucos", tr("Enseñarle trucos a tu gato"), {"normal": tr("a su manera, si le apetece"), "listo": tr("aprende enseguida"), "no": tr("no")},
                    tr("En la casa donde vive, le enseñas trucos con unas lecciones al día. Con a su manera, que es lo de serie, unas veces colabora y otras pasa de ti, según el cariño "
                       "que te tiene y el hambre que pasa. Con aprende enseguida, siempre colabora en las lecciones y aprende el doble. Con no, no hay trucos; jugar con él sigue ahí."), depende=dep),
            lista_p("gato_aranazo", tr("Si tu gato está muy descuidado"), {"normal": tr("puede arañarte, flojo"), "bufa": tr("solo te bufa"), "no": tr("nada")},
                    tr("Con muy poco cariño o sin comer, al tocarle no siempre se deja. Con puede arañarte, que es lo de serie, te quita muy poca salud y nunca te tumba. "
                       "Con solo te bufa, no hace daño. Con nada, siempre se deja."), depende=dep)]
