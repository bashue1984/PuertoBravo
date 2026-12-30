"""Incursiones de fauna y respuesta vecinal. Los ejemplares proceden del censo de cada hábitat."""
from . import entorno_activo, estado_redes as ER, equipo_especial, necesidades_npc, delitos_peatones
from . import traje_sigilo_estado, pacifismo, estado_infancia
from . import conservacion_urbana
from .formato import euros
from .i18n import tr


# La primera entrada rota entre incidentes. Las especies que no viven en esta época no participan.
ESPECIES = ("tigre", "leon", "mono", "elefante", "jaguar", "tapir", "cocodrilo", "mamut",
            "oso_blanco", "oso_cavernario", "buey_almizclero", "rinoceronte_lanudo", "ibice", "cisne")
CARNIVOROS = ("tigre", "leon", "jaguar", "cocodrilo", "oso_blanco", "oso_cavernario")


def _valor(e, clave, defecto):
    valor = e.reglas.get("fauna_" + clave)
    return valor if type(valor) is int and valor > 0 else defecto


def _activo(e):
    return (entorno_activo.fauna(e.p) and e.fecha >= -300000
            and (e.anio is not None or e.mundo.tipo not in ("mar", "recinto")))


def _nombre(e, k):
    return tr(e.fichas[k]["nombre"]) if k in e.fichas else tr("Fauna desplazada")


def _companeros(e):
    return e.d.get("fauna", {}).get("guardianes", {})


def proteger(e, amenaza):
    """Pueden alertar de un peligro natural o apartar otra fiera sin hacerle daño."""
    return bool(amenaza and _activo(e) and any(k in e.fichas and n > 0 for k, n in _companeros(e).items()))


def _incidente(e):
    return e.d.get("fauna", {}).get("actual")


def _noticia(e, texto):
    if e.anio is None:
        e.p.po_noticia(texto)
    return texto


def _personas(e, centro):
    p = e.p
    if e.anio is not None or p.mundo is not e.mundo:
        return []
    radio = _valor(e, "radio", 20)
    presente = []
    for q in p.personas:
        if (q.dist(*centro) > radio or not necesidades_npc.humano(q) or not q.activo or q.tag
                or getattr(q, "mapa", p.mundo.id) != p.mundo.id
                or any(getattr(q, k, None) for k in ("veh", "mision", "inmortal", "invencible", "ko", "rehen", "deportivo",
                                                      "reducido", "inconsciente", "prision_id", "_visita_local",
                                                      "_familia_id", "_vida_social_id", "de_banda", "puesto"))
                or necesidades_npc.oculto(p, q) or equipo_especial.incapacitado(p, q)
                or traje_sigilo_estado.activo(p, q) or delitos_peatones.protegido(p, q) or p._va_contigo(q)):
            continue
        presente.append(q)
    return sorted(presente, key=lambda q: q.dist(*centro))


def _respuesta(e, x):
    if x["fase"] == 0:
        return (tr("Acuden los cuidadores de la aldea.") if e.fecha < 1800
                else tr("Rescate animal y conservación están en camino."))
    if x["fase"] == 1:
        return (tr("La guardia protege a los vecinos.") if e.fecha < 1800
                else tr("La policía acordona la plaza y protege a los vecinos."))
    return (tr("Los centinelas escoltan a las familias.") if e.fecha < 1800
            else tr("Los militares evacúan la plaza. Los rescatistas preparan el traslado."))


def aviso(e):
    if not _activo(e):
        return ""
    x = _incidente(e)
    if x:
        return tr("Pánico en los poblados. {animal}. {aviso}").format(
            animal=_nombre(e, x["especie"]), aviso=_respuesta(e, x))
    if proteger(e, "poblado"):
        return tr("Animales guardianes. {lista}.").format(
            lista=", ".join(f"{_nombre(e, k)}, {n}" for k, n in _companeros(e).items() if n and k in e.fichas))
    return ""


def desplazamiento(e, causa):
    """Una misma alarma nunca descuenta dos ejemplares y una población agotada no puede desplazarse."""
    if not _activo(e) or _incidente(e) or (causa == "tala" and e.d["bosque"] > 80):
        return ""
    estado = e.d.setdefault("fauna", {})
    if estado.get("alarma") == e.p.dia:
        return ""
    if proteger(e, causa) and estado.get("desvio") != e.p.dia:
        estado["desvio"] = e.p.dia
        return _noticia(e, tr("Los animales guardianes desvían la estampida y protegen las casas."))
    reservas = e.d.get("reservas", {})
    orden = estado.get("cursor", 0) % len(ESPECIES)
    for k in ESPECIES[orden:] + ESPECIES[:orden]:
        if k not in e.fichas or not e.actual(k):
            continue
        habitat = e.fichas[k]["habitat"]
        if reservas.get(habitat) or (causa == "tala" and habitat != "selva"):
            continue
        e.d["poblaciones"][k] = e.actual(k) - 1
        estado.update(alarma=e.p.dia, cursor=ESPECIES.index(k) + 1, tiempo=0.,
                      actual={"especie": k, "causa": causa, "fase": 0, "dia": e.p.dia})
        if e.anio is None:
            centro = ER.punto(e.p, "poblado")
            for q in _personas(e, centro):
                if q.tipo == "civil" and not q.hostil:
                    e.p.asustar(q, 5., grito=0., callar=True)
            e.p.son("panico", xy=centro, ref=10, maxd=120, vol=.55)
        return _noticia(e, aviso(e))
    return ""


def _terminar(e, x, cuidador=None):
    """Un animal pasa al grupo protector o vuelve al hábitat. Si no cabe, se entrega a otro refugio."""
    f = e.d["fauna"]
    k = x["especie"]
    del f["actual"]
    if cuidador:
        guardianes = f.setdefault("guardianes", {})
        guardianes[k] = guardianes.get(k, 0) + 1
        texto = tr("{nombre} aporta comida. El animal se calma y protege a la comunidad. Los agentes se retiran.").format(nombre=cuidador)
    elif k in e.fichas and e.actual(k) < e.cabida(e.fichas[k]):
        e.d["poblaciones"][k] = e.actual(k) + 1
        e.d.setdefault("refugio", {})[k] = e.p.dia
        texto = tr("Los conservacionistas devuelven al animal a su hábitat.")
    else:
        texto = tr("El equipo traslada al animal a otra reserva con espacio.")
    return _noticia(e, texto)


def _racion(e, x):
    if x["especie"] in CARNIVOROS:
        return next((k for k in ("pescado", "carne_caza") if e.bienes.get(k, 0) > 0), None)
    return None


def atender(e, x, alimento):
    """Nunca cambia una compra al contado por un lote ni al revés sin que se vuelva a elegir."""
    if not _activo(e) or not x or _incidente(e) is not x or not e.cerca_poblado():
        return ""
    if alimento == "rescate":
        e._apoyo(1)
        return _terminar(e, x)
    if alimento == "racion":
        coste = _valor(e, "alimento", 6)
        if not e.p.pagar(coste):
            return ""
    elif alimento and alimento == _racion(e, x):
        e.bienes[alimento] -= 1
    else:
        return ""
    e._apoyo(2)
    return _terminar(e, x, tr("Tu personaje"))


def opciones(e, opcion_local):
    if not _activo(e):
        return
    x = _incidente(e)
    if not x:
        texto = aviso(e)
        if texto:
            yield opcion_local(texto, lambda: aviso(e), tr("Avisan de catástrofes y detienen a los agresores del poblado."))
        return
    ayuda = tr("La comida convierte al animal en guardián. Se retiran los servicios de emergencia.")
    yield opcion_local(aviso(e), lambda: aviso(e), ayuda)
    k = _racion(e, x)
    if k:
        titulo = (tr("Alimentar con pescado del almacén") if k == "pescado"
                  else tr("Alimentar con carne de caza del almacén"))
        yield opcion_local(titulo, lambda: atender(e, x, k), ayuda)
    coste = euros(_valor(e, "alimento", 6))
    yield opcion_local(tr("Comprar una ración para el animal, {e}").format(e=coste),
                       lambda: atender(e, x, "racion"), ayuda)
    yield opcion_local(tr("Ayudar al equipo de rescate animal"), lambda: atender(e, x, "rescate"),
                       tr("Traslado sin coste. Si hay espacio vuelve a su hábitat."))


def _intervenir(e, personas, junto):
    x = _incidente(e)
    if not x:
        return ""
    p = e.p
    coste = _valor(e, "alimento", 6)
    for q in personas:
        if q.tipo == "civil" and not q.hostil and getattr(q, "dinero", 0) >= coste:
            q.dinero -= coste
            return _terminar(e, x, q.nombre)
    if e.d["confianza"] >= 10:
        return _terminar(e, x, tr("La cooperativa del poblado"))
    if e.anio is None and x["fase"] == 0:
        conservacion_urbana.estampida(p)
    if x["fase"] >= max(2, _valor(e, "turnos", 3)):
        return _terminar(e, x)
    riesgo = ""
    if not pacifismo.activo(p) and e.anio is None:
        if x["fase"] == 0 and personas:
            q = personas[0]
            antes = q.salud
            p.herir_por_otro(q, min(_valor(e, "dano", 12), max(0, q.salud - 1)), None)
            if q.salud < antes:
                riesgo = tr("El animal hiere a {persona}. ").format(persona=q.nombre)
        elif x["fase"] <= 1 and junto and not p.j.veh and not traje_sigilo_estado.activo(p):
            antes = p.j.salud
            p.danar_jugador(min(_valor(e, "dano", 12), max(0, antes - 5)), None)
            if not e.valido() or _incidente(e) is not x:
                return ""
            if p.j.salud < antes:
                riesgo = tr("El animal te ataca. ")
    x["fase"] += 1
    return _noticia(e, riesgo + _respuesta(e, x))


def dia(e):
    """Sin el jugador en la plaza, solo se expone el vecindario, nunca su personaje."""
    x = _incidente(e)
    if not _activo(e) or not x or e.p.dia <= x["dia"]:
        return
    x["dia"] = e.p.dia
    personas = _personas(e, ER.punto(e.p, "poblado")) if e.anio is None else []
    _intervenir(e, personas, False)


def tiempo(p, dt, clase_paraje):
    """El reloj solo corre en la calle. Sin alarma ni aliados no se generan puntos, censos ni partidas locales."""
    if not dt or dt < 0 or not entorno_activo.fauna(p) or p.mundo.tipo in ("mar", "recinto"):
        return
    zonas = ER.cuenta(p).get("zonas")
    if not zonas:
        return
    clave = str(ER.era(p)) + ":" + str(p.mundo.id).split("::interior::", 1)[0]
    d = zonas.get(clave, {}).get("ecologia", {}).get("fauna")
    if not d or not (d.get("actual") or d.get("guardianes")) or not p.app.pila or p.app.pila[-1] is not p:
        return
    d["tiempo"] = d.get("tiempo", 0.) + dt
    if d["tiempo"] < 12:
        return
    d["tiempo"] = 0.
    e = clase_paraje(p)
    if not _activo(e) or not e.cerca_poblado() or estado_infancia.en_curso(p) or p.rendido:
        return
    personas = _personas(e, p.pos())
    texto = ""
    if d.get("actual"):
        texto = _intervenir(e, personas, True)
    elif proteger(e, "ataque"):
        for q in personas:
            if q.hostil and q.tipo in ("banda", "enemigo") and not equipo_especial.inmune(p, q):
                equipo_especial.estado(q)["aturdido"] = 6.
                texto = tr("Un animal guardián intercepta a {nombre} y frena el ataque.").format(nombre=q.nombre)
                break
    if texto and e.valido():
        p.decir(texto, True)
