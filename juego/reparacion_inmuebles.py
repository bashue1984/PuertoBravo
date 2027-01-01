"""Averías privadas que no aparecen en el registro municipal de conservación."""
from . import constructor, partida_local
from .i18n import tr


def reparar(p):
    """Cuenta cada local una vez, incluso si varias partes del juego registraron daños."""
    if not partida_local.local(p):
        return 0
    j = p.j
    cl = j.clientela
    reparados = set(j.desgaste.locales)
    j.desgaste.locales.clear()
    for lista in (cl.averias, cl.incendio):
        reparados.update(lista)
        lista.clear()

    # Si una llamada queda pendiente, al vencer vuelve a causar daños y gastos.
    for aviso in list(cl.avisos):
        if aviso.get("tipo") in ("averia", "incendio"):
            reparados.add(aviso["local"])
            p.sis.clientela._quitar(aviso, tr("Ya está arreglado."))

    for pid, proyecto in (j.constructor.get("proyectos") or {}).items():
        hecho = proyecto.get("hecho")
        if not hecho or not hecho.get("averias"):
            continue
        hecho["averias"].clear()
        lid = constructor.lid_de(pid)
        reparados.add(lid)
        # Un local ya colocado guarda el rendimiento diario, con las averías descontadas.
        lugar = p.lugares.get(lid)
        if lugar and lugar.tipo == "negocio":
            lugar.d["ingresos"] = constructor.ingresos(p, proyecto)
    return len(reparados)
