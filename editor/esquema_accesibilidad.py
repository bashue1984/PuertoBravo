"""Esquema del editor para las ayudas de accesibilidad de la 1.8.3 (data/datos/accesibilidad.json; juego/accesibilidad.py):
los números, las listas y las frases de la velocidad del juego, el tiempo de más, los minijuegos de reflejos y la prueba de
auriculares; y los perfiles de ayudas que ofrece el asistente del primer arranque."""
from juego.i18n import tr
from juego import accesibilidad


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_RIT = tr("Velocidad y tiempo")
_G_REF = tr("Reflejos")
_G_AUR = tr("Prueba de auriculares")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUMEROS = {
    "auriculares_metros": (tr("Metros a los que suena cada lado en la prueba de auriculares"), _G_AUR, tr("Cerca se oye claro; lejos, más flojo."), 1, 30),
    "auriculares_pausa": (tr("Segundos entre un lado y el siguiente al probar los cuatro seguidos"), _G_AUR, "", 0.5, 10),
    "velocidad_minima": (tr("Velocidad del juego más baja que se puede poner, por ciento"), _G_RIT, tr("Nunca más de 100: la velocidad solo baja."), 10, 100),
    "tiempo_maximo": (tr("Tiempo de más más alto que se puede poner, por ciento"), _G_RIT, tr("200 es el doble."), 100, 1000),
    "reflejos_medio_pct": (tr("Resultado de un minijuego que se resuelve solo, por ciento"), _G_REF, tr("50 es ni bien ni mal."), 0, 100),
}
_LISTAS = {
    "velocidades": (tr("Velocidades del juego que se ofrecen, por ciento"), tr("Una por línea, de 100 hacia abajo: 100, 90, 80, 70 y 60.")),
    "tiempos_extra": (tr("Tiempos de más que se ofrecen, por ciento"), tr("Uno por línea, de 100 hacia arriba: 100, 125, 150, 200 y 300.")),
    "minijuegos_solos": (tr("Minijuegos de reflejos que se pueden resolver solos"),
                         tr("Uno por línea: marinero (las voces del contramaestre y la estacha), laboratorio (la tanda del laboratorio) y pulsos (el pulso sin apuesta).")),
}
_FRASES = {"frases_resuelto": tr("Un minijuego se resuelve solo"), "frases_servidor": tr("En un servidor, la velocidad y el tiempo no se aplican"),
           "frases_amigos": tr("Con amigos, la velocidad no se aplica")}


def _campos_ajustes():
    aj = accesibilidad.AJ
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in aj._n.items():
        e, grupo, ayuda, minimo, maximo = _NUMEROS[k]
        campos.append(c(k, e, "decimal" if k == "auriculares_pausa" else "entero", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in aj._l:
        if k in _LISTAS:
            e, ayuda = _LISTAS[k]
            campos.append(c(k, e, "textos", ayuda, grupo=tr("Listas")))
        else:
            campos.append(c(k, _FRASES[k], "textos", tr("Una por línea; se dice una al azar."), grupo=tr("Frases")))
    return campos


_OPS = {
    "dificultad": ((tr("Dificultad")), [("facil", tr("fácil")), ("normal", tr("normal")), ("dificil", tr("difícil"))]),
    "punteria": (tr("Ayuda de puntería"), [("completa", tr("completa, apunta sola")), ("manual", tr("manual"))]),
    "conduccion": (tr("Conducción"), [("asistida", tr("asistida")), ("libre", tr("libre"))]),
    "detalle_voz": (tr("Cuánto explica el juego al hablar"), [("poco", tr("poco")), ("normal", tr("normal")), ("mucho", tr("mucho"))]),
    "aguante_correr": (tr("Aguante al correr"), [("normal", tr("normal")), ("poco", tr("poco")), ("mucho", tr("mucho")), ("sin", tr("sin cansancio"))]),
    "caidas_moto": (tr("Caerse de la moto"), [("normal", tr("normal")), ("leve", tr("leve")), ("realista", tr("realista")), ("sin", tr("sin caída"))]),
    "escolta_misiones": (tr("Las misiones se ajustan a tu escolta"), [("no", tr("no")), ("moderado", tr("moderado")), ("fuerte", tr("fuerte"))]),
}
_SI_NO = {
    "piloto_gps": tr("Piloto del GPS"), "piloto_trabajos": tr("El piloto sigue solo en los trabajos"), "frenada_auto": tr("Frenada automática"),
    "anunciar_cruces": tr("Anunciar los cruces"), "anunciar_lugares": tr("Anunciar los lugares"), "anunciar_barrios": tr("Anunciar los barrios"),
    "anunciar_superficie": tr("Anunciar el suelo que pisas"), "describir_zonas": tr("Describir los barrios la primera vez"),
    "semaforos_coche": tr("El semáforo del próximo cruce al conducir"), "ayuda_persecucion": tr("Ayuda en las persecuciones"),
    "aviso_acierto": tr("Aviso al dar en el blanco"), "recoger_al_pasar": tr("Recoger al pasar por encima"), "correr_alternar": tr("Correr con una pulsación"),
    "menu_posicion": tr("Decir la posición en los menús"), "paseo_esperar": tr("Caminando solo, esperar a que pasen los vehículos"),
    "motor_al_subir": tr("El motor arranca solo al subir"), "reflejos_solos": tr("Los minijuegos de reflejos se resuelven solos"),
}


def _campos_perfil():
    campos = [c("id", tr("Identificador"), req=True, ayuda=tr("Sin espacios. Con el de un perfil del juego (todas, equilibrado o sin_red), lo sustituye.")),
              c("nombre", tr("Nombre"), req=True, ayuda=tr("Lo que se oye en el asistente y en Opciones.")),
              c("descripcion", tr("Descripción"), "largo", tr("Qué pone, en una o dos frases. Se dice al elegirlo."))]
    for k in accesibilidad.CLAVES_PERFIL:
        if k in _OPS:
            e, ops = _OPS[k]
            campos.append(c(k, e, "opcion", tr("Sin valor, el perfil no la toca."), ops=ops, grupo=tr("Opciones")))
        elif k in _SI_NO:
            campos.append(c(k, _SI_NO[k], "si_no", "", grupo=tr("Ayudas")))
    campos.append(c("velocidad_juego", tr("Velocidad del juego, por ciento"), "entero", tr("De 10 a 100. Sin valor, no la toca."), minimo=10, maximo=100, grupo=tr("Ritmo")))
    campos.append(c("tiempo_extra", tr("Tiempo de más en las pruebas y los reflejos, por ciento"), "entero", tr("De 100 a 1000. Sin valor, no lo toca."), minimo=100, maximo=1000, grupo=tr("Ritmo")))
    return campos


ESQUEMAS = {
    "ajuste_accesibilidad": {"titulo": tr("Ayudas de accesibilidad: números, listas y frases"),
                             "resumen": lambda d: tr('Velocidad desde el {a} por ciento, resultado medio {b}').format(a=d.get("velocidad_minima", 50), b=d.get("reflejos_medio_pct", 50)),
                             "campos": _campos_ajustes()},
    "perfil_ayudas": {"titulo": tr("Perfil de ayudas"), "resumen": lambda d: str(d.get("nombre", "?")), "campos": _campos_perfil()},
}
SECCIONES = [("accesibilidad", tr("Ayudas de accesibilidad: números, listas y frases"), "ajuste_accesibilidad"),
             ("perfiles_ayudas", tr("Perfiles de ayudas del asistente"), "perfil_ayudas")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    pos = next((k for k, x in enumerate(secciones) if x[0] == "puertas_pasajeros"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
