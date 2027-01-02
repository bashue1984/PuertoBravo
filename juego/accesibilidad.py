"""Ayudas de accesibilidad de la 1.8.3: los perfiles de ayudas, la velocidad del juego, el tiempo de más y los minijuegos
de reflejos que se resuelven solos.

- Los perfiles de ayudas («Todas las ayudas», «Equilibrado» y «Sin red») son listas de valores de las opciones, en
  data/datos/accesibilidad.json (sección perfiles_ayudas), que un mod puede cambiar o ampliar. Aplicar uno pone esas
  opciones de golpe; luego todo se retoca a mano en Opciones. Los ofrece el asistente del primer arranque (asistente.py)
  y Opciones, al principio.
- La velocidad del juego (opción velocidad_juego) baja el ritmo del mundo con el mismo cálculo que el truco de la
  velocidad del mundo (trucos.truco_tiempo, que llama _paso_lento): no marca la partida ni quita logros, porque solo puede
  bajar. En un servidor en línea y jugando con amigos el mundo es de todos y no se aplica (se dice una vez).
- El tiempo de más (opción tiempo_extra) estira los relojes de las misiones, los trabajos, los avisos de servicio y las
  ventanas de los minijuegos de reflejos. En un servidor no se aplica.
- Los minijuegos de reflejos que no son el centro del juego (la lista minijuegos_solos: el marinero del ferry, la tanda del
  laboratorio y el pulso sin apuesta) se resuelven solos con un resultado medio si se pide (opción reflejos_solos). Nunca
  en las apuestas.

Los números, las listas y las frases están en la sección accesibilidad del mismo archivo.
"""
from .i18n import tr
from .ajustes import Ajustes

AJ = Ajustes("accesibilidad", {
    "auriculares_metros": 4, "auriculares_pausa": 1.4, "velocidad_minima": 50, "tiempo_maximo": 400, "reflejos_medio_pct": 50,
    "margen_fallo_corto": 0.4, "margen_fallo_normal": 0.8, "margen_fallo_largo": 1.5,     # segundos en que el Espacio no elige al fallar una misión (1.8.4, foro)
}, {
    "velocidades": ["100", "90", "80", "70", "60"],
    "tiempos_extra": ["100", "125", "150", "200", "300"],
    "minijuegos_solos": ["marinero", "laboratorio", "pulsos", "tambor"],
    "frases_resuelto": [tr("Lo haces sin pensarlo mucho: sale normal, ni bien ni mal.")],
    "frases_servidor": [tr("En un servidor en línea la velocidad del juego y el tiempo de más no se aplican: el mundo y los relojes son los de todos. "
                           "Los minijuegos de reflejos sí se pueden resolver solos.")],
    "frases_amigos": [tr("Jugando con amigos el mundo va a la velocidad de todos: tu velocidad del juego vuelve a contar cuando juegues por tu cuenta. "
                         "El tiempo de más sí se aplica.")],
})

# Los minijuegos de reflejos que se pueden resolver solos: identificador -> nombre (la lista de cuáles, en los datos).
MINIJUEGOS = {"marinero": tr("las voces del contramaestre y la estacha del marinero del ferry"),
              "laboratorio": tr("la tanda del laboratorio, con el contenido para adultos"),
              "pulsos": tr("el pulso, cuando no os jugáis dinero"),
              "tambor": tr("el ritmo del tambor en la grada del estadio")}

# Las opciones que puede tocar un perfil: clave -> valores posibles (None: sí o no; una tupla de enteros: de, a).
CLAVES_PERFIL = {
    "dificultad": ("facil", "normal", "dificil"), "punteria": ("completa", "manual", "a_mano"), "conduccion": ("asistida", "libre"),
    "detalle_voz": ("poco", "normal", "mucho"), "aguante_correr": ("normal", "poco", "mucho", "sin"),
    "caidas_moto": ("normal", "leve", "realista", "sin"), "escolta_misiones": ("no", "moderado", "fuerte"),
    "piloto_gps": None, "piloto_trabajos": None, "frenada_auto": None, "anunciar_cruces": None, "anunciar_lugares": None,
    "anunciar_barrios": None, "anunciar_superficie": None, "describir_zonas": None, "semaforos_coche": None,
    "ayuda_persecucion": None, "aviso_acierto": None, "recoger_al_pasar": None, "correr_alternar": None, "menu_posicion": None,
    "paseo_esperar": None, "motor_al_subir": None, "reflejos_solos": None,
    "velocidad_juego": (1, 100), "tiempo_extra": (100, 1000),
}

PERFILES = []


def configurar(d):
    """Los perfiles de los datos (y de los mods, mezclados por id). Sin datos, solo «Equilibrado», con lo de serie."""
    lista = [x for x in d.get("perfiles_ayudas", []) if isinstance(x, dict) and x.get("id") and x.get("nombre")]
    if not lista:
        from .config import POR_DEFECTO
        lista = [dict({k: POR_DEFECTO[k] for k in CLAVES_PERFIL if k in POR_DEFECTO}, id="equilibrado", nombre=tr("Equilibrado"),
                      descripcion=tr("Como viene el juego."))]
    PERFILES[:] = lista


def valores_perfil(perfil):
    """Lo que pone un perfil, ya comprobado: {clave: valor}. Lo que no sabe o viene mal no entra."""
    from .config import POR_DEFECTO
    fuera = {}
    for k, ops in CLAVES_PERFIL.items():
        if k not in perfil or k not in POR_DEFECTO:
            continue
        v = perfil[k]
        if ops is None:
            if isinstance(v, bool):
                fuera[k] = v
        elif isinstance(ops, tuple) and ops and isinstance(ops[0], int):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                fuera[k] = int(max(ops[0], min(ops[1], v)))
        elif v in ops:
            fuera[k] = v
    return fuera


def aplicar_perfil(cfg, perfil):
    """Pone las opciones de un perfil. Devuelve cuántas han cambiado."""
    n = 0
    for k, v in valores_perfil(perfil).items():
        if cfg[k] != v:
            cfg[k] = v
            n += 1
    return n


def perfil_actual(cfg):
    """El perfil con el que coinciden ahora todas sus opciones, o None."""
    for pf in PERFILES:
        vals = valores_perfil(pf)
        if vals and all(cfg[k] == v for k, v in vals.items()):
            return pf
    return None


# ------------------------------------------------------------------ el ritmo
def _niveles(clave, minimo, maximo, incluir):
    vistos = []
    for x in AJ.lista(clave):
        try:
            n = int(round(float(x)))
        except (TypeError, ValueError):
            continue
        n = max(minimo, min(maximo, n))
        if n not in vistos:
            vistos.append(n)
    if incluir not in vistos:
        vistos.insert(0, incluir)
    return vistos


def velocidades():
    """Las velocidades del juego que se ofrecen, por ciento: de la normal hacia abajo. Nunca más de 100."""
    return sorted(_niveles("velocidades", max(1, AJ.entero("velocidad_minima")), 100, 100), reverse=True)


def tiempos_extra():
    """Los tiempos que se ofrecen, por ciento: 100 es el normal; 150, la mitad más."""
    return sorted(_niveles("tiempos_extra", 100, max(100, AJ.entero("tiempo_maximo")), 100))


def margen_fallo(cfg):
    """Los segundos en que el Espacio no elige nada en el menú de misión fallida (opción mision_fallida_margen)."""
    v = cfg["mision_fallida_margen"]
    return 0.0 if v == "no" else AJ.n.get("margen_fallo_" + str(v), AJ.n["margen_fallo_normal"])


def margenes_txt():
    """Los tres márgenes en segundos, con coma decimal, para la ayuda F1 de la opción."""
    return {k: f"{AJ.n['margen_fallo_' + n]:g}".replace(".", ",") for k, n in (("n", "normal"), ("c", "corto"), ("l", "largo"))}


def _cfg(p):
    return getattr(p, "cfg", None) or p.app.cfg


def _avisar(p, que):
    """Dice una vez por partida que la ayuda no vale aquí."""
    if getattr(p, "_ritmo_avisado", None) == que:
        return
    p._ritmo_avisado = que
    try:
        p.decir(AJ.frase("frases_servidor" if que == "servidor" else "frases_amigos"))
    except Exception:
        pass


def factor_mundo(p):
    """Cuánto va el mundo con la velocidad del juego: 1 es lo normal; 0,7, al 70 por ciento."""
    v = int(_cfg(p)["velocidad_juego"] or 100)
    if v >= 100:
        return 1.0
    if getattr(p, "en_servidor", False):
        _avisar(p, "servidor")
        return 1.0
    if getattr(p, "online_activo", None) and p.online_activo():
        _avisar(p, "amigos")
        return 1.0
    return max(AJ("velocidad_minima"), min(100, v)) / 100.0


def factor_tiempo(p):
    """Cuánto más duran los relojes de las pruebas y las ventanas de los reflejos: 1 es lo normal; 1,5, la mitad más."""
    v = int(_cfg(p)["tiempo_extra"] or 100)
    if v <= 100:
        return 1.0
    if getattr(p, "en_servidor", False):
        _avisar(p, "servidor")
        return 1.0
    return min(max(100, AJ("tiempo_maximo")), v) / 100.0


def reloj(p, dt):
    """Lo que avanza un reloj de una prueba en este fotograma, con el tiempo de más."""
    return dt / factor_tiempo(p)


def resuelve_solo(p, ident):
    """¿Se resuelve solo ese minijuego de reflejos? Solo con la opción puesta y si está en la lista de los datos."""
    return bool(_cfg(p)["reflejos_solos"]) and ident in AJ.lista("minijuegos_solos")


def frase_resuelto():
    return AJ.frase("frases_resuelto")


def medio():
    """El resultado medio, de 0 a 1."""
    return max(0.0, min(1.0, AJ("reflejos_medio_pct") / 100.0))


# ------------------------------------------------------------------ las opciones
def opciones(app, Opcion):
    """Las tres opciones de Combate y dificultad: la velocidad del juego, el tiempo de más y los reflejos que se resuelven solos."""
    cfg = app.cfg

    def ciclo(clave, valores):
        def aj(d):
            actual = cfg[clave] if cfg[clave] in valores else (100 if 100 in valores else valores[0])
            cfg[clave] = valores[(valores.index(actual) + d) % len(valores)]
            if clave == "velocidad_juego":                    # una muestra: el reloj que se para un poco
                app.mez.sonar("pasan_horas", cat="interfaz", vol=0.4, tono=max(0.5, cfg[clave] / 100.0))
        return aj

    def vel_txt():
        v = cfg["velocidad_juego"]
        que = tr("100 por ciento, la normal") if v >= 100 else tr("{n} por ciento").format(n=v)
        return tr("Velocidad del juego") + ": " + que

    def tiempo_txt():
        v = cfg["tiempo_extra"]
        que = tr("sin tiempo de más") if v <= 100 else tr("{n} por ciento del tiempo").format(n=v)
        return tr("Más tiempo en las pruebas contra el reloj y en los minijuegos de reflejos") + ": " + que

    lista_mj = ", ".join(MINIJUEGOS.get(x, x) for x in AJ.lista("minijuegos_solos"))
    ops = [
        Opcion(vel_txt, ajuste=lambda d: ciclo("velocidad_juego", velocidades())(d),
               ayuda=tr("Una ayuda de accesibilidad: el mundo entero va más despacio, el tráfico, la gente, los enemigos, tú y los relojes, para que dé tiempo a orientarse de oído. "
                        "Con 100 va a la velocidad normal; con 70, al setenta por ciento. Solo baja, nunca sube, y no es un truco: no marca la partida ni quita logros. "
                        "Jugando con amigos o en un servidor en línea el mundo es de todos y va a la velocidad normal; el juego lo dice una vez. "
                        "Cámbiala con las flechas izquierda y derecha.")),
        Opcion(tiempo_txt, ajuste=lambda d: ciclo("tiempo_extra", tiempos_extra())(d),
               ayuda=tr("Los segundos que te dan las misiones y los trabajos con reloj, los avisos de servicio, las voces del contramaestre, los peligros de la mina, "
                        "el golpe del pulso y las notas de los juegos de la consola duran más: con 150, la mitad más; con 200, el doble. "
                        "Lo que el juego te dice que te queda sigue contando en segundos del juego, que ahora pasan más despacio. "
                        "Con amigos se aplica; en un servidor en línea, no. Cámbialo con las flechas izquierda y derecha.")),
        Opcion(lambda: tr("Los minijuegos de reflejos se resuelven solos") + ": " + (tr("sí") if cfg["reflejos_solos"] else tr("no")),
               ajuste=lambda d: cfg.__setitem__("reflejos_solos", not cfg["reflejos_solos"]),
               ayuda=tr("Con sí, los minijuegos que son solo de reflejos y no el centro del juego salen solos, con un resultado medio, ni bien ni mal: {lista}. "
                        "Nunca cuando hay una apuesta. Con no, que es lo de serie, los juegas tú.").format(lista=lista_mj)),
    ]
    for o, clave in zip(ops, ("velocidad_juego", "tiempo_extra", "reflejos_solos")):
        o.clave = clave
    return ops
