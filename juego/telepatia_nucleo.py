"""La telepatía comparte sucesos de la partida local, sin depender del teléfono ni del alcance."""
import math

from . import nucleo_estado as NE, contactos_vivos as CV, nucleo_espiritu as NS, identidad_prision as IP
from . import posesion_estado, necesidades_npc as N, vigia
from . import ciclo_vida as C, cita_nucleo, avisos_mision
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion, pedir_numero


def _activo(p):
    return bool(getattr(p, "j", None) and NE.miembros(p) and NE.local(p))


def _voces(p):
    return [m for m in NE.vivos(p) if CV.disponible_nucleo(p, m)]


def recordar(p, texto):
    """Una memoria común para todo el núcleo. No se copian conversaciones a cada ficha."""
    if not texto or not _activo(p) or not _voces(p):
        return
    estado = p.sis.nucleo.estado()
    notas = estado.get("telepatia")
    if not isinstance(notas, list):
        notas = estado["telepatia"] = []
    nueva = str(texto).strip()[:520]
    if nueva and (not notas or nueva != notas[-1]):
        notas.append(nueva)
        del notas[:-32]


def evento(p, cual, datos):
    """El vigía comunica los actos de la partida, nunca pulsaciones ni la navegación por menús."""
    if (not _activo(p) or not isinstance(cual, str) or cual not in vigia.EVENTOS
            or cual in ("dia", "hora", "amanece", "anochece", "cambia_estacion", "llueve", "escampa")):
        return
    descripcion = vigia.EVENTOS[cual][0]
    datos = datos if isinstance(datos, dict) else {}
    clave, mapa = datos.get("lugar"), datos.get("mapa")
    sitio = p.lugares.get(clave) if isinstance(clave, str) else None
    if not sitio and isinstance(mapa, str):
        sitio = p.mapas.get(mapa)
    if sitio:
        descripcion += ". " + sitio.nombre
    if cual == "sube_vehiculo" and p.j.veh:
        descripcion += ". " + p.j.veh.nombre
    recordar(p, descripcion)


def _recibir(p):
    return p.sis.nucleo.estado().get("recibir_ayuda", True)


def _avisar(p, clave, texto, voz=None):
    # Con voz explícita pide ayuda el compañero. El jugador solo silencia su propia asistencia.
    personal = voz is None
    if personal and not _recibir(p):
        return
    sis = p.sis.nucleo
    ahora = p._t_audio
    vetos = getattr(sis, "_eco_mental", {})
    if vetos.get(clave, -1) > ahora:
        return
    voces = _voces(p)
    if not voces:
        return
    sis._eco_mental = {k: t for k, t in vetos.items() if t > ahora}
    sis._eco_mental[clave] = ahora + 12
    voz = voz or voces[0]
    frase = tr("Telepatía. {nombre}. {mensaje}").format(nombre=voz["nombre"], mensaje=texto)
    recordar(p, frase)
    # No interrumpir la narración ni solapar cada disparo de una ráfaga.
    if getattr(sis, "_proxima_voz_mental", -1) <= ahora:
        sis._proxima_voz_mental = ahora + 2
        p.decir(frase, canal="avisos", prioridad="urgente")
    else:
        cola = getattr(sis, "_avisos_mentales", [])
        if personal:
            if len(cola) < 5:
                sis._avisos_mentales = cola + [(frase, True)]
        else:
            cola.append((frase, False, clave))
            cola.sort(key=lambda aviso: aviso[1])
            sis._avisos_mentales = cola


def _zona(p, xy, lugar=None):
    sala = getattr(p, "_combate_interior", None)
    if lugar is None:
        lugar = getattr(sala, "l", None) or p.mundo
    if not xy or len(xy) < 2 or not all(isinstance(n, (int, float)) and math.isfinite(n) for n in xy):
        return lugar.nombre
    return tr("{lugar}, coordenadas {x}, {y}").format(lugar=lugar.nombre, x=round(xy[0]), y=round(xy[1]))


def ubicacion(p):
    sala = getattr(p, "_combate_interior", None)
    return _zona(p, getattr(sala, "xy", None) or p.pos())


def alarma(p, clave, xy):
    if _activo(p):
        _avisar(p, ("alarma", clave, p.mundo.id),
                tr("Ha saltado una alarma en {sitio}.").format(sitio=_zona(p, xy)))


def ataque(p, autor, victima):
    """Señalar solo ataques confirmados. No concede defensa propia ni denuncia nada."""
    if (not _activo(p) or autor is p.j or NE.miembro(p, autor) or getattr(autor, "deportivo", False)
            or getattr(victima, "deportivo", False)):
        return
    destino = NE.ficha(p, victima) if victima is not p.j else None
    if victima is not p.j and not CV.disponible_nucleo(p, destino):
        return
    clave = ("ataque", autor.id, destino["cuerpo"] if destino else None)
    if getattr(p.sis.nucleo, "_eco_mental", {}).get(clave, -1) > p._t_audio:
        return
    donde = _zona(p, (autor.x, autor.y))
    if destino and NE.compartido(p, victima, "invencible"):
        aviso = tr("¡{quien} me ataca! Estoy a salvo. {sitio}.")
    else:
        aviso = (tr("¡{quien} me ataca! Necesito ayuda. {sitio}.") if destino else
                 tr("¡{quien} va a por ti! {sitio}. Puedes pedirme ayuda."))
    _avisar(p, clave, aviso.format(quien=autor.nombre, sitio=donde), destino)


def atendido(p, cuerpo):
    """Retira solo los avisos de lesión ya resueltos. Los de ataques siguen siendo válidos."""
    sis = p.sis.nucleo
    clave = ("herida", cuerpo)
    getattr(sis, "_graves", set()).discard(cuerpo)
    getattr(sis, "_eco_mental", {}).pop(clave, None)
    if getattr(sis, "_avisos_mentales", None):
        sis._avisos_mentales = [a for a in sis._avisos_mentales if len(a) < 3 or a[2] != clave]


def paso(p):
    if not _activo(p):
        return
    sis = p.sis.nucleo
    ahora = p._t_audio
    cola = getattr(sis, "_avisos_mentales", None)
    if cola and ahora >= sis._proxima_voz_mental:
        p.decir(cola.pop(0)[0], canal="avisos", prioridad="urgente")
        sis._proxima_voz_mental = ahora + 2
    if getattr(sis, "_rastrear", -1) > ahora or p.transicion:
        return
    sis._rastrear = ahora + 1
    # Los cambios de posición se comparten, pero solo se anuncian las emergencias.
    sis.posicion_compartida = ubicacion(p)
    if p.j.estrellas and p.j.estrellas > getattr(sis, "_nivel_anterior", 0):
        _avisar(p, ("policia", p.j.estrellas), tr("La policía te busca. Estrellas, {n}.").format(n=p.j.estrellas))
    sis._nivel_anterior = p.j.estrellas
    fichas = {m["cuerpo"]: m for m in _voces(p)}
    graves = set()
    sala = getattr(p, "_combate_interior", None)
    gente = list(N.actores(p)) + list(getattr(sala, "gente", ()))
    gente.extend(q for q in p.personas if q.tipo == "aliado" and q.salud == 0 and p.sis.heridos.noqueado(q))
    for q in gente:
        m = fichas.get(NE.identidad(p, q))
        if (not m or q.muerto or m["cuerpo"] in graves or NE.espiritual(p, q)
                or (q.salud <= 0 and not (q.tipo == "aliado" and p.sis.heridos.noqueado(q)))):
            continue
        if NE.compartido(p, q, "invencible"):
            if q.tipo == "aliado" and p.sis.heridos.noqueado(q):
                p.sis.heridos.paso(q, 0.)
            continue
        if NE.herida_grave(q):
            graves.add(m["cuerpo"])
            if m["cuerpo"] not in getattr(sis, "_graves", ()):
                _avisar(p, ("herida", m["cuerpo"]), tr("Necesito ayuda en {sitio}.").format(
                    sitio=localizacion(p, m)), m)
    sis._graves = graves


def _flota(p, m):
    a = p.sis.nucleo.estado().get("alianza_alienigena") or {}
    return m["id"] in a.get("miembros", {}).values()


def localizacion(p, m):
    """Resolver por cuerpo, también para interiores, pasajeros, reclusos y mapas inactivos."""
    sala = getattr(p, "_combate_interior", None)
    if sala:
        for q, xy in getattr(sala, "posiciones", {}).items():
            if NE.identidad(p, q) == m["cuerpo"]:
                return _zona(p, xy, sala.l)
    for q in p.personas:
        if q.tipo == "aliado" and not q.muerto and NE.identidad(p, q) == m["cuerpo"] and p.sis.heridos.noqueado(q):
            return _zona(p, (q.x, q.y), p.mundo)
    for q in NS._actores(p, m["cuerpo"]):
        for veh in p.vehiculos:
            if q in getattr(veh, "pasajeros", ()):
                return veh.nombre + ", " + _zona(p, (veh.x, veh.y), p.mundo)
        return _zona(p, (q.x, q.y), p.mundo)
    for mapa, fila in NS._filas(p, m):
        if mapa in p.mapas:
            lugar = p.lugares.get(fila.get("lugar")) or p.mapas[mapa]
            return _zona(p, (fila.get("x"), fila.get("y")), lugar)
    if NE.espiritual(p, m["vida"]):
        return tr("En espíritu, sin posición física. Puedes pedirle que vuelva.")
    if m.get("familia"):
        f = (p.j.ciclo_vida or {}).get("familia", {}).get(m["familia"]) or {}
        lugar = p.lugares.get(f.get("lugar"))
        if lugar and NE.identidad(p, f) == m["cuerpo"]:
            return _zona(p, (lugar.x, lugar.y), lugar)
    if (ident := m.get("prision_id")) and IP.disponible(p, ident):
        return tr("Prisión de Monteferro")
    pid = m.get("social") or (IP.clave(ident) if ident else None)
    contacto = (p.j.relaciones.get(pid) or {}).get("contacto") or {}
    lugar = p.lugares.get(contacto.get("lugar"))
    if lugar:
        return _zona(p, (lugar.x, lugar.y), lugar)
    if _flota(p, m):
        return tr("Con la flota alienígena, sin escolta activa.")
    if pid:
        ficha = (p.j.ciclo_vida or {}).get("sociales", {}).get(C._clave_social(pid)) or {}
        lugar = p.lugares.get(ficha.get("lugar"))
        if lugar and NE.identidad(p, ficha) == m["cuerpo"]:
            return tr("Lugar habitual de {n}: {sitio}.").format(n=m["nombre"], sitio=lugar.nombre)
    if m.get("necesidades_id"):
        return tr("En contacto mental, fuera de las calles y recintos activos.")
    return tr("En contacto mental, sin posición física registrada.")


def _sin_presencia(p, m):
    if (not m.get("social") or any(m.get(k) for k in ("familia", "prision_id", "banda"))
            or _flota(p, m)
            or NS._actores(p, m["cuerpo"]) or NS._filas(p, m)):
        return False
    social = (p.j.ciclo_vida or {}).get("sociales", {}).get(C._clave_social(m["social"]))
    return bool(social and NE.identidad(p, social) == m["cuerpo"] and not social.get("muerto")
                and not any(NE.identidad(p, q) == m["cuerpo"] for q in p.personas))


def _reunir(p, m):
    """Dar presencia a un contacto sin actor. Su vida social y sus bienes siguen siendo los mismos."""
    if (not _sin_presencia(p, m) or not NS._resolver(p, m["vida"]) or p.j.veh or p.interior
            or p.jus_preso() or p.caida or p.en_el_aire() or p.transicion or p.j.salud <= 0
            or getattr(p, "_combate_interior", None) or posesion_estado.activa(p)
            or p.mundo.tipo not in ("ciudad", "pueblo") or not p.mundo.transitable(*p.pos())):
        return tr("Para reuniros, sal a pie a una calle de la misma época.")
    pid = m["social"]
    if cita_nucleo._valido(p, m) and (aviso := cita_nucleo.aviso_social(p, m)):
        return aviso
    pers = p.persona_social(pid) or {}
    q = Persona("civil", *p.pos(), m["nombre"])
    q.estado, q.bloque = "quieto", None
    q.ciclo_vida, q._vida_social_id = m["vida"], pid
    q.genero = m.get("genero", pers.get("genero", "x"))
    q.ficha = {"contacto_id": pid, "presentado": True, "confianza": 100,
               "le_atraen": pers.get("le_atraen", ""), "disponible": bool(pers.get("disponible"))}
    from . import charla
    charla.ficha(q)
    if m.get("necesidades_id"):
        q.necesidades_id = m["necesidades_id"]
    N._preparar(p, q)
    m["necesidades_id"] = q.necesidades_id
    p.personas.append(q)
    return tr("{n} aparece a tu lado. Pulsa J para hablar.").format(n=m["nombre"])


def _reencarnar(p, m):
    if not NS.reencarnar(p, m["vida"]):
        return tr("Esa persona ya no está disponible para hablar.")
    texto = tr("{n} vuelve al mundo mortal con un cuerpo nuevo.").format(n=m["nombre"])
    return texto + " " + _reunir(p, m) if _sin_presencia(p, m) else texto


def opcion(p, padre):
    if not _activo(p) or not _voces(p):
        return []
    j, firma = p.j, posesion_estado.firma(p)

    def vigente(menu):
        return (p.app.pila and p.app.pila[-1] is menu and j is p.j and _activo(p)
                and firma == posesion_estado.firma(p) and not p.transicion)

    def abrir():
        if vigente(padre()) and _voces(p):
            _menu(p, vigente)

    return [Opcion(tr("Telepatía del núcleo"), abrir, ayuda=tr("Localiza a tus compañeros, pide ayuda o acude en su ayuda. Funciona sin batería ni cobertura."))] + avisos_mision.opciones(p, lambda: vigente(padre()))


def _conmutador(p, actual, k, titulo, ayuda):
    def cambiar():
        if actual():
            d = p.sis.nucleo.estado()
            d[k] = not d.get(k, True)
            if k == "recibir_ayuda" and not d[k]:
                sis = p.sis.nucleo
                sis._avisos_mentales = [a for a in getattr(sis, "_avisos_mentales", []) if not a[1]]
            p.app.pila[-1].refrescar(False)
            p.app.decir(etiqueta(), True)

    def etiqueta():
        return titulo + ". " + (tr("Sí") if p.sis.nucleo.estado().get(k, True) else tr("No"))

    return Opcion(etiqueta, cambiar, ajuste=lambda d: cambiar(), ayuda=ayuda)


def compartir_fondos(p, actual):
    return _conmutador(p, actual, "compartir_fondos", tr("Compartir dinero con el núcleo y la familia"),
                        tr("Cubre solo lo que falta para pagar. También se aplica a la familia durante la infancia."))


def _menu(p, vigente):
    app = p.app

    def historial():
        if not vigente(menu):
            return
        notas = p.sis.nucleo.estado().get("telepatia")
        filas = [Opcion(t) for t in reversed(notas) if isinstance(t, str)] if isinstance(notas, list) else []
        if not filas:
            filas.append(Opcion(tr("Aún no hay recuerdos compartidos.")))
        filas.append(Opcion(tr("Volver"), lambda: app.cerrar(recuerdos)))
        recuerdos = Menu(app, tr("Recuerdos compartidos"), filas)
        app.abrir(recuerdos)

    def enlace(m):
        from . import auxilio_nucleo
        if not vigente(menu) or not CV.disponible_nucleo(p, m):
            return
        cuerpo = m["cuerpo"]

        def intercambiar(accion):
            nonlocal cuerpo
            if not vigente(mente) or not CV.disponible_nucleo(p, m) or m["cuerpo"] != cuerpo:
                return app.decir(tr("Esa persona ya no está disponible para hablar."), True)
            if accion is auxilio_nucleo.ayuda_jugador and not _recibir(p):
                return
            texto = accion(p, m)
            if accion is _reencarnar:
                cuerpo = m["cuerpo"]
            if texto:
                recordar(p, texto)
                mente.refrescar(False)
                app.decir(texto, True)

        def pedir_dinero():
            from . import apoyo_economico
            if vigente(mente) and p.sis.nucleo.estado().get("compartir_fondos", True):
                pedir_numero(app, tr("Precio total en euros. Se pedirá solo lo que falte."),
                             lambda n: intercambiar(lambda p, m: apoyo_economico.ayuda_jugador(p, m, n)), tope=None)

        def opciones():
            filas = []
            if _recibir(p):
                filas.append(Opcion(tr("Pedir ayuda a {n}").format(n=m["nombre"]), lambda: intercambiar(auxilio_nucleo.ayuda_jugador)))
            filas += [Opcion(tr("Ayudar a {n}").format(n=m["nombre"]), lambda: intercambiar(auxilio_nucleo.ayudar_miembro)),
                      Opcion(tr("Enviar cariño por telepatía"), lambda: intercambiar(auxilio_nucleo.enviar_carino))]
            if p.sis.nucleo.estado().get("compartir_fondos", True):
                filas.append(Opcion(tr("Pedir dinero para cubrir un gasto"), pedir_dinero))
            espiritu = NE.espiritual(p, m["vida"])
            if _sin_presencia(p, m) and (espiritu or m.get("espiritual", {}).get("recibo")):
                texto = tr("Invitar a {n} a tu lado como espíritu") if espiritu else tr("Invitar a {n} a tu lado")
                filas.append(Opcion(texto.format(n=m["nombre"]), lambda: intercambiar(_reunir)))
            if espiritu:
                filas.append(Opcion(tr("Pedir al miembro que se reencarne"), lambda: intercambiar(_reencarnar)))
            return filas + [Opcion(tr("Volver"), lambda: app.cerrar(mente))]
        mente = Menu(app, m["nombre"], opciones, intro=localizacion(p, m))
        app.abrir(mente)

    def opciones():
        filas = [Opcion(tr("Recuerdos compartidos"), historial),
                 Opcion(tr("El núcleo te localiza en {sitio}.").format(sitio=ubicacion(p)))]
        filas += [_conmutador(p, lambda: vigente(menu), "recibir_ayuda", tr("Recibir ayuda telepática"),
                              tr("Desactiva tus avisos de peligro y tu petición de ayuda. Tus compañeros siempre pueden pedirte ayuda.")),
                  compartir_fondos(p, lambda: vigente(menu))]
        for m in _voces(p):
            filas.append(Opcion(m["nombre"] + ". " + localizacion(p, m), lambda m=m: enlace(m)))
        return filas + [Opcion(tr("Volver"), lambda: app.cerrar(menu))]

    menu = Menu(app, tr("Telepatía del núcleo"), opciones)
    app.abrir(menu)
