"""Una invitación en persona. Solo el titular puede proponer regalar su negocio."""
import math
from random import random

from . import acceso_propietarios, ciclo_vida, contactos_vivos, encuentros, espiritu_estado, familia_cuidados
from . import higiene_citas, justicia_npc, noches, nucleo_estado, oferta_propietario, posesion_estado
from . import citas_entorno, recuperar_regalo, trato_privado
from .aviso_encuentro import Aviso
from .i18n import tr
from .menus import Menu, Opcion
from .partida_local import local


def _identidad(p, vendedor):
    tipo, r, clave, nombre = vendedor
    if tipo in ("regalo", "social"):
        return {"social_id": clave}
    if tipo == "residente":
        return {"vida_id": clave}
    if tipo == "conocido":
        if r.get("titular_negocio"):
            return r["titular_negocio"]
        agenda = [k for k in p.j.conocidos if k.get("nombre") == nombre]
        if len(agenda) == 1 and contactos_vivos.conocido(p, agenda[0]):
            return agenda[0]
    return {}


def _contacto(q):
    c = getattr(q, "conocido", None) or {}
    return (getattr(q, "_vida_social_id", None) or (getattr(q, "ficha", None) or {}).get("contacto_id")
            or (c["datos"].get("id") if c.get("tipo") == "social" else None))


def _adulto(f):
    edad = f.get("edad")
    return isinstance(edad, (int, float)) and math.isfinite(edad) and edad >= 18


def _interes(p, f, relacion=None):
    if not _adulto(f) or f.get("genero") not in ("h", "m", "x"):
        return False
    perfil = dict(f)
    if relacion is not None:
        # El catálogo de Vida social expresa el interés mediante la afinidad.
        if (relacion.get("afinidad", 0) < 10 or relacion.get("calabazas") or relacion.get("ofendido")
                or not relacion.get("interes", True) or not relacion.get("disponible", True)):
            return False
        perfil.setdefault("disponible", True)
        perfil.setdefault("interes", relacion["afinidad"] >= 10)
        perfil.setdefault("le_atraen", "hm")
    return (isinstance(perfil.get("le_atraen"), str) and perfil["le_atraen"]
            and perfil.get("disponible") and p._interes_mutuo(perfil))


def _presente(p, l, vendedor):
    tipo, r, _, _ = vendedor
    if (tipo == "jefe" or p.j.contrato.get("sucesion_lugar") == l.id or p.mision
            or p.j.veh or p.mundo.lugares.get(l.id) is not l or math.dist(p.pos(), (l.x, l.y)) > 16
            or p.nivel_deterioro() >= 3 or not ciclo_vida.adulto(p) or espiritu_estado.en_espiritu(p)
            or posesion_estado.activa(p) or not contactos_vivos.conocido(p, r)):
        return None
    titulo = _identidad(p, vendedor)
    if (not titulo or titulo.get("doble_id") or titulo.get("familia_id")
            or "edad" in titulo and not _adulto(titulo) or "edad" in r and not _adulto(r)):
        return None
    pid, vida = titulo.get("social_id"), titulo.get("vida_id")
    for k, f in p.j.ciclo_vida.get("sociales", {}).items():
        cuerpo = f.get("cuerpo", {}).get("id")
        if vida and cuerpo == vida or pid and k == "social:" + pid:
            if (pid and k != "social:" + pid or vida and vida != cuerpo
                    or not contactos_vivos.disponible(p, f) or not ciclo_vida.adulto(p, f)):
                return None
            pid, vida = k.removeprefix("social:"), cuerpo
    if vida and (vida == ciclo_vida.cuerpo(p)["id"] or any(
            f.get("cuerpo", {}).get("id") == vida for f in p.j.ciclo_vida.get("familia", {}).values())):
        return None
    # Un actor que sigue en el mapa prevalece sobre una cita anotada en la agenda.
    actores = [q for q in p.personas if (pid and _contacto(q) == pid
               or vida and (getattr(q, "ciclo_vida", None) or {}).get("id") == vida
               or titulo.get("apuro_id") and (getattr(q, "ficha", None) or {}).get("apuro_id") == titulo["apuro_id"]
               or (getattr(q, "conocido", None) or {}).get("datos") is titulo)]
    if len(actores) > 1:
        return None
    q = actores[0] if actores else None
    if q is None and p.j.estrellas and not nucleo_estado.contacto(p, pid):
        return None
    if q is not None:
        f = getattr(q, "ficha", None) or {}
        if (not acceso_propietarios.es_dueno_npc(p, l, q) or not trato_privado._libre(p, q)
                or trato_privado.buscados(p, q) or not justicia_npc._despierto(p, q)
                or justicia_npc.sometido(p, q) or q.tipo == "policia" or getattr(q, "mapa", p.mundo.id) != p.mundo.id
                or any(getattr(q, k, None) for k in ("prision_id", "empleo_temporal", "de_banda", "puesto"))
                or not familia_cuidados.romance_permitido(p, q) or not _interes(p, f)
                or not noches.presencia_actual(p, q=q) or not trato_privado.contacto_disponible(p, q, f)
                or pid and _contacto(q) and pid != _contacto(q)):
            return None
        pid = pid or _contacto(q)
    if pid:
        pers = p.persona_social(pid)
        rel = p.j.relaciones.get(pid)
        if (not pers or not rel or not _interes(p, pers, rel) or p.hielo_ex(rel)
                or rel.get("sep") or encuentros.dias_de_planton(p, rel)
                or any(pid in (f.get("pareja_pid"), p.sis.banda_romance.pid(f)) for f in p.j.banda_gente)
                or not contactos_vivos.conocido(p, {"social_id": pid})
                or p.sis.amistades.solo_amigos(pid) or p.sis.agresion_social.le_teme(pid)
                or p.fp_retenido("pareja", pid) is not None
                or q is None and not noches.presencia_actual(p, pers=pers)):
            return None
        return q, pid, rel
    if q is not None and trato_privado._perfil(q.ficha):
        return q, None, q.ficha
    return None


def _unico(p, l, q, pid):
    """Cuenta títulos, sin confundir una casa del mismo titular con otro negocio."""
    vida = (getattr(q, "ciclo_vida", None) or {}).get("id")
    if pid:
        f = p.j.ciclo_vida.get("sociales", {}).get("social:" + pid, {})
        vida = f.get("cuerpo", {}).get("id") or vida
        if any(k != l.id and x.get("tipo") == "sueno" and x.get("pid") == pid
               for k, x in p.j.cesiones.get("cedidos", {}).items()):
            return False
    for r in (p.j.trucos.get("vida") or {}).values():
        if not isinstance(r, dict) or not r.get("negocio") or r["negocio"] == l.id:
            continue
        t = r.get("titular_negocio", {})
        if (pid and t.get("social_id") == pid or vida and t.get("vida_id") == vida
                or q and t.get("apuro_id") and t["apuro_id"] == q.ficha.get("apuro_id")):
            return False
    for grupo in ("residentes", "sociales"):
        for r in p.j.ciclo_vida.get(grupo, {}).values():
            if vida and r.get("cuerpo", {}).get("id") == vida and any(
                    k != l.id and k in p.lugares and oferta_propietario.comercial(p, p.lugares[k])
                    for k in r.get("propiedades", ())):
                return False
    return True


def opciones(p, l, menu):
    if not local(p) or not p.vida_sentimental() or not noches.activo(p):
        return []
    vendedor = oferta_propietario.titular(p, l)
    if not vendedor or not vendedor[3] or not oferta_propietario.cotizar(p, l):
        return []
    presente = _presente(p, l, vendedor)
    if not presente:
        return []
    q, pid, relacion = presente
    nombre = vendedor[3]
    app, j, cuerpo, mundo, dia = p.app, p.j, ciclo_vida.cuerpo(p), p.mundo, p.dia
    ficha = getattr(q, "ficha", None)

    def vigente():
        if (not app.pila or app.pila[-1] is not menu or p.j is not j or p.mundo is not mundo or p.dia != dia
                or not local(p) or not noches.activo(p) or not p.vida_sentimental() or ciclo_vida.cuerpo(p) is not cuerpo
                or getattr(q, "ficha", None) is not ficha):
            return False
        actual = oferta_propietario.titular(p, l)
        if actual != vendedor or actual[1] is not vendedor[1] or not oferta_propietario.cotizar(p, l):
            return False
        ahora = _presente(p, l, actual)
        return ahora and ahora[0] is q and ahora[1] == pid and ahora[2] is relacion

    def contacto():
        if not vigente() or p.sin_consentimiento(nombre):
            return
        if pid:
            p.sis.gente_conocida.abrir_ficha(pid)
        elif p.intercambiar_numero(q):
            if hoy():
                p.relacion(ficha["contacto_id"]).setdefault("hoy", {})["cita_titular"] = dia
            menu.refrescar(False)

    def puede_regalar():
        return (_unico(p, l, q, pid) and (vendedor[0] != "regalo" or
                recuperar_regalo.activo(p) and not recuperar_regalo.espera(p, l)))

    def regalo(texto):
        def responder(si):
            if not app.pila or app.pila[-1] is not aviso:
                return
            app.cerrar(aviso)
            if not si or not vigente() or not puede_regalar():
                return
            if oferta_propietario.ceder(p, l, vendedor):
                app.cerrar(menu)
                p.son("mision_ok", cat="interfaz")
                p.decir(tr("¡{nombre} es tuyo!").format(nombre=l.nombre), True)

        pregunta = tr("{nombre} quiere regalarte {negocio} y seguir al frente con sueldo. ¿Aceptas?").format(
            nombre=nombre, negocio=l.nombre)
        aviso = Menu(app, texto + " " + pregunta, [Opcion(tr("No"), lambda: responder(False), ayuda=tr("Volver")),
                                                 Opcion(tr("Sí"), lambda: responder(True), ayuda=pregunta)])
        app.abrir(aviso)

    def puntos():
        return relacion["afinidad"] if pid else relacion["confianza"]

    def privado():
        return (citas_entorno.permite(p, citas_entorno.sede(l)) and (not q or p.puede_proponer(q))
                and (not pid or (puntos() >= 55 or j.pareja == pid)
                and not p.sis.esquiva.veto(pid, "noche")))

    def hoy():
        return any(datos and datos.get("hoy", {}).get(clave) == dia
                   for datos in (relacion, ficha) for clave in ("cita_titular", "cita", "noche"))

    def invitar(intimo):
        aviso = Aviso(p, nombre, pid, q)

        def valido():
            return vigente() and not hoy() and (not intimo or privado()) and not p.sin_consentimiento(nombre)

        def aceptar():
            if not valido():
                return False
            relacion.setdefault("hoy", {})["cita_titular"] = dia
            if ficha is not None:
                ficha.setdefault("hoy", {})["cita_titular"] = dia
            if pid:
                relacion["hoy"]["noche" if intimo else "cita"] = dia
                p.sumar_afinidad(pid, 5)
            else:
                p._trato(ficha, 5)
            if not aviso.sustituye_aviso_posterior():
                p.celos(pid, "aventura" if intimo else "cita", nombre=nombre)
            p.son("cita", cat="interfaz")
            if intimo:
                texto = citas_entorno.relato(p, citas_entorno.sede(l), nombre)
                texto = texto or tr("Ambos aceptáis pasar un rato en privado. Guardáis el recuerdo para vosotros.")
            else:
                texto = tr("{nombre} acepta la cita. Paseáis y charláis un rato.").format(nombre=nombre)
            menu.refrescar(False)
            probabilidad = recuperar_regalo.AJ("gratis_afinidad") * min(100, puntos()) / 100
            if vigente() and puede_regalar() and random() * 100 < probabilidad:
                regalo(texto)
            else:
                p.decir(texto, True)
            return True

        if not valido():
            return
        def preparar():
            if valido() and not (intimo and higiene_citas.ofrecer(p, q, nombre, valido, aceptar, pid=pid)):
                aceptar()

        if not intimo or not aviso.preguntar(preparar):
            preparar()

    ayuda = tr("Una cita al día, solo si ambos queréis. La cita no cambia la propiedad del negocio.")
    texto = tr("Vida social con {n}") if pid or nucleo_estado.interlocutor(p, q) else tr("Seguir en contacto con {n}")
    filas = [Opcion(texto.format(n=nombre), contacto,
                    ayuda=tr("Citas, gestos, noches y pedirle que sea tu pareja, como con cualquiera de tu Vida social."))]
    if not hoy():
        filas.append(Opcion(tr("Proponer una cita a {nombre}").format(nombre=nombre), lambda: invitar(False), ayuda=ayuda))
        if privado():
            filas.append(Opcion(tr("Proponer un encuentro privado"), lambda: invitar(True), ayuda=ayuda))
    return filas
