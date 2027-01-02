"""Cupos de encuentros por partida. Nunca expulsan a alguien conocido ni retiran un papel de la historia."""
from . import ciclo_vida as C, nucleo_estado as NE, cupo_nucleo
from .cupo_nucleo import puede_socializar
from .partida_local import local
from .i18n import tr

LIMITES = {"agentes": 16, "peatones": 48}
OPCIONES = (0, 1, 2, 4, 8, 16, 24, 32, 48, 64, 96, 128, 200, -1)


def aviso():
    return tr("El núcleo está lleno aquí. Solo pueden incorporarse personajes de la historia y, antes de que cumplas dieciocho años, quienes quepan en las plazas extra de la infancia.")


def _estado(p):
    return p.j.comunidad.nucleo


def _limite(p, grupo):
    n = _estado(p).get("cupo_" + grupo)
    return n if type(n) is int and n in OPCIONES else LIMITES[grupo]


def _recordar(d, cuerpo, grupo):
    if isinstance(cuerpo, dict) and isinstance(cuerpo.get("id"), str) and cuerpo["id"]:
        cuerpo["vecino_pacifico"] = d.setdefault(cuerpo["id"], grupo)


def _anterior(d, tipo, datos):
    if not isinstance(datos, dict):
        return
    c, f = datos.get("ciclo_vida") or {}, datos.get("ficha") or {}
    if not isinstance(c, dict):
        return
    if tipo == "policia" and datos.get("policia_pacifico"):
        _recordar(d, c, "agentes")
    elif tipo == "civil" and (c.get("vecino_pacifico") or c.get("oracion_estrella") or c.get("origen_doctrina")
                              or isinstance(f, dict) and f.get("presentado")):
        _recordar(d, c, "peatones")


def _registro(p):
    e = _estado(p)
    if not isinstance(e.get("vecinos_pacificos"), dict):
        d = e["vecinos_pacificos"] = {}
        for filas in (getattr(p, "_necesidades_npc", None) or {}).get("mapas", {}).values():
            for fila in filas:
                if isinstance(fila, dict):
                    _anterior(d, fila.get("tipo"), fila.get("cuerpo"))
        for a in list(p.personas) + [q for v in p.vehiculos for q in (getattr(v, "pasajeros", None) or ())]:
            _anterior(d, a.tipo, vars(a))
        for r in (getattr(p.j, "ciclo_vida", None) or {}).get("personal_lugares", {}).values():
            if (isinstance(r, dict) and r.get("policia_pacifico") is not False and isinstance(r.get("cuerpo"), dict)
                    and (r.get("policia_pacifico") or r["cuerpo"].get("vecino_pacifico") == "agentes")):
                _recordar(d, r["cuerpo"], "agentes")
    return e["vecinos_pacificos"]


def _totales(p):
    # Una nueva encarnación, una boda o un segundo encuentro no gastan otra plaza.
    # También cuentan los personajes de la trama y familiares incorporados al núcleo.
    d = _registro(p).copy()
    for clave, r in NE.miembros(p).items():
        if not isinstance(r, dict) or r.get("plaza_mesa") or r.get("plaza_fija"):
            continue
        grupo = "agentes" if r.get("recoge_placas") else "peatones"
        for ident in (r.get("cuerpo"), *(r.get("cuerpos") or ())):
            if isinstance(ident, str) and ident in d:
                grupo = d.pop(ident)
        d.setdefault(clave, grupo)
    return d


def disponibles(p, grupo):
    if local(p) and not cupo_nucleo.plaza(p):
        return 0
    if not local(p) or _limite(p, grupo) == -1:
        return 1_000_000
    return max(0, _limite(p, grupo) - sum(v == grupo for v in _totales(p).values()))


def inscrito(p, q, grupo):
    c = getattr(q, "ciclo_vida", None)
    return bool(local(p) and isinstance(c, dict) and
                (c.get("vecino_pacifico") == grupo or _registro(p).get(c.get("id")) == grupo))


def registrar(p, q, grupo):
    """Solo limita nuevas caras de ambiente. Los encuentros existentes tienen prioridad."""
    if not local(p):
        return True
    c = C.cuerpo(p, q)
    d = _registro(p)
    if not (inscrito(p, q, grupo) or NE.miembro(p, q) or disponibles(p, grupo) or cupo_nucleo.historia(p, q)):
        return False
    _recordar(d, c, grupo)
    return True


def opcion(p, vigente, Menu, Opcion):
    """Menú de la partida. Enter abre cada lista, Escape conserva la selección anterior."""
    jugador, app = p.j, p.app

    def actual(m):
        return NE.local(p) and p.j is jugador and app.pila and app.pila[-1] is m

    def texto(n):
        return tr("Sin límite") if n == -1 else str(n)

    def elegir(grupo, titulo):
        if not actual(menu):
            return

        def aplicar(n):
            if actual(lista):
                _estado(p)["cupo_" + grupo] = n
                app.cerrar(lista)
                if actual(menu):
                    menu.refrescar()

        valores = cupo_nucleo.LIMITES if grupo == "mapa" else OPCIONES
        lista = Menu(app, titulo, [Opcion(texto(n), lambda n=n: aplicar(n)) for n in valores])
        lista.i = valores.index(cupo_nucleo.limite(p) if grupo == "mapa" else _limite(p, grupo))
        app.abrir(lista)

    def opciones():
        total = _totales(p)
        filas = []
        for grupo, titulo in (("agentes", tr("Agentes pacíficos")), ("peatones", tr("Peatones pacíficos"))):
            etiqueta = tr("{grupo}: {usados} de {tope}").format(
                grupo=titulo, usados=sum(1 for v in total.values() if v == grupo), tope=texto(_limite(p, grupo)))
            filas.append(Opcion(etiqueta, lambda g=grupo, t=titulo: elegir(g, t),
                         ayuda=tr("Elige cuántas personas diferentes pueden aparecer. Los agentes ordinarios siguen de servicio.")))
        aqui, mundo, extras = cupo_nucleo.totales(p)
        actual = p.mapas.get(cupo_nucleo.mapa(p), p.mundo)
        titulo = tr("Reclutas del núcleo en {mapa}").format(mapa=actual.nombre)
        formato = tr("{grupo}: {usados} de {tope}")
        ayuda = tr("Los personajes de la historia pueden superar los límites sin gastar plazas extra. Los miembros actuales conservan su lugar. Las plazas extra se comparten entre todos los mapas y se conservan al crecer.")
        filas.append(Opcion(formato.format(grupo=titulo, usados=aqui, tope=cupo_nucleo.limite(p)),
                     lambda: elegir("mapa", titulo),
                     ayuda=tr("Elige el límite de reclutas por mapa. Cada persona cuenta en el mapa donde se unió, aunque se mude.")))
        filas.append(Opcion(formato.format(grupo=tr("Núcleo en todo el mundo"), usados=mundo,
                                           tope=cupo_nucleo.MUNDIAL), ayuda=ayuda))
        filas.append(Opcion(formato.format(grupo=tr("Plazas extra de la infancia"), usados=extras,
                                           tope=cupo_nucleo.EXTRA), ayuda=ayuda))
        extra_mesa = sum(1 for m in NE.miembros(p).values() if isinstance(m, dict) and m.get("plaza_mesa"))
        if extra_mesa:
            filas.append(Opcion(tr("Plazas extra de la mesa compartida: {n}").format(n=extra_mesa),
                         ayuda=tr("Solo el truco de propiedades puede añadir estas plazas. No gastan plazas de la infancia.")))
        return filas

    def abrir():
        nonlocal menu
        if vigente():
            menu = Menu(app, tr("Población pacífica"), opciones)
            app.abrir(menu)

    menu = None
    return Opcion(tr("Población pacífica"), abrir, ayuda=tr("El límite cuenta personas distintas en toda la partida, también las de la historia. Al alcanzarlo dejan de aparecer nuevos voluntarios en la calle. Nadie pierde su lugar y la historia continúa."))
