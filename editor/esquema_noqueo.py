"""Esquema del editor para noquear, reducir a quien te ataca y lo que contesta el 112 (data/datos/vida_cotidiana.json,
sección «noqueo»; juego/noqueo.py), y el campo «noquea» de las armas cuerpo a cuerpo."""
from juego.i18n import tr
from juego import noqueo


def c(k, e, t="texto", ayuda="", **kw):
    d = {"k": k, "e": e, "t": t, "ayuda": ayuda}
    d.update(kw)
    return d


_G_KO = tr("Noquear")
_G_REDUCIR = tr("Reducir y la policía")
_G_112 = tr("El 112")

# clave: (etiqueta, grupo, ayuda, mínimo, máximo)
_NUM = {
    "ko_min": (tr("Segundos que dura el KO, como poco"), _G_KO, "", 1, 600),
    "ko_max": (tr("Segundos que dura el KO, como mucho"), _G_KO, "", 1, 600),
    "ko_salud": (tr("Salud con la que se queda quien cae KO"), _G_KO, "", 1, 100),
    "corto": (tr("Multiplicador de la duración con «corto»"), _G_KO, "", 0.1, 1),
    "largo": (tr("Multiplicador de la duración con «largo»"), _G_KO, "", 1, 10),
    "huye_segundos": (tr("Segundos que huye al volver en sí"), _G_KO, "", 1, 300),
    "aviso_metros": (tr("Metros a los que se dice que vuelve en sí"), _G_KO, "", 1, 200),
    "delito_civil": (tr("Búsqueda que sube por dejar KO a un vecino que no te ha hecho nada"), _G_KO, "", 0, 6),
    "delito_otro": (tr("Búsqueda que sube por dejar KO a cualquier otro que no te ha atacado"), _G_KO, "", 0, 6),
    "rep_banda": (tr("Respeto que pierdes con su banda si no te atacaba"), _G_KO, "", 0, 50),
    "reducir_metros": (tr("Metros a los que puedes reducir a alguien con Intro"), _G_REDUCIR, "", 0.5, 10),
    "suelta_metros": (tr("Metros a los que, si te alejas, se te suelta"), _G_REDUCIR, "", 2, 100),
    "detener_metros": (tr("Metros a los que un agente se lo lleva detenido"), _G_REDUCIR, "", 0.5, 10),
    "prestigio_detener": (tr("Cuánto mejora cómo te ven los vecinos al entregarlo a la policía"), _G_REDUCIR, "", 0, 20),
    "vel_patrulla": (tr("Velocidad de la patrulla para calcular lo que tarda, en metros por segundo"), _G_112, "", 1, 50),
    "aviso_minimo": (tr("Segundos que la patrulla sigue acudiendo, como poco"), _G_112, "", 10, 1200),
    "aviso_margen": (tr("Segundos de margen sobre lo que tarda en llegar"), _G_112, "", 0, 600),
    "intentos_patrulla": (tr("Intentos de sacar una patrulla nueva si no hay ninguna"), _G_112, "", 1, 50),
    "aclarar_estrellas": (tr("Nivel de búsqueda que se quita al contar que te defendías"), _G_112, tr("Con cero, nunca."), 0, 5),
}
_FRASES = {
    "frases_ko": (tr("Cae KO"), "{nombre}"), "frases_ko_defensa": (tr("La primera vez, que era defensa propia"), ""),
    "frases_ko_reducir": (tr("La primera vez, cómo reducirle"), ""), "frases_ko_golpe": (tr("Le pegas estando KO"), "{nombre}"),
    "frases_despierta": (tr("Vuelve en sí y huye"), "{nombre}"), "frases_despierta_reducido": (tr("Vuelve en sí, pero reducido"), "{nombre}"),
    "frases_reduce": (tr("Le reduces"), "{nombre}"), "frases_suelta": (tr("Te alejas y se te suelta"), "{nombre}"),
    "frases_sueltas": (tr("Le sueltas con Intro"), "{nombre}"), "frases_detienen": (tr("La policía se lo lleva"), "{nombre}"),
    "frases_112_va": (tr("Va una patrulla"), "{tiempo}"), "frases_112_ya": (tr("La patrulla ya venía"), "{tiempo}"),
    "frases_112_sin_unidades": (tr("No hay unidades libres"), ""), "frases_112_sin_policia": (tr("Aquí no hay policía"), "[o|a]"),
    "frases_112_buscado": (tr("Te busca la policía"), ""), "frases_112_aclaras": (tr("Cuentas que te defendías y te creen"), ""),
    "frases_112_servidor": (tr("En un servidor con policía común"), ""),
    "tiempo_segundos": (tr("Lo que tarda, en segundos"), "{n}"), "tiempo_minuto": (tr("Lo que tarda: un minuto"), ""),
    "tiempo_minutos": (tr("Lo que tarda, en minutos"), "{n}"),
}
_ENTEROS = ("huye_segundos", "aviso_metros", "suelta_metros", "intentos_patrulla", "aclarar_estrellas", "aviso_minimo", "aviso_margen")


def _campos():
    campos = [c("id", tr("Identificador"), req=True, defecto="general", ayuda=tr("Déjalo en general: solo se usa el primero."))]
    for k, serie in noqueo.AJ._n.items():
        e, grupo, ayuda, minimo, maximo = _NUM[k]
        campos.append(c(k, e, "entero" if k in _ENTEROS else "decimal", ayuda, minimo=minimo, maximo=maximo, grupo=grupo,
                        defecto=int(serie) if float(serie).is_integer() else serie))
    for k in noqueo.AJ._l:
        e, huecos = _FRASES[k]
        campos.append(c(k, e, "textos", (tr("Una por línea; se dice una al azar. ") + (tr("Huecos: ") + huecos + "." if huecos else "")).strip(), grupo=tr("Frases")))
    return campos


ESQUEMAS = {
    "ajuste_noqueo": {"titulo": tr("Noquear, reducir y el 112: números y frases"),
                      "resumen": lambda d: tr("KO de {a} a {b} segundos").format(a=d.get("ko_min", 25), b=d.get("ko_max", 45)),
                      "campos": _campos()},
}
SECCIONES = [("noqueo", tr("Noquear, reducir y el 112"), "ajuste_noqueo")]


def aplicar(esquemas, secciones):
    esquemas.update(ESQUEMAS)
    arma = esquemas["arma"]["campos"]
    if not any(cp["k"] == "noquea" for cp in arma):
        pos = next((k for k, cp in enumerate(arma) if cp["k"] == "tipo"), 0) + 1
        arma.insert(pos, c("noquea", tr("Noquea"), "si_no",
                           tr("Solo cuerpo a cuerpo y sin filo, como los puños o un bate: el golpe que dejaría a alguien sin vida le deja KO un rato, con la opción Noquear con los puños."),
                           si=lambda d: d.get("tipo") == "cuerpo"))
    pos = next((k for k, x in enumerate(secciones) if x[0] == "desarme"), len(secciones) - 1) + 1
    secciones[pos:pos] = SECCIONES
