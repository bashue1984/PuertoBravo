"""El expediente de Monteferro sigue a cada persona aunque cambie de apodo o de banda."""
import copy
import random

from . import gente as G, nucleo_estado as NE


def turno_guardia(p, ident):
    guardias = (f["id"] for f in p.datos.get("prision_prologo", ())
                if f.get("guardia") in ("h", "m") and f.get("nombre") and not f.get("accion"))
    return next((i % 2 for i, clave in enumerate(guardias) if clave == ident), None)


def guardia_de_turno(p, ident):
    """Los dos turnos se relevan a las seis de la mañana y de la tarde."""
    turno = turno_guardia(p, ident)
    return turno is not None and (6 * 60 <= p.reloj % 1440 < 18 * 60) == (turno == 0)


def perfil_guardia(ficha):
    """Conservar los vínculos al cambiar de escenario, sin copiar el puesto ni la plantilla."""
    campos = ("disponible", "le_atraen", "interes", "ofendido", "calabazas", "solo_amigos", "caracter",
              "quiere_casarse", "acepta_otras_bodas", "parentesco", "quiere_jubilarse")
    return {k: copy.deepcopy(ficha[k]) for k in campos if k in ficha}


def ficha_ingreso(p, ident):
    """La nueva persona ocupa la plaza, sin quedarse con la historia de quien salió."""
    r = expediente(p, ident)
    if not r.get("ingreso_modulo"):
        return None
    return dict(id=ident, nombre=r["nombre"], apodo=r["nombre"], genero=r["genero"],
                caracter="", banda="", oficio="", desc="", charla=[], favores=[], conoce="", reencuentro=[])


def plazas(p, titulares, *, admitir=False):
    """Una vacante por rescate. No se repone hasta otra visita en un día posterior."""
    d = p.jus()
    ocupantes = d.get("plazas_monteferro", {})
    usados = None
    for base in titulares:
        plaza = base["id"]
        x = ficha_ingreso(p, ocupantes[plaza]) if plaza in ocupantes else base
        if not x:
            continue
        r = expediente(p, x["id"])
        if not r.get("fuga_ayudada"):
            yield x
            continue
        if not admitir or p.dia <= r.get("dia_rescate", -1):
            continue
        if usados is None:
            usados = {x["nombre"] for x in titulares}
            usados.update(f.get("nombre") for f in (p.j.ciclo_vida or {}).get("sociales", {}).values()
                          if isinstance(f, dict) and f.get("ingreso_modulo"))
        ident = f"ingreso_{plaza}_{p.dia}"
        rng = random.Random(f"monteferro:{p.j.semilla}:{ident}")
        nombre = G.con_apellido(rng.choice(G.nombres(base["genero"])), clave=ident, usados=usados)
        usados.add(nombre)
        registro(p, dict(id=ident, nombre=nombre, genero=base["genero"]))["ingreso_modulo"] = True
        d.setdefault("plazas_monteferro", {})[plaza] = ident
        yield ficha_ingreso(p, ident)


def recordar_modulo(p, preso):
    """Las actividades sobreviven a la fuga. El peculio anterior ya se paga al salir."""
    campos = ("hoy", "taller_dia", "taller_dias", "visita", "celda", "banda", "taquilla_abierta", "favores_reintentar")
    visita = {k: preso[k] for k in campos if k in preso}
    visita.setdefault("hoy", {})
    visita["peculio"] = 0
    p.jus()["visita_monteferro"] = visita
    return visita


def regreso(p):
    d = p.jus()
    return (not d.get("preso") and bool(d.get("fugado") or d.get("visita_monteferro")
                                       or p.j.stats.get("fugas")))


def actividad(p):
    """Solo dentro de la visita vigente. No sustituye a jus_preso en el sistema judicial."""
    preso = p.jus_preso()
    if preso is not None:
        return preso
    s = getattr(p, "_combate_interior", None)
    if getattr(s, "visita", None) is not None and p.app.pila and s.vigente_en(p.app.pila[-1]):
        return s.visita
    return None


def clave(ident):
    return "prision:" + str(ident)


def expediente(p, ident):
    vida = getattr(p.j, "ciclo_vida", None) or {}
    return vida.get("sociales", {}).get(clave(ident), {})


def registro(p, ficha):
    from . import ciclo_vida as C
    k = clave(ficha["id"])
    registros = C.estado(p)["sociales"]
    if k not in registros:
        reglas = next((x for x in p.datos.get("prision_prologo", ()) if x.get("id") == "condena"), {})
        registros[k] = dict(id=k, nombre=ficha["nombre"], genero=ficha["genero"],
                            cuerpo=C.nuevo_cuerpo(p, edad=float(reglas.get("edad_presos", 30)), ident=k), muerto=False)
    r = registros[k]
    miembro = NE.miembros(p).get(k)
    if (miembro and NE.local(p) and miembro.get("id") == k
            and miembro.get("cuerpo") == miembro.get("vida", {}).get("id")
            and r["cuerpo"]["id"] in (miembro.get("cuerpo"), *miembro.get("cuerpos", ()))):
        r["cuerpo"] = miembro["vida"]
    return r


def del_nucleo(p, ident):
    r = expediente(p, ident)
    return bool(r and NE.miembro(p, r))


def disponible(p, ident):
    r = expediente(p, ident)
    if r.get("decision_guardia") == "fuera":
        return False
    c = r.get("cuerpo", {})
    if any(f.get("muerto") or f.get("desaparecido") for f in (r, c)):
        return False
    # El contacto que ya se incorporó a la plantilla de fuera no ocupa otra celda.
    if any(f.get("preso_id") == ident for f in (p.j.banda_gente or ()) if isinstance(f, dict)):
        return False
    escena = getattr(p, "_combate_interior", None)
    return not any(getattr(q, "prision_id", None) == ident and
                   (q.muerto or getattr(q, "desaparecido", False) or q.salud <= 0)
                   for q in getattr(escena, "gente", ()))


def escolta_voluntaria(p, q):
    """Un guardia que salió contigo nunca formó parte de la plantilla de pago."""
    r = NE.ficha(p, q)
    return bool(r and r.get("prision_id") and expediente(p, r["prision_id"]).get("decision_guardia") == "fuera")


def acompanar_salida(p, *, solo=None, sala=None):
    """Al salir, el guardia pasa a la escolta sin ocupar una plaza en la banda."""
    if not NE.local(p) or getattr(p, "_combate_interior", None) is not sala:
        return
    if sala is not None and (not solo or getattr(sala, "a_bordo", False) or sala.l.id == "mf_prision"
                             or sala._contexto is not None or not p.sis.interiores_fisicos.vigente(sala)):
        return
    # Las relaciones del módulo también consultan estas identidades.
    from . import charla, necesidades_npc as N, romance_penal, visita_guardia
    for f in p.datos.get("prision_prologo", ()):
        if not f.get("guardia") or f.get("accion"):
            continue
        ident = f["id"]
        if solo and solo != ident:
            continue
        r = expediente(p, ident)
        if r.get("decision_guardia") != "sale" or not disponible(p, ident):
            continue
        r = registro(p, dict(f, genero=f["guardia"]))
        miembro = NE.ficha(p, r)
        if (not miembro or miembro.get("prision_id") != ident or r.get("salud", 0) <= 0
                or any(NE.ficha(p, a) is miembro for a in N.actores(p))):
            continue
        q = p.crear_aliado()
        if solo:
            # La invitación por teléfono promete J inmediato. Al lado de una
            # valla, punto_libre puede colocar a la visita demasiado lejos.
            q.x, q.y = p.pos()
        N.cargar_persona(q, r.pop("fisico", {}))
        q.necesidades_lugar = q.necesidades_mapa = None
        q.necesidades_npc = {}
        q.ciclo_vida, q.necesidades_id = miembro["vida"], miembro["necesidades_id"]
        q.nombre, q.genero = r["nombre"], r["genero"]
        q.salud, q.arma = r["salud"], r.get("arma")
        q.ficha = dict(nombre=q.nombre, genero=q.genero, confianza=p.jus_confianza(ident), presentado=True)
        pid = clave(ident)
        relacion = p.j.relaciones.get(pid) or {}
        # Los mismos valores de reserva del módulo. La ficha personal tiene la última palabra.
        q.ficha.update(disponible=True, le_atraen="hm")
        if relacion.get("vinculo_penal") == "amor":
            q.ficha["interes"] = True
        q.ficha.update(r.pop("perfil_guardia", {}))
        charla.ficha(q)
        contacto = relacion.get("contacto")
        if isinstance(contacto, dict) and contacto.get("id") == pid:
            q.ficha["contacto_id"] = q._vida_social_id = pid
            if contacto.get("lugar") == "mf_prision":
                contacto["lugar"] = relacion.pop("lugar_salida_prision", None) or "bar_gaviota"
        elif contacto is None and relacion.get("vinculo_penal") == "amor":
            romance_penal.contacto_salida(p, q, pid, relacion)
        r["decision_guardia"] = "fuera"
    if not solo:
        # La salida también funciona con el reloj detenido. Una visita concreta
        # vuelve a entrar por solo=ident y nunca despacha otra invitación.
        visita_guardia.relevo(p, 0)


def ficha(p, x):
    """Las definiciones globales se comparten entre partidas y nunca se modifican."""
    if x is None or not disponible(p, x["id"]):
        return None
    if del_nucleo(p, x["id"]):
        return dict(x, banda="", oficio="" if x["oficio"] == "banda" else x["oficio"])
    return x


def baja(p, registro, cuerpo, fuera_de_escena=False):
    """Cierra las otras vistas de la misma persona sin repetir muerte, botín ni delitos."""
    if not str(registro.get("id", "")).startswith("prision:"):
        return
    ident = registro["id"].removeprefix("prision:")
    d = getattr(p.j, "justicia", None) or {}
    if ident in d.get("contactos", ()):
        d["contactos"] = [i for i in d["contactos"] if i != ident]
    preso = d.get("preso")
    if preso and preso.get("celda") == ident:
        preso["celda"] = ""
    cc = (getattr(p.j, "social_foro", None) or {}).get("carcel") or {}
    for campo in ("favor", "quedada", "soplo"):
        if (cc.get(campo) or {}).get("id") == ident:
            cc[campo] = None
    escena = getattr(p, "_combate_interior", None)
    contexto = getattr(escena, "_contexto", None)
    exterior = contexto[0] if contexto else {}
    gente = list(getattr(escena, "gente", ())) + list(p.personas) + list(exterior.get("personas", ()))
    for v in list(p.vehiculos) + list(exterior.get("vehiculos", ())):
        gente.extend(getattr(v, "pasajeros", ()))
    for q in gente:
        if NE.identidad(p, q) == cuerpo["id"] or getattr(q, "prision_id", None) == ident:
            q.ciclo_vida = cuerpo
            q.muerto, q.salud = True, 0.
    if fuera_de_escena:
        puesto = next((f for f in p.j.banda_gente if f.get("preso_id") == ident), None)
        if puesto is not None and not NE.banda(p, puesto):
            p.fun_caido(puesto, avisar=False)
            p.j.banda = max(0, p.j.banda - 1)
            p.banda_quitar_ficha(puesto["id"])


def alta_banda(p, x, puesto):
    """El puesto ordinario recupera la vida de la cárcel, sin darle protección del núcleo."""
    if puesto is None or not NE.local(p):
        return
    from . import necesidades_npc as N
    r = registro(p, x)
    puesto["preso_id"] = x["id"]
    cuerpo = dict(r.pop("fisico", {}), ciclo_vida=r["cuerpo"])
    for campo in ("necesidades_mapa", "necesidades_lugar", "necesidades_npc"):
        cuerpo.pop(campo, None)
    N._estado(p)["miembros"][str(puesto["id"])] = {
        "cuerpo": cuerpo, "salud": r.get("salud", 50.), "arma": r.get("arma")}
