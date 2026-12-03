"""Esquema del editor para «Tu banda y tu placa» (1.8.3; data/datos/foro_banda.json; juego/foro_banda.py y sus módulos):
el precio de la protección y sus niveles, prestar vehículos (clases y destinos), las tareas a varios, el antiguo dueño de los
locales y sus caracteres, la reserva de la policía con sus encargos, los avisos que suben y la duración del día."""
import re

from juego.i18n import tr
from juego import proteccion_barrios, prestamo_vehiculos, tareas_grupo, antiguo_dueno, reserva_policia, duracion_dia


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_P = tr("Por ciento.")
_E = tr("En euros.")
_H = tr("Horas del reloj del juego.")
_D = tr("Días del juego.")
_L = tr("Puntos de lealtad, de 0 a 100.")

# clave: (etiqueta, ayuda, mínimo, máximo)
_NUM = {
    "proteccion_barrios": {
        "suaves_pct": (tr("Con consecuencias suaves, cuánto pesan"), _P, 0, 100),
        "duras_pct": (tr("Con consecuencias duras, cuánto pesan"), _P, 100, 500),
        "queja_lealtad": (tr("Lealtad del barrio que se pierde con cada queja"), _L, 0, 100),
        "cierre_pct": (tr("Lo que da de menos el barrio por cada negocio cerrado"), _P, 0, 100),
        "cierres_max": (tr("Negocios cerrados, como mucho, en un barrio"), "", 0, 20),
        "reabre_dias": (tr("Días que tarda en reabrir un negocio con un precio justo"), _D, 1, 60),
        "denuncia_multa": (tr("Multa por una denuncia de extorsión"), _E, 0, 100000),
        "revuelta_lealtad": (tr("Por debajo de esta lealtad del barrio, puede rebelarse"), _L, 0, 100),
        "revuelta_dias": (tr("Días que dura una revuelta"), _D, 1, 30),
        "alianza_lealtad": (tr("Por debajo de esta lealtad, otra banda se alía con el barrio"), _L, 0, 100),
        "alianza_fuerza": (tr("Fuerza que gana la banda que se alía"), "", 0, 100),
        "alianza_lealtad_resta": (tr("Lealtad del barrio que se pierde con la alianza"), _L, 0, 100),
        "rep_revuelta": (tr("Fama que pierdes con una revuelta"), "", 0, 100),
        "cantidad_max": (tr("Cantidad exacta, como mucho, por barrio y día"), _E, 1, 1000000),
        "banda_todos_pct": (tr("Lo que cuenta para tu banda cada barrio de más"), tr("La lealtad de la banda cambia por el precio medio: cada barrio de más cuenta este tanto por ciento."), 0, 100),
    },
    "prestamo_vehiculos": {
        "dias": (tr("Días que tarda en volver"), _D, 1, 14),
        "comision_pct": (tr("Parte que se queda quien hace el viaje"), _P, 0, 100),
        "control_pct": (tr("Probabilidad de un control de policía"), _P, 0, 100),
        "accidente_pct": (tr("Probabilidad de un accidente"), _P, 0, 100),
        "fuga_lealtad": (tr("Por debajo de esta lealtad, se puede escapar"), _L, 0, 100),
        "fuga_pct": (tr("Probabilidad de que se escape, con poca lealtad"), _P, 0, 100),
        "dano_min": (tr("Daño del vehículo en un accidente, como poco"), _P, 0, 100),
        "dano_max": (tr("Daño, como mucho"), _P, 0, 100),
        "perdida_accidente_pct": (tr("Mercancía que se pierde en un accidente"), _P, 0, 100),
        "lealtad_bien": (tr("Lealtad que gana si sale bien"), _L, 0, 100),
        "merito": (tr("Mérito que gana si sale bien"), "", 0, 100),
        "riesgo_bajo_pct": (tr("Con riesgo bajo, cuánto riesgo queda"), _P, 0, 100),
        "riesgo_alto_pct": (tr("Con riesgo alto, cuánto riesgo hay"), _P, 100, 500),
        "ganancia_minima_pct": (tr("Lo que vale la mercancía allí, como poco"), tr("Por ciento de su precio en la calle de aquí."), 1, 1000),
    },
    "tareas_grupo": {
        "aviso_marcados": (tr("Desde cuántos marcados te lo recuerda al confirmar"), "", 0, 100),
    },
    "antiguo_dueno": {
        "fama_amenaza": (tr("Fama con la que una amenaza ya asusta"), tr("De 0 a 100."), 0, 100),
        "azar_amenaza": (tr("Lo que el azar mueve una amenaza"), tr("Puntos de rencor, arriba o abajo."), 0, 100),
        "silencio_pct": (tr("Lo que pide por su silencio"), tr("Por ciento de lo que vale el local."), 0, 100),
        "silencio_rencor": (tr("Rencor que baja al pagarle"), "", 0, 100),
        "silencio_dias": (tr("Días que no denuncia tras pagarle"), _D, 0, 365),
        "susto_horas": (tr("Horas que pasan al darle un susto"), _H, 0, 24),
        "susto_policia": (tr("Probabilidad de que te pillen en el susto"), _P, 0, 100),
        "susto_botin_min": (tr("Lo que le sacas en el susto, como poco"), _E, 0, 100000),
        "susto_botin_max": (tr("Lo que le sacas, como mucho"), _E, 0, 100000),
        "susto_delito": (tr("Estrellas de búsqueda si te pillan"), "", 0, 5),
        "trabajo_rencor": (tr("Rencor que baja si acepta trabajo"), "", 0, 100),
        "parte_rencor": (tr("Rencor que baja si acepta una parte"), "", 0, 100),
        "rechazo_rencor": (tr("Rencor que sube si te dice que no"), "", 0, 100),
        "pandilleros_rencor": (tr("Desde este rencor, tiene pandilleros"), tr("De 0 a 100."), 0, 100),
        "pandilleros_n": (tr("Cuántos pandilleros"), "", 1, 10),
        "pandilleros_salud": (tr("Salud de cada pandillero"), "", 10, 500),
        "pandilleros_rencor_baja": (tr("Rencor que baja al acabar con ellos"), "", 0, 100),
        "multa_pct": (tr("Parte del local que se pide de multa si denuncia"), _P, 0, 100),
        "visita_horas": (tr("Horas que pasan en una visita"), _H, 0, 24),
        "denuncia_pocas_pct": (tr("Con pocas denuncias, cuántas quedan"), _P, 0, 100),
        "denuncia_muchas_pct": (tr("Con muchas denuncias, cuántas hay"), _P, 100, 500),
    },
    "reserva_policia": {
        "rango_minimo": (tr("Rango de agente para entrar en la reserva"), tr("Desde 0, agente en prácticas."), 0, 10),
        "ciudadania_minima": (tr("Sin ser agente, relación con la policía para entrar"), tr("Tu ciudadanía, de 0 a 100, viviendo honradamente."), 0, 100),
        "prob_pocos": (tr("Probabilidad cada día de un encargo, con pocos"), _P, 0, 100),
        "prob_normal": (tr("Probabilidad cada día, con normal"), _P, 0, 100),
        "prob_muchos": (tr("Probabilidad cada día, con muchos"), _P, 0, 100),
        "hora_min": (tr("Hora, como pronto, de la llamada"), tr("De 0 a 23."), 0, 23),
        "hora_max": (tr("Hora, como tarde, de la llamada"), tr("De 0 a 23."), 0, 23),
        "caduca_horas": (tr("Horas para aceptar el encargo"), _H, 1, 48),
        "placa_bono": (tr("Lo que sube la paga cada placa"), _P, 0, 500),
        "placa_bono_max": (tr("Lo que sube la paga, como mucho"), _P, 0, 1000),
        "ciudadania_cumplido": (tr("Ciudadanía que ganas con cada encargo cumplido"), "", 0, 100),
        "fallos_baja": (tr("Fallos seguidos con los que te dan de baja"), tr("Con cero, nunca."), 0, 20),
    },
    "avisos_progreso": {
        "cada": (tr("Avisos resueltos para subir de nivel"), "", 1, 100),
        "nivel_max": (tr("Nivel, como mucho"), "", 0, 50),
        "paga_por_nivel": (tr("Lo que sube la paga cada nivel"), _P, 0, 100),
        "plazo_por_nivel": (tr("Lo que baja el plazo para llegar cada nivel"), _P, 0, 50),
        "plazo_minimo_pct": (tr("Plazo, como poco"), tr("Por ciento del plazo de siempre."), 10, 100),
        "extra_cada": (tr("Niveles para un atracador de más"), tr("Con cero, nunca hay más."), 0, 50),
        "extra_max": (tr("Atracadores de más, como mucho"), "", 0, 10),
        "suave_pct": (tr("Con más despacio, cuánto se nota"), _P, 1, 100),
    },
    "duracion_dia": {
        "corto": (tr("Minutos reales del día corto"), "", 5, 1440),
        "normal": (tr("Minutos reales del día normal"), tr("El de siempre, 48."), 5, 1440),
        "largo": (tr("Minutos reales del día largo"), "", 5, 1440),
        "muy_largo": (tr("Minutos reales del día muy largo"), "", 5, 1440),
        "minimo": (tr("A tu gusto, como poco"), "", 5, 1440),
        "maximo": (tr("A tu gusto, como mucho"), "", 5, 1440),
    },
}
_DECIMALES = {"ciudadania_cumplido"}

_FR = tr("Una por línea; se dice una al azar.")
_LISTAS = {
    "placas": tr("Una por línea: encargos cumplidos, un igual y el nombre de la placa: 5=la placa especial de plata."),
    "personas": tr("Una por línea: nombres de la gente de los encargos."),
}


def _ajuste(mod, aj, seccion):
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, ayuda, minimo, maximo = _NUM[seccion][k]
        ent = k not in _DECIMALES
        campos.append(c(k, e, "entero" if ent else "decimal", ayuda, minimo=minimo, maximo=maximo, defecto=int(serie) if ent else serie))
    for k in aj._l:
        if k in _LISTAS:
            campos.append(c(k, k.replace("_", " ").capitalize(), "textos", _LISTAS[k], grupo=tr("Frases y listas")))
        else:
            h = ", ".join(sorted(set(re.findall(r"\{\w+\}", " ".join(aj._l[k])))))
            campos.append(c(k, k[len("frases_"):].replace("_", " ").capitalize() if k.startswith("frases_") else k, "textos",
                            _FR + (" " + tr("Huecos: ") + h + "." if h else ""), grupo=tr("Frases y listas")))
    return campos


def _resumen_ajuste(d):
    return tr("Números y frases")


_PESO = tr("Por ciento sobre lo de serie: 100 es igual, 200 el doble.")
ESQUEMAS = {
    "ajuste_proteccion_barrios": {"titulo": tr("Precio de la protección: números y frases"), "resumen": _resumen_ajuste,
                                  "campos": _ajuste(proteccion_barrios, proteccion_barrios.AJ, "proteccion_barrios")},
    "nivel_proteccion": {"titulo": tr("Un nivel de precio de la protección"), "resumen": lambda d: f"{d.get('nombre', d.get('id', '?'))}: {d.get('pct', 100)} %", "campos": [
        c("id", tr("Identificador"), req=True, ayuda=tr("baja, normal, alta, abusiva u otro nuevo.")),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("Como se dice en el menú, en minúscula: abusiva.")),
        c("pct", tr("Lo que se cobra"), "entero", tr("Por ciento del tributo de siempre del barrio: 100 es lo normal."), minimo=1, maximo=1000, defecto=100),
        c("barrio", tr("Lealtad del barrio cada día"), "decimal", tr("Lo que sube o, en negativo, baja."), minimo=-50, maximo=50, defecto=0),
        c("banda", tr("Lealtad de tu banda cada día"), "decimal", tr("Lo que sube o, en negativo, baja."), minimo=-50, maximo=50, defecto=0),
        c("queja", tr("Probabilidad de quejas cada día"), "decimal", _P, minimo=0, maximo=100, defecto=0),
        c("cierre", tr("Probabilidad de que cierre un negocio"), "decimal", _P, minimo=0, maximo=100, defecto=0),
        c("denuncia", tr("Probabilidad de una denuncia"), "decimal", _P, minimo=0, maximo=100, defecto=0),
        c("alianza", tr("Probabilidad de que otra banda se alíe con el barrio"), "decimal", _P, minimo=0, maximo=100, defecto=0),
        c("revuelta", tr("Probabilidad de revuelta, con poca lealtad"), "decimal", _P, minimo=0, maximo=100, defecto=0),
        c("desc", tr("Descripción"), ayuda=tr("Lo que se dice al elegirlo.")),
    ]},
    "ajuste_prestamo_vehiculos": {"titulo": tr("Prestar vehículos: números y frases"), "resumen": _resumen_ajuste,
                                  "campos": _ajuste(prestamo_vehiculos, prestamo_vehiculos.AJ, "prestamo_vehiculos")},
    "clase_prestamo": {"titulo": tr("Una clase de vehículo para llevar mercancía"), "resumen": lambda d: f"{d.get('id', '?')}: {d.get('nombre', '')}", "campos": [
        c("id", tr("Identificador"), "opcion", tr("Por tierra, por mar o por aire."), req=True,
          ops=[("tierra", tr("Por carretera")), ("barco", tr("Por mar")), ("aire", tr("Por aire"))]),
        c("nombre", tr("Nombre"), ayuda=tr("En minúscula: por carretera.")),
        c("carga", tr("Gramos que caben"), "entero", "", minimo=1, maximo=100000, defecto=40),
        c("ganancia_pct", tr("Lo que se gana"), "entero", _PESO, minimo=1, maximo=1000, defecto=100),
        c("control_pct", tr("Riesgo de control"), "entero", _PESO, minimo=0, maximo=1000, defecto=100),
        c("accidente_pct", tr("Riesgo de accidente"), "entero", _PESO, minimo=0, maximo=1000, defecto=100),
    ]},
    "localidad_prestamo": {"titulo": tr("Una localidad adonde llevar mercancía"), "resumen": lambda d: f"{d.get('mapa', '?')}: {d.get('ganancia_pct', 130)} %", "campos": [
        c("mapa", tr("Localidad"), req=True, ayuda=tr("El identificador del mapa: san_lucero, monteferro, isla_tortuga...")),
        c("ganancia_pct", tr("Lo que vale allí la mercancía"), "entero", tr("Por ciento de su precio en la calle de aquí."), minimo=1, maximo=1000, defecto=130),
        c("control_pct", tr("Riesgo de control"), "entero", _PESO, minimo=0, maximo=1000, defecto=100),
        c("solo", tr("Solo se llega"), "textos", tr("Una por línea: tierra, barco o aire. Vacío, con cualquiera.")),
    ]},
    "ajuste_tareas_grupo": {"titulo": tr("Tareas a varios: números y frases"), "resumen": _resumen_ajuste,
                            "campos": _ajuste(tareas_grupo, tareas_grupo.AJ, "tareas_grupo")},
    "ajuste_antiguo_dueno": {"titulo": tr("El antiguo dueño: números y frases"), "resumen": _resumen_ajuste,
                             "campos": _ajuste(antiguo_dueno, antiguo_dueno.AJ, "antiguo_dueno")},
    "caracter_dueno": {"titulo": tr("Un carácter de antiguo dueño"), "resumen": lambda d: d.get("nombre", d.get("id", "?")), "campos": [
        c("id", tr("Identificador"), req=True),
        c("nombre", tr("Nombre"), req=True, ayuda=tr("En minúscula: cobarde.")),
        c("amenaza", tr("Cómo le cambia el rencor una amenaza"), "decimal", tr("Negativo, baja; positivo, sube."), minimo=-100, maximo=100, defecto=0),
        c("susto", tr("Cómo le cambia el rencor un susto"), "decimal", tr("Negativo, baja; positivo, sube."), minimo=-100, maximo=100, defecto=0),
        c("denuncia", tr("Probabilidad de que denuncie"), "decimal", _P, minimo=0, maximo=100, defecto=10),
        c("dinero", tr("Lo que multiplica lo que pide por su silencio"), "decimal", "", minimo=0.1, maximo=10, defecto=1.0),
        c("acepta", tr("Probabilidad de que acepte trabajo o una parte"), "decimal", _P, minimo=0, maximo=100, defecto=50),
    ]},
    "ajuste_reserva_policia": {"titulo": tr("Agente especial de reserva: números y frases"), "resumen": _resumen_ajuste,
                               "campos": _ajuste(reserva_policia, reserva_policia.AJ, "reserva_policia")},
    "encargo_especial": {"titulo": tr("Un encargo especial de la reserva"), "resumen": lambda d: f"{d.get('nombre', d.get('id', '?'))}: {d.get('paga', 0)} €", "campos": [
        c("id", tr("Identificador"), req=True),
        c("tipo", tr("Cómo se juega"), "opcion", "", req=True, ops=[("seguir", tr("Seguir a alguien")), ("vigilar", tr("Vigilar un sitio")),
                                                                  ("perseguir", tr("Perseguir un coche")), ("escoltar", tr("Acompañar a alguien"))]),
        c("nombre", tr("Nombre"), ayuda=tr("Con su artículo: Un seguimiento.")),
        c("paga", tr("Paga"), "entero", _E, minimo=0, maximo=100000, defecto=300),
        c("segundos", tr("Segundos de vigilancia"), "entero", tr("Solo para vigilar."), minimo=5, maximo=600, defecto=45),
        c("modelo", tr("Modelo del coche"), ayuda=tr("Solo para perseguir: sedan, deportivo...")),
        c("texto", tr("Lo que te dicen"), req=True, ayuda=tr("Huecos: {lugar}, {persona}, {destino}; [o|a] según seas hombre o mujer.")),
        c("resultado", tr("Al acabar"), ayuda=tr("Solo para vigilar.")),
    ]},
    "ajuste_avisos_progreso": {"titulo": tr("Los avisos de servicio que suben: números"), "resumen": _resumen_ajuste,
                               "campos": _ajuste(reserva_policia, reserva_policia.AJP, "avisos_progreso")},
    "ajuste_duracion_dia": {"titulo": tr("La duración del día: números"), "resumen": _resumen_ajuste,
                            "campos": _ajuste(duracion_dia, duracion_dia.AJ, "duracion_dia")},
}
SECCIONES = [("proteccion_barrios", tr("Precio de la protección: números y frases"), "ajuste_proteccion_barrios"),
             ("niveles_proteccion", tr("Precio de la protección: los niveles"), "nivel_proteccion"),
             ("prestamo_vehiculos", tr("Prestar vehículos: números y frases"), "ajuste_prestamo_vehiculos"),
             ("clases_prestamo", tr("Prestar vehículos: por tierra, mar y aire"), "clase_prestamo"),
             ("localidades_prestamo", tr("Prestar vehículos: los destinos"), "localidad_prestamo"),
             ("tareas_grupo", tr("Tareas a varios: números y frases"), "ajuste_tareas_grupo"),
             ("antiguo_dueno", tr("El antiguo dueño: números y frases"), "ajuste_antiguo_dueno"),
             ("caracteres_dueno", tr("El antiguo dueño: los caracteres"), "caracter_dueno"),
             ("reserva_policia", tr("Agente especial de reserva: números y frases"), "ajuste_reserva_policia"),
             ("encargos_especiales", tr("Agente especial de reserva: los encargos"), "encargo_especial"),
             ("avisos_progreso", tr("Los avisos de servicio que suben"), "ajuste_avisos_progreso"),
             ("duracion_dia", tr("La duración del día"), "ajuste_duracion_dia")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "avisos_familia"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
