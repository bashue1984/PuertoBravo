"""Encuentros cotidianos en persona, sin gastar la charla ni la cita del día."""
import math

from . import acceso_vehiculo, cupo_vecinos, foro_183c, mensajes_pareja
from . import encuentros, estres_personas, identidad_prision as IP, nucleo_estado, trucos_tiempo
from . import ciclo_vida, contactos_vivos as CV, equipo_especial, necesidades_npc, nucleo_lealtad, ventanillas
from . import entrenamiento_nucleo as EN
from . import aprender_estrella, discernimiento, peculio, telepatia_nucleo
from .i18n import tr
from .menus import Opcion


def pasar_minutos(p, q, minutos):
    """El acompañante se queda durante la actividad, sin congelar el resto del mundo."""
    if q is None:
        return p.pasar_horas(minutos / 60.)
    anterior = getattr(q, "_cuidados_compartidos", None)
    q._cuidados_compartidos = True
    try:
        p.pasar_horas(minutos / 60.)
    finally:
        if anterior is None:
            q.__dict__.pop("_cuidados_compartidos", None)
        else:
            q._cuidados_compartidos = anterior


def _afinidad(p, pid):
    r = p.relacion(pid)
    if r["afinidad"] < 100:
        p.sumar_afinidad(pid, 10)
    r["ultimo"] = p.dia
    return r["afinidad"]


def _aliviar(p, q, comer):
    if comer and p.vida_realista():
        q.hambre = max(0., getattr(q, "hambre", 0.) - 45.)
        q.sed = max(0., getattr(q, "sed", 0.) - 18.)
    estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p, q))


def _subir(f, campo):
    n = f.get(campo, 0)
    if n < 100:
        f[campo] = n = min(100, n + 10)
    return n


def en_visita(p, obtener_menu, l, nombre, vigente, subir, *, hijo=None):
    """Un anfitrión con ficha propia en su edificio, sin crear un peatón ficticio."""
    jugador, mundo = p.j, p.mundo

    def disponible():
        return (nucleo_estado.local(p) and p.j is jugador and p.mundo is mundo and not p.transicion
                and p.j.salud > 0 and getattr(p, "_combate_interior", None) is None
                and p.lugares.get(l.id) is l and l.mapa == mundo.id
                and math.dist(p.pos(), (l.x, l.y)) <= acceso_vehiculo.radio(p, l, 16) and vigente())

    ident = "hogar:hijo:" + str(hijo["id"]) if hijo is not None else "visita:marli"

    def invitar():
        return p.sis.nucleo.agregar_anfitrion(ident, nombre, hijo)

    return _opciones(p, obtener_menu, nombre, disponible, lambda comer: subir(),
                     invitar, lambda: nucleo_estado.miembro(p, ident),
                     permiso=lambda: cupo_vecinos.puede_socializar(p, cuerpo={"id": ident}))


def presentes(p):
    """Indexar una sola vez la agenda completa. Un nombre repetido no identifica a nadie."""
    actores = {}
    for q in necesidades_npc.actores(p):
        for campo, ident in (("vida_id", (getattr(q, "ciclo_vida", None) or {}).get("id")),
                             ("familia_id", getattr(q, "_familia_id", None)),
                             ("doble_id", getattr(q, "_doble_id", None))):
            if ident:
                actores[campo, ident] = q
    return actores


def con_contacto(p, obtener_menu, k, actores=None):
    q = p.sis.gente_conocida.q
    if q is not None and (getattr(q, "conocido", None) or {}).get("datos") is k:
        return con_persona(p, obtener_menu, q)
    if actores is None:
        actores = presentes(p)
    for campo in ("familia_id", "doble_id", "vida_id"):
        if k.get(campo):
            q = actores.get((campo, k[campo]))
            return con_persona(p, obtener_menu, q, nombre=k["nombre"], contacto=k)
    return []


def con_persona(p, obtener_menu, q, *, nombre=None, visita=None, vigente=None, contacto=None):
    """La misma persona que abrió la conversación, incluso al salir del contexto del recinto."""
    # hablar_vehiculos importa charla, que importa los menús familiares.
    from . import hablar_vehiculos as HV
    if not nucleo_estado.local(p) or not necesidades_npc.humano(q):
        return []
    jugador, mio = p.j, p.j.veh
    escena = getattr(p, "_combate_interior", None)
    mundo = escena.mundo if escena else p.mundo
    en_vehiculo = HV.contexto(p, q)
    viaja = mio and not escena and q.tipo == "aliado" and q in foro_183c.aliados_contigo(p)
    familiar = getattr(p, "_familia_actores", {}).get(q)
    cuerpo = getattr(q, "ciclo_vida", None)
    conocido = getattr(q, "conocido", None)
    datos = conocido["datos"] if conocido else None
    ficha = getattr(q, "ficha", None)
    pid = getattr(q, "_vida_social_id", None) or (ficha or {}).get("contacto_id")
    if conocido and conocido["tipo"] == "social":
        pid = datos["id"]
    if not conocido and not contacto and cuerpo and cuerpo.get("id"):
        contacto = next((k for k in p.j.conocidos if k.get("vida_id") == cuerpo["id"] and CV.conocido(p, k)), None)
    aliado = p.sis.arsenal._ficha(q) if getattr(q, "de_banda", False) else None
    otro = p.vp_otro_de(q) if q.tag == "protagonista" else None

    def cerca():
        if (p.mundo is not mundo or getattr(q, "mapa", mundo.id) != mundo.id
                or not necesidades_npc.humano(q) or q.hostil or q.estado in ("ataca", "huye")
                or getattr(q, "dormido", False) or getattr(q, "inconsciente", False)
                or getattr(q, "ko", 0) > 0 or getattr(q, "t_gas", 0) > 0
                or equipo_especial.incapacitado(p, q) or equipo_especial.incapacitado(p, p.j)
                or (getattr(q, "ciclo_vida", None) or {}).get("muerto")
                or cuerpo is not None and getattr(q, "ciclo_vida", None) is not cuerpo
                or getattr(q, "ficha", None) is not ficha or (ficha or {}).get("ofendido")
                or getattr(q, "conocido", None) is not conocido or vigente and not vigente()):
            return False
        if familiar is not None or getattr(q, "_familia_id", None):
            if (not CV.disponible(p, familiar) or getattr(p, "_familia_actores", {}).get(q) is not familiar
                    or familiar.get("cuerpo") is not q.ciclo_vida):
                return False
        if contacto and not CV.vigente(p, contacto):
            return False
        if conocido:
            if (p.sis.gente_conocida.q is not q or conocido["datos"] is not datos
                    or conocido["agredido"] is not None or conocido["tipo"] == "conocido" and not CV.vigente(p, datos)):
                return False
        if pid:
            pers, r = p.persona_social(pid), p.j.relaciones.get(pid)
            if (not pers or not r or p.hielo_ex(r) or not CV.social(p, pid) or encuentros.retenida(p, pers)
                    or p.sis.agresion_social.rechazo_txt(pid, pers)):
                return False
        if (aliado and p.sis.arsenal._ficha(q) is not aliado) or (otro and p.vp_otro_de(q) is not otro):
            return False
        if visita:
            return visita()
        if en_vehiculo is not None:
            return True  # La plaza, la ventanilla y el alcance se comprobaron antes de entrar al recinto.
        if viaja:
            return (q in foro_183c.aliados_contigo(p) and mio in p.vehiculos
                    and HV._alcance(p, mio) is not None and not necesidades_npc.oculto(p, q))
        if mio and not escena and (not ventanillas.bajadas(mio) or ventanillas._kmh(mio) > ventanillas.AJ("hablar_kmh")):
            return False
        return (q in p.personas and not necesidades_npc.oculto(p, q) and not getattr(q, "veh", None)
                and q.dist(*p.pos()) < HV.AL_LADO_HABLAR + (1.5 if mio else 0)
                and all(q not in HV._ocupantes(v) for v in p.vehiculos))

    def disponible():
        if (p.j is not jugador or not escena and p.j.veh is not mio or not nucleo_estado.local(p) or p.transicion
                or p.j.salud <= 0 or getattr(p, "_combate_interior", None) is not escena):
            return False
        if en_vehiculo is not None and not en_vehiculo():
            return False
        if escena is None:
            return cerca()
        if (escena.terminada or escena not in p.app.pila or not escena.control_valido()
                or q not in escena.posiciones or q not in escena.gente and q not in escena.visitantes):
            return False
        with escena.contexto():
            return cerca()

    def mejorar(comer):
        if escena:
            with escena.contexto():
                _aliviar(p, q, comer)
        else:
            _aliviar(p, q, comer)
        if familiar is not None:
            return _subir(familiar, "afecto")
        if pid:
            return _afinidad(p, pid)
        if conocido or contacto:
            amistad = _subir(datos if conocido else contacto, "amistad")
            if ficha is not None:
                ficha["confianza"] = max(ficha.get("confianza", 0), amistad)
            return amistad
        if aliado is not None:
            n = aliado.get("lealtad", 50)
            return nucleo_lealtad.poner(p, aliado, min(100, n + 10)) if n < 100 else n
        if otro is not None:
            return _subir(otro, "confianza")
        if ficha is not None:
            return _subir(ficha, "confianza")
        # No se fabrica una ficha adulta para un menor ni para un actor especial.
        return _subir(ciclo_vida.cuerpo(p, q), "confianza")

    def invitar():
        # La comprobación y el alta ven a la persona de esta sala, no a un homónimo de la calle.
        if escena:
            with escena.contexto():
                return p.sis.nucleo.agregar(q)
        return p.sis.nucleo.agregar(q)

    def miembro():
        return nucleo_estado.miembro(p, q) or (pid and nucleo_estado.contacto(p, pid))

    return _opciones(p, obtener_menu, nombre or q.nombre, disponible, mejorar, invitar, miembro, participante=q,
                     permiso=lambda: cupo_vecinos.puede_socializar(p, q, social=pid, familiar=getattr(q, "_familia_id", None)))


def opciones(p, obtener_menu, nombre, *, ident=None, pers=None, vigente=None):
    if not nucleo_estado.local(p):
        return []
    jugador, mundo = p.j, p.mundo
    s = getattr(p, "_combate_interior", None)
    q = None
    if ident is not None:
        pid = IP.clave(ident)
        q = next((a for a in getattr(s, "gente", ()) if getattr(a, "prision_id", None) == ident), None)
        if q is None:
            return []
    else:
        pid = pers["id"]

    def disponible():
        if (p.j is not jugador or p.mundo is not mundo or not nucleo_estado.local(p) or p.transicion
                or p.j.salud <= 0 or getattr(p, "_combate_interior", None) is not s
                or not p.app.pila):
            return False
        if q is None:
            r = p.j.relaciones.get(pid)
            return (r is not None and (vigente is None or vigente()) and not p.hielo_ex(r) and not p.sis.agresion_social.rechazo_txt(pid, pers)
                    and encuentros.cara_a_cara(p, pers, estricto=True))
        if (not s.vigente_en(p.app.pila[-1]) or not IP.disponible(p, ident) or q.hostil or q.estado in ("huye", "ataca")
                or IP.expediente(p, ident).get("cuerpo") is not q.ciclo_vida or IP.expediente(p, ident).get("fuga_ayudada")):
            return False
        with s.contexto():
            return s.disponible(q)

    def mejorar(comer):
        if q is not None:
            if pid not in p.j.relaciones:
                p.relacion(pid)["afinidad"] = 0
            p.jus_sumar_confianza(ident, 10)
            with s.contexto():
                _aliviar(p, q, comer)
        return _afinidad(p, pid)

    if ident is not None:
        # Los menús del módulo gestionan el cambio de banda y las obligaciones del puesto.
        return _opciones(p, obtener_menu, nombre, disponible, mejorar, participante=q,
                         permiso=lambda: cupo_vecinos.puede_socializar(p, q, preso=ident))
    return _opciones(p, obtener_menu, nombre, disponible, mejorar,
                     lambda: p.sis.nucleo.agregar_social(pid), lambda: nucleo_estado.contacto(p, pid),
                     permiso=lambda: cupo_vecinos.puede_socializar(p, social=pid))


def _opciones(p, obtener_menu, nombre, disponible, mejorar, invitar=None, miembro=None, *, permiso, hasta=None, participante=None):
    jugador = p.j

    def compartir(comer):
        menu = obtener_menu()
        if not p.app.pila or p.app.pila[-1] is not menu or not disponible():
            p.decir(tr("Esa persona no está disponible."), True)
            return
        if not permiso():
            return p.decir(cupo_vecinos.aviso(), True)
        if comer:
            p.ha_comido(45.)
        afinidad = mejorar(comer)
        estres_personas.aliviar_actividad(p, estres_personas.preparar_alivio(p))
        texto = tr("Compartes una comida con {nombre}.") if comer else tr("Pasas un rato con {nombre}.")
        texto = texto.format(nombre=nombre) + tr(" Afinidad {n} de 100.").format(n=afinidad)
        if not (p.truco("velocidad_mundo") and trucos_tiempo.porcentaje(p) == 0):
            pasar_minutos(p, participante, 15 if hasta is None else min(15, max(0., hasta - p.reloj)))
        if p.j is jugador and p.app.pila and p.app.pila[-1] is menu:
            menu.refrescar(False)
            telepatia_nucleo.recordar(p, texto)
            p.decir(texto, True)

    if not disponible():
        return []
    permitido = permiso()
    ops = []
    if permitido:
        ayuda = tr("Podéis repetirlo para ganar afinidad. En Monteferro también aumenta la confianza. Pasan quince minutos, salvo con el reloj detenido.")
        ops.extend([Opcion(tr("Comer con {nombre}").format(nombre=nombre), lambda: compartir(True), ayuda=ayuda),
                    Opcion(tr("Pasar tiempo con {nombre}").format(nombre=nombre), lambda: compartir(False), ayuda=ayuda)])

    ops.extend(EN.opciones(p, obtener_menu, participante, disponible))
    ops.extend(aprender_estrella.opciones(p, obtener_menu, disponible, participante))
    ops.extend(discernimiento.opciones(p, participante, obtener_menu, disponible))
    if participante is not None and not getattr(participante, "prision_guardia", False):
        ops.extend(peculio.guardia(p, participante, obtener_menu, disponible))

    def solicitar():
        menu = obtener_menu()
        if not p.app.pila or p.app.pila[-1] is not menu or not disponible() or miembro():
            return p.decir(tr("Esa persona no está disponible."), True)
        if not permiso():
            return p.decir(cupo_vecinos.aviso(), True)
        if not invitar():
            return p.decir(ayuda_nucleo, True)
        p.son("afinidad_sube", cat="interfaz", vol=0.4)
        menu.refrescar(False)
        p.decir(tr("{nombre} se incorpora a tu núcleo leal.").format(nombre=nombre), True)

    if permitido and invitar and not miembro():
        ayuda_nucleo = tr("Invita a esta persona a tu núcleo leal al llegar a 100 de afinidad, cariño, amistad, confianza o lealtad. Conserva sus pertenencias.")
        ops.append(Opcion(tr("Invitar al núcleo: {nombre}").format(nombre=nombre), solicitar, ayuda=ayuda_nucleo))
    ops.extend(mensajes_pareja.opciones(p, participante, disponible, obtener_menu))
    return ops
