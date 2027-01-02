"""Consultar el titular de una puerta lejana sin abrir, comprar ni crear expedientes."""
import math

from . import acceso_vehiculo, contactos_vivos as CV, edificios, familia_origen as FO
from . import locales, mudanza, negocio_legalidad, nombres_titular, oferta_propietario as OP
from . import plantas_comerciales as PL, propietarios_contratados
from . import titulos_comerciales as TC
from .i18n import tr


def _inscritos(p, l):
    """La residencia por sí sola no da la propiedad. Se admiten varios titulares."""
    ciclo = p.j.ciclo_vida or {}
    for grupo in ("familia", "sociales", "residentes"):
        for r in ciclo.get(grupo, {}).values():
            if isinstance(r, dict) and l.id in (r.get("propiedades") or ()):
                cuerpo = r.get("cuerpo") or {}
                if not any(r.get(k) or cuerpo.get(k) for k in ("muerto", "desaparecido", "pendiente")):
                    nombre = FO.nombre(r)
                    if nombre:
                        yield nombre


def _titular(p, l):
    """None significa desconocido y la cadena vacía, expresamente sin dueño."""
    j = p.j
    if l.tipo == "base_rival":
        if l.get("solar_de"):
            return ""
        return tr("la guarnición militar") if l.get("ejercito") else l.get("banda") or None
    if l.tipo == "sede_banda":
        sede = p.sis.sedes.sede_de_lugar(l) if l.get("sede") is not None else None
        if not sede:
            return None
        if sede.get("nucleo_leal"):
            return tr("tu núcleo leal")
        return j.banda_nombre or tr("tu banda")

    if p.en_servidor and l.id in p.sv["props"]:
        return p.sv["props"][l.id].get("nombre") or None

    # Las consultas de compra y de herencia pueden inicializar la partida o transmitir un título.
    # Basta leer sus registros. El cobro de tributo no convierte al jugador en dueño.
    local = (j.locales or {}).get(l.id, {})
    if (l.id in j.propiedades or local.get("modo") == "propio"
            or l.id in (j.imperio or {}).get("locales", ())):
        nombre = tr("tú ({nombre})").format(nombre=f"{j.nombre} {j.apellido}".strip())
        socios = PL._datos(p, l.id).get("socios", {}).values()
        return ", ".join([nombre] + [PL._nombre(p, socio) for socio in socios if socio.get("nombre")])

    otro = p.vp_dueno_casa(l)
    if otro:
        return otro
    if not p.en_servidor and edificios.es_vivienda(l):
        hijo = (j.casa_hijos.casas or {}).get(l.id) or p.sis.casa_hijos.dueno_otro(l)
        if hijo:
            return hijo.get("nombre") or None
    cesion = (j.cesiones or {}).get("cedidos", {}).get(l.id, {})
    if cesion.get("tipo") == "sueno":
        return cesion.get("a") or None
    for nombre, r in ((j.trucos or {}).get("vida") or {}).items():
        if isinstance(r, dict) and r.get("negocio") == l.id:
            return nombre or None
    inscritos = list(_inscritos(p, l))
    if inscritos:
        return ", ".join(inscritos)
    if l.tipo == mudanza.TIPO and l.get("de_pareja"):
        pid = l.get("de_pareja")
        ficha = p.persona_social(pid)
        if ficha and mudanza.vivienda_de(ficha)["propia"] and CV.social(p, pid):
            return FO.nombre(ficha) or None
        return None

    _, jefe = propietarios_contratados.origen(p, l)
    if jefe and not any(jefe.get(k) for k in ("resuelto", "empleo_temporal", "planta_independiente")):
        return jefe.get("nombre") or None
    if locales.sin_dueno(p, l):
        return ""
    if l.id in TC.FIJOS:
        titular = OP._titular_de_historia(p, l)
        return titular[3] if titular else None
    if l.id in TC.SOCIALES:
        pid = TC.SOCIALES[l.id]
        ficha = p.persona_social(pid)
        if ficha and ficha.get("lugar") == l.id and CV.conocido(p, ficha) and CV.social(p, pid):
            return FO.nombre(ficha) or None
        return None
    if local.get("dueno"):
        return local["dueno"]
    if OP.comercial(p, l) and l.tipo not in ("negocio", *negocio_legalidad.TIPOS):
        return nombres_titular.nombre(p, l)
    return None


def anunciar(p, l):
    """El control proporciona la selección actual. De cerca se conserva la acción habitual."""
    if l is None or p.lugares.get(getattr(l, "id", None)) is not l:
        return False
    mapa = p.mapas.get(l.mapa)
    if mapa is None or mapa.lugares.get(l.id) is not l or not edificios.es_edificio(l):
        return False
    if mapa is p.mundo:
        radio = 26 if mapa.tipo == "mar" else 16 if p.j.veh else 7
        if math.dist(p.pos(), (l.x, l.y)) <= acceso_vehiculo.radio(p, l, radio):
            return False
    # Una sucursal de otra época o un mostrador tiene el título de la sede.
    real = negocio_legalidad.origen(p, l)
    if real is None or real.mapa not in p.mapas or p.mapas[real.mapa].lugares.get(real.id) is not real:
        return False
    titular = _titular(p, real)
    if titular is None:
        texto = tr("{lugar}. No consta quién es el titular.").format(lugar=l.nombre)
    elif titular:
        texto = tr("{lugar}. Titular: {nombre}.").format(lugar=l.nombre, nombre=titular)
    else:
        texto = tr("{lugar}. No tiene dueño.").format(lugar=l.nombre)
    p.decir(texto, True)
    return True
