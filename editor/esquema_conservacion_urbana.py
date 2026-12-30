"""Equilibrio del mantenimiento y las obras públicas."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    titulo = tr("Mantenimiento de la ciudad")
    campos = [dict(k="id", e=tr("Identificador"), t="texto", req=True, defecto="reglas")]
    for k, nombre, inicial, limite in (
        ("evacuacion", tr("Segundos para evacuar"), 30, 600),
        ("deterioro", tr("Desgaste diario"), 1, 100),
        ("cupo", tr("Instalaciones por cuadrilla"), 40, 10000),
        ("umbral", tr("Revisar por debajo de esta condición o al alcanzarla"), 70, 99),
        ("umbral_incendio", tr("Estado máximo con riesgo de incendio en la red"), 60, 99),
        ("riesgo_incendio", tr("Probabilidad diaria de incendio por avería, en porcentaje"), 2, 100),
        ("precio_equipo", tr("Precio de compra por equipo minero"), 3000, 1000000000),
        ("desgaste_turno", tr("Desgaste por turno de extracción o refino"), 2, 100),
        ("precio_mapa", tr("Precio de compra de la localidad"), 150000, 1000000000),
        ("tarifa", tr("Coste por punto de reparación"), 2, 10000),
        ("radio", tr("Radio de los daños"), 12, 250),
        ("radio_siniestro", tr("Radio de los daños de una explosión grave"), 120, 2000),
        ("potencia_siniestro", tr("Potencia mínima de una explosión grave"), 300, 10000),
        ("celdas_siniestro", tr("Celdas en llamas para un gran incendio"), 25, 10000),
        ("dano_choque", tr("Daños por choque"), 15, 100),
        ("dano_explosion", tr("Daños por explosión"), 35, 100),
        ("dano_fauna", tr("Daños por estampida"), 12, 100),
        ("paso_averia", tr("Velocidad en vía deteriorada, en porcentaje"), 25, 100),
    ):
        campos.append(dict(k=k, e=nombre, t="entero", minimo=1, maximo=limite, req=True, defecto=inicial))
    esquemas["conservacion_local"] = dict(titulo=titulo, campos=campos)
    secciones.append(("conservacion_urbana", titulo, "conservacion_local"))
