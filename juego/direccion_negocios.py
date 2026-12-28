"""Una política de gestión para la empresa, el local y su mostrador."""
from .i18n import tr

MANUAL = "direccion_sin_truco"


def oferta_mejora(p, l, e, comprar, *, local=False):
    """Una mejora automática puede cambiar el precio con el menú ya abierto."""
    j, nivel = p.j, e.get("nivel", 1)

    def confirmar():
        nonlocal nivel
        if p.j is not j or p.app.partida is not p:
            return
        if local:
            if j.locales.get(l.id) is not e or e.get("modo") != "propio":
                return
        elif j.empresa.get(l.id) is not e or l.id not in j.propiedades:
            return
        if e.get("nivel", 1) != nivel:
            nivel = e.get("nivel", 1)
            return p.decir(tr("El nivel ha cambiado. Revisa la siguiente mejora antes de pagar."), True)
        resultado = comprar()
        nivel = e.get("nivel", 1)
        return resultado

    return confirmar


def plantilla(e):
    return bool(e.get("encargado") or e.get("antiguo_propietario") or int(e.get("emp", 0) or 0) > 0)


def ampliar(e):
    return plantilla(e) or MANUAL in e


def revisar(e):
    """Al perder al último trabajador se conserva el horario si lo cubre el encargado."""
    if e.get("horario") == "ampliado" and not ampliar(e):
        e["horario"] = "normal"


def aplicar(p, e, propio):
    """El perfil manual viaja en el mismo registro que sus valores efectivos."""
    # Algunos guardados antiguos pasaron el identificador de horario por el
    # traductor de "precios normales". No volver a guardar la forma plural.
    for perfil in (e, e.get(MANUAL, {})):
        if perfil.get("horario") == "normales":
            perfil["horario"] = "normal"
        if perfil.get("precios") == "normal":
            perfil["precios"] = "normales"
    if propio and p.truco("negocios_preferidos"):
        if MANUAL not in e:
            e[MANUAL] = {"precios": e.get("precios", "normales"), "horario": e.get("horario", "normal")}
        e.update(precios="bajos", horario="ampliado")
    elif MANUAL in e:
        anterior = e.pop(MANUAL)
        e["precios"] = anterior.get("precios", "normales")
        e["horario"] = anterior.get("horario", "normal")
        revisar(e)
    return e


def empresa(p, l, e):
    aplicar(p, e, l.id in p.j.propiedades)
    mostrador = p.j.locales.get(l.id)
    if mostrador and mostrador.get("modo") == "comprado" and l.id in p.j.propiedades:
        # El mostrador guarda el género y las secciones, no una segunda política de precios.
        mostrador["precios"] = e["precios"]
    elif mostrador and mostrador.get("modo") == "propio":
        aplicar(p, mostrador, True)
    return e


def sincronizar(p):
    for lid in set(p.j.propiedades) | set(p.j.empresa):
        l = p.lugares.get(lid)
        if l is not None and (lid in p.j.empresa or p.truco("negocios_preferidos") and (l.tipo == "negocio" or l.get("ingresos", 0))):
            p.hon_emp(l)
    for e in p.j.locales.values():
        if isinstance(e, dict) and (e.get("modo") == "propio" or MANUAL in e):
            aplicar(p, e, e.get("modo") == "propio")


def precios(e):
    return {"bajos": tr("bajos"), "altos": tr("altos")}.get(e.get("precios"), tr("normales"))


def horario(e):
    return tr("ampliado") if e.get("horario") == "ampliado" else tr("normal")


def resumen(e):
    if MANUAL in e:
        return tr("El truco mantiene los precios bajos y el horario ampliado. Desactívalo para recuperar tus ajustes.")
    return tr("Precios {precios}. Horario {horario}.").format(precios=precios(e), horario=horario(e))


def avisar(p, e):
    if MANUAL not in e:
        return False
    p.decir(resumen(e), True)
    return True


def requisito():
    return tr("Para abrir más horas necesitas un encargado o al menos un empleado.")


def ayuda(e, porcentaje):
    if MANUAL in e:
        return resumen(e)
    return tr("El horario ampliado aumenta los ingresos un {porcentaje} por ciento. Basta con un encargado, incluido el antiguo propietario, o un empleado.").format(porcentaje=porcentaje)
