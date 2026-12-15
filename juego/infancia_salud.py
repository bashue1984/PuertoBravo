"""Atención familiar mientras el menor depende del calendario guiado."""


def anotar(p, clase, nombre=""):
    d = p.j.infancia.datos
    if d.get("fase") != "infancia":
        return
    lista = d.setdefault("sucesos_familia", [])
    lista.append({"dia": p.dia, "clase": clase, "nombre": nombre})
    del lista[:-80]


def atender(p, estado, curar):
    """También durante un avance largo y al cargar una enfermedad ya grave."""
    d = getattr(getattr(p.j, "infancia", None), "datos", {})
    if d.get("fase") != "infancia":
        return 0
    brote = estado.get("brote") or {}
    inicio = brote.get("inicio")
    if inicio != d.get("ultimo_brote"):
        anotar(p, "brote" if brote else "fin_brote")
        d["ultimo_brote"] = inicio
    atendidos = 0
    for ident in (None, *d.get("familia_ids", ())):
        if ident is None:
            registro, cuerpo = {}, estado["jugador"]
        else:
            registro = estado["familia"].get(ident) or {}
            cuerpo = registro.get("cuerpo", {})
        if any(x.get("muerto") or x.get("desaparecido") for x in (registro, cuerpo)):
            continue
        if not cuerpo.get("enfermedad") and (cuerpo.get("agonia") or {}).get("causa") != "enfermedad":
            continue
        curar(p, cuerpo)
        if not cuerpo.get("enfermedad") and (cuerpo.get("agonia") or {}).get("causa") != "enfermedad":
            nombre = (registro.get("nombre", "") + " " + registro.get("apellido", "")).strip()
            anotar(p, "consulta" if registro else "menor", nombre)
            atendidos += 1
    return atendidos
