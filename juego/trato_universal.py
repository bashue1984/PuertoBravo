"""Conversaciones presenciales con el personal de los lugares y sus visitantes."""
import math
from uuid import uuid4

from . import acceso_vehiculo, charla, citas_entorno, ciclo_vida as C, contactos_vivos, encuentros, equipo_especial
from . import espiritu_estado, familia_cuidados, higiene_citas, noches, nucleo_estado, tiempo_juntos
from . import justicia_npc, trato_privado, necesidades_npc, posesion_estado, traje_sigilo_estado, policia_personal
from .entidades import Persona
from . import bodas_nucleo, entrenamiento_nucleo as EN, cupo_vecinos
from .aviso_encuentro import Aviso
from .i18n import tr
from . import identidad_hablada as IH, mesa_sedes
from .menus import Menu, Opcion


def _puede(p):
    return (espiritu_estado.local(p) and espiritu_estado.puede_actuar(p) and not p.transicion
            and p.j.salud > 0 and not equipo_especial.incapacitado(p, p.j))


def _oficio(l):
    if l.tipo == "comisaria":
        return tr("Policía")
    if l.tipo == "hospital":
        return tr("Personal sanitario")
    if l.tipo in ("juzgado", "juzgados", "tribunal"):
        return tr("Personal de los juzgados")
    if l.tipo in ("aeropuerto", "helipuerto", "aerodromo"):
        return tr("Personal del aeropuerto")
    if l.tipo in ("puerto", "muelle", "embarcadero"):
        return tr("Personal del puerto")
    if l.tipo in ("granja", "finca", "huerto", "campo") or "granja" in l.id or "finca" in l.id:
        return tr("Personal de la granja")
    return tr("Personal del establecimiento")


def _puestos(p, l, juzgado):
    if not juzgado and p.alc_es_despacho(l):
        a = p.alc_alcalde(l.mapa)
        pid = a.get("pid")
        if not a.get("tu") and pid != "_tu" and not (pid and p.po_estado(pid)["caido"] is not None):
            if pid:
                identidad = (pid, p.po_estado(pid)["relevo"])
            else:
                identidad = a.setdefault("identidad_social", uuid4().hex)
            yield "alcaldia:" + str(identidad), p.alc_cargo(a["genero"]), a
    if juzgado or l.id == "ayuntamiento":
        yield "juzgados", tr("Personal de los juzgados"), None
    if not juzgado:
        yield "personal", _oficio(l), None


def _persona(p, l, puesto, oficio, titular):
    # Se conserva la identidad del cargo al volver y se respeta cada relevo.
    clave = repr((l.mapa, l.id, puesto))
    registro = C.estado(p).setdefault("personal_lugares", {})
    guardado = registro.get(clave)
    q = Persona("policia" if l.tipo == "comisaria" else "civil", l.x, l.y)
    nuevo = guardado is None
    if nuevo:
        f = charla.ficha(q)
        if titular:
            f.update(nombre=titular["nombre"], apellido="", genero=titular["genero"])
        f.update(oficio=oficio, presentado=True)
        guardado = registro[clave] = {"ficha": f, "cuerpo": C.nuevo_cuerpo(p, f["edad"])}
    guardado.update(lugar=l.id, mapa=l.mapa)
    f = q.ficha = guardado["ficha"]
    q.ciclo_vida = C.canonico(p, guardado["cuerpo"])
    if f.get("contacto_id"):
        q._vida_social_id = f["contacto_id"]
        if not contactos_vivos.social(p, q._vida_social_id):
            return None
        q.ciclo_vida = C.cuerpo(p, q)
    guardado["cuerpo"] = q.ciclo_vida
    if q.tipo == "policia" and guardado.get("policia_pacifico", True):
        policia_personal.marcar(p, q)
        guardado["policia_pacifico"] = policia_personal.pacifico(p, q)
    q.nombre = (f["nombre"] + " " + f["apellido"]).strip()
    q.genero = f["genero"]
    q.edad = f["edad"] = int(q.ciclo_vida["edad_dias"] / C.ANIO)
    if nuevo and puesto == "personal":
        mesa_sedes.primera_visita(p, l, puesto, [q])
    return q


def _presente(p, q):
    c = q.ciclo_vida
    pid = q.ficha.get("contacto_id")
    if pid:
        pers = p.persona_social(pid)
        r = p.j.relaciones.get(pid)
        if (not pers or not r or p.hielo_ex(r) or not contactos_vivos.social(p, pid)
                or encuentros.retenida(p, pers) or p.sis.agresion_social.rechazo_txt(pid, pers)):
            return False
    return (not q.muerto and not q.hostil and not q.ficha.get("ofendido") and not c.get("muerto")
            and not c.get("desaparecido") and not c.get("agonia") and not c.get("pendiente")
            and not equipo_especial.incapacitado(p, q))


def _privado(p, q, validar, menu, entorno=None):
    """Un encuentro breve y voluntario, sin reservar hotel ni mover al interlocutor."""
    f = q.ficha
    pid = f.get("contacto_id")
    nombre = q.nombre
    aviso = Aviso(p, nombre, pid, q)
    contexto = noches.contexto_actual(p)
    dia = p.dia

    def disponible():
        return (p.dia == dia and validar() and noches.contexto_actual(p) == contexto and citas_entorno.permite(p, entorno)
                and q.ficha is f and f.get("contacto_id") == pid and noches.activo(p) and p.vida_sentimental()
                and not posesion_estado.activa(p) and not espiritu_estado.en_espiritu(p)
                and not justicia_npc.sometido(p, q)
                and not any(getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "inconsciente", "ko", "t_gas"))
                and noches.presencia_actual(p, q=q, solo_estado=True)
                and p._interes_mutuo(f) and p.puede_proponer(q)
                and (not pid or noches.atraccion_contacto(p, p.persona_social(pid) or {})))

    def valido():
        return (disponible() and f["confianza"] >= 55
                and not p.sin_consentimiento(nombre) and not trato_privado.buscados(p, q)
                and (not pid or not p.sis.esquiva.veto(pid, "noche"))
                and (f.get("privado_dia") != p.dia or nucleo_estado.recuerda_bucle(p, q)))

    def aceptar():
        if not valido():
            return False
        f["privado_dia"] = p.dia
        if pid:
            p.relacion(pid)["hoy"]["noche"] = p.dia
            p.sumar_afinidad(pid, 5)
        p._trato(f, 5)
        if not aviso.sustituye_aviso_posterior():
            p.celos(pid, "aventura", nombre=nombre)
        p.son("cita", cat="interfaz")
        menu.refrescar(False)
        texto = citas_entorno.relato(p, entorno, f["nombre"])
        p.decir(texto or tr("Ambos aceptáis pasar un rato en privado. Guardáis el recuerdo para vosotros."), True)
        return True

    if (not disponible() or p.sin_consentimiento(nombre)
            or (f.get("privado_dia") == p.dia and not nucleo_estado.recuerda_bucle(p, q))):
        return
    if trato_privado.buscados(p, q):
        p.decir(trato_privado.aplazamiento(nombre) if f["confianza"] >= 55
                else tr("Con la policía detrás no es momento."), True)
        return
    if not valido():
        p.decir(tr("{n}: Hoy no.").format(n=nombre), True)
        return
    def preparar():
        if valido() and not higiene_citas.ofrecer(p, q, nombre, valido, aceptar, pid=pid):
            aceptar()

    if not aviso.preguntar(preparar):
        preparar()


def _hablar(p, q, oficio, lugar_vigente, lugar, *, visita=False):
    if not lugar_vigente() or not _presente(p, q):
        p.decir(tr("Esa persona no está disponible."), True)
        return
    f, c = q.ficha, q.ciclo_vida

    def disponible():
        return (lugar_vigente() and q.ciclo_vida is c and q.ficha is f and _presente(p, q))

    def validar():
        return (p.app.pila and p.app.pila[-1] is m and disponible()
                and familia_cuidados.romance_permitido(p, q) and f["edad"] >= 18 and C.adulto(p, c)
                and p.vida_sentimental() and trato_privado.contacto_disponible(p, q, f))

    def mejorar(comer):
        tiempo_juntos._aliviar(p, q, comer)
        n = tiempo_juntos._subir(f, "confianza")
        if f.get("contacto_id"):
            n = max(n, tiempo_juntos._afinidad(p, f["contacto_id"]))
            f["confianza"] = n
        return n

    def invitar():
        pid = f.get("contacto_id")
        if not p.sis.nucleo.acepta(q, social=pid):
            return False
        return p.sis.nucleo._registrar(c, q.nombre, pid, actor=q)

    def interes():
        if not validar() or p.sin_consentimiento(q.nombre):
            return
        texto = p.ligar(q) if p.modo_adulto() else p.mostrar_interes(q)
        m.refrescar(False)
        p.decir(texto, True)

    def contacto():
        if not validar() or p.sin_consentimiento(q.nombre):
            return
        if f.get("contacto_id"):
            p.sis.gente_conocida.abrir_ficha(f["contacto_id"])
        elif p.intercambiar_numero(q):
            pid = f["contacto_id"]
            rel = p.relacion(pid)
            rel["afinidad"] = max(rel["afinidad"], f["confianza"])
            if not visita:
                rel["contacto"]["lugar"] = lugar.id
            C.cuerpo(p, q)
            miembro = nucleo_estado.ficha(p, q)
            if miembro:
                miembro["social"] = pid
            m.refrescar(False)

    def filas():
        if not disponible():
            return [Opcion(tr("Esa persona no está disponible."))]
        ayuda = tr("Podéis conoceros, intercambiar números y seguir la relación en Vida social. Ambos podéis decir que no.")
        if visita:
            ops = tiempo_juntos.con_persona(p, lambda: m, q, visita=disponible)
        else:
            ops = tiempo_juntos._opciones(p, lambda: m, q.nombre, disponible, mejorar, invitar,
                                          lambda: nucleo_estado.interlocutor(p, q),
                                          permiso=lambda: cupo_vecinos.puede_socializar(p, q, social=f.get("contacto_id")))
        if (p.vida_sentimental() and familia_cuidados.romance_permitido(p, q)
                and f["edad"] >= 18 and C.adulto(p, c) and not f.get("calabazas")
                and trato_privado.contacto_disponible(p, q, f)):
            if p.me_atrae(f.get("genero")):
                ops.append(Opcion(tr("Coquetear") if p.modo_adulto() else tr("Mostrar interés en una cita"), interes, ayuda=ayuda))
            ops.extend(bodas_nucleo.tras_coqueteo(p, q, lambda: m, validar))
            if f.get("contacto_id"):
                ops.append(Opcion(tr("Abrir su ficha de Vida social"), contacto, ayuda=ayuda))
            elif p._interes_mutuo(f):
                ops.append(Opcion(tr("Organizar citas en Vida social") if nucleo_estado.interlocutor(p, q)
                                  else tr("Intercambiar números para una cita"), contacto, ayuda=ayuda))
            entorno = citas_entorno.sede(lugar)
            if (citas_entorno.permite(p, entorno) and noches.activo(p) and p._interes_mutuo(f)
                    and p.puede_proponer(q) and (f.get("privado_dia") != p.dia or nucleo_estado.recuerda_bucle(p, q))):
                ops.append(EN.invitacion(q, Opcion(tr("Proponer un encuentro privado"), lambda: _privado(p, q, validar, m, entorno),
                                  ayuda=citas_entorno.ayuda() if entorno else ayuda)))
        return ops or [Opcion(cupo_vecinos.aviso())]

    intro = policia_personal.hablar(p, q) if visita and q.tipo == "policia" else ""
    m = Menu(p.app, IH.describir(policia_personal.nombre(q, q.nombre), IH.genero(q)) + ", " + oficio, filas, intro=intro or None)
    p.app.abrir(m)


def opciones_lugar(p, l, origen, *, juzgado=False):
    if (not origen.escapable or not _puede(p) or l.mapa != p.mundo.id
            or l.tipo in ("salida", "tesoro", "casa_pareja", "escondite") or p.jus_preso()
            or l.tipo == "casa" and "granja" not in l.id and "finca" not in l.id):
        return []
    j, mundo, veh = p.j, p.mundo, p.j.veh

    def presente():
        return (p.j is j and p.mundo is mundo and p.j.veh is veh and origen in p.app.pila
                and _puede(p) and not p.jus_preso() and p.lugares.get(l.id) is l
                and (getattr(p, "_local", None) is l or math.dist(p.pos(), (l.x, l.y)) <= acceso_vehiculo.radio(p, l, 16)))

    def elegir(puesto, oficio, q):
        def actual():
            return (presente() and menu in p.app.pila
                    and any(k == puesto for k, _, _ in _puestos(p, l, juzgado)))
        if p.app.pila and p.app.pila[-1] is menu and actual():
            _hablar(p, q, oficio, actual, l)

    def visita(q):
        if not (necesidades_npc.humano(q) and q in p.personas and not q.hostil
                and not getattr(q, "_familia_id", None) and not getattr(q, "prision_id", None)
                and not getattr(q, "conocido", None) and not getattr(q, "veh", None)
                and q.estado not in ("huye", "ataca") and not posesion_estado.controlado(p, q)
                and not any(getattr(q, k, None) for k in ("rehen", "reducido", "dormido", "inconsciente", "ko", "t_gas"))
                and not equipo_especial.incapacitado(p, q) and not traje_sigilo_estado.activo(p, q)):
            return False
        ruta = p.sis.interiores_fisicos.visitas.rutas.get(q)
        return (necesidades_npc.dentro(p, q) is l or
                ruta and ruta["lugar"] is l and getattr(q, "_visita_local", "") == "dentro" and not ruta.get("persigue"))

    def charlar(q):
        def actual():
            return presente() and menu in p.app.pila and visita(q)
        if p.app.pila and p.app.pila[-1] is menu and actual():
            f = charla.ficha(q)
            C.cuerpo(p, q)
            _hablar(p, q, f["oficio"], actual, l, visita=True)

    def rotulo(q):
        nombre = policia_personal.nombre(q, q.nombre)
        return nombre + ", " + tr("Miembro del núcleo") if nucleo_estado.interlocutor(p, q) else nombre

    def lista():
        if not presente():
            return []
        ops = []
        for puesto, oficio, titular in _puestos(p, l, juzgado):
            q = _persona(p, l, puesto, oficio, titular)
            if q and _presente(p, q):
                ops.append(Opcion(oficio + ", " + rotulo(q), lambda k=puesto, o=oficio, q=q: elegir(k, o, q),
                                  ayuda=tr("Hablar con {nombre}").format(nombre=q.nombre)))
        for q in p.personas:
            if visita(q):
                texto = tr("Hablar con {nombre}").format(nombre=rotulo(q))
                ops.append(Opcion(texto, lambda q=q: charlar(q), ayuda=texto))
        return ops or [Opcion(tr("Esa persona no está disponible."))]

    def abrir():
        nonlocal menu
        if presente() and p.app.pila[-1] is origen:
            menu = Menu(p.app, tr("Personas de este lugar"), lista)
            p.app.abrir(menu)
        else:
            p.decir(tr("Esa persona no está disponible."), True)

    menu = None
    return [Opcion(tr("Personas de este lugar"), abrir,
                   ayuda=tr("Conoce al personal, comparte una comida o pasa tiempo con alguien. Puedes invitarle a tu núcleo al alcanzar 100 de confianza."))]
