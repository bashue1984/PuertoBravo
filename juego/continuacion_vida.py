"""Continuaciones locales: un heredero real o un cuerpo nuevo en el hospital."""
import copy

from . import ciclo_vida as C, espiritu as E, genero, herencia_identidad as HI
from . import herencia_personaje as H, vida, familia_cuidados as F
from .entidades import Jugador
from .i18n import tr
from .menus import Dialogo, Menu, Opcion


def _vigente(p):
    return C.local(p) and p.app.partida is p


def _relevos(p):
    reales = [(r, C.edad(p, r)) for r in C.hijos(p)]
    reales.sort(key=lambda par: (-par[1], str(par[0]["id"])))
    opciones = [("familia", r["id"], " ".join((r["nombre"], r.get("apellido", ""))).strip())
                for r, edad in reales if edad >= 18]
    # En automático un hermano solo toma el relevo por voluntad expresa. Sin heredero sigue el hospital.
    voluntad = (p.vs_testamento() or {}).get("relevo")
    preguntar = p.cfg["muerte_permanente_relevo"] == "preguntar"
    opciones.extend(("testamento", ident, nombre) for ident, nombre in p.vs_relevos()
                    if not ident.startswith("f:") or ident == voluntad
                    or preguntar and p.sis.familia_prota.familiar_conocido(ident[2:]))
    return sorted(opciones, key=lambda o: o[1] != voluntad)


def _heredar_familia(p, ident):
    elegible = next((r for r in C.hijos(p) if r["id"] == ident and C.edad(p, r) >= 18), None)
    if elegible is None:
        return False
    persona = C.estado(p)["familia"][ident]
    jugador, cuerpo_id = p.j, C.cuerpo(p)["id"]
    alma = p.sis.espiritu.preparar_cambio()
    doble = p.sis.doble_jugador.preparar_cambio()
    if (not _vigente(p) or p.j is not jugador or C.cuerpo(p)["id"] != cuerpo_id
            or C.estado(p)["familia"].get(ident) is not persona):
        return False
    F.guardar(p)
    if not any(r["id"] == ident and C.edad(p, r) >= 18 for r in C.hijos(p)):
        return False
    base = Jugador()
    if not HI.disponible_personal(p, persona):
        return False
    personales = HI.personales_familia(p, persona, base)
    if personales is None or personales["salud"] <= 0:
        return False
    edad = C.edad(p, persona)
    perfil = vida.personaje_propio(persona["nombre"], persona.get("apellido", ""), persona.get("genero", "h"),
                                  {}, "ninguna", persona.get("voz", p.j.voz), "")
    anterior_nombre = " ".join((p.j.nombre, p.j.apellido)).strip()
    anterior_genero = p.j.genero
    anterior_edad = C.edad(p)
    antepasados = copy.deepcopy(p.mv().get("antepasados", []))
    patrimonio = {k: copy.deepcopy(getattr(p.j, k)) for k in H.PATRIMONIO}
    e = C.estado(p)
    viejo = e["jugador"]
    e["familia"].setdefault(viejo["id"], {"id": viejo["id"], "nombre": p.j.nombre,
        "apellido": p.j.apellido, "genero": p.j.genero, "padres": [], "cuerpo": viejo})
    with HI.cambio(p):
        familia = p.sis.familia_prota.al_relevo("hijo", heredero=ident)
        anterior = HI.cambiar(p, edad, persona)
        for k in p.PERSONAL:
            if hasattr(base, k):
                setattr(p.j, k, copy.deepcopy(getattr(base, k)))
        p.aplicar_personaje(perfil)
        for k, valor in personales.items():
            setattr(p.j, k, valor)
        for k, valor in patrimonio.items():
            setattr(p.j, k, valor)
        pareja = p.j.relaciones.get(p.j.pareja)
        if isinstance(pareja, dict):
            pareja.update(estado="conocida", parentesco="progenitor")
            for clave in ("compromiso", "hoy", "desconfia_hasta"):
                pareja.pop(clave, None)
        p._vs_relaciones_heredadas(anterior_nombre)
        p.j.pareja, p.j.convive, p.j.convive_casa, p.j.convive_desde = "", "", "", 0
        p.j.contrato, p.j.policia = {}, {}
        p.j.honra.pop("pensiones", None)
        p.j.mente = {"edad": edad, "edad_dia": p.dia, "estres": 0.,
                    "antepasados": antepasados + [{"nombre": anterior_nombre, "genero": anterior_genero,
                        "edad": anterior_edad, "dia": p.dia, "parentesco": "hijo", "vida_anterior": anterior}]}
        p.j.mente.update(HI.mente_personal(persona["cuerpo"]))
        p.j.stats["generacion"] = int(p.j.stats.get("generacion", 0)) + 1
        p.j.salud = min(p.j.salud_max, personales["salud"])
        p.sis.vida_mas.restablecer_cuerpo()
        p.j.herencia_personaje = {"modo": "heredero", "origen": viejo["id"], "cuerpo": C.cuerpo(p)["id"]}
    genero.poner(p.j.genero)
    p._herencia_iniciada = p._herencia_consumida = False
    p._vs_llevar_a_casa()
    p.sis.espiritu.cambiar(alma, anterior["cuerpo"])
    p.sis.doble_jugador.cambiar(doble)
    p.son("cambio_protagonista", cat="interfaz")
    p.app.abrir(Dialogo(p.app, [(tr("Narrador"),
        tr("La historia continúa con {nombre}, de {edad} años. El mundo y el patrimonio siguen aquí.").format(
            nombre=" ".join((p.j.nombre, p.j.apellido)).strip(), edad=int(edad)))] + [(tr("Narrador"), t) for t in familia]))
    return True


def _heredar(p, opcion):
    clase, ident, _ = opcion
    if opcion not in _relevos(p):
        return False
    if clase == "familia":
        return _heredar_familia(p, ident)
    difunto = " ".join((p.j.nombre, p.j.apellido)).strip()
    lineas = p.vs_hacer_relevo(ident, difunto)
    if not lineas:
        return False
    p.app.abrir(Dialogo(p.app, lineas, lambda: p.sis.herencia.preguntar(difunto)))
    return True


def al_morir(p):
    """True consume el relevo o espíritu; False deja seguir el hospital nativo."""
    if not _vigente(p):
        return False
    if E.en_espiritu(p):
        return True
    if E.envejecimiento(p) and p.sis.espiritu.entrar("muerte"):
        return True
    jugador, cuerpo_id = p.j, C.cuerpo(p)["id"]
    opciones = _relevos(p)
    if not opciones:
        return False
    if p.cfg["muerte_permanente"] and p.cfg["muerte_permanente_relevo"] == "heredero":
        elegido = p.vs_relevo_elegido()
        opcion = next((o for o in opciones if o[0] == "testamento" and o[1] == elegido), opciones[0])
        if _heredar(p, opcion):
            return True
        if not _vigente(p) or p.j is not jugador or C.cuerpo(p)["id"] != cuerpo_id:
            return True
        opciones = _relevos(p)
        if not opciones:
            return False
    abrir_eleccion(p, opciones)
    return True


def abrir_eleccion(p, opciones=None):
    if not _vigente(p):
        return False
    if getattr(p, "_continuacion_menu", None) is not None:
        return True
    opciones = _relevos(p) if opciones is None else opciones
    jugador, ident = p.j, C.cuerpo(p)["id"]
    menu = None

    def continuar(opcion=None):
        if (not _vigente(p) or p.j is not jugador or C.cuerpo(p)["id"] != ident
                or getattr(p, "_continuacion_menu", None) is not menu or not p.app.pila or p.app.pila[-1] is not menu):
            return
        p.app.cerrar(menu)
        p._continuacion_menu = None
        if opcion is not None and _heredar(p, opcion):
            p.transicion = False
            return
        if not _vigente(p) or p.j is not jugador or C.cuerpo(p)["id"] != ident:
            return
        if opcion is not None:
            p.decir(tr("Ese heredero ya no está disponible. Continúas en el hospital."), True)
        p.transicion = True
        p.continuar_hospital()

    candidatos = {c["clave"]: c for c in p.vs_candidatos()}

    def descripcion(o):
        if o[0] == "familia":
            r = C.estado(p)["familia"][o[1]]
            sexo = r.get("genero", "h")
            que = tr("tu hija") if sexo == "m" else tr("tu hijo")
            edad = int(C.edad(p, r))
        else:
            c = candidatos[o[1]]
            sexo, que, edad = c["genero"], c["que"], c["edad"]
        return tr("Continuar como {nombre}, {que}, {sexo} de {edad} años").format(
            nombre=o[2], que=que, sexo=tr("mujer") if sexo == "m" else tr("hombre"), edad=edad)

    ops = [Opcion(descripcion(o), lambda o=o: continuar(o),
                  ayuda=tr("Sigues como este heredero adulto y vivo, en el mismo mundo, con el patrimonio que le corresponde."))
           for o in opciones]
    ops.append(Opcion(tr("Despertar en el hospital con dieciocho años"), continuar,
        ayuda=tr("Recibes un cuerpo nuevo de dieciocho años. Conservas tu identidad, el mundo y tus progresos. Se aplica la atención habitual del hospital.")))
    menu = Menu(p.app, tr("¿Cómo continúa tu vida?"), ops, escapable=False)
    p._continuacion_menu = menu
    p.app.abrir(menu)
    return True


def natural(p):
    """La muerte natural utiliza la misma continuación, sin Nueva partida automática."""
    if not _vigente(p):
        return False
    e = getattr(p.j, "ciclo_vida", {}) or {}
    if p.j.salud > 0 and not e.get("muerte_pendiente") and not e.get("jugador", {}).get("muerto"):
        return False
    if getattr(p, "_continuacion_menu", None) is not None:
        return True
    suenos = getattr(p.sis, "suenos_noche", None)
    if suenos is not None and suenos.interceptar("muerte"):
        return True
    # Combate importa esta continuación: la llamada inversa cierra un ciclo real.
    from .combate import Combate
    Combate.morir(p)
    return True


def preparar_hospital(p):
    if _vigente(p):
        return p.sis.espiritu.renacer_hospital()
    return False


def horas_hospital(p):
    """El paciente despierta con dieciocho; la ciudad sí vive las horas del ingreso."""
    p._continuacion_hospital_tiempo = True
    try:
        p.pasar_horas(6)
    finally:
        p._continuacion_hospital_tiempo = False
