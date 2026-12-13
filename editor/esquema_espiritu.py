"""Edades y textos del alma y la reencarnación."""
from juego.i18n import tr


def aplicar(esquemas, secciones):
    esquemas["espiritu"] = {
        "titulo": tr("Alma y reencarnación"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="edad_nueva", e=tr("Edad del nuevo cuerpo"), t="entero", minimo=18, maximo=100),
            dict(k="edad_espiritu", e=tr("Edad de la forma espiritual completa"), t="entero", minimo=65, maximo=1000),
            dict(k="doblamientos", e=tr("Reencarnaciones hasta los valores ilimitados"), t="entero", minimo=1, maximo=10),
            dict(k="frases_entrada", e=tr("Entrada en espíritu"), t="textos"),
            dict(k="frases_revelacion", e=tr("Revelación de las vidas paralelas"), t="textos"),
            dict(k="frases_reencarnar", e=tr("Reencarnación; hueco: {edad}"), t="textos"),
        ],
    }
    secciones.append(("espiritu", tr("Alma y reencarnación"), "espiritu"))

    esquemas["espiritu_acciones"] = {
        "titulo": tr("Acciones del espíritu"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="intervalo", e=tr("Segundos entre efectos"), t="decimal", minimo=.01, maximo=3600),
            dict(k="radio", e=tr("Radio de presencia"), t="decimal", minimo=.1, maximo=100000),
            dict(k="por_paso", e=tr("Personas por intervalo"), t="entero", minimo=1, maximo=10000),
            dict(k="velocidad", e=tr("Velocidad de viaje"), t="decimal", minimo=.1, maximo=10000),
            dict(k="velocidad_correr", e=tr("Velocidad de viaje rápido"), t="decimal", minimo=.1, maximo=10000),
            dict(k="paso_manual", e=tr("Distancia por pulsación"), t="decimal", minimo=.01, maximo=1000),
            dict(k="giro", e=tr("Grados de giro"), t="decimal", minimo=.1, maximo=360),
            dict(k="terror_segundos", e=tr("Segundos hasta el terror fatal"), t="decimal", minimo=.01, maximo=3600),
            dict(k="miedo_segundos", e=tr("Duración del miedo"), t="decimal", minimo=.01, maximo=3600),
            dict(k="alivio", e=tr("Alivio del estrés"), t="decimal", minimo=0, maximo=100),
            dict(k="recarga", e=tr("Segundos entre ayudas"), t="decimal", minimo=.01, maximo=86400),
            dict(k="roles_ayuda", e=tr("Profesiones que reciben ánimo"), t="textos"),
            dict(k="lugares_ayuda", e=tr("Lugares donde se presta ayuda"), t="textos"),
        ],
    }
    secciones.append(("espiritu_acciones", tr("Acciones del espíritu"), "espiritu_acciones"))

    esquemas["posesion"] = {
        "titulo": tr("Posesión de cuerpos"),
        "resumen": lambda d: d.get("id", ""),
        "campos": [
            dict(k="id", e=tr("Identificador"), t="texto", req=True),
            dict(k="factor_correr", e=tr("Factor de velocidad al correr"), t="decimal", minimo=1, maximo=10),
            dict(k="gasto_correr", e=tr("Aliento gastado por segundo de carrera"), t="decimal", minimo=.01, maximo=100),
            dict(k="recuperar_aliento", e=tr("Aliento recuperado por segundo"), t="decimal", minimo=.01, maximo=100),
            dict(k="giro", e=tr("Grados de giro"), t="decimal", minimo=.1, maximo=360),
            dict(k="alcance_seleccion", e=tr("Distancia para seleccionar personas"), t="decimal", minimo=.1, maximo=1000),
        ],
    }
    secciones.append(("posesion", tr("Posesión de cuerpos"), "posesion"))
