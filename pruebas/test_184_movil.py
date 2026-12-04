"""1.8.4, issue 85: el móvil, por temas. Lo de ahora (objetivo, emergencias, misiones, agenda), moverse (lugares, GPS,
vehículos, servicios), tú (inventario, propiedades, tu cuerpo y tu cabeza), tu gente, el trabajo y la calle, la ciudad y,
al final, jugar con amigos y las estadísticas. Se reconoce cada opción en cualquier idioma."""
import pytest

from juego import i18n, menus_juego
from juego.menus import Opcion


def _textos(robot):
    p = robot.nueva_partida()
    p.modo_adulto = lambda: True
    menus_juego.movil(p)
    m = robot.app.pila[-1]
    t = [o.texto for o in m.opciones]
    robot.app.cerrar(m)
    return t


def _orden(t, *principios):
    pos = [next(i for i, x in enumerate(t) if x.startswith(pr)) for pr in principios]
    assert pos == sorted(pos), list(zip(principios, pos))


def test_por_temas(robot):
    t = _textos(robot)
    _orden(t, "Objetivo actual", "Llamar al 112", "Misiones disponibles", "Agenda", "Lugares y GPS", "Mis vehículos", "Pedir comida",
           "Inventario", "Propiedades", "Tu aspecto", "Vida social", "Brava Cita", "Tus conocidos", "Tu carrera", "Encargos y oficios",
           "La calle y la policía", "Política municipal", "Barrios", "Lotería", "Jugar con amigos", "Estadísticas")
    assert t[-1] == "Volver" and t[-3] == "Estadísticas" and t[-4] == "Jugar con amigos"
    assert t[-2].startswith("Aplicaciones de tus aparatos")          # al final, dónde va cada aplicación (portatil.py, 1.8.4)


@pytest.fixture
def en_ingles(monkeypatch):
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
    i18n.cargar()
    assert i18n.actual() == "en"
    yield
    monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "es")
    i18n.cargar()


def test_en_otro_idioma_igual(robot, en_ingles):
    t = _textos(robot)
    tr = i18n.tr
    _orden(t, tr("Objetivo actual"), tr("Misiones disponibles"), tr("Lugares y GPS"), tr("Inventario"), tr("Vida social: relaciones"),
           tr("Tu carrera: vida honrada y vida delictiva"), tr("Barrios"), tr("Jugar con amigos"), tr("Estadísticas"))
    assert t[-3] == tr("Estadísticas")


def test_lo_que_no_se_reconoce_va_con_la_ciudad():
    a, b, c = Opcion("Algo nuevo"), Opcion("Estadísticas"), Opcion("Inventario")
    assert menus_juego.ordenar_movil([a, b, c]) == [c, a, b]
