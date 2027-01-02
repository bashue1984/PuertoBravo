"""Una llamada a una sola alma del registro de ultratumba, sin crear otro cuerpo."""
from . import crisis_cotidianas as crisis, espiritu_estado as E, karma_vidas as K, magia
from . import necesidades_npc as N, pactos_infierno as pactos, ultratumba as U
from .i18n import tr


def disponible(p):
    return p.cfg["epoca_magia"] and pactos._calle(p)


def preparar(p):
    """Solo se abre el registro al decidir buscar un espíritu."""
    if not disponible(p):
        return False
    U.inicializar(p)
    return True


def activa(p):
    e = U.consultar(p)
    clave = e.get("enlace_activo")
    if e.get("almas", {}).get(clave, {}).get("reino") == "enlace":
        return clave


def atacantes(p):
    """La influencia del día y las invocaciones usan las mismas claves que el Infierno."""
    e = U.consultar(p)
    aliados = p.sis.hechiceros_npc.aliados
    origen = e.get("influencia_origen") if e.get("influencia") else None
    enlace = activa(p)
    return [(k, a) for k, a in e.get("almas", {}).items()
            if (k == enlace and a.get("enlace") in ("ataque", "posesion"))
            or (a["reino"] == "infierno" and not a.get("paso") and not a.get("sellada")
                and (k == origen or aliados.get(k, {}).get("alma") is a))]


def opciones(p):
    if not disponible(p):
        return []
    ocupadas = {k for k, _ in atacantes(p)}
    ocupadas.update(crisis.origenes(p))
    return [(k, a) for k, a in U.consultar(p).get("almas", {}).items()
            if k not in ocupadas and a["reino"] == "infierno" and not a.get("paso")
            and not a.get("sellada") and not a.get("entregada") and not a.get("reformada")
            and a.get("acepta_pacto", True) is True]


def enlazar(p, clave):
    if activa(p):
        return False
    a = dict(opciones(p)).get(clave)
    if not a:
        return False
    U.consultar(p)["enlace_activo"] = clave
    a.update(reino="enlace", enlace="vinculo")
    return True


def enemiga(p, clave):
    a = U.consultar(p).get("almas", {}).get(clave, {})
    return bool(a.get("rebelde") or a.get("enemiga"))


def _libre(p, clave):
    if not clave or clave != activa(p) or not disponible(p):
        return False
    a = U.consultar(p)["almas"][clave]
    return a["enlace"] == "vinculo" and a.get("acepta_pacto", True) is True


def soltar(p, clave):
    if not _libre(p, clave):
        return False
    if not enemiga(p, clave):
        U.consultar(p)["almas"][clave]["enlace"] = "visita"
        return True
    ficha = magia.ficha(p, magia.GUARDIA)
    if not ficha:
        return False
    U.consultar(p)["almas"][clave].update(enlace="ataque", duracion_enlace=ficha["duracion"],
                                          espera_enlace=ficha["intervalo"])
    return True


def candidatos(p, clave):
    if not _libre(p, clave) or not enemiga(p, clave):
        return []
    ficha = magia.ficha(p, magia.GUARDIA)
    if not ficha:
        return []
    return [q for q in p.personas if pactos._vecino(p, q) and N.disponible_para_servicio(p, q)
            and crisis._disponible(p, q) and not crisis._protegido(p, q)
            and pactos._alcance(p, p.j, q, ficha["radio"])]


def poseer(p, clave, q):
    if q not in candidatos(p, clave) or not crisis.iniciar(p, q, "espiritu", enlace=clave):
        return False
    U.consultar(p)["almas"][clave]["enlace"] = "posesion"
    return True


def devolver(p, clave):
    """También al desactivar las influencias, en interiores o durante una misión."""
    if not E.local(p) or not clave or activa(p) != clave:
        return False
    e = U.consultar(p)
    a = e["almas"][clave]
    pactos.detener_enlace(p)
    a.pop("enlace")
    a["reino"] = "infierno"
    e.pop("enlace_activo")
    return True


def armonizar(p, clave):
    """Resolver el vínculo una sola vez, incluso si quien lo inició fue otro."""
    if not E.local(p) or not clave or (activa(p) != clave and clave not in dict(atacantes(p))):
        return ""
    e = U.consultar(p)
    a = e["almas"][clave]
    rechazo = enemiga(p, clave)
    if clave == activa(p):
        devolver(p, clave)
    p.sis.hechiceros_npc.aliados.pop(clave, None)
    if clave == e.get("influencia_origen"):
        U.resistir(p)
    a.update(paso=2, rebelde=False, enemiga=False, sellada=True, acepta_pacto=False)
    if rechazo:
        a.update(reino="custodia", entregada=True)
    else:
        a.update(reino="cielo", reformada=True)
    e["auxilios"] += 1
    if K.destino(p) == "infierno":
        e["reparacion"] = True
    K.registrar(p, acto="rescate")
    return "soberano" if rechazo else "cielo"


def rezar(p, clave):
    nombre = U.consultar(p).get("almas", {}).get(clave, {}).get("nombre")
    resultado = armonizar(p, clave)
    if resultado == "cielo":
        return tr("{n} acepta las oraciones de la Estrella y entra en el Cielo.").format(n=nombre)
    if resultado == "soberano":
        return tr("{n} rechaza las oraciones. El Poder Soberano Oscuro se hace cargo del espíritu. Cesan sus ataques y mejora tu karma.").format(n=nombre)
    return ""
