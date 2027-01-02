"""Llamadas por identidad del núcleo. La agenda no necesita un peatón visible."""
import copy

from . import afinidad_nucleo as AN, contactos_vivos as CV, espiritu_estado, estado_redes, identidad_prision
from . import listin_papel as LP, mensajes_pareja, necesidades_npc as N, nucleo_espiritu as NS
from . import nucleo_estado as NE, posesion_estado, reloj_epocas
from .entidades import Persona
from . import aprender_estrella, bodas_nucleo, cita_nucleo, entrenamiento_nucleo, peculio, reto_distancia, visita_guardia
from .i18n import tr
from .menus import Menu, Opcion


def social(p, m):
    claves = [m.get("social")]
    if m.get("prision_id"):
        claves.append(identidad_prision.clave(m["prision_id"]))
    if m.get("banda"):
        claves.append("banda_" + str(m["banda"]))
    return next((pid for pid in claves if pid and pid in p.j.relaciones and CV.miembro_nucleo(p, pid) is m), None)


def recordar_pasaje(p, q):
    """El billete conserva el equipo hasta llegar. La ficha del núcleo recuerda sus decisiones después."""
    m = NE.ficha(p, q)
    AN.recordar(p, q, m)
    s = getattr(p, "_combate_interior", None)
    pasaje = (getattr(s, "a_bordo", False) and getattr(s, "viaje", None)
              and q in s.estado["equipo"].values())
    if not m or not getattr(q, "ficha", None) or not (pasaje or m.get("cuerpo_llamada") == m["cuerpo"]):
        return
    campos = ("nombre", "apellido", "genero", "edad", "oficio", "caracter", "confianza", "presentado",
              "disponible", "le_atraen", "interes", "calabazas", "ofendido", "quiere_casarse", "quiere_pareja",
              "acepta_otras_parejas", "acepta_otras_bodas", "parentesco", "solo_amigos", "contacto_id", "coqueteos", "frases")
    m["perfil_llamada"] = {k: q.ficha[k] for k in campos if k in q.ficha}
    m["cuerpo_llamada"] = m["cuerpo"]


def opciones_llamada(p, m, padre, vigente):
    """El contacto y la llamada se vuelven a comprobar al aceptar los votos."""
    if not CV.disponible_nucleo(p, m):
        return []
    opciones = [Opcion(tr("Pedir una cita en persona"),
                       lambda: vigente() and not reto_distancia.en_camino(p, m) and cita_nucleo.solicitar(p, m, padre()),
                       ayuda=tr("Pide a esta persona que venga a verte para hablar cara a cara."))]
    opciones.extend(reto_distancia.opciones(p, m, padre, vigente, entrenamiento_nucleo))
    opciones.extend(aprender_estrella.opciones(p, padre, vigente, m=m))
    if not m.get("prision_id") and bodas_nucleo._activo(p) and bodas_nucleo._pretendiente(p, m):
        opciones.append(Opcion(AN.propuesta(p, m.get("social"), m["nombre"]),
                               lambda: bodas_nucleo.menu(p, propuesta=m, desde=padre(), llamada=vigente),
                               ayuda=tr("Ambos debéis aceptar. Hace falta una relación con al menos 85 de afinidad.")))
    return opciones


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
            or fila.get("estado") in ("ataca", "detenido") or fila.get("muerto")
            or (fila.get("estado") == "huye" and fila["salud"] <= NE.SALUD_GRAVE
                and not NE.compartido(p, m["vida"], "invencible"))
            or fila["cuerpo"].get("necesidades_lugar") or fila["cuerpo"].get("necesidades_npc", {}).get("fase")
            or any(fila["cuerpo"].get(k) for k in ("t_gas", "desaparecido", "inconsciente", "noqueado",
                                                      "rehen", "reducido", "dormido", "ko"))):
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

        def hablar(intencion):
            if not disponible(menu):
                return
            q = bodas_nucleo.interlocutor(p, m)
            if q is None or m.get("prision_id") or m.get("familia"):
                return app.decir(tr("{n} contesta. «Hola, ¿cómo estás?»").format(n=m["nombre"]), True)
            texto = p.responder(q, intencion)
            recordar_pasaje(p, q)
            menu.refrescar(False)
            app.decir(texto, True)

        menu = None

        def opciones():
            ops = [Opcion(tr("Preguntar qué se cuenta"), charla, ayuda=tr("Escucha las noticias del día."))]
            ops.append(Opcion(tr("Saludar"), lambda: hablar("saludar")))
            if (not m.get("prision_id") and not m.get("familia")
                    and (bodas_nucleo._actor(p, m) or bodas_nucleo._voz(p, m))):
                ops.extend([Opcion(tr("Preguntar a qué se dedica"), lambda: hablar("trabajo_npc")),
                            Opcion(tr("Hacer un cumplido"), lambda: hablar("cumplido")),
                            Opcion(tr("Contar un chiste"), lambda: hablar("chiste"))])
            if (pid and not m.get("prision_id") and bodas_nucleo._activo(p)
                    and bodas_nucleo._perfil(p, m, boda=False)):
                ops.append(Opcion(tr("Abrir su ficha de Vida social"),
                                  lambda: disponible(menu) and social(p, m) == pid and p.sis.gente_conocida.abrir_ficha(pid)))
            ops.extend(opciones_llamada(p, m, lambda: menu, lambda: disponible(menu)))
            if _viaje(p, m):
                ops.append(Opcion(tr("Invitar a {n} a viajar a esta época").format(n=m["nombre"]), invitar,
                                  ayuda=tr("Viajará a tu lado con sus propias pertenencias.")))
            ops.extend(peculio.interno(p, m.get("prision_id"), lambda: menu, lambda: disponible(menu)))
            ops.extend(visita_guardia.opciones(p, m, lambda: disponible(menu), lambda: menu))
            ops.append(Opcion(tr("Colgar"), lambda: app.cerrar(menu), ayuda=tr("Volver")))
            return ops

        intro = " ".join(filter(None, (AN.preferencia(p, m), intro)))
        menu = Menu(app, tr("Llamada del núcleo leal con {nombre}").format(nombre=nombre), opciones, intro=intro)
        app.abrir(menu)

    return llamar
