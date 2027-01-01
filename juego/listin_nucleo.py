"""Llamadas por identidad del núcleo. La agenda no necesita un peatón visible."""
import copy

from . import contactos_vivos as CV, espiritu_estado, estado_redes, identidad_prision
from . import listin_papel as LP, mensajes_pareja, necesidades_npc as N, nucleo_espiritu as NS
from . import nucleo_estado as NE, posesion_estado, reloj_epocas
from .entidades import Persona
from . import peculio, visita_guardia
from .i18n import tr
from .menus import Menu, Opcion


def social(p, m):
    claves = [m.get("social")]
    if m.get("prision_id"):
        claves.append(identidad_prision.clave(m["prision_id"]))
    if m.get("banda"):
        claves.append("banda_" + str(m["banda"]))
    return next((pid for pid in claves if pid and pid in p.j.relaciones and CV.miembro_nucleo(p, pid) is m), None)


def etiqueta(p, m):
    # Partidas anteriores podían guardar «Peatón» aunque ya conocieras su nombre.
    if NE.anonimo(m.get("nombre")) and CV.disponible_nucleo(p, m):
        pid = social(p, m)
        if pid:
            nombre = (p.persona_social(pid) or {}).get("nombre")
            if not NE.anonimo(nombre):
                m["nombre"] = nombre
        actores = NS._actores(p, m["cuerpo"])
        if len(actores) == 1:
            NE.reconocer(p, actores[0], m)
        if NE.anonimo(m.get("nombre")):
            filas = NS._filas(p, m)
            if len(filas) == 1:
                datos = filas[0][1]["cuerpo"]
                ficha = datos.get("ficha")
                nombre = ficha.get("nombre") if isinstance(ficha, dict) else None
                if not NE.anonimo(nombre):
                    m["nombre"] = nombre
                    if NE.anonimo(datos.get("nombre")):
                        datos["nombre"] = nombre
    return mensajes_pareja.nombre(p, social(p, m), m["nombre"])


def _viaje(p, m):
    """Solo se traslada a una persona libre que tenga una única ficha de peatón guardada."""
    if (not CV.disponible_nucleo(p, m) or not m.get("necesidades_id")
            or any(m.get(k) for k in ("familia", "prision_id", "banda"))
            or p.transicion or p.mundo.tipo not in ("ciudad", "pueblo")
            or p.j.veh or getattr(p, "_combate_interior", None) or posesion_estado.activa(p)
            or not p.mundo.transitable(*p.pos()) or NS._actores(p, m["cuerpo"])):
        return None
    filas = NS._filas(p, m)
    if len(filas) != 1:
        return None
    mapa, fila = filas[0]
    origen = p.mapas.get(mapa)
    if (not origen or mapa == p.mundo.id
            or int(getattr(origen, "epoca", None) or 2026) == estado_redes.era(p)
            or fila.get("tipo") not in ("civil", "banda", "enemigo", "policia")
            or fila.get("tag") is not None or fila.get("salud", 0) <= 0 or fila.get("hostil")
            or fila.get("estado") in ("ataca", "huye", "detenido") or fila.get("muerto")
            or fila["cuerpo"].get("necesidades_lugar") or fila["cuerpo"].get("necesidades_npc", {}).get("fase")
            or fila["cuerpo"].get("t_gas") or fila["cuerpo"].get("desaparecido")):
        return None
    grupo = N._estado(p)["mapas"].get(mapa, ())
    if any(f is fila for f in grupo):
        return grupo, fila


def _invitar(p, m):
    destino = _viaje(p, m)
    if destino is None:
        return tr("Esa persona ya no está disponible para hablar.")
    grupo, fila = destino
    if not NS.instantanea(p, fila):
        return tr("Esa persona ya no está disponible para hablar.")
    q = Persona(fila["tipo"], *p.pos(), m["nombre"])
    for k in N._BASE:
        if k in fila and k not in ("bloque", "u", "estado", "sentido", "tag"):
            setattr(q, k, copy.deepcopy(fila[k]))
    N.cargar_persona(q, fila["cuerpo"])
    q.ciclo_vida = m["vida"]
    q.estado, q.bloque = "quieto", None
    q.necesidades_npc, q.necesidades_mapa = {}, None
    grupo.remove(fila)
    q.ciclo_vida["epoca_vida"] = reloj_epocas.epoca(p)
    p.personas.append(q)
    p.son("paso_npc", xy=p.pos(), vol=.6)
    return tr("{n} cruza el tiempo y se reúne contigo. Pulsa J para hablar.").format(n=m["nombre"])


def opcion(p, m, padre):
    nombre = etiqueta(p, m)
    return Opcion(tr("Llamar a {n}").format(n=nombre), accion(p, m, padre),
                  ayuda=tr("Tu núcleo leal puede responder desde cualquier época. Puedes invitar a quienes estén libres para viajar."))


def accion(p, m, padre):
    """El menú y el número caducan al cambiar de cuerpo o de partida."""
    app, j, mundo, ident = p.app, p.j, p.mundo, m["cuerpo"]
    firma = posesion_estado.firma(p)

    def disponible(menu):
        if (not app.pila or app.pila[-1] is not menu or p.j is not j or p.mundo is not mundo
                or not CV.disponible_nucleo(p, m) or m["cuerpo"] != ident or p.transicion
                or posesion_estado.firma(p) != firma or espiritu_estado.observador(p)):
            return False
        if p.sis.movil.sin_bateria():
            app.decir(p.sis.movil.sin_bateria_txt(), True)
            return False
        if not p.sis.movil.cobertura():
            app.decir(tr("Aquí no hay cobertura."), True)
            return False
        return True

    def llamar():
        if not disponible(padre()):
            return
        nombre = etiqueta(p, m)
        pid = social(p, m)
        p.son("movil", cat="interfaz", vol=.6)
        intro = mensajes_pareja.responder(p, pid) or tr("{n} contesta. «Hola, ¿cómo estás?»").format(n=m["nombre"])
        k = next((k for k in CV.conocidos(p) if CV.del_nucleo(p, k) is m), None)
        historico = m.get("epoca_alta", 2026) < 1990 or m["vida"].get("epoca_vida") == "1929"
        if (k and LP.nivel(k) < 3) or (historico and not m.get("domina_equipo")):
            LP.aprender(m, k)
            intro += " " + LP.leccion(m["nombre"])

        def invitar():
            if disponible(menu):
                resultado = _invitar(p, m)
                menu.refrescar(False)
                app.decir(resultado, True)

        def charla():
            if disponible(menu):
                if k and CV.vigente(p, k):
                    app.decir(p.llamar_conocido(k), True)
                else:
                    app.decir(tr("{n} te cuenta las novedades. {rumor}").format(n=m["nombre"], rumor=p.rumor(nucleo=True)), True)

        menu = None

        def opciones():
            ops = [Opcion(tr("Preguntar qué se cuenta"), charla, ayuda=tr("Escucha las noticias del día."))]
            if _viaje(p, m):
                ops.append(Opcion(tr("Invitar a {n} a viajar a esta época").format(n=m["nombre"]), invitar,
                                  ayuda=tr("Viajará a tu lado con sus propias pertenencias.")))
            ops.extend(peculio.interno(p, m.get("prision_id"), lambda: menu, lambda: disponible(menu)))
            ops.extend(visita_guardia.opciones(p, m, lambda: disponible(menu), lambda: menu))
            ops.append(Opcion(tr("Colgar"), lambda: app.cerrar(menu), ayuda=tr("Volver")))
            return ops

        menu = Menu(app, tr("Llamada del núcleo leal con {nombre}").format(nombre=nombre), opciones, intro=intro)
        app.abrir(menu)

    return llamar
