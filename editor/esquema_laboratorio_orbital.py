"""Precios, duración y potencia de los sistemas de Meridiano."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True)]
    for k, nombre in (
        ("programa", tr("Piezas para el programa")),
        ("nova", tr("Coste de la nova")),
        ("sintesis", tr("Coste de la síntesis")),
        ("cantidad", tr("Unidades por recurso")),
        ("reparacion", tr("Coste de la reparación")),
        ("cura", tr("Reparación del traje")),
        ("eco", tr("Coste de la reconstrucción")),
        ("apoyo", tr("Daño de apoyo")),
        ("frio", tr("Coste de la criogénesis")),
        ("hielo", tr("Turnos de congelación")),
        ("reposo", tr("Turnos de suspensión")),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=100, req=True))
    titulo = tr("Tecnología de Meridiano")
    esquemas["laboratorio_orbital"] = dict(titulo=titulo, resumen=lambda d: d.get("id", ""), campos=campos)
    secciones.append(("laboratorio_orbital", titulo, "laboratorio_orbital"))
