"""Las visitas del locutorio duran una hora de juego como máximo, incluso al guardar."""
import math

from . import ciclo_vida, contactos_vivos, cupo_vecinos, familia_origen, identidad_prision, justicia, nucleo_estado, tiempo_juntos
from .entidades import Persona
from .i18n import tr
from .menus import Menu, Opcion


def preparar(p, visitas):
    gente = []
    for tipo, nombre, ref in visitas:
        if tipo == "familia":
            familiares = familia_origen.registros(p)
            if familiares:
                f = next((f for f in familiares if contactos_vivos.disponible(p, f)
                          and not familia_origen.sin_parentesco(p, f)), None)
                if not f:
                    continue
                nombre = familia_origen.nombre(f)
                ref = dict(ref, nombre=nombre, familiar=f["id"], frases=[])
            elif familia_origen.sin_titulo_encarna(p):
                if ref.get("id") != "encarna":
                    continue
                nombre = "Encarna"
                ref = dict(ref, nombre=nombre, frases=[])
        elif not contactos_vivos.social(p, ref):
            continue
        gente.append((tipo, nombre, ref))
    return gente


def empezar(p, preso, visitas):
    hasta = min(p.reloj + 60, justicia.AJ.entero("visita_hasta") * 60)
    presentes = []
    for tipo, nombre, ref in visitas:
        fila = {"nombre": nombre}
        if tipo != "familia":
            fila["social"] = ref
        elif ref.get("familiar"):
            fila["familia"] = ref["familiar"]
        else:
            clave = "locutorio:" + ref["id"]
            ficha = p.jus().setdefault("familia_locutorio", {})
            if clave not in ficha:
                ficha[clave] = {"cuerpo": ciclo_vida.nuevo_cuerpo(p, 45, clave), "afecto": 0}
            fila["pariente"] = clave
        presentes.append(fila)
    preso["locutorio"] = {"dia": p.dia, "hasta": hasta, "presentes": presentes}
    return abrir(p)


def _registro(p, fila):
    if "familia" in fila:
        f = ciclo_vida.estado(p)["familia"].get(fila["familia"])
    elif "social" in fila:
        if not contactos_vivos.social(p, fila["social"]):
            return None
        f = ciclo_vida.social(p, fila["social"])
    else:
        f = p.jus().get("familia_locutorio", {}).get(fila.get("pariente"))
    return f if contactos_vivos.disponible(p, f) else None


def _turno(p):
    preso = identidad_prision.actividad(p)
    turno = preso.get("locutorio") if preso else None
    if turno and (turno["dia"] != p.dia or p.reloj >= turno["hasta"] or p.transicion or p.j.salud <= 0):
        preso.pop("locutorio", None)
        return None
    return turno


def situar(s):
    """Estos visitantes vienen por cita; no dependen del tráfico peatonal de la calle."""
    p = s.p
    turno = _turno(p)
    filas = turno["presentes"] if turno else []
    presentes = set()
    for q in list(s.visitantes):
        fila = getattr(q, "_locutorio", None)
        if not fila:
            continue
        if q.muerto or getattr(q, "desaparecido", False):
            fila["ausente"] = True
        if not any(f is fila for f in filas) or fila.get("ausente") or not _registro(p, fila):
            p.sis.interiores_fisicos.visitas._retirar(s, q)
        else:
            presentes.add(id(fila))
    if not filas:
        return
    punto = s.mundo.plano.por_id["visitas"]
    for i, fila in enumerate(filas):
        if id(fila) in presentes or fila.get("ausente"):
            continue
        f = _registro(p, fila)
        if not f:
            continue
        q = Persona("civil", s.l.x, s.l.y, fila["nombre"])
        q._locutorio, q.ciclo_vida = fila, ciclo_vida.cuerpo(p, f)
        q.mapa, q.estado = s.l.mapa, "quieto"
        q.ficha = {"nombre": q.nombre, "oficio": tr("Visitante"), "disponible": False}
        if "social" in fila:
            q._vida_social_id = fila["social"]
        if "familia" in fila:
            q._familia_id = fila["familia"]
        s.visitantes.append(q)
        s.posiciones[q] = s.mundo.punto_libre(punto["x"] + i, punto["y"])


def abrir(p, elegida=None):
    turno = _turno(p)
    if not turno:
        return False
    filas = [f for f in turno["presentes"] if not f.get("ausente") and _registro(p, f)]
    if not filas or elegida is not None and not any(f is elegida for f in filas):
        return False
    jugador = p.j
    s = getattr(p, "_combate_interior", None)
    if s and s._contexto is None:
        situar(s)

    def vigente():
        return (p.app.partida is p and p.j is jugador and _turno(p) is turno
                and getattr(p, "_combate_interior", None) is s and (not s or not s.terminada and s in p.app.pila))

    def fin():
        if menu in p.app.pila:
            p.app.cerrar(menu)
        if s and not s.terminada and s._contexto is None:
            situar(s)
        if p.app.partida is p and p.j is jugador:
            p.decir(tr("Ha terminado el horario de tu visita."), True)
            p.jus_revisar()

    def esperar():
        if p.app.pila[-1] is menu and vigente():
            p.pasar_horas((turno["hasta"] - p.reloj) / 60.)
            if _turno(p) is turno:
                identidad_prision.actividad(p).pop("locutorio", None)
            fin()

    def acciones(fila):
        def disponible():
            return vigente() and not fila.get("ausente") and bool(_registro(p, fila))

        def mejorar(comer):
            if "social" in fila:
                return tiempo_juntos._afinidad(p, fila["social"])
            return tiempo_juntos._subir(_registro(p, fila), "afecto")

        def invitar():
            if "social" in fila:
                return p.sis.nucleo.agregar_social(fila["social"])
            if "familia" in fila:
                return p.sis.nucleo.agregar_familiar(fila["familia"])
            f = _registro(p, fila)
            return f.get("afecto", 0) >= 100 and p.sis.nucleo._registrar(f["cuerpo"], fila["nombre"])

        def permiso():
            return cupo_vecinos.puede_socializar(p, social=fila.get("social"), familiar=fila.get("familia"),
                                                cuerpo=_registro(p, fila)["cuerpo"])

        return tiempo_juntos._opciones(p, lambda: menu, fila["nombre"], disponible, mejorar, invitar,
                                       lambda: nucleo_estado.miembro(p, _registro(p, fila)), permiso=permiso, hasta=turno["hasta"])

    def titulo():
        minutos = max(0, math.ceil(turno["hasta"] - p.reloj))
        return tr("Locutorio. Visita de {nombres}. Quedan {minutos} minutos.").format(
            nombres=", ".join(f["nombre"] for f in filas), minutos=minutos)

    def opciones():
        ops = [o for fila in filas if elegida is None or fila is elegida for o in acciones(fila)]
        ops.append(Opcion(tr("Esperar hasta el final de la visita"), esperar,
                          ayuda=tr("Escape te permite volver al locutorio antes de que se acabe la visita. El regalo se recibe una sola vez.")))
        return ops

    class Visita(Menu):
        def tecla(self, ev):
            if vigente():
                super().tecla(ev)
            if p.app.pila and p.app.pila[-1] is self and not vigente():
                fin()

    menu = Visita(p.app, titulo, opciones)
    p.app.abrir(menu)
    return True
