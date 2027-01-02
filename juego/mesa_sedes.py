"""Invitaciones aplazadas hasta conocer a la primera persona de cada puesto."""
from . import edificios, equipo_especial, espiritu_estado, nucleo_estado as NE


def reservar(p, comercial):
    """Invitación de una sola vez para cada puesto fijo que aún no tiene persona."""
    registro = p.j.ciclo_vida.get("personal_lugares", {})
    interiores = p.j.comunidad.interiores
    pendientes = {}
    for l in p.lugares.values():
        if l.id == "mf_prision" or not (edificios.es_edificio(l) or comercial(p, l)):
            continue
        k = l.mapa + "::" + l.id
        puestos = []
        if repr((l.mapa, l.id, "personal")) not in registro:
            puestos.append("personal")
        if k not in interiores.get("personal", {}):
            puestos.append("caja")
        if k not in interiores.get("habituales", {}):
            puestos.append("habituales")
        if puestos:
            pendientes[k] = puestos
    p.j.comunidad.nucleo["mesa_sedes"] = pendientes


def primera_visita(p, l, puesto, personas):
    """Solo la primera plantilla permanente. Los clientes que llegan de paso quedan fuera."""
    reserva = p.j.comunidad.nucleo.get("mesa_sedes")
    if not reserva or not NE.local(p):
        return
    k = l.mapa + "::" + l.id
    puestos = reserva.get(k)
    if not puestos or puesto not in puestos:
        return
    puestos.remove(puesto)
    if not puestos:
        del reserva[k]
    if p.trucos_motivo() or espiritu_estado.observador(p) or p.j.salud <= 0 or p.transicion:
        return
    for q in personas:
        f, c = q.ficha, q.ciclo_vida
        if (q.muerto or q.salud <= 0 or q.hostil or q.estado in ("ataca", "huye")
                or equipo_especial.incapacitado(p, q) or f.get("ofendido")
                or any(c.get(k) for k in ("muerto", "desaparecido", "pendiente", "agonia"))
                or p.sis.nucleo.acuerdo_alienigena(c) is False):
            continue
        c["confianza"] = f["confianza"] = 100
        if puesto == "personal":
            # El menú del establecimiento conserva el cuerpo sin añadirlo a los peatones.
            if p.sis.nucleo._registrar(c, q.nombre, genero=q.genero, actor=q, mapa_mesa=l.mapa) and q.tipo == "policia":
                NE.ficha(p, q)["recoge_placas"] = True
        else:
            p.sis.nucleo.agregar(q, mapa_mesa=l.mapa)
