"""Los techos de lo privado que se juega en línea (issue 154, apartado 3): lo más que puede dar cada fuente de dinero en
una hora del juego, sacado de los datos y de los números de cada mecánica, para que un servidor sepa hasta dónde creerse
lo que justifica cada jugador sin tener el juego.

Va en el mundo que se manda al servidor (enlinea._mundo_servidor, clave «techos»), que no entra en la huella: un servidor
anterior no lo mira, y uno de la 1.8.6 que no lo tiene usa sus cifras de serie (servidor/liquidacion.TECHOS_DE_SERIE).
También van las máquinas de las tragaperras (para repetir cada tirada con la semilla del servidor), los días de las fiestas
y las reglas del mundo que el servidor puede anunciar a todos a la vez.

Se llama con los datos ya cargados y los módulos configurados (mundo.cargar_datos).
"""
from . import ajustes, fiestas, ocio
from . import tragaperras as T
from .clima import dias_estacion

# Lo de serie cuando no se puede sacar de los datos: euros por hora del juego, como servidor/liquidacion.TECHOS_DE_SERIE.
SERIE = {"negocios": 3000, "clientela": 1000, "banda": 2000, "robo_casas": 3000, "trabajos_turbios": 2500, "bajos_fondos": 3000,
         "joyeria": 6000, "oficios": 800, "deportes": 1500, "vida": 800, "alquileres": 1000, "pesca": 2000, "historias": 5000,
         "tragaperras": 6000, "caballos": 4000, "fiestas": 600, "reglas": 600, "ciudad": 600}
DELITOS = {"robo_casas": 4.0, "trabajos_turbios": 4.0, "bajos_fondos": 5.0, "joyeria": 8.0}
REGLAS_CUANDO = ("hora", "amanece", "anochece", "dia_nuevo", "cambia_estacion", "llueve", "escampa")
REGLAS_SI = ("hora", "lluvia", "noche", "estacion")


def _n(v, serie=0):
    try:
        return float(v)
    except (TypeError, ValueError):
        return serie


def _aj(nombre, clave, serie):
    """Un número de los Ajustes de una mecánica, o lo de serie si no lo tiene."""
    aj = next((a for a in ajustes._TODOS if a.seccion == nombre), None)
    try:
        return _n(aj(clave), serie) if aj is not None else serie
    except (KeyError, TypeError, ValueError):
        return serie


def _fuentes(datos):
    out = dict(SERIE)
    lugares = [l for m in datos.get("mapas") or [] if isinstance(m, dict) for l in m.get("lugares") or [] if isinstance(l, dict)]
    ingresos = [_n(l.get("ingresos")) for l in lugares if l.get("tipo") == "negocio"]
    noches = [_n(((t.get("produccion") or {}) if isinstance(t.get("produccion"), dict) else {}).get("por_noche")) for t in datos.get("tipos_negocio_mas") or []]
    sucesos = [_n(s.get("ingreso")) for t in datos.get("tipos_negocio_mas") or [] for s in t.get("sucesos") or [] if isinstance(s, dict)]
    out["negocios"] = int(max([out["negocios"]] + [x * 2 for x in ingresos] + noches + sucesos))
    out["clientela"] = int(max(out["clientela"], _aj("clientela", "record_bono", 200), _aj("clientela", "pedido_bono", 350), _aj("clientela", "banda_paga", 800)))
    botin = max([_n(p.get("botin")) for p in datos.get("perfiles_casa") or [] if isinstance(p, dict)] + [3500])
    out["robo_casas"] = int(max(out["robo_casas"], botin * 2.5 * 1.5 * _aj("robo_casas", "perista_pct", 45) / 100.0))
    pagas = [_n(o.get("paga")) * max(1, _n(o.get("casos_jornada"), 4)) for o in datos.get("oficios_jugados") or [] if isinstance(o, dict)]
    turbias = [_n(o.get("paga")) * max(1, _n(o.get("casos_jornada"), 4)) for o in datos.get("oficios_jugados") or [] if isinstance(o, dict) and o.get("turbio")]
    f_cat = 1.0 + _aj("oficios_jugados_aj", "categoria_pct", 15) / 100.0 * (_aj("oficios_jugados_aj", "categorias", 4) - 1)
    out["oficios"] = int(max([out["oficios"]] + [x * f_cat for x in pagas]))
    out["trabajos_turbios"] = int(max([out["trabajos_turbios"]] + [x * f_cat for x in turbias]))
    out["deportes"] = int(max(out["deportes"], _aj("deportes", "liga_premio", 500) * 2))
    out["pesca"] = int(max(out["pesca"], _aj("pesca_mas", "turistas_paga", 250) * 4))
    recompensas = [_n((m.get("recompensa") or {}).get("dinero")) for m in datos.get("misiones") or []
                   if isinstance(m, dict) and str(m.get("id", "")) in set((datos.get("solo_sin_conexion") or {}).get("misiones") or ())]
    out["historias"] = int(max([out["historias"]] + recompensas))
    return out


def _tragaperras(datos):
    maquinas = {}
    tope = 0
    for m in T.maquinas():
        sims = [{k: s.get(k) for k in ("id", "peso", "paga", "dispersa", "bote") if s.get(k) is not None} for s in m.get("simbolos") or []]
        apuestas = [int(_n(x)) for x in m.get("apuestas") or [5]]
        lineas = [int(_n(x)) for x in m.get("lineas") or [1]]
        maquinas[str(m["id"])] = {"modo": m.get("modo", "clasica"), "dobles": int(_n(m.get("dobles"), 0)), "apuestas": apuestas, "lineas": lineas, "simbolos": sims}
        paga = max([int(_n(s.get("paga"))) for s in sims] + [0])
        tope = max(tope, max(apuestas) * paga * 3 * max(lineas), max(apuestas) * int(_n(m.get("dobles"), 2)) * 2 ** T.AJ.entero("doblar_max"))
    bote_max = max(T.AJ.entero("bote_inicial") * 25, 50000)
    return {"maquinas": maquinas, "giros_gratis": T.AJ.entero("giros_gratis"), "doblar_max": T.AJ.entero("doblar_max"), "bote_inicial": T.AJ.entero("bote_inicial"),
            "bote_pct": T.AJ.entero("bote_pct"), "bote_max": bote_max}, tope


def _fiestas(datos):
    """Los días del año en que empieza cada fiesta que no depende de una iglesia, como fiestas.fi_es_dia."""
    ests = ocio.AJ.lista("estaciones") or ["otoño"]
    n = max(1, dias_estacion() or ocio.AJ.entero("caza_dias_estacion"))
    dias = {}
    for f in fiestas.FIESTAS:
        if f.get("iglesia") or f.get("estacion") not in ests:
            continue
        objetivo = ests.index(f["estacion"]) * n + min(n, max(1, int(f["dia"]))) - 1
        dias.setdefault(str(objetivo), []).append(str(f["nombre"]))
    return {"ano": n * len(ests), "dias": dias, "estaciones": list(ests), "dias_estacion": n}


def anunciables(reglas):
    """Los identificadores de las reglas que puede anunciar el servidor a todos (las mismas que _reglas)."""
    out = set()
    for r in reglas or []:
        if not isinstance(r, dict) or r.get("cuando") not in REGLAS_CUANDO or not r.get("hacer"):
            continue
        if all(isinstance(c, dict) and c.get("que") in REGLAS_SI for c in r.get("si") or []) and all(
                isinstance(h, dict) and h.get("que") == "decir" for h in r.get("hacer") or []):
            out.add(str(r.get("id")))
    return out


def _reglas(datos, fi):
    """Las reglas del mundo que solo dependen de la hora, la lluvia, la noche o la estación, y solo dicen algo: el servidor
    las puede anunciar a todos a la vez."""
    out = []
    for r in datos.get("reglas") or []:
        if not isinstance(r, dict) or r.get("cuando") not in REGLAS_CUANDO:
            continue
        si = r.get("si") or []
        hacer = r.get("hacer") or []
        if any(not isinstance(c, dict) or c.get("que") not in REGLAS_SI for c in si) or not hacer or any(h.get("que") != "decir" for h in hacer if isinstance(h, dict)):
            continue
        cond = {c["que"]: c.get("valor") for c in si}
        x = {"id": str(r.get("id")), "texto": " ".join(str(h.get("texto", "")) for h in hacer if isinstance(h, dict)).strip()}
        if "hora" in cond:
            x["si"] = {"hora": int(_n(cond["hora"], 9))}
        else:
            x["si"] = {}
            x["a_las"] = 22 if cond.get("noche") else 9
        if "lluvia" in cond or r.get("cuando") in ("llueve", "escampa"):
            x["si"]["lluvia"] = bool(cond.get("lluvia", r.get("cuando") == "llueve"))
        if "noche" in cond:
            x["si"]["noche"] = bool(cond["noche"])
        if "estacion" in cond or r.get("cuando") == "cambia_estacion":
            est = cond.get("estacion")
            if est not in fi["estaciones"]:
                continue
            x["ano"], x["dia_ano"] = fi["ano"], fi["estaciones"].index(est) * fi["dias_estacion"]
        if x["texto"]:
            out.append(x)
    return out


def para_servidor(datos):
    """Los techos de lo privado, para el mundo que se manda al servidor."""
    out = {"v": 1, "fuentes": _fuentes(datos), "delitos": dict(DELITOS), "objetos": {}}
    try:
        out["tragaperras"], tope = _tragaperras(datos)
        out["fuentes"]["tragaperras"] = int(max(out["fuentes"]["tragaperras"], tope))
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    out["instancias"] = {"robo_casa": {"botin": out["fuentes"]["robo_casas"], "delito": DELITOS["robo_casas"]},
                         "turbio": {"botin": out["fuentes"]["trabajos_turbios"], "delito": DELITOS["trabajos_turbios"]},
                         "bajos_fondos": {"botin": out["fuentes"]["bajos_fondos"], "delito": DELITOS["bajos_fondos"]},
                         "historia": {"botin": out["fuentes"]["historias"], "delito": 4.0},
                         "joyeria": {"botin": out["fuentes"]["joyeria"], "delito": DELITOS["joyeria"]}}
    try:
        out["fiestas"] = _fiestas(datos)
        out["reglas"] = _reglas(datos, out["fiestas"])
    except (KeyError, TypeError, ValueError, AttributeError):
        pass
    return out
