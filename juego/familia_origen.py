"""Identidades y contactos de la familia de origen, sin duplicar sus cuerpos."""
from . import acceso_vehiculo, contactos_vivos as CV
import math
import random

from . import gente
from .i18n import tr
from . import alivio_actividades as AA
from .infancia_actividades import DIAS_ANIO
from .menus import Opcion


def registros(p):
    datos = p.j.infancia.datos
    familia = (getattr(p.j, "ciclo_vida", None) or {}).get("familia", {})
    return [familia[k] for k in datos.get("familia_ids", []) if isinstance(familia.get(k), dict)]


def nombre(f):
    return " ".join(str(x) for x in (f.get("nombre", ""), f.get("apellido", "")) if x)


def vivo(f):
    c = f.get("cuerpo", {})
    return not (f.get("muerto") or f.get("desaparecido") or c.get("muerto") or c.get("desaparecido"))


def ficha(p, f):
    return next((x for x in p.datos.get("infancia_familia", [])
                 if x.get("id") == f.get("parentesco")), {})


def preparar(p):
    """Migra solo etiquetas antiguas; nunca crea, rejuvenece ni sustituye personas."""
    datos = p.j.infancia.datos
    if getattr(p.app, "enlace", None) or getattr(p, "red", None):
        return
    familia = (getattr(p.j, "ciclo_vida", None) or {}).get("familia", {})
    p.j.conocidos[:] = [k for k in p.j.conocidos if not k.get("familia_id")
                       or isinstance(familia.get(k["familia_id"]), dict)]
    if not datos.get("familia_iniciada"):
        return
    adulto = datos.get("fase") in ("transicion", "prision", "adulta")
    for f in registros(p):
        d = ficha(p, f)
        if not f.get("nombre_asignado"):
            etiquetas = [d.get("nombre")] + list(d.get("etiquetas_anteriores", []))
            if d.get("nombre_rol") and f.get("nombre") in etiquetas:
                rng = random.Random(str(p.j.semilla) + ":familia:" + f["id"])
                f["nombre"] = rng.choice(gente.nombres(f.get("genero", "h")))
                if d.get("rol") == "tutor":
                    f["apellido"] = rng.choice(gente.lista("apellidos"))
            f["nombre_asignado"] = True
        hogar = p.lugares.get(d.get("hogar_adulto"))
        if hogar is not None:
            f.setdefault("hogar_familiar", hogar.id)
            if adulto and not f.get("hogar_inicial_asignado"):
                # Las bajas y los traslados conservan su ubicación y sus pertenencias.
                if vivo(f) and f.get("lugar") == datos.get("hogar") and not f.get("cuidado") and not f.get("traslado"):
                    f.update(lugar=hogar.id, mapa=hogar.mapa)
                f["hogar_inicial_asignado"] = True
        if adulto and CV.disponible(p, f):
            k = next((k for k in p.j.conocidos if k.get("familia_id") == f["id"]), None)
            if k is None:
                k = {"familia_id": f["id"], "dia": p.dia, "ultimo": -1}
                p.j.conocidos.append(k)
            k.update(nombre=nombre(f), genero=f.get("genero", "h"), oficio=tr("Familia"),
                     edad=int(float(f["cuerpo"]["edad_dias"]) / DIAS_ANIO),
                     caracter="amable", mapa=f.get("mapa", p.mundo.id))

    herencias = getattr(getattr(p, "sis", None), "herencias_hogares", None)
    if herencias is not None:
        herencias.preparar()


def recortar(conocidos):
    """Los números familiares no consumen el cupo de conocidos de la calle."""
    otros = [id(k) for k in conocidos if not k.get("familia_id")][-30:]
    conocidos[:] = [k for k in conocidos if k.get("familia_id") or id(k) in otros]


def resolver(p, contacto):
    # La clave estable manda: ni el nombre ni el parentesco crean otra identidad.
    if getattr(p.app, "partida", None) is not p:
        return None
    familia = (getattr(p.j, "ciclo_vida", None) or {}).get("familia", {})
    f = familia.get(contacto.get("familia_id"))
    return f if isinstance(f, dict) and f.get("origen") == "infancia" else None


def estado(p, contacto):
    f = resolver(p, contacto)
    if f is None:
        return tr("Este contacto familiar ya no está disponible.")
    cuerpo = f["cuerpo"]
    if f.get("desaparecido") or cuerpo.get("desaparecido"):
        return tr("{nombre}: en paradero desconocido.").format(nombre=nombre(f))
    if not CV.disponible(p, f):
        return tr("{nombre}: ha fallecido.").format(nombre=nombre(f))
    l = p.lugares.get(f.get("lugar"))
    sitio = l.nombre if l else tr("ubicación desconocida")
    return tr("{nombre}: {edad} años; con vida; {lugar}.").format(
        nombre=nombre(f), edad=int(float(cuerpo["edad_dias"]) / DIAS_ANIO), lugar=sitio)


def llamar(p, contacto):
    f = resolver(p, contacto)
    if f is None or not CV.conocido(p, contacto):
        return estado(p, contacto)
    alivio = AA.preparar(p)
    contacto["ultimo"] = p.dia
    AA.terminar(p, alivio)
    return tr("Hablas por teléfono con {nombre}. {estado}").format(
        nombre=nombre(f), estado=estado(p, contacto))


def localizar(p, contacto):
    f = resolver(p, contacto)
    l = p.lugares.get(f.get("lugar")) if f and CV.conocido(p, contacto) and not f.get("traslado") else None
    if l is None:
        p.decir(estado(p, contacto), True)
        return False
    p.gps_a_lugar(l)
    return True


def proteger_opciones(p, opciones, menu):
    """Un menú cerrado, cubierto o de otra vida no conserva acciones activas."""
    jugador = p.j
    cuerpo = (getattr(jugador, "ciclo_vida", None) or {}).get("jugador")
    def proteger(accion):
        def ejecutar():
            actual = (getattr(p.j, "ciclo_vida", None) or {}).get("jugador")
            if (p.app.partida is not p or p.j is not jugador or actual is not cuerpo
                    or not isinstance(cuerpo, dict) or cuerpo.get("muerto") or not p.app.pila or p.app.pila[-1] is not menu()):
                return False
            return accion()
        return ejecutar
    for op in opciones:
        if op.accion:
            op.accion = proteger(op.accion)
    return opciones


def opciones_contacto(p, k, menu):
    if not CV.conocido(p, k):
        return []
    return proteger_opciones(p, [
        Opcion(lambda: estado(p, k), lambda: p.app.decir(p.llamar_conocido(k), True),
               ayuda=tr("Llama a este mismo familiar y consulta su edad y estado. Un familiar fallecido o desaparecido no contesta.")),
        Opcion(tr("Visitar a {nombre}: marcar su ubicación en el GPS").format(nombre=k["nombre"]),
               lambda: localizar(p, k),
               ayuda=tr("Marca el hogar o centro donde vive ahora. Debes viajar hasta allí; no crea otra persona ni cambia sus cuidados.")),
    ], menu)


def es_hogar(p, l):
    return any(d.get("hogar_adulto") == l.id for d in p.datos.get("infancia_familia", []))


def opciones_hogar(p, l, conversar):
    """La visita usa actores presentes, y revalida su identidad al pulsar Intro."""
    preparar(p)
    familiares = [f for f in registros(p) if f.get("hogar_familiar") == l.id and CV.disponible(p, f)]
    ops = []
    for f in familiares:
        contacto = {"familia_id": f["id"]}
        def residente(ident):
            actual = resolver(p, {"familia_id": ident})
            q = next((q for q, r in getattr(p, "_familia_actores", {}).items()
                      if r is actual and CV.disponible(p, r) and r.get("lugar") == l.id
                      and not r.get("traslado") and not q.muerto
                      and q.necesidades_lugar == l.id and q.necesidades_mapa == l.mapa), None)
            x, y = p.pos()
            radio = acceso_vehiculo.radio(p, l, 16) if p.j.veh and p.truco_en_vehiculo_al_sitio() else 7
            if p.app.partida is not p or p.lugares.get(l.id) is not l or p.mundo.id != l.mapa or math.hypot(x - l.x, y - l.y) > radio:
                return None
            return q
        def saludar(ident=f["id"]):
            q = residente(ident)
            if q is None:
                p.decir(estado(p, {"familia_id": ident}), True)
                return
            conversar(p, q, visita=lambda: residente(ident) is q)
        def regalos(ident=f["id"]):
            actual = resolver(p, {"familia_id": ident})
            q = next((q for q, r in getattr(p, "_familia_actores", {}).items()
                      if r is actual and CV.disponible(p, r) and p.sis.herencias_hogares.visita(q, l)), None)
            if q is not None:
                return p.sis.nucleo_regalos.menu(q, hogar=l)
            return False
        q = next((q for q, r in getattr(p, "_familia_actores", {}).items() if r is f), None)
        if q is not None and p.sis.herencias_hogares.visita(q, l):
            ops.append(Opcion(tr("Regalos y legados voluntarios con {nombre}").format(nombre=nombre(f)), regalos,
                ayuda=tr("Habla con este mismo familiar en su casa. Puede ofrecerte pertenencias o su parte de una vivienda; tú confirmas o rechazas. No fuerza una mudanza ni la entrega de otro cotitular.")))
        ops.append(Opcion(lambda k=contacto: estado(p, k), saludar,
                          ayuda=tr("Saluda al familiar que está realmente en casa. Conserva su cuerpo, sus pertenencias y sus relaciones familiares.")))
    if not ops:
        ops.append(Opcion(tr("No tienes familiares de origen registrados en esta vivienda."),
                          ayuda=tr("La visita no crea familiares ni cambia por sí sola la propiedad de la vivienda.")))
    ops.append(Opcion(l.desc, ayuda=tr("Descripción de esta vivienda familiar.")))
    return ops
