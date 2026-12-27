"""La policía de cada localidad (issues 177 y 179): un perfil en lugar de un sí o un no.

En los datos de un mapa, «policia» puede ser lo de siempre, true o false, o un perfil:

    "policia": {"activa": true, "densidad": 0.6, "nivel_max": 3, "retraso": 8, "controles": true, "helicoptero": false,
                "perros": true, "lanchas": false, "especiales": false, "jurisdiccion": "Guardia rural de Valdeolmos",
                "persecucion": "control"}

- activa: si hay policía. Sin ella no sale ninguna patrulla, la radio no cuenta una persecución que no existe y, si te
  buscan aquí, al poco la búsqueda se pierde porque te has ido de su jurisdicción (jurisdiccion.py).
- densidad: cuántas patrullas, por uno: 1 es lo de serie, 0,5 la mitad (siempre al menos una).
- nivel_max: el nivel de búsqueda más alto que alcanza aquí la policía, de 1 a 5.
- retraso: segundos de más que tarda en llegar la primera patrulla.
- vehiculo: con qué sale la patrulla: «serie» (lo de siempre: el vehículo del tipo de agente de los datos, el coche
  patrulla), «patrulla», «moto» o «cuatrimoto». En la moto y en el cuatrimoto van dos agentes; la unidad de asalto
  sale siempre en su furgón. Lo apaga la opción «Policía en moto y en cuatrimoto», y en un servidor sale el coche.
- controles, helicoptero, perros, lanchas y especiales: si esta policía tiene controles de carretera y pinchos, el
  helicóptero, perros policía, lanchas y unidades especiales.
- jurisdiccion: cómo se llama esta policía; sin nombre, «la policía de» y el nombre de la localidad.
- persecucion: qué pasa al cambiar de localidad con la policía detrás. "sigue": la de aquí toma el relevo con el mismo
  nivel (hasta su nivel_max); "control": además te espera un control en la entrada; "frontera": los pierdes al cruzar, y
  se dice. Sin valor, lo de siempre: la búsqueda se acaba al cambiar de localidad. Manda la de la localidad a la que
  llegas; si no dice nada, la de la que sales.

true y false son lo de siempre: true, todo con los números de serie; false, sin policía. El único predicado que dice si la
policía puede actuar en un mapa es actua_en(): lo usan las patrullas, los controles, el helicóptero y la radio.
"""
from .i18n import tr

PERSECUCIONES = ("sigue", "control", "frontera")
MEDIOS = ("controles", "helicoptero", "perros", "lanchas", "especiales")
# Con qué sale la patrulla a la calle. «serie» deja el vehículo que diga el tipo de agente de los datos, que es el coche
# patrulla de siempre; así, una localidad que no dice nada se juega igual que antes.
VEHICULOS = ("serie", "patrulla", "moto", "cuatrimoto")
# lo de serie: true. La clave «declarado» dice si el mapa trae un perfil y no un sí o un no.
SERIE = {"activa": True, "densidad": 1.0, "nivel_max": 5, "retraso": 0.0, "vehiculo": "serie", "controles": True, "helicoptero": True,
         "perros": True, "lanchas": True, "especiales": True, "jurisdiccion": "", "persecucion": "", "declarado": False}
# Los locales cuyo atraco pone un nivel de búsqueda de 3 o más: los que avisa el comprobador si su mapa no tiene policía.
NIVEL_AVISO = 3


def _numero(v, defecto, minimo, maximo):
    try:
        n = float(v)
    except (TypeError, ValueError):
        return defecto
    if n != n:                                   # NaN
        return defecto
    return max(minimo, min(maximo, n))


def perfil(valor):
    """El perfil de la policía de un mapa a partir de lo que trae su «policia»: true, false o un diccionario."""
    p = dict(SERIE)
    if isinstance(valor, dict):
        p["declarado"] = True
        p["activa"] = bool(valor.get("activa", True))
        p["densidad"] = _numero(valor.get("densidad"), 1.0, 0.1, 3.0)
        p["nivel_max"] = int(_numero(valor.get("nivel_max"), 5, 1, 5))
        p["retraso"] = _numero(valor.get("retraso"), 0.0, 0.0, 600.0)
        for k in MEDIOS:
            if k in valor:
                p[k] = bool(valor[k])
        v = str(valor.get("vehiculo") or "").strip().lower()
        p["vehiculo"] = v if v in VEHICULOS else "serie"
        p["jurisdiccion"] = str(valor.get("jurisdiccion") or "").strip()
        p["persecucion"] = valor.get("persecucion") if valor.get("persecucion") in PERSECUCIONES else ""
    else:
        p["activa"] = bool(True if valor is None else valor)
    return p


def en_la_calle(p):
    """El perfil con el que sale ahora la patrulla: el de la localidad, o en el coche de siempre si la opción lo dice o si se
    juega en un servidor, donde la moto y el cuatrimoto de la policía no existen."""
    pf = de(p.mundo)
    return pf if p.cfg["policia_moto"] and not getattr(p, "en_servidor", False) else dict(pf, vehiculo="serie")


def opciones(si_no, lista_p, D):
    return [
        si_no("policia_moto", tr("Policía en moto y en cuatrimoto"),
              tr("Con sí, que es lo de serie, en algunos pueblos la patrulla no va en coche: sale en una moto o en un cuatrimoto de la policía, con dos agentes y su "
                 "sirena. Corren más y se cuelan mejor, pero aguantan menos golpes. La unidad de asalto viene siempre en su furgón. Con no, la policía va en coche "
                 "patrulla en todas partes. En un servidor en línea, siempre en coche.")),
    ]


def de(m):
    """El perfil de un mapa ya construido (mundo.Mundo)."""
    pf = getattr(m, "perfil_policia", None)
    return pf if isinstance(pf, dict) else perfil(getattr(m, "policia", True))


def actua_en(m, medio=None):
    """El predicado de la policía: ¿puede salir aquí? Con medio, además, si esta policía lo tiene (controles, helicoptero,
    perros, lanchas o especiales). Lo usan igual lo que sale a por ti y la radio, para que nunca se cuente una persecución
    que no puede existir. En el mar no hay patrullas: allí solo salen las lanchas de una huida por mar."""
    pf = de(m)
    if not pf["activa"] or getattr(m, "tipo", "ciudad") == "mar" or getattr(m, "NX", 0) < 2 or getattr(m, "NY", 0) < 2:
        return False
    return not medio or bool(pf.get(medio, True))


def jurisdiccion(m):
    """Cómo se llama la policía de un mapa, para decirlo."""
    nombre = de(m)["jurisdiccion"]
    return nombre or tr("la policía de {localidad}").format(localidad=getattr(m, "nombre", ""))


def con_densidad(m, cuantas):
    """Las patrullas que tocan con la densidad de este mapa: con la de serie, las mismas; nunca menos de una si tocaba alguna."""
    d = de(m)["densidad"]
    if cuantas <= 0 or d == 1.0:
        return cuantas
    return max(1, int(round(cuantas * d)))


def tope_nivel(m):
    return de(m)["nivel_max"]


def para_servidor(m):
    """Lo de la policía que se manda a un servidor con el mapa: «policia», 1 o 0, como siempre, y solo si el mapa trae un
    perfil, también «policia_perfil» con el tope del nivel y la densidad. Sin perfil no cambia nada, ni la huella del mundo."""
    pf = de(m)
    out = {"policia": int(bool(pf["activa"]))}
    if pf["declarado"] and pf["activa"] and (pf["nivel_max"] < 5 or pf["densidad"] != 1.0):
        out["policia_perfil"] = {"nivel_max": pf["nivel_max"], "densidad": pf["densidad"]}
    return out


def aviso_mapa(nombre, pf, lugares, cajas):
    """Lo que avisa el comprobador de una localidad: sin policía y con un banco, o con locales cuyo atraco pone un nivel de
    búsqueda alto. Se puede jugar (allí nadie te persigue y la búsqueda se pierde enseguida), pero quien hace el mod suele no
    darse cuenta. pf: su perfil; lugares: [(tipo, nombre)]; cajas: {tipo de local: nivel de búsqueda de su atraco}.
    Devuelve la frase, o None si no hay nada que avisar."""
    if pf["activa"]:
        return None
    sitios = sorted({n for t, n in lugares if t == "banco" or int(cajas.get(t) or 0) >= NIVEL_AVISO})
    if not sitios:
        return None
    return tr('Localidad «{nombre}»: no tiene policía, pero tiene sitios cuyo atraco pone a la policía a buscarte: {sitios}. '
              'Allí nadie te persigue y la búsqueda se pierde enseguida, porque te has ido de su jurisdicción. Si no es lo que quieres, '
              'ponle policía o un perfil de policía pequeño, por ejemplo con un nivel de búsqueda más alto de 2.').format(nombre=nombre, sitios=", ".join(sitios))


def avisos(mapas, cajas):
    """Los avisos de aviso_mapa para los mapas ya construidos (al cargar los datos y los mods)."""
    out = []
    for m in mapas:
        if getattr(m, "tipo", "ciudad") == "mar":
            continue
        a = aviso_mapa(getattr(m, "nombre", "?"), de(m), [(l.tipo, l.nombre) for l in getattr(m, "lugares", {}).values()], cajas)
        if a:
            out.append(a)
    return out
