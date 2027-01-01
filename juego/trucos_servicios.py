"""Los interruptores locales consultan la misma titularidad y estado que la guía municipal."""
from . import conservacion_urbana as CU, estado_redes as ER, espiritu_estado
from . import menus_conservacion as MC, proveedores as P
from . import incendios_persistentes as F, reparacion_inmuebles
from .i18n import tr


MAPA = {"blindaje_mapa": "blindaje", "renovables_mapa": "renovable"}
LOCALES = (*MAPA, "blindaje_equipos", "internet_municipal")


def _apagar_en_obras(p, mapa, claves):
    """Solo el inmueble reparado y su acometida. Las llamas del campo siguen su curso."""
    fuegos = getattr(p, "_world_fires", {})
    exterior = fuegos.get(mapa)
    mundo = p.mapas.get(mapa)
    puntos = []
    for k in claves:
        if k in ER.SITIOS:
            if mundo and (exterior or mapa == p.mundo.id and p.vc_fuegos):
                puntos.append(ER.punto_mapa(mundo, k))
            continue
        l = p.lugares.get(k.removeprefix("edificio:"))
        if not l or l.mapa != mapa:
            continue
        puntos.append((l.x, l.y))
        interior = f"{mapa}::interior::{l.id}"
        fuegos.pop(interior, None)
        sala = getattr(p, "_combates_interiores", {}).get(interior)
        if sala:
            guardados = sala.get("fuegos", []) if isinstance(sala, dict) else sala.fuegos
            for f in guardados:
                if f.get("canal") is not None:
                    f["canal"].parar()
            guardados.clear()
    for x, y in puntos:
        F.apagar_zona(exterior, x, y, 3, float("inf"))
    if mapa == p.mundo.id:
        for f in list(p.vc_fuegos):
            averia = f.get("averia_urbana")
            if averia in claves or (not averia and not f.get("persistente") and
                    any((x-f["x"])**2 + (y-f["y"])**2 <= 9 for x, y in puntos)):
                p.vc_apagar(f)


def _restaurar(p, zona, mapa=None):
    d = zona.get("conservacion", {})
    campos = ("estado", "causas", "emergencias", "caidas", "focos")
    claves = {k for campo in campos for k in d.get(campo, {}) if not k.startswith("monte:")}
    red = zona.get("red", {})
    claves.update(red.get("averias", ()))
    if claves:
        if mapa:
            _apagar_en_obras(p, mapa, claves)
        for campo in campos:
            if campo in d:
                for k in claves:
                    d[campo].pop(k, None)
        if red.get("averias"):
            red["averias"].clear()
    riesgo = zona.get("ecologia", {}).get("riesgos", {})
    corte = riesgo.get("corte") in ("agua", "luz", "ambos")
    if not riesgo.get("reparado") and (corte or riesgo.get("danos")):
        riesgo["reparado"] = True
        return len(claves) + int(corte)
    return len(claves)


def reparar_todo(p):
    """Reparación puntual, sin cambiar de mapa, comprarlo ni pagar turnos de trabajo."""
    sala = getattr(p, "_combate_interior", None)
    if sala and sala._contexto:
        return sala.guardado(lambda: reparar_todo(p)) or 0
    datos = ER.cuenta(p)
    total = reparacion_inmuebles.reparar(p)
    for clave, zona in datos.get("zonas", {}).items():
        total += _restaurar(p, zona, clave.partition(":")[2])
    for zona in datos.get("historicas", {}).values():
        total += _restaurar(p, zona)
    return total


def guardado(p, ident):
    if not ER.disponible(p):
        return False
    if ident == "internet_municipal":
        return P.activo(p) and ER.zona(p, crear=False).get("proveedores", {}).get("velocidad") == -1
    d = CU._leer(p)
    if ident in MAPA:
        return bool(CU.activo(p) and d.get("propiedad") and d.get(MAPA[ident]))
    propios = d.get("equipos_propios", {})
    return bool(CU.mantenimiento(p) and propios and all(propios.values()))


def motivo(p, ident):
    if (not ER.disponible(p) or not espiritu_estado.puede_actuar(p) or p.transicion or p.jus_preso()
            or p.mundo.tipo == "recinto" or getattr(p, "_combate_interior", None)):
        return tr("Vuelve al mapa y activa los servicios urbanos.")
    if ident == "internet_municipal":
        if not P.gobierno(p) or "internet" not in P.sectores(p) or P.gratuito(p, "internet"):
            return tr("Necesitas la alcaldía y acceso a Internet. Elige la velocidad antes de financiar el día.")
    elif not CU.mantenimiento(p):
        return tr("Activa el mantenimiento de la ciudad.")
    elif ident in MAPA and (not MC.disponible(p) or not CU._leer(p).get("propiedad")):
        return tr("Compra primero la infraestructura de este mapa en la alcaldía.")
    elif ident == "blindaje_equipos" and not CU._leer(p).get("equipos_propios"):
        return tr("Compra primero un equipo en Canteras, minas, petróleo y gas.")
    return ""


def alternar(p, t):
    ident = t["id"]
    fallo = p.trucos_motivo(t) or motivo(p, ident)
    if fallo:
        p.app.son("error")
        return fallo
    encender = not guardado(p, ident)
    if ident in MAPA:
        return MC.alternar(p, MAPA[ident])
    if ident == "internet_municipal":
        cuenta = P.cuenta(p)
        opciones = {v for _, v in P.ofertas(p, "internet")}
        anterior = cuenta.get("velocidad_anterior")
        if anterior not in opciones:
            anterior = max((v for v in opciones if v <= 1000000), default=20)
        if not P.fijar_velocidad(p, -1 if encender else anterior):
            return tr("No se puede cambiar la velocidad municipal.")
    else:
        propios = CU.datos(p)["equipos_propios"]
        for k in propios:
            propios[k] = encender
            if encender:
                CU.reparar(p, k)
        if encender:
            p.trucos_usar()
    p.son("truco_activar" if encender else "truco_desactivar", cat="interfaz")
    texto = tr("{nombre}: puesto.") if encender else tr("{nombre}: quitado.")
    return texto.format(nombre=t["nombre"])
