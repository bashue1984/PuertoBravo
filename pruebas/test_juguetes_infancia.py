"""El surtido infantil, la cesta y el plan automático usan el stock de la localidad."""
import pygame

from juego import ciclo_vida as C, estado_redes as ER, industrias as I, juguetes_infancia as J, menus_infancia as MI
from pruebas.test_infancia_integracion import nueva, elegir


def inicio(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 10 * C.ANIO
    p.dia = C.estado(p)["dia"] = 1
    p.reloj = 600
    p.j.dinero = 1000
    p.cfg["servicios_urbanos"] = True
    p.app.pila[-1].refrescar(False)
    return p


def entrar(p):
    s = p.sis.infancia
    ficha = next(f for f in s.opciones() if f["id"] == J.ID)
    MI.actividad(s, ficha, p.app.pila[-1])
    return p.app.pila[-1]


def test_cesta_de_juguetes_y_repeticion(robot):
    p = inicio(robot)
    menu = p.app.pila[-1]
    tienda = entrar(p)
    assert tienda is not menu and len(tienda.opciones) == 7
    assert {d["grupo"] for d in J._oferta(p).values()} == {"juegos"}
    for titulo in ("Tren de madera", "Muñeca de trapo"):
        tienda.i = next(i for i, o in enumerate(tienda.opciones) if o.texto.startswith(titulo))
        robot.tecla(pygame.K_RIGHT)
    robot.tecla(pygame.K_RETURN)
    assert p.app.pila[-1] is menu
    assert ER.cuenta(p)["compras"] == {"tren": 2, "muneca": 2}
    assert I.tienda(p)["tren"] == 1 and I.tienda(p)["muneca"] == 2
    assert p.j.dinero == 920
    s = p.sis.infancia
    assert s.realizar(J.ID)["practica"]
    assert p.j.dinero == 920
    assert ER.cuenta(p)["compras"] == {"tren": 2, "muneca": 2}


def test_comprar_todo_y_revisar_stock(robot):
    p = inicio(robot)
    tienda = entrar(p)
    elegir(p.app, "Comprar todo")
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is tienda and p.j.dinero == 1000
    elegir(p.app, "Comprar todo")
    I.tienda(p)["tren"] = 0
    elegir(p.app, "Confirmar compra")
    assert p.j.dinero == 1000 and p.app.pila[-1] is tienda
    assert not ER.cuenta(p).get("compras")
    robot.tecla(pygame.K_ESCAPE)
    entrar(p)
    elegir(p.app, "Comprar todo")
    elegir(p.app, "Confirmar compra")
    assert sum(ER.cuenta(p)["compras"].values()) == 17
    assert all(I.disponibles(p, d) == 0 for d in J._oferta(p).values())
    assert p.j.dinero == 624


def test_dinero_y_plan_familiar(robot):
    p = inicio(robot)
    # Sin ayuda, conserva el rechazo en la compra normal y el fiado del plan familiar.
    p.sis.nucleo.estado()["compartir_fondos"] = False
    s = p.sis.infancia
    p.j.dinero = 10
    tienda = entrar(p)
    elegir(p.app, "Tren de madera")
    assert p.j.dinero == 10 and p.app.pila[-1] is tienda
    assert J.ID not in s.datos.get("actividades_anuales", {})
    robot.tecla(pygame.K_ESCAPE)
    s.datos["inicio_prision"] = True
    entrar(p)
    elegir(p.app, "Tren de madera")
    assert p.j.dinero == 0 and p.hon()["fiado"] == 12
    assert ER.cuenta(p)["compras"] == {"tren": 1}


def test_visita_automatica_y_plan_desactivado(robot):
    p = inicio(robot)
    s = p.sis.infancia
    p.j.dinero = 0
    p.cfg["servicios_urbanos"] = False
    assert not J.disponible(s)
    p.cfg["servicios_urbanos"] = True
    assert J.disponible(s)
    s._programar(1440, cuidado=True)
    r = s._realizar(J.ID, avance=s.datos["avance"])
    assert r["ok"] and not r["practica"]
    assert sum(ER.cuenta(p)["compras"].values()) == 20
    assert p.j.dinero == 0 and p.hon()["fiado"] == 442
    assert "20" in r["texto_excursion"]


def test_autonomia_en_jugueteria_y_sesion_caducada(robot):
    from juego import infancia_familia as F
    p = inicio(robot)
    s = p.sis.infancia
    C.cuerpo(p)["edad_dias"] = 16 * C.ANIO
    for r in F._registros(s):
        r["cuerpo"]["muerto"] = True
    F.actualizar(s)
    assert p.sis.infancia_compras._tutor() is None
    assert p.sis.infancia_compras.autonoma(J.ID)
    tienda = entrar(p)
    accion = next(o.accion for o in tienda.opciones if o.texto.startswith("Robot de juguete"))
    accion()
    assert ER.cuenta(p)["compras"] == {"robot": 1}
    saldo = p.j.dinero
    accion()
    assert p.j.dinero == saldo and I.tienda(p)["robot"] == 2
