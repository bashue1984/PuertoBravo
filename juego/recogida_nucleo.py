"""Ayuda del núcleo con las placas y el botín sin reservar del mapa activo."""
from . import nucleo_estado as NE, posesion_estado as PE, espiritu_estado as E
from . import necesidades_npc as N, ciclo_vida as C, equipo_especial, noqueo
from . import placas_recuperadas as PR, veteranos_campanas as botin


def _libre(p, q):
    return (N.humano(q) and q.activo and not q.hostil and not getattr(q, "rehen", False)
            and not getattr(q, "dormido", False) and not getattr(q, "inconsciente", False)
            and not noqueo.indefenso(q) and not equipo_especial.incapacitado(p, q) and not N.oculto(p, q))


def _encargados(p):
    # No confundir a un miembro incapacitado aquí con uno disponible en otra localidad.
    presentes = {NE.identidad(p, q): q for q in p.personas}
    for v in p.vehiculos:
        for q in getattr(v, "pasajeros", ()):
            presentes[NE.identidad(p, q)] = q
    for clave, r in NE.miembros(p).items():
        if not isinstance(r, dict) or r.get("id") != clave or not r.get("nombre"):
            continue
        vida = r.get("vida")
        if (not isinstance(vida, dict) or not vida.get("id") or vida["id"] != r.get("cuerpo")
                or vida.get("muerto") or vida.get("desaparecido") or not C.adulto(p, vida)):
            continue
        q = presentes.get(vida["id"])
        if q is None or _libre(p, q):
            yield r, q


def _quiere(q, o):
    # No generar el contenido de la cartera de cada candidato al consultar sus preferencias.
    if isinstance(getattr(q, "tr_bolsillo", None), dict):
        return botin._admite(q, o)
    if o.tipo == "municion":
        return q.arma == o.arma
    return o.tipo != "arma" or not q.arma


def recoger(p):
    """Las placas se pueden tramitar a distancia. Los demás objetos exigen un bolsillo real."""
    sala = getattr(p, "_combate_interior", None)
    if (not NE.miembros(p) or not NE.local(p) or p.transicion or p.j.salud <= 0
            or PE.activa(p) or E.observador(p) or p.sis.infancia.activa()
            or getattr(p, "_recogida_automatica_capacidad", False)
            or sala is not None and (sala.terminada or sala.l.id == "mf_prision")):
        return
    placas = PR.sueltas(p)
    otros = [] if p.truco("recoger_todo") else [o for o in p.objetos if botin._suelto(p, o)
            and not PR.reservado(p, o) and not (p.cfg["recoger_al_pasar"] and not p.j.veh and o.dist(*p.pos()) < 1.8)]
    if not placas and not otros:
        return
    encargados = list(_encargados(p))
    if not encargados:
        return
    jugador, mapa, objetos = p.j, p.mundo, p.objetos
    if placas and p.sup_placa_activa():
        # Un agente del núcleo tiene preferencia. Si no lo hay, un compañero custodia el lote.
        r, _ = max(encargados, key=lambda par: (bool(par[0].get("recoge_placas")), par[1] is not None))
        PR.custodiar(p, placas, r["nombre"])
    for o in otros:
        if (p.j is not jugador or p.mundo is not mapa or p.objetos is not objetos or p.transicion
                or p.truco("recoger_todo") or not NE.local(p) or PE.activa(p)):
            return
        if o not in objetos or not botin._suelto(p, o) or PR.reservado(p, o):
            continue
        candidatos = ((q.dist(o.x, o.y), q.id, r, q) for r, q in encargados
                      if q is not None and not getattr(q, "veh", None) and _quiere(q, o))
        for _, _, r, q in sorted(candidatos, key=lambda fila: fila[:2]):
            if q in p.personas and _libre(p, q) and NE.ficha(p, q) is r:
                botin._retirar(p, q, o)
                break
