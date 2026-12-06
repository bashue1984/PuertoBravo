"""El orden de las clases base de Partida es comportamiento (issue 127, E1).

Partida hereda de muchas clases (mixins) que comparten el mismo self. Cuando dos definen el mismo método, gana la que va
antes en la lista, y la de detrás solo se ejecuta si la primera llama a super(). Por eso PoliciaGolpes va la primera:
mira lo suyo (el atraco con rehenes, la policía que te tiene rodeado...) antes que lo de siempre de Combate o de Calle.

Cambiar el orden de la lista, o definir en una clase base un método que ya tiene otra, cambia lo que pasa en el juego sin
que se note. Estas pruebas lo fijan: si fallan, mira qué método gana ahora y por qué, y pon aquí la lista nueva solo si es
lo que se quería. La regla está en AGENTS.md."""
from juego.partida import Partida

ORDEN = [
    "PoliciaGolpes", "Suplantacion", "Conduccion", "Combate", "Misiones", "Trabajos", "Extras", "Extras2", "Extras3", "Adultos",
    "Vida", "Online", "EnLinea", "Charla", "Intimidad", "Necesidades", "Azar", "Combustible", "Realismo", "MisVehiculos", "Calle",
    "Guerra", "Domicilio", "Atracos", "Golpes", "Vuelo", "Pactos", "Contratos", "Reacciones", "Convivencia", "Agente", "Compra",
    "Reconquista", "Escolta", "Destinos", "Honrado", "Alquiler", "Mochila", "Bolsa", "Capo", "Imperio", "Persecucion",
    "Recompensas", "Tuneo", "Acrobacias", "Escuelas", "Pecios", "Limpieza", "Tactica", "Defensa", "Iglesias", "Estadio",
    "Universidad", "Biblioteca", "TrabajosMundo", "Museos", "Justicia", "Talleres", "TallerRed", "SocialRed", "BandaPropia",
    "VehiculosCalle", "VidaProtagonista", "Ceder", "Divorcio", "RoboGuardias", "Trucos", "Detenidos", "Astillero",
    "Espectaculos", "Funeraria", "Aliento", "Motos", "Pasajeros", "Agenda", "Marcadores", "AyudasJuego", "Familia", "Mascotas",
    "SocialForo", "Mudanza", "FamiliaPeligro", "Torneos", "Orientacion", "Volante", "Amenazas", "CrimenMemoria", "Testigos",
    "Rivales", "PruebasCrimen", "Rumores", "Conspiraciones", "MercadoSemana", "Vigilancia", "GruposCiudad", "Mente", "VidaSigue",
    "MundoCuenta", "Poder", "Politica", "GolpesOficios", "ForoBanda",
]

# Los métodos que definen varias clases base a propósito, con las clases en el orden en que se miran (la primera gana).
PISADOS = {
    "_estallar": ["PoliciaGolpes", "Combate"],
    "_svm_detenido": ["PoliciaGolpes", "EnLinea"],
    "actualizar_calle": ["PoliciaGolpes", "Calle"],
    "asaltar_proveedor": ["PoliciaGolpes", "Atracos"],
    "atacar": ["PoliciaGolpes", "Combate"],
    "atracar_local": ["PoliciaGolpes", "Atracos"],
    "danar_persona": ["PoliciaGolpes", "Combate"],
    "delito": ["PoliciaGolpes", "Combate"],
    "detener": ["PoliciaGolpes", "Suplantacion", "Combate"],
    "empezar_atraco_banco": ["PoliciaGolpes", "Extras2"],
    "morir": ["PoliciaGolpes", "Combate"],
    "pol_factor_pie": ["PoliciaGolpes", "Persecucion"],
    "rendirse": ["PoliciaGolpes", "Calle"],
}


def _pisados():
    """{nombre: [clases que lo definen, en el orden de las bases]} para los nombres que define más de una clase base."""
    donde = {}
    for base in Partida.__bases__:
        for c in base.__mro__:
            if c is object:
                continue
            for k in vars(c):
                if k.startswith("__"):
                    continue
                lista = donde.setdefault(k, [])
                if c.__name__ not in lista:
                    lista.append(c.__name__)
    return {k: v for k, v in donde.items() if len(v) > 1}


def test_el_orden_de_las_bases_de_partida():
    actual = [b.__name__ for b in Partida.__bases__]
    assert actual == ORDEN, ("Ha cambiado el orden de las clases base de Partida, y con él qué método gana cuando dos se "
                             "llaman igual. Mira PISADOS y la explicación de arriba.")


def test_los_metodos_que_se_pisan_son_los_de_siempre():
    actual = _pisados()
    nuevos = {k: v for k, v in actual.items() if k not in PISADOS}
    assert not nuevos, (f"Métodos nuevos con el mismo nombre en varias clases base de Partida: {nuevos}. Solo uno se "
                        "ejecuta (el de la primera). Cambia el nombre, o, si es a propósito, apúntalo en PISADOS.")
    assert actual == PISADOS


def test_gana_el_de_la_primera_clase():
    for nombre, clases in PISADOS.items():
        definido = next(c for c in Partida.__mro__ if nombre in vars(c))
        assert definido.__name__ == clases[0], nombre
