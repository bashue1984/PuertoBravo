"""Formulario de las vidas y familias históricas."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["etapa_trayecto"] = {
        "titulo": tr("Etapa de un contrato histórico"),
        "resumen": lambda d: d.get("tarea", ""),
        "campos": [
            dict(k="zona", e=tr("Zona del vehículo"), t="texto", req=True),
            dict(k="tarea", e=tr("Tarea en esa zona"), t="texto", req=True),
        ],
    }
    esquemas["trayecto_historico"] = {
        "titulo": tr("Contrato histórico de transporte"),
        "resumen": lambda d: str(d.get("anio", "")),
        "campos": [
            dict(k="anio", e=tr("Año del contrato"), t="entero", minimo=1913, maximo=1928, req=True),
            dict(k="modelo", e=tr("Identificador del modelo de vehículo"), t="texto", req=True),
            dict(k="tipo", e=tr("Tipo de interior del vehículo"), t="opcion", req=True,
                 ops=[("crucero", tr("Crucero de pasajeros")), ("tren", tr("Tren de pasajeros o mercancías")),
                      ("cochera", tr("Vehículo de carretera")), ("carga", tr("Avión de carga")),
                      ("barco", tr("Embarcación de trabajo"))]),
            dict(k="paga", e=tr("Paga del contrato"), t="entero", minimo=1, maximo=1000000, req=True),
            dict(k="pasos", e=tr("Tres etapas del contrato"), t="lista", req=True,
                 sub="etapa_trayecto", como_pares=("zona", "tarea")),
            dict(k="titular", e=tr("Titular del periódico"), t="texto", req=True),
        ],
    }
    ayuda = tr("Escribe tres líneas. Una tarea por parada y el desenlace.")
    esquemas["servicio_historico"] = {
        "titulo": tr("Año del diario de guerra"),
        "resumen": lambda d: str(d.get("anio", "")),
        "campos": [
            dict(k="anio", e=tr("Año del diario de guerra"), t="entero", minimo=1914, maximo=1945, req=True),
            dict(k="mapa", e=tr("Escenario de servicio"), t="opcion", req=True,
                 ops=[("puerto", tr("Puerto de New Calder")), ("via", tr("Ferrocarril de campaña"))]),
            dict(k="titular", e=tr("Noticia del año"), t="texto", req=True),
            dict(k="civil", e=tr("Servicio civil"), t="textos", ayuda=ayuda, req=True),
            dict(k="combatiente", e=tr("Servicio combatiente"), t="textos", ayuda=ayuda, req=True),
            dict(k="paga", e=tr("Paga del servicio"), t="entero", minimo=1, maximo=1000000, req=True),
            dict(k="cupos", e=tr("Cupones de racionamiento"), t="entero", minimo=0, maximo=100, req=True,
                 ayuda=tr("Cero para comprar sin cartilla.")),
            dict(k="alimento", e=tr("Alimento disponible"), t="texto", req=True),
        ],
    }
    esquemas["historica"] = {
        "titulo": tr("Vidas y familia de 1929"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="edad", e=tr("Edad inicial de la persona histórica"), t="entero", minimo=18, maximo=1000000),
            dict(k="dias_obra", e=tr("Días de construcción"), t="entero", minimo=0, maximo=1000000),
            dict(k="precio_obra", e=tr("Precio de la construcción"), t="entero", minimo=0, maximo=1000000),
            dict(k="dias_gestacion", e=tr("Días de gestación"), t="entero", minimo=0, maximo=1000000),
            dict(k="afinidad_cita", e=tr("Afinidad por paseo"), t="entero", minimo=0, maximo=100),
            dict(k="afinidad_pareja", e=tr("Afinidad para acordar una pareja"), t="entero", minimo=70, maximo=100),
            dict(k="minutos_cita", e=tr("Minutos por paseo"), t="entero", minimo=0, maximo=1000000),
            dict(k="afinidad_inicial", e=tr("Afinidad inicial"), t="entero", minimo=0, maximo=100),
            dict(k="edad_padres_futuro", e=tr("Edad inicial de progenitores sin registro anterior"), t="entero", minimo=18, maximo=1000000),
            dict(k="distancia_lugar", e=tr("Distancia de interacción"), t="entero", minimo=0, maximo=1000000),
            dict(k="nombres_pareja_m", e=tr("Nombres de pareja femenina"), t="textos"),
            dict(k="nombres_pareja_h", e=tr("Nombres de pareja masculina"), t="textos"),
            dict(k="apellidos_pareja", e=tr("Apellidos de la pareja"), t="textos"),
            dict(k="otros_nombres", e=tr("Nombres de los otros progenitores"), t="textos"),
            dict(k="otros_apellidos", e=tr("Apellidos de la otra familia"), t="textos"),
            dict(k="nombres_padres", e=tr("Nombres de progenitores futuros sin registro anterior"), t="textos"),
            dict(k="finales", e=tr("Finales completados que revelan la salida espiritual"), t="textos"),
            dict(k="lugares_hogar", e=tr("Solares familiares históricos"), t="textos"),
            dict(k="lugares_vecinos", e=tr("Casas de la otra familia"), t="textos"),
            dict(k="hospitales", e=tr("Hospitales históricos"), t="textos"),
            dict(k="trayectos", e=tr("Contratos de transporte de 1913 a 1928"), t="lista", sub="trayecto_historico"),
            dict(k="guerras", e=tr("Servicios de las dos guerras mundiales"), t="lista", sub="servicio_historico",
                 ayuda=tr("Una entrada por año de 1914 a 1918 y de 1939 a 1945.")),
        ],
    }
    secciones.append(("historica", tr("Vidas y familia de 1929"), "historica"))
