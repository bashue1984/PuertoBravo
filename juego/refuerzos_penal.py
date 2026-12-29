"""Cerco exterior de Monteferro. La guardia interior sigue a cargo del módulo."""
from . import combate, espiritu_estado, gente, identidad_prision, justicia
from . import nucleo_estado, policia_mapa, posesion_estado, traje_sigilo_estado
from .entidades import Vehiculo
from .i18n import tr


def permitido(p):
    """Consulta sin activar la escena ni asignar una búsqueda en un mapa sin policía."""
    if (not nucleo_estado.local(p) or p.transicion or p.j.salud <= 0 or p.cfg["sin_policia"]
            or p.truco_sin_busqueda() or traje_sigilo_estado.activo(p) or espiritu_estado.en_espiritu(p)
            or posesion_estado.activa(p) or getattr(p, "_riesgo_sin_testigo", False)):
        return False
    s = getattr(p, "_combate_interior", None)
    penal = p.lugares.get(justicia.PRISION)
    if penal is None or (s is not None and (s.l is not penal or s.terminada)):
        return False
    mundo = s._contexto[0]["mundo"] if s is not None and s._contexto is not None else p.mundo
    return (mundo.id == penal.mapa and policia_mapa.actua_en(mundo)
            and identidad_prision.actividad(p) is not None)


def _militares(p, ident, penal):
    """Un transporte con fusileros. La IA de patrulla los baja y también permite rendirse."""
    if not p.cfg["unidades_especiales"] or not policia_mapa.actua_en(p.mundo, "especiales"):
        return False
    if any(v.ia == "policia" and not v.muerto and getattr(v, "refuerzo_penal", None) for v in p.vehiculos):
        return True
    for _ in range(4):
        pos = p._punto_llegada(penal.x, penal.y)
        if pos:
            break
    else:
        return False
    modelo = p.modelos.get("fs_blindado") or p.modelos.get("furgon_asalto") or p.modelos["patrulla"]
    v = Vehiculo(modelo, *pos, "policia")
    v.nombre = tr("Transporte militar de Monteferro")
    v.refuerzo_penal = ident
    v.especial = v.ocupado = v.hostil = True
    v.vel = min(12., modelo["vel_max"])
    # Sin clase aleatoria, todos desembarcan con el mismo equipo de la unidad.
    v.agentes = gente.agentes_nivel(5)
    v.agentes.update(nombre=tr("Soldado de Monteferro"), clase="", casco=True, ocupantes=4, vehiculo=modelo["id"])
    if "fs_fusil" in p.armas_d:
        v.agentes["arma"] = "fs_fusil"
    p.vehiculos.append(v)
    return True


def _cerco(p, ident, nombre):
    penal = p.lugares[justicia.PRISION]
    nivel = policia_mapa.tope_nivel(p.mundo)
    p.poner_busqueda(nivel)
    p.t_evasion = 0.
    p.actualizar_policia(0.)  # Publica el nivel y usa los avisos normales, sin avanzar el reloj.
    if p.j.estrellas < nivel:
        return tr("No se pudo activar el cerco de Monteferro.")
    # Completa el cupo normal de la localidad sin duplicar las patrullas que ya están allí.
    cupo = combate.PATRULLAS[nivel] - int(p.cfg["dificultad"] == "facil" and nivel >= 3)
    tope = policia_mapa.con_densidad(p.mundo, cupo)
    presentes = sum(v.ia == "policia" and not v.muerto and not getattr(v, "refuerzo_penal", None)
                    for v in p.vehiculos)
    # En Monteferro la cárcel queda en una esquina. Un sorteo puede caer fuera del mapa.
    for _ in range(tope - presentes):
        antes = len(p.vehiculos)
        for intento in range(4):
            p._llegar_patrulla(penal.x, penal.y, operativo=True)
            if len(p.vehiculos) > antes:
                break
        else:
            break
    if _militares(p, ident, penal):
        return tr("{nombre} da la alarma. La policía y una unidad militar cercan la prisión de Monteferro.").format(nombre=nombre)
    return tr("{nombre} da la alarma. La policía de Monteferro moviliza todas las patrullas disponibles.").format(nombre=nombre)


def movilizar(p, ident):
    """Aviso confirmado de un guardia. El interior no es un mapa de tráfico."""
    if not permitido(p):
        return tr("No se activan refuerzos en el exterior de la prisión.")
    ident = str(ident).removeprefix("prision:")
    guardia = next((f for f in p.datos.get("prision_prologo", ()) if f.get("id") == ident
                    and f.get("guardia") in ("m", "h") and f.get("nombre") and not f.get("accion")), None)
    s = getattr(p, "_combate_interior", None)
    presente = s is None or any(getattr(q, "prision_guardia", False) and q.prision_id == ident
                                 and not q.muerto and q.salud > 0 for q in s.gente)
    if (not guardia or not presente or not identidad_prision.disponible(p, ident)
            or identidad_prision.del_nucleo(p, ident)):
        return tr("Ese guardia no puede dar la alarma.")
    if s is not None and s._contexto is not None:
        return s.guardado(lambda: _cerco(p, ident, guardia["nombre"]))
    return _cerco(p, ident, guardia["nombre"])
