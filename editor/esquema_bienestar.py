"""Parámetros ficticios de salud y servicios financiados por el fondo público."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    campos = lambda: [dict(k="id", e=tr("Identificador"), t="texto", req=True)]
    salud = campos() + [
        dict(k=k, e=tr(e), t="decimal", minimo=0, maximo=100)
        for k, e in (("genetica_pct", "Predisposición genética, porcentaje"),
                     ("discapacidad_nacer_pct", "Discapacidad de nacimiento por tipo, porcentaje"),
                     ("discapacidad_anual_pct", "Discapacidad adquirida por tipo y año, porcentaje"),
                     ("movilidad_nivel_pct", "Reducción de movilidad por nivel, porcentaje"),
                     ("estres_nivel_pct", "Aumento de estrés por nivel, porcentaje"),
                     ("fumadores_pct", "Fumadores adultos, porcentaje"),
                     ("colilla_encendida_pct", "Vecinos que abandonan restos encendidos en el campo, porcentaje"),
                     ("compra_inflamable_pct", "Compra de alcohol o sustancias en comercios por vecinos adultos, porcentaje"),
                     ("limite_combate", "Severidad que impide combatir"))]
    salud += [dict(k=k, e=tr(e), t="entero", minimo=0, maximo=1000000)
              for k, e in (("tabaco_precio", "Precio del tabaco"), ("tratamiento_precio", "Precio de tratamiento"),
                           ("tratamiento_dias", "Días de alivio por tratamiento"))]
    esquemas["salud_social"] = dict(titulo=tr("Salud social ficticia"), resumen=lambda d: d.get("id", ""), campos=salud)
    enfermedad = campos() + [dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
                            dict(k="nombre_en", e=tr("Nombre en inglés"), t="texto")]
    enfermedad += [dict(k=k, e=tr(e), t="decimal", minimo=0, maximo=mx)
                   for k, e, mx in (("edad_min", "Edad mínima", 150), ("riesgo", "Riesgo diario, porcentaje", 100),
                                    ("dias", "Días hasta complicación grave", 100000),
                                    ("movilidad", "Factor de movilidad", 1), ("dolor", "Dolor diario", 100))]
    enfermedad += [dict(k=k, e=tr(e), t="si_no")
                   for k, e in (("cronica", "Crónica"), ("genetica", "Genética y curable en hospital"),
                                ("tabaco", "Riesgo aumenta con el tabaco"), ("grave", "Puede causar muerte natural"))]
    esquemas["afeccion_social"] = dict(titulo=tr("Afección ficticia"), resumen=lambda d: d.get("nombre", ""), campos=enfermedad)
    bienestar = campos() + [
        dict(k=k, e=tr(e), t="entero", minimo=0, maximo=1000000000)
        for k, e in (("reserva_inicial", "Reserva inicial del mundo"), ("paro_diario", "Ayuda diaria de desempleo"),
                     ("patrimonio_maximo", "Ahorros máximos para recibir ayuda"), ("impuesto_npc", "Impuesto diario de trabajadores"),
                     ("consulta_capacidad", "Consultas por persona y fecha"), ("comida_mayor_capacidad", "Comidas por mayor y fecha"),
                     ("transporte_mayor_capacidad", "Viajes por mayor y fecha"))]
    esquemas["bienestar"] = dict(titulo=tr("Fondo público"), resumen=lambda d: d.get("id", ""), campos=bienestar)
    for clave, titulo, esquema in (("salud_social", tr("Salud social ficticia"), "salud_social"),
                                  ("afecciones_sociales", tr("Afecciones ficticias"), "afeccion_social"),
                                  ("bienestar", tr("Fondo público"), "bienestar")):
        secciones.append((clave, titulo, esquema))
