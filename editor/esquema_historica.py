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
    esquemas["viajero_epoca"] = {
        "titulo": tr("Viajero de época"), "resumen": lambda d: d.get("nombre", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True,
                 ayuda=tr("Identificador del sendero, año del capítulo, frente o refugio.")),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="parada", e=tr("Número de parada"), t="entero", minimo=1, maximo=9, req=True),
            dict(k="lugar", e=tr("Lugar de espera"), t="opcion", req=True,
                 ops=[("interior", tr("Dentro del edificio")), ("aire", tr("Al aire libre"))]),
            dict(k="espera", e=tr("Segundos en la parada"), t="entero", minimo=1, maximo=60, req=True),
        ],
    }
    esquemas["paisaje_epoca"] = {
        "titulo": tr("Sendero climático"), "resumen": lambda d: d.get("nombre", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="descripcion", e=tr("Descripción"), t="texto", req=True),
            dict(k="filas", e=tr("Plano de 0 a 3"), t="textos", req=True),
            dict(k="paradas", e=tr("Tres paradas"), t="textos", req=True),
            dict(k="relatos", e=tr("Tres relatos"), t="textos", req=True),
            dict(k="suelo", e=tr("Suelo"), t="opcion", req=True,
                 ops=[("arena", tr("Arena")), ("hierba", tr("Hierba")), ("muelle", tr("Muelle"))]),
            dict(k="ambiente", e=tr("Sonido de llegada"), t="texto", req=True),
        ],
    }
    esquemas["viaje_historico"] = {
        "titulo": tr("Viajes por la historia"), "resumen": lambda d: d.get("nombre", ""),
        "campos": [
            dict(k="anio", e=tr("Año inicial"), t="entero", minimo=-250000000, maximo=1945, req=True),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="descripcion", e=tr("Descripción"), t="texto", req=True),
            dict(k="filas", e=tr("Plano de 0 a 3"), t="textos", req=True),
            dict(k="paradas", e=tr("Tres paradas"), t="textos", req=True),
            dict(k="relatos", e=tr("Tres relatos"), t="textos", req=True),
            dict(k="acciones", e=tr("Tres decisiones"), t="textos", req=True),
            dict(k="expedicion", e=tr("Tipo de expedición"), t="opcion", ops=[
                ("valle", tr("Exploración de fauna")), ("glaciacion", tr("Glaciación")), ("supererupcion", tr("Supererupción"))]),
            dict(k="raciones", e=tr("Raciones iniciales de la expedición"), t="entero", minimo=1, maximo=30),
            dict(k="especies", e=tr("Tres especies locales, por identificador"), t="textos"),
            dict(k="sonidos", e=tr("Tres sonidos de llegada"), t="textos"),
            dict(k="hallazgo", e=tr("Hallazgo del cuaderno de campo"), t="texto"),
            dict(k="rescate", e=tr("Rescate opcional en la segunda parada"), t="texto"),
            dict(k="provisiones", e=tr("Relato al recuperar una ración"), t="texto"),
        ],
    }
    esquemas["cuidados_epoca"] = {
        "titulo": tr("Cuidados y refugios"), "resumen": lambda d: str(d.get("anio", "")),
        "campos": [
            dict(k="anio", e=tr("Año inicial"), t="entero", minimo=1914, maximo=1945, req=True),
            dict(k="acto", e=tr("Acto comunitario"), t="texto", req=True),
            dict(k="culto", e=tr("Descripción del acto"), t="texto", req=True),
            dict(k="visita", e=tr("Visita al sanatorio"), t="texto", req=True),
            dict(k="sala", e=tr("Relato de la visita"), t="texto", req=True),
            dict(k="paciente", e=tr("Paciente"), t="texto", req=True),
            dict(k="testigo", e=tr("Testigo"), t="texto", req=True),
        ],
    }
    esquemas["arma_asedio"] = {
        "titulo": tr("Arco y armas de asedio"), "resumen": lambda d: d.get("nombre", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="opcion", req=True,
                 ops=[("hist_arco", tr("Arco de caza")), ("hist_balista", tr("Balista")),
                      ("hist_catapulta", tr("Catapulta")), ("hist_trabuquete", tr("Trabuquete"))]),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="desc", e=tr("Descripción"), t="texto", req=True),
            dict(k="unidad", e=tr("Cómo se dice su munición"), t="texto", req=True,
                 ayuda=tr("En singular y en plural, separados por una barra: granada|granadas, cohete|cohetes. Vacío, bala|balas.")),
            dict(k="dano", e=tr("Daño"), t="entero", minimo=1, maximo=1000, req=True),
            dict(k="alcance", e=tr("Alcance en metros"), t="entero", minimo=1, maximo=1000, req=True),
            dict(k="cadencia", e=tr("Segundos entre ataques"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="precision", e=tr("Precisión, de 0 a 1"), t="decimal", minimo=0, maximo=1, req=True),
            dict(k="ruido", e=tr("Ruido, de 0 a 3"), t="entero", minimo=0, maximo=3, req=True),
            dict(k="balas", e=tr("Proyectiles de reserva por lote"), t="entero", minimo=1, maximo=1000, req=True),
            dict(k="precio", e=tr("Precio"), t="entero", minimo=1, maximo=1000000, req=True),
            dict(k="precio_balas", e=tr("Precio de la munición"), t="entero", minimo=1, maximo=1000000, req=True),
        ],
    }
    esquemas["hechizo_historico"] = {
        "titulo": tr("Hechizo"), "resumen": lambda d: d.get("nombre", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="opcion", req=True,
                 ops=[("magia_sutura", tr("Sutura de luz")), ("magia_paso", tr("Paso de niebla")),
                      ("magia_rayo", tr("Rayo de tormenta")), ("magia_cataclismo", tr("Cataclismo de cristal")),
                      ("magia_cosecha", tr("Cosecha de estrellas")), ("magia_circulo", tr("Círculo de vida")),
                      ("magia_guardia", tr("Guardia de las sombras"))]),
            dict(k="nombre", e=tr("Nombre"), t="texto", req=True),
            dict(k="fuerza", e=tr("Salud, metros de salto o daño"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="alcance", e=tr("Alcance del rayo o del cataclismo en metros"), t="entero", minimo=1, maximo=100),
            dict(k="radio", e=tr("Radio del hechizo en metros"), t="entero", minimo=1, maximo=100),
            dict(k="maximo", e=tr("Máximo de blancos o sombras"), t="entero", minimo=1, maximo=100),
            dict(k="intervalo", e=tr("Segundos entre ataques de las sombras"), t="entero", minimo=1, maximo=100),
            dict(k="duracion", e=tr("Segundos que dura la guardia"), t="entero", minimo=1, maximo=100),
            dict(k="coste", e=tr("Coste en concentración"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="cadencia", e=tr("Segundos entre hechizos"), t="entero", minimo=1, maximo=100, req=True),
            dict(k="lugares", e=tr("Lugares de descubrimiento"), t="textos"),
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
            dict(k="asedio", e=tr("Arco y armas de asedio"), t="lista", sub="arma_asedio"),
            dict(k="hechizos", e=tr("Grimorio"), t="lista", sub="hechizo_historico"),
            dict(k="viajes", e=tr("Rutas de otras épocas"), t="lista", sub="viaje_historico"),
            dict(k="viajeros_epocas", e=tr("Viajeros de época"), t="lista", sub="viajero_epoca"),
            dict(k="paisajes", e=tr("Senderos y climas"), t="lista", sub="paisaje_epoca"),
            dict(k="cuidados", e=tr("Cuidados y refugios"), t="lista", sub="cuidados_epoca"),
            dict(k="trayectos", e=tr("Contratos de transporte de 1913 a 1928"), t="lista", sub="trayecto_historico"),
            dict(k="guerras", e=tr("Servicios de las dos guerras mundiales"), t="lista", sub="servicio_historico",
                 ayuda=tr("Una entrada por año de 1914 a 1918 y de 1939 a 1945.")),
        ],
    }
    secciones.append(("historica", tr("Vidas y familia de 1929"), "historica"))
