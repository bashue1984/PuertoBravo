"""J ofrece los pasos que acaba de permitir la respuesta de la persona presente."""
import pygame
import pytest

from juego import pasaje
from pruebas.test_180_noches import _adultos
from pruebas.test_comunidades import elegir, fila
from pruebas.test_encuentros_viaje import preparar
from pruebas.test_servicios_calle import _interes


NUMERO = "Intercambiar números para una cita"
HOTEL = "Proponerle ir a un hotel"


def _charla(robot, adulto=True, interesado=False):
    p, q = _interes(robot, False)
    p.cfg["adultos"] = adulto
    q.ficha["interes"] = interesado
    robot.tecla(pygame.K_j)
    return p, q, p.app.pila[-1]


@pytest.mark.parametrize("adulto,accion", [(True, "Coquetear"), (False, "Mostrar interés en una cita")])
def test_j_ofrece_numero_sin_reabrir_la_charla(robot, adulto, accion):
    p, q, menu = _charla(robot, adulto)
    assert not any(o.texto.startswith((NUMERO, HOTEL)) for o in menu.opciones)
    elegir(robot, accion)
    assert q.ficha["interes"] and p.app.pila[-1] is menu
    assert menu.opciones[menu.i].texto == accion
    assert any(o.texto.startswith(HOTEL) for o in menu.opciones) == adulto
    elegir(robot, NUMERO)
    assert q.ficha["contacto_id"] in p.j.relaciones
    assert not any(o.texto.startswith(NUMERO) for o in menu.opciones)


def test_j_una_negativa_retira_las_propuestas(robot):
    p, q, menu = _charla(robot, interesado=True)
    assert fila(p, NUMERO) and fila(p, HOTEL)
    q.ficha["disponible"] = False
    elegir(robot, "Coquetear")
    assert q.ficha["calabazas"]
    assert not any(o.texto.startswith((NUMERO, HOTEL)) for o in menu.opciones)


@pytest.mark.parametrize("cambio", ["ausente", "distancia", "hostil", "otra_ficha", "menor", "familia", "muerto",
                                    "retenido", "cerrado", "sin_modo"])
def test_j_no_coquetea_con_una_persona_que_ya_no_puede_responder(robot, cambio):
    p, q, menu = _charla(robot)
    accion = fila(p, "Coquetear").accion
    if cambio == "ausente":
        p.personas.remove(q)
    elif cambio == "distancia":
        q.x += 20
    elif cambio == "hostil":
        q.hostil = True
    elif cambio == "otra_ficha":
        q.ficha = dict(q.ficha)
    elif cambio == "menor":
        q.ficha["edad"] = 17
    elif cambio == "familia":
        q._familia_id = "madre"
    elif cambio == "muerto":
        q.muerto = True
    elif cambio == "retenido":
        q.rehen = True
    elif cambio == "cerrado":
        p.app.cerrar(menu)
    else:
        p.cfg["adultos"] = False
    accion()
    assert not q.ficha.get("coqueteos") and not q.ficha["interes"]
    assert not any(o.texto.startswith((NUMERO, HOTEL)) for o in menu.opciones)


def test_j_sin_interes_tras_marcharse(robot):
    p, q, _ = _charla(robot, False)
    interes = fila(p, "Mostrar interés en una cita").accion
    p.personas.remove(q)
    interes()
    assert not q.ficha["interes"]


def test_j_sin_numero_ni_hotel_tras_marcharse(robot):
    p, q, _ = _charla(robot, interesado=True)
    numero, hotel = fila(p, NUMERO).accion, fila(p, HOTEL).accion
    p.personas.remove(q)
    antes = p.j.dinero, p.dia, p.reloj
    numero()
    hotel()
    assert not q.ficha.get("contacto_id") and antes == (p.j.dinero, p.dia, p.reloj)


@pytest.mark.parametrize("cabina", [False, True])
def test_j_tambien_actualiza_a_bordo(robot, cabina):
    with _adultos(robot, atraccion="todos") as p:
        v, q = preparar(robot, p)
        q.ficha["interes"] = False
        if cabina:
            p.j.veh = None
            s = pasaje.abrir(p, "asiento", v.nombre, vehiculo=v)
            s.posiciones[q] = s.xy
        robot.tecla(pygame.K_j)
        elegir(robot, "Coquetear")
        assert q.ficha["interes"] and fila(p, "Proponer un encuentro a bordo")
        numero = fila(p, NUMERO).accion
        if cabina:
            s.posiciones[q] = (s.xy[0] + 10, s.xy[1])
        else:
            v.pasajeros.remove(q)
        numero()
        assert not q.ficha.get("contacto_id")
