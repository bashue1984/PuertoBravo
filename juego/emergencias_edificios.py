"""Evacuación en tiempo de juego. Un derrumbe afecta al interior, no a la acera."""
import math

from . import conservacion_urbana as CU, estado_redes as ER, incendios_persistentes as F
from . import nucleo_estado as NE, posesion_estado as PE, riesgo_exterior, siniestros_urbanos, fuego_silvestre
from . import necesidades_npc as N
from .i18n import tr


def incendio(p, clave, x, y, nombre=None):
    """La avería ocurre en la calle aun cuando se detecta desde una habitación."""
    if (not CU.mantenimiento(p) or CU.protegida(p) or not CU.opcion(p, "emergencias_edificios")
            or not clave or not math.isfinite(x) or not math.isfinite(y)):
        return False
    if p.mundo.tipo == "interior":
        s = getattr(p, "_combate_interior", None)
        return bool(s and s._contexto and s.guardado(lambda: incendio(p, clave, x, y, nombre)))
    # El borde transitable de la acera puede quedar fuera del eje de la última calle.
    if p.mundo.superficie(x, y) == "fuera":
        return False
    if any(f.get("averia_urbana") == clave for f in p.vc_fuegos):
        return False
    nombre = nombre or tr("una instalación averiada")
    f = p.vc_incendio(x, y, nombre, forzar=True, averia_urbana=clave)
    if f:
        guardar_foco(p, f)
    return f is not None


def guardar_foco(p, f):
    """Nunca guardar un canal de sonido, una referencia al bombero o una segunda víctima."""
    CU.datos(p).setdefault("focos", {})[f["averia_urbana"]] = {
        campo: f[campo] for campo in ("x", "y", "nombre", "t", "fuerza", "t_quema", "silvestre", "fuente", "testigo", "intensidad") if campo in f}


def apagado(p, f):
    CU._leer(p).get("focos", {}).pop(f["averia_urbana"], None)


def _recuperar(p, d):
    encendidos = {f.get("averia_urbana") for f in p.vc_fuegos}
    for k, dato in list(d.get("focos", {}).items()):
        if k in encendidos or not isinstance(dato, dict):
            continue
        x, y = dato.get("x"), dato.get("y")
        if not all(type(v) in (int, float) and -1e9 <= v <= 1e9 for v in (x, y)):
            continue
        t, fuerza = F._number(dato.get("t")), F._number(dato.get("fuerza"))
        if not (t > 0 and fuerza > 0) or p.mundo.superficie(x, y) == "fuera":
            continue
        f = p.vc_incendio(x, y, str(dato.get("nombre", "")), t, forzar=True, averia_urbana=k)
        if f:
            f.update(fuerza=fuerza, t_quema=F._number(dato.get("t_quema")))
            if k.startswith("monte:") and isinstance(dato.get("fuente"), dict):
                f["intensidad"] = max(1, min(3, F._number(dato.get("intensidad"), 1)))
                f.update(silvestre=F._number(dato.get("silvestre"), -1), fuente=dato["fuente"], testigo=bool(dato.get("testigo")))


def reparado(p, k):
    """No se extinguen otros focos ni se perdona otro derrumbe del mismo edificio."""
    d = CU._leer(p)
    d.get("emergencias", {}).pop(k, None)
    d.get("caidas", {}).pop(k, None)
    if p.mundo.tipo == "interior":
        s = getattr(p, "_combate_interior", None)
        if s and s._contexto and k in d.get("focos", {}):
            s.guardado(lambda: reparado(p, k))
        return
    d.get("focos", {}).pop(k, None)
    for f in list(getattr(p, "vc_fuegos", ())):
        if f.get("averia_urbana") == k:
            p.vc_apagar(f)


def _activo(p):
    return (CU.activo(p) and CU.opcion(p, "emergencias_edificios") and not CU.protegida(p))


def refugio(p, claves):
    """El plan salva a los ocupantes de este siniestro, sin reparar el inmueble."""
    if not _activo(p):
        return
    avisos = CU.datos(p).setdefault("emergencias", {})
    plazo = CU.regla(p, "evacuacion", 30)
    locales = {CU.edif(l.id) for l in CU.inmuebles(p)}
    for k in locales.intersection(claves):
        e = avisos.setdefault(k, {"resta": float(plazo), "derrumbe": CU.salud(p, k) == 0})
        if e["resta"] > 0:
            e["refugio"] = True


def control_protegido(p):
    actor = PE.actor(p)
    return NE.miembro(p, actor) if actor is not None else p.truco("refugio_personal")


def peligro(p, l):
    if l.mapa != str(p.mundo.id).split("::interior::", 1)[0]:
        return None
    e = CU._leer(p).get("emergencias", {}).get(CU.edif(l.id))
    return e if e and e["resta"] > 0 and _activo(p) else None


def alarma(s):
    return None if getattr(s, "a_bordo", False) else peligro(s.p, s.l)


def _texto(l, e):
    motivo = tr("Peligro de derrumbe") if e["derrumbe"] else tr("Incendio")
    return tr("{motivo} en {lugar}. Quedan {n} segundos para evacuar.").format(
        motivo=motivo, lugar=l.nombre, n=math.ceil(e["resta"]))


def avisar(s):
    e = alarma(s)
    if e:
        s.p.son("alarma", cat="interfaz", vol=.55)
        texto = _texto(s.l, e)
        if e.get("refugio"):
            texto += " " + tr("El refugio protege a los ocupantes de este derrumbe.")
        if getattr(s, "ingreso", None) is None and not getattr(s, "prologo", False):
            texto += " " + tr("Pulsa Escape para salir a la calle o F1 para repetir el aviso.")
        s.p.decir(texto, True)


def _duracion_inactiva(mapa, dt):
    """Una llama breve no gana minutos de vida al cambiar de lado de la puerta."""
    if mapa and mapa["flames"]:
        for llama in mapa["flames"].values():
            llama[4] -= dt
        F._finite_index(mapa)


def _focos(p, locales, radio, dt, escena):
    """Se conserva la causa física. No confundir un proxy extinguido con una llama."""
    focos = {}
    trabajo = p.trabajo or {}
    if trabajo.get("tipo") == "bomberos" and (objetivo := trabajo.get("lugar")):
        clave = CU.edif(objetivo.id)
        if locales.get(clave) is objetivo:
            focos[clave] = {}
    for aviso in p.j.clientela.avisos:
        if aviso.get("tipo") == "incendio" and aviso.get("local"):
            clave = CU.edif(aviso["local"])
            if clave in locales:
                focos[clave] = {}
    normales = []
    for f in list(p.vc_fuegos):
        if f.get("persistente"):
            continue
        if escena and not f.get("tuyo"):
            f["t"] -= dt
            if f["t"] <= 0:
                p.vc_apagar(f)
                continue
            if f.get("averia_urbana"):
                guardar_foco(p, f)
        if f.get("t", 0) > 0:
            normales.append(f)
    mapas = getattr(p, "_world_fires", {})
    armas = bool(mapas and F.enabled(p))
    exterior = mapas.get(p.mundo.id) if armas else None
    if escena:
        _duracion_inactiva(exterior, dt)
    interiores = getattr(p, "_combates_interiores", {})
    for k, l in locales.items():
        f = next((f for f in normales if math.hypot(f["x"] - l.x, f["y"] - l.y) <= radio), None)
        if f:
            focos[k] = f
        elif exterior and (fila := F._row(p, exterior, l.x, l.y)):
            focos[k] = {"fuente": fila[3], "testigo": len(fila) < 6 or fila[5]}
        ident = f"{l.mapa}::interior::{l.id}"
        sala = interiores.get(ident)
        if sala:
            fuegos = sala.get("fuegos", []) if isinstance(sala, dict) else sala.fuegos
            if not isinstance(fuegos, list):
                fuegos = []
            for fuego in list(fuegos):
                if not isinstance(fuego, dict) or fuego.get("persistente"):
                    continue
                if sala is not escena:
                    # Fuera de la sala solo avanza la duración, nunca el daño de contacto.
                    fuego["t"] = F._number(fuego.get("t")) - dt
                    if fuego["t"] <= 0:
                        fuegos.remove(fuego)
                        continue
                focos.setdefault(k, fuego)
        interior = mapas.get(ident) if armas else None
        if interior:
            if escena is None or sala is not escena:
                _duracion_inactiva(interior, dt)
            if k in focos:
                continue
            llama = next(iter(interior["flames"].values()), None)
            if llama:
                focos[k] = {"fuente": llama[5], "testigo": len(llama) < 7 or llama[6]}
            elif p.truco(F.OPTION):
                fila = next((f for f in interior["cells"].values() if f[1] is None or F._active(p, f, interior)), None)
                if fila:
                    focos[k] = {"fuente": fila[3], "testigo": len(fila) < 6 or fila[5]}
    return focos


def _presentes(p, locales, escena):
    visitas = p.sis.interiores_fisicos.visitas
    gente = {k: [] for k in locales}
    pasajeros = {q for v in p.vehiculos if not v.muerto for q in getattr(v, "pasajeros", ())}
    for q in p.personas:
        if not N.humano(q) or q in pasajeros or getattr(q, "mapa", None) not in (None, p.mundo.id):
            continue
        lugar = N.dentro(p, q)
        if lugar is None and getattr(q, "_visita_local", None) == "dentro":
            lugar = visitas.rutas.get(q, {}).get("lugar")
        if lugar and locales.get(k := CU.edif(lugar.id)) is lugar:
            gente[k].append(q)
    if escena and (k := CU.edif(escena.l.id)) in locales:
        # Presos y guardias del módulo, visitas y perseguidores no tienen por qué
        # estar también en la lista de la calle. La sala activa conserva sus cuerpos.
        propios = [q for q in escena.gente if N.dentro(p, q) is escena.l or getattr(q, "prision_id", None)]
        for q in [*propios, *escena.visitantes, *escena.perseguidores]:
            if N.humano(q) and q not in gente[k]:
                gente[k].append(q)
        veh = escena.control.vehiculo()
        if veh:
            gente[k].extend(q for q in getattr(veh, "pasajeros", ()) if N.humano(q) and q not in gente[k])
    return gente


def _evacuar(p, personas, sala):
    """Los clientes y visitantes pueden abandonar su rutina y usar su salida habitual."""
    visitas = p.sis.interiores_fisicos.visitas
    for q in personas:
        if (q.hostil or any(getattr(q, campo, None) for campo in ("rehen", "ko", "reducido", "t_gas", "atrop_suelo"))
                or sala and q is sala.controlador()):
            continue
        ruta = visitas.rutas.get(q)
        if ruta and getattr(q, "_visita_local", None) == "dentro":
            if sala and q in sala.visitantes:
                if not ruta.get("regreso"):
                    xy = sala.posiciones[q]
                    ruta.update(regreso=True, ruta=sala.mundo.ruta(*xy, *visitas._puerta(sala)))
            else:
                visitas._volver(q, ruta)
        elif q.necesidades_npc.get("fase") == "cuidado" and q.necesidades_npc.get("retorno"):
            q.necesidades_npc["fase"] = "salir"


def _victimas(p, personas, foco, sala):
    for q in personas:
        if q.muerto or NE.miembro(p, q) or sala and q is sala.controlador():
            continue
        # Igual que al sangrar dentro de un local, solo queda expuesto este cuerpo.
        anterior = getattr(p, "_rn_lesion_en_curso", None)
        p._rn_lesion_en_curso = q
        try:
            dano = max(1., q.salud) * 10
            if "fuente" in foco:
                F._person_damage(p, q, dano, foco["fuente"], foco["testigo"])
            elif foco.get("rn_jugador"):
                p.danar_persona(q, dano, crecimiento_aplicado=True)
            else:
                p.herir_por_otro(q, dano, foco.get("rn_autor"))
        finally:
            p._rn_lesion_en_curso = anterior


def paso(p, dt, radio=3., escena=None):
    """Un solo reloj por localidad y época. Se llama desde la calle, fuera del contexto de combate."""
    if (dt <= 0 or not math.isfinite(dt) or p.transicion or p.mundo.tipo in ("recinto", "interior")
            or not ER.disponible(p)):
        return
    d = CU._leer(p)
    reloj = getattr(p, "_paso_emergencias", None)
    clave = (p.mundo.id, id(escena))
    if reloj and reloj[0] == clave:
        dt += reloj[1]
        if dt < .25:
            p._paso_emergencias = (clave, dt)
            return
    p._paso_emergencias = (clave, 0.)
    if CU.protegida(p) or not CU.opcion(p, "emergencias_edificios") or not CU.opcion(p, "conservacion_urbana"):
        d.pop("focos", None)
        d.pop("emergencias", None)
        d.pop("caidas", None)
        for f in list(p.vc_fuegos):
            if f.get("averia_urbana"):
                p.vc_apagar(f)
        return
    if d.get("focos"):
        _recuperar(p, d)
    if not _activo(p):
        return
    if p.vc_fuegos or d.get("quemados"):
        fuego_silvestre.paso(p, dt)
    if CU.opcion(p, "danos_urbanos") and (p.vc_fuegos or getattr(p, "_world_fires", {}).get(p.mundo.id)):
        siniestros_urbanos.propagar(p)
        d = CU._leer(p)
    # Primero todos los ocupantes y la calle. Una muerte del protagonista puede
    # cerrar la sala, cambiar de mapa o dar el control al heredero.
    afectado = _edificios(p, d, dt, radio, escena)
    riesgo_exterior.paso(p, dt)
    if (afectado and not p.transicion and not escena.terminada and escena.control_valido()
            and getattr(p, "_combate_interior", None) is escena and not control_protegido(p)):
        with escena.contexto():
            p.danar_jugador((escena.controlador().salud + 100) * 100, p.pos(), causa={"tipo": "otro"})


def _edificios(p, d, dt, radio, escena):
    estado = d.get("estado", {})
    if (not d.get("emergencias") and not p.vc_fuegos and not getattr(p, "_world_fires", None)
            and not getattr(p, "_combates_interiores", None) and 0 not in estado.values()
            and (p.trabajo or {}).get("tipo") != "bomberos" and not p.j.clientela.avisos):
        return
    locales = {CU.edif(l.id): l for l in CU.inmuebles(p)}
    focos = _focos(p, locales, radio, dt, escena) if CU.opcion(p, "danos_urbanos") else {}
    riesgos = {k: l for k, l in locales.items() if k in focos or estado.get(k) == 0}
    if not riesgos and not d.get("emergencias"):
        return
    avisos = CU.datos(p).setdefault("emergencias", {})
    for k in list(avisos):
        if k not in riesgos:
            if escena and k == CU.edif(escena.l.id):
                p.decir(tr("Ya no hay peligro. Se cancela la evacuación."), True)
            del avisos[k]
    plazo = CU.regla(p, "evacuacion", 30)
    activos = {k: l for k, l in riesgos.items() if avisos.get(k, {}).get("resta", plazo) > 0}
    if not activos:
        return
    gente = _presentes(p, activos, escena)
    cercano = min(activos, key=lambda k: math.dist(p.pos(), (activos[k].x, activos[k].y)))
    afectado = False
    for k, l in activos.items():
        ruina = estado.get(k) == 0
        sala = escena if escena and escena.l is l else None
        nuevo = k not in avisos
        e = avisos.setdefault(k, {"resta": float(plazo), "derrumbe": ruina})
        e["derrumbe"] = ruina
        antes = e["resta"]
        _evacuar(p, gente[k], sala)
        if sala and (nuevo or getattr(sala, "_alarma_urbana", None) is not e):
            sala._alarma_urbana = e
            avisar(sala)
        elif nuevo and not escena and cercano == k and math.dist(p.pos(), (l.x, l.y)) <= 60:
            p.son("alarma", xy=(l.x, l.y), ref=10, maxd=70, vol=.55)
            p.decir(_texto(l, e))
        e["resta"] = max(0., antes - dt)
        if e["resta"] > 0:
            if sala and antes > 10 >= e["resta"]:
                avisar(sala)
            continue
        if not ruina:
            CU.desgaste(p, k, 100, "incendio")
        if sala or not escena and cercano == k and math.dist(p.pos(), (l.x, l.y)) <= 60:
            p.son("derrumbe", xy=None if sala else (l.x, l.y), ref=12, maxd=75, vol=.8)
            p.decir(tr("Se ha derrumbado {lugar}.").format(lugar=l.nombre), bool(sala))
        if e.get("refugio"):
            continue
        por_fuego = not ruina or d.get("causas", {}).get(k) == "incendio"
        foco = focos.get(k, {}) if por_fuego else {}
        if sala:
            with sala.contexto():
                _victimas(p, gente[k], foco, sala)
            afectado = True
        else:
            _victimas(p, gente[k], foco, None)
    return afectado
