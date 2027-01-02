"""Encargos pactados. La rendición es un papel temporal, sin tocar el botín del aliado."""
from . import nucleo_estado as NE, voces_dialogo, vozgen
from .i18n import tr
from .menus import Menu, Opcion


# Papeles del reparto local para ambos idiomas. El apodo El Chispas es ambiguo.
_REPARTO = {
    "buscado:el_chispas": "Paco", "prision:chispas": "Chispas", "locutorio:encarna": "Encarna",
    "buscado:el_tuerto": "El Mellao", "buscado:la_gata": "Celia", "buscado:el_notario": "Anselmo",
    "buscado:la_rubia": "Nerea", "buscado:el_carnicero": "El Gordo", "buscado:la_contable": "Marta",
    "buscado:el_sordo": "El alcalde", "buscado:la_maestra": "Remedios", "buscado:el_gallego": "Tomás",
    "buscado:la_viuda": "Amparo", "buscado:el_saltamontes": "Salva",
}


def papeles(m):
    actor = _REPARTO.get(m.get("id"))
    return {m["nombre"]: actor} if actor else {}


def clave(c):
    return "buscado:" + c["id"]


def miembro(p, c):
    if not isinstance(c, dict) or not c.get("id") or not NE.local(p):
        return None
    k = clave(c)
    m = NE.miembros(p).get(k)
    return m if isinstance(m, dict) and m.get("id") == k else NE.por_cuerpo(p, k)


def aliado(p, q):
    return q is not None and q is p.caza_obj and bool(p.j.caza) and NE.miembro(p, q)


def preparar(p, q):
    """El actor no se entrega a la policía ni se convierte en un enemigo real."""
    if not getattr(q, "_papel_caza", None):
        q._papel_caza = dict(tipo=q.tipo if q.tipo != "enemigo" else "civil",
                             tag=None if q.tag == "recompensa" else q.tag, activo=q.activo)
    q.caza, q.sospechoso, q.activo = True, False, True
    q.tipo, q.estado = "civil", "quieto"
    q.hostil = q.agresor = q.provocado = False
    q.reaccionado = True


def avisar(p):
    p.decir(tr("Es un simulacro con tu núcleo. Usa H o gana un asalto de entrenamiento. Pulsa Intro cerca para terminar."))


def rendir(p, q):
    preparar(p, q)
    q._entrega_pactada = True
    p.decir(tr("Me rindo. Tú sigue el juego. Acércate y pulsa Intro."), True)


def restaurar(p, q, c, *, cumplido=False):
    """No se copiaron armas, dinero ni inventario. Solo termina la representación."""
    m = NE.ficha(p, q)
    if not m:
        return
    previo = vars(q).pop("_papel_caza", {})
    q.tipo, q.tag = previo.get("tipo", "civil"), previo.get("tag")
    q.activo = previo.get("activo", True)
    q.caza = q.sospechoso = q.rendido = q.hostil = q.agresor = q.provocado = False
    q.estado = "quieto"
    for campo in ("_entrega_pactada", "caza_alias", "reaccionado", "alto_dado"):
        vars(q).pop(campo, None)
    asalto = getattr(p.sis.nucleo, "asalto", None)
    if asalto and q in asalto.pareja:
        p.sis.nucleo.asalto = None
    if cumplido or m.get("id") in c.get("avisados_nucleo", ()):
        recordar(m, c["id"], c["alias"])


def recordar(m, ident, alias):
    pendiente = {"id": ident, "alias": alias}
    if not m.get("disculpa_encargo"):
        m["disculpa_encargo"] = pendiente
    elif pendiente != m["disculpa_encargo"] and pendiente not in m.get("mas_disculpas", ()):
        m.setdefault("mas_disculpas", []).append(pendiente)


def lineas(m, encargo):
    quien = m["nombre"]
    motivo = (tr("Acepté porque conocía el taller y podía llevarte al escondite sin que nadie saliera herido.")
              if encargo["id"] == "el_chispas" else
              tr("Yo propuse fingir la derrota. Así podías cumplir el encargo sin hacer daño a nadie."))
    return [(vozgen.PROTA, tr("Ya tienes todo lo tuyo. Perdóname por hacer como si te hubiera traicionado.")),
            (quien, motivo),
            (vozgen.PROTA, tr("Era la única forma de cumplir la misión. Nunca dejaría atrás a alguien del núcleo.")),
            (quien, tr("Lo sabía desde el principio. Lo ensayamos juntos. La próxima vez te toca caer a ti."))]


def _juntos(m):
    return [(vozgen.PROTA, tr("Todo está devuelto. Perdonadme por fingir que os traicionaba.")),
            (m["nombre"], tr("Todos conocíamos el plan. Seguimos el juego para que nadie saliera herido."))]


def opciones(p, vigente):
    def actual(m, e):
        return (p.app.partida is p and NE.miembros(p).get(m["id"]) is m
                and m.get("disculpa_encargo") is e)

    def hablar(grupo):
        if not vigente() or not all(actual(m, e) for m, e in grupo):
            return
        def fin():
            for miembro, pendiente in grupo:
                if actual(miembro, pendiente):
                    miembro.pop("disculpa_encargo")
                    if miembro.get("mas_disculpas"):
                        miembro["disculpa_encargo"] = miembro["mas_disculpas"].pop(0)
            if vigente():
                p.app.pila[-1].refrescar()
        m, e = grupo[0]
        guion = _juntos(m) if len(grupo) > 1 else lineas(m, e)
        p.app.abrir(voces_dialogo.crear(p, "pacto_recompensa", guion, al_terminar=fin, papeles=papeles(m)))

    def elegir(grupo, titulo):
        if not vigente():
            return
        def responder(lista):
            if p.app.pila and p.app.pila[-1] is menu:
                p.app.cerrar(menu)
                hablar(lista)
        filas = [Opcion(tr("Pedir disculpas a todos juntos"), lambda: responder(grupo))]
        filas.extend(Opcion(m["nombre"], lambda m=m, e=e: responder([(m, e)])) for m, e in grupo)
        menu = Menu(p.app, titulo, filas)
        p.app.abrir(menu)

    grupos = {}
    for m in NE.miembros(p).values():
        e = m.get("disculpa_encargo") if isinstance(m, dict) else None
        if isinstance(e, dict) and e.get("alias") and e.get("id"):
            grupos.setdefault(e["id"], []).append((m, e))
    ops = []
    for grupo in grupos.values():
        m, e = grupo[0]
        if len(grupo) == 1:
            titulo = tr("Pedir disculpas a {nombre} por el encargo de {alias}").format(nombre=m["nombre"], alias=e["alias"])
            accion = lambda g=grupo: hablar(g)
        else:
            titulo = tr("Disculpas por {alias}. {n} personas").format(alias=e["alias"], n=len(grupo))
            accion = lambda g=grupo, t=titulo: elegir(g, t)
        ops.append(Opcion(titulo, accion, ayuda=tr("Ya recuperó sus pertenencias. Hablad por telepatía de por qué fingisteis la derrota.")))
    return ops
