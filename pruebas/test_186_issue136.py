"""Issue 136 (1.8.6): lo que se oye con el lector y jugar con amigos.

- Callar al lector ya no le manda una frase vacía (NVDA decía «en blanco» en cada frase de una escena con voces): usa
  la orden de silencio de cada lector, y solo la salida que no la tiene recibe la frase vacía.
- Las ceremonias (la audioguía, el planetario...) esperan a que se lea lo dicho antes del momento siguiente.
- Abrir la partida a los amigos dice si la compañía de internet comparte tu dirección (CGNAT): en test_resto4.
- La escena que dice que sigue sola sigue también tras una frase que lee el lector: en test_184_escenas.
"""
from juego import lector
from juego.menus_iglesia import Ceremonia


class _ConSilencio:
    name = "con silencio"

    def __init__(self):
        self.dicho, self.callado = [], 0

    def is_active(self):
        return True

    def speak(self, texto, interrupt=False):
        self.dicho.append(texto)

    def braille(self, texto):
        pass

    def silence(self):
        self.callado += 1


class _SinSilencio(_ConSilencio):
    name = "sin silencio"
    silence = None


def test_callar_usa_el_silencio_del_lector_y_no_una_frase_vacia():
    s = lector.crear_salida(clases=[_ConSilencio])
    s.callar()
    nvda = s.outputs[0]
    assert nvda.callado == 1 and nvda.dicho == []           # nada de «en blanco»


def test_la_salida_sin_orden_de_silencio_recibe_la_frase_vacia():
    s = lector.crear_salida(clases=[_SinSilencio])
    s.callar()
    assert s.outputs[0].dicho == [""]


def test_voz_callar_no_dice_en_blanco(app):
    s = lector.crear_salida(clases=[_ConSilencio])
    antes, app.voz.salida, muda = app.voz.salida, s, app.voz.muda
    app.voz.muda = False
    try:
        app.voz.callar()
        assert s.outputs[0].callado == 1 and s.outputs[0].dicho == []
    finally:
        app.voz.salida, app.voz.muda = antes, muda


def test_la_ceremonia_espera_a_que_se_lea_lo_dicho(robot):
    p = robot.nueva_partida()
    largo = "Una explicación muy larga de la audioguía sobre el esqueleto de la ballena y los pescadores. " * 3
    pasos = []
    c = Ceremonia(p, "Visita de prueba")
    c.paso(0.1, "sala", lambda: c.decir(largo))
    c.paso(1.0, "sala", lambda: pasos.append("menú"))
    robot.app.abrir(c)
    c.actualizar(0.2)                         # dice la explicación
    espera = c.t
    assert espera >= len(largo) / Ceremonia.LECTOR_LETRAS > 1.0
    c.actualizar(1.1)
    assert pasos == []                        # a 1 segundo, el menú ya la habría cortado
    c.actualizar(espera)
    assert pasos == ["menú"]
