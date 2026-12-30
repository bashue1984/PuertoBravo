"""Equilibrio del mantenimiento y las obras públicas."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Mantenimiento de la ciudad")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="reglas")]
    for k, nombre, inicial, limite in (
        ("deterioro", tr("Desgaste diario"), 1, 100),
        ("cupo", tr("Instalaciones por cuadrilla"), 40, 10000),
        ("umbral", tr("Revisar por debajo de esta condición o al alcanzarla"), 70, 99),
        ("precio_mapa", tr("Precio de compra de la localidad"), 150000, 1000000000),
        ("tarifa", tr("Coste por punto de reparación"), 2, 10000),
        ("radio", tr("Radio de los daños"), 12, 250),
        ("dano_choque", tr("Daños por choque"), 15, 100),
        ("dano_explosion", tr("Daños por explosión"), 35, 100),
        ("dano_fauna", tr("Daños por estampida"), 12, 100),
        ("paso_averia", tr("Velocidad en vía deteriorada, en porcentaje"), 25, 100),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=limite, req=True, defecto=inicial))
    esquemas["conservacion_local"] = dict(titulo=titulo, campos=campos)
    secciones.append(("conservacion_urbana", titulo, "conservacion_local"))
