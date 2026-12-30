"""Observaciones del mapa o del capítulo. Filmar no captura fauna ni adelanta el reloj."""
from math import dist

from . import agua_libre, cuaderno_campo, ecologia_local as ECO, entorno_activo, extras, habitats
from . import cadena_trofica, redes_urbanas as R
from .i18n import tr


_AGUAS = {"rio": "rio", "costa": "mar", "lago": "lago", "estanque": "lago"}


def _lugares(p, e):
    if e.anio is not None:
        return e.habitats()
    if p.mundo.tipo in ("interior", "recinto"):
        return []
    if p.mundo.tipo == "mar":
        return ["costa"]
    # La visita habitual a un paraje exige bajar del vehículo. La cámara no.
    pos = p.pos()
    radio = R.regla(p, "radio", 8)
    cerca = [k for k in e.habitats() if dist(pos, R.punto(p, k)) <= radio]
    if any(dist(pos, R.punto(p, k)) <= radio for k in ("orilla", "presa")):
        cerca.append("rio")
    for l in p.mundo.lugares.values():
        if l.tipo in ("pesca", "embarcadero", "muelle") and dist(pos, (l.x, l.y)) <= radio:
            agua = extras.agua_de(l, p.mundo)
            cerca.append("costa" if agua == "mar" else agua)
    return list(dict.fromkeys(cerca))


def _tiempo(e, r, alertas):
    p = e.p
    partes = []
    if e.anio is None:
        tiempo = p.cl_tiempo()
        if tiempo:
            partes.append(tr(tiempo["nombre"]) + ".")
        else:
            partes.append(tr("Llueve.") if p.lluvia else tr("Cielo despejado."))
        if p.cl_activo():
            partes.append(tr("Previsión para mañana, {tiempo}.").format(tiempo=tr(p.cl_nombre(p.cl_prevision()))))
    partes.append(tr("Hielo en el fiordo, {h} %. Agua en el lago, {n} %.").format(
        h=r.get("hielo", 50), n=r.get("nivel", 50)))
    partes.extend(alertas)
    return " ".join(partes)


def _agua(p, e, k, profundidad, n):
    if profundidad:
        inicio = tr("Inmersión a {n} metros.").format(n=round(profundidad, 1))
    else:
        inicio = tr("Cámara sumergida desde la superficie.")
    if e.anio is None:
        z = p.limpieza_zona(p.mundo.id, _AGUAS[k], *p.pos())
        inicio += " " + tr("Índice de limpieza del agua, {n} %.").format(n=round(p.limpieza_valor(z)))
    return inicio + " " + tr("Especies animales presentes en este hábitat, {n}.").format(n=n)


def temas(p, anio=None):
    """Los identificadores de las tomas sobreviven al cambio de idioma y de población."""
    if not cuaderno_campo.disponible(p) or p.es_anfitrion():
        return []
    fichas = {f["id"]: f for f in p.datos.get("estudio_natural", ())
              if isinstance(f, dict) and isinstance(f.get("id"), str)
              and isinstance(f.get("detalle"), str) and f["detalle"].strip()}
    e = ECO.Paraje(p, anio)
    lista = []

    def agregar(clave, tipo, sonido, lectura, especie=None):
        f = fichas.get(clave)
        nombre = especie or (f and f.get("nombre"))
        if f and isinstance(nombre, str) and nombre.strip():
            lista.append(dict(id=clave, nombre=tr(nombre), detalle=lectura + " " + tr(f["detalle"]),
                              sonido=sonido, tipo=tipo))

    r = e.d.get("riesgos", {}) if entorno_activo.fenomenos(p) else {}
    dia = p.dia if anio is None else r.get("ultimo", 0)
    ahora = r.get("actual") if r.get("hasta", 0) > dia else None
    siguiente = r.get("seguimiento") if ahora else r.get("previsto")
    nombres = {f["id"]: tr(f["nombre"]) for f in p.datos.get("fenomenos_locales", ())
               if isinstance(f, dict) and f.get("id") and f.get("nombre")}
    alertas = []
    if ahora in nombres:
        alertas.append(tr("Alerta activa, {fenomeno}.").format(fenomeno=nombres[ahora]))
    if siguiente in nombres:
        alertas.append(tr("Riesgo posterior, {fenomeno}.").format(fenomeno=nombres[siguiente]))
    agua = r.get("nivel", 50)
    bosque = e.d["bosque"]
    lluvia = anio is None and p.lluvia
    arrastre = min(100, 100 - bosque + max(0, agua - 50) + (10 if lluvia else 0))
    erosion = tr("Cubierta forestal, {b} %. Riesgo estimado de arrastre, {n} %.").format(b=bosque, n=arrastre)
    agregar("erosion", "terreno", "pico_roca", erosion)
    polvo = tr("Suelo sin cubierta, {n} %.").format(n=100 - bosque)
    if anio is None and p.sis.ciudad_mas.si("contaminacion"):
        polvo += " " + tr("Contaminación del aire, {n} %.").format(n=round(p.j.ciudad_mas.aire))
    if ahora in nombres and ahora in ("forestal", "matorral", "erupcion", "supererupcion"):
        polvo += " " + tr("Ceniza en suspensión por {fenomeno}.").format(fenomeno=nombres[ahora])
    else:
        polvo += " " + tr("Sin lluvia de ceniza.")
    agregar("contaminacion", "terreno", "viento_playa", polvo)
    agregar("clima", "clima", "viento_playa", _tiempo(e, r, alertas))
    sismo = tr("Tensión entre placas, {s} %. Presión volcánica, {m} %.").format(
        s=r.get("placas", 0), m=r.get("magma", 0))
    if ahora in ("terremoto", "tsunami", "erupcion", "supererupcion"):
        sismo += " " + " ".join(alertas)
    agregar("sismo", "sismo", "crujido_entibado", sismo)

    profundidad = agua_libre.profundidad_jugador(p) if anio is None else 0
    for k in _lugares(p, e):
        fauna = [i for i, f in e.fichas.items() if f["habitat"] == k and "fauna_" + i in fichas and e.actual(i) > 0]
        if k in _AGUAS:
            agregar("agua_" + k, "agua", "bajo_agua", _agua(p, e, k, profundidad, len(fauna)))
        for ident in fauna:
            lectura = tr("{lugar}. Población local, {n}. Capacidad del hábitat, {c}.").format(
                lugar=tr(ECO.SITIOS[k]), n=e.actual(ident), c=e.cabida(e.fichas[ident]))
            if habitats.protegida(e, k):
                lectura += " " + tr("Hábitat protegido.")
            sonido = "bajo_agua" if profundidad else ECO.SONIDOS[k]
            agregar("fauna_" + ident, "fauna", sonido, lectura, e.fichas[ident]["nombre"])
    if not profundidad:
        lista.extend(cadena_trofica.temas(p, anio))
    return lista
