"""1.8.5, foro: de agente, el coche patrulla no salía en el móvil, en Mis vehículos, y tras una persecución a pie no se
sabía dónde se había quedado. Ahora sale, con dónde está y la opción de marcarlo en el GPS; como no es tuyo, no se trae,
no se guarda, no se pone a tu nombre ni se le cambia el nombre. Lo mismo con los demás vehículos del trabajo."""
import pygame

from juego import misvehiculos

from pruebas.test_171_tanda5 import _agente, _empezar
from pruebas.test_183_policia import datos_de_serie  # noqa: F401


def _texto(o):
    return o.texto() if callable(o.texto) else o.texto


def _acciones(robot, p, w):
    """Abre Mis vehículos, entra en la ficha de `w` y devuelve los textos de lo que se puede hacer con él."""
    misvehiculos.menu_mis_vehiculos(p)
    m = robot.app.pila[-1]
    m.refrescar(False)
    m.i = next(k for k, o in enumerate(m.opciones) if _texto(o).startswith(w.nombre))
    robot.tecla(pygame.K_RETURN)
    return [_texto(o) for o in robot.app.pila[-1].opciones]


def test_el_coche_patrulla_sale_en_mis_vehiculos(robot, datos_de_serie):
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    patrulla = p.trabajo["patrulla"]
    fichas = [f for f in misvehiculos.lista_mis_vehiculos(p) if f.get("veh") is patrulla]
    assert len(fichas) == 1 and fichas[0]["tipo"] == "trabajo" and "En la calle" in fichas[0]["texto"]
    # vas en él: sale una vez, como del trabajo, sin «ponerlo a tu nombre»
    p._subir(patrulla, False, callar=True)
    fichas = [f for f in misvehiculos.lista_mis_vehiculos(p) if f.get("veh") is patrulla]
    assert len(fichas) == 1 and fichas[0]["tipo"] == "trabajo" and "Vas en él" in fichas[0]["texto"]
    # te bajas, persigues a pie y te subes a otro: el coche patrulla sigue en la lista, y se marca en el GPS
    p.salir_vehiculo()
    x, y = p.mundo.punto_libre(p.j.x + 40, p.j.y)
    otro = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    p._subir(otro, False, callar=True)
    p.salir_vehiculo()
    assert any(f.get("veh") is patrulla and f["tipo"] == "trabajo" for f in misvehiculos.lista_mis_vehiculos(p))
    textos = _acciones(robot, p, patrulla)
    assert "Marcarlo en el GPS" in textos
    for no in ("Ponerlo a tu nombre", "Cambiarle el nombre", "Pedir que te lo traigan", "Mandarlo a un garaje"):
        assert not any(t.startswith(no) for t in textos), no
    m = robot.app.pila[-1]
    m.i = textos.index("Marcarlo en el GPS")
    robot.tecla(pygame.K_RETURN)
    assert p.gps is not None and p.gps.get("cosa") is patrulla


def test_un_vehiculo_del_oficio_sale_como_del_trabajo(robot):
    p = _empezar(robot)
    x, y = p.mundo.punto_libre(*p.pos())
    v = p.crear_vehiculo("sedan", x, y, 0, "aparcado")
    v.de_trabajo = True
    p._subir(v, False, callar=True)
    p.salir_vehiculo()
    fichas = misvehiculos.lista_mis_vehiculos(p)
    assert [f["tipo"] for f in fichas if f.get("veh") is v] == ["trabajo"]      # ya no como «el último, que no es tuyo»


def test_si_el_coche_patrulla_explota_deja_de_salir(robot, datos_de_serie):
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    patrulla = p.trabajo["patrulla"]
    patrulla.muerto = True
    assert not any(f.get("veh") is patrulla for f in misvehiculos.lista_mis_vehiculos(p))
