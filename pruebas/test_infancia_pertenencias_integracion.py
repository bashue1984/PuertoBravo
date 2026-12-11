"""El inventario real y sus callbacks respetan la infancia y la custodia."""
import copy

import pygame

from juego import ciclo_vida as C, infancia_pertenencias as P, inventario, mochila
from juego import menus_pertenencias_infancia as M


def nueva(robot):
    robot.app.cfg["vida_realista"] = False
    robot.app.cfg["brotes_ficticios"] = False
    robot.app.cfg["brotes_delictivos"] = False
    robot.app.empezar_partida(None, infancia=True)
    return robot.app.partida


def escoger(menu, prefijo):
    opcion = next(o for o in menu.opciones if o.texto.startswith(prefijo))
    assert opcion.accion is not None
    opcion.accion()


def test_i_y_menu_infancia_muestran_el_mismo_inventario_sin_regalos(robot):
    p = nueva(robot)
    p.j.armas["pistola"] = {"cargador": 3, "reserva": 19, "ampliado": True}
    p.j.sustancias["alcohol"] = 2
    antes = copy.deepcopy((p.j.armas, p.j.objetos, p.j.sustancias))
    menu = p.app.pila[-1]
    menu.tecla(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_i, mod=0, unicode="i"))
    assert p.app.pila[-1].titulo == "Tus pertenencias durante la infancia"
    escoger(p.app.pila[-1], "Tus pertenencias")
    textos = " ".join(o.texto for o in p.app.pila[-1].opciones)
    assert "Bloqueado hasta los 18 años" in textos and "19" in textos
    assert (p.j.armas, p.j.objetos, p.j.sustancias) == antes


def test_entrega_explicita_separa_custodia_y_callback_obsoleto_no_actua(robot):
    p = nueva(robot)
    p.j.objetos["jetpack"] = 1
    inventario.abrir(p)
    escoger(p.app.pila[-1], "Tus pertenencias")
    seccion = p.app.pila[-1]
    fila = next(f for f in P.listado(p) if f["id"] == "jetpack")
    escoger(seccion, M.nombre(p, fila))
    detalle = p.app.pila[-1]
    entregar = next(o.accion for o in detalle.opciones if o.texto.startswith("Entregar a tu tutor"))
    entregar()
    assert P.retenidas(p, "objetos", "jetpack") == 1
    assert all("jetpack" not in o.texto.lower() for o in seccion.opciones)
    antes = copy.deepcopy(p.j.infancia.datos)
    entregar()  # El detalle ya se cerró.
    assert p.j.infancia.datos == antes
    p.app.cerrar(seccion)
    escoger(p.app.pila[-1], "En poder de tu tutor")
    assert any(M.nombre(p, fila) in o.texto for o in p.app.pila[-1].opciones)
    assert p.j.objetos["jetpack"] == 1


def test_recoger_armas_y_municion_no_las_equipa_hasta_18(robot):
    p = nueva(robot)
    p.dar_arma("pistola", 30)
    assert p.j.armas["pistola"]["reserva"] >= 30
    assert p.j.arma == "punos"
    p.elegir_arma("pistola")
    assert p.j.arma == "punos"
    p.j.arma = "pistola"  # Una partida antigua puede traer esta selección.
    antes = copy.deepcopy(p.j.armas)
    p.recargar()
    assert p.j.armas == antes
    p.j.arma = "punos"
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.j.infancia.datos["fase"] = "transicion"
    p.elegir_arma("pistola")
    assert p.j.arma == "pistola"


def test_sustancias_bloqueadas_incluso_sin_restar_inventario(robot):
    p = nueva(robot)
    p.j.sustancias["alcohol"] = 3
    antes = copy.deepcopy((p.j.sustancias, p.j.efectos, p.j.adiccion, p.j.stats))
    p.consumir("alcohol")
    p.consumir("alcohol", de_inventario=False)
    assert (p.j.sustancias, p.j.efectos, p.j.adiccion, p.j.stats) == antes


def test_menu_mochila_antiguo_no_puede_soltar_lo_retenido(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 20 * C.ANIO
    p.j.infancia.datos["fase"] = "completa"
    p.j.mochila = [{"id": "reloj", "robado": False}]
    mochila.menu_mochila(p)
    m = p.app.pila[-1]
    soltar = next(o.accion for o in m.opciones if "reloj" in o.texto and o.accion)
    C.cuerpo(p)["edad_dias"] = 15 * C.ANIO
    p.j.infancia.datos["fase"] = "infancia"
    P.retener(p, "mochila", "reloj")
    antes = copy.deepcopy(p.j.mochila)
    soltar()
    assert p.j.mochila == antes


def test_cargar_y_cumplir18_conserva_native_ammo_y_devuelve_una_vez(robot):
    p = nueva(robot)
    p.j.armas["pistola"] = {"cargador": 4, "reserva": 73, "ampliado": True}
    P.retener(p, "armas", "pistola")
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    q = p.app.partida
    assert P.retenidas(q, "armas", "pistola") == 1
    C.cuerpo(q)["edad_dias"] = 18 * C.ANIO
    q.sis.infancia._actualizar_etapa()
    P.actualizar(q)
    assert not q.j.infancia.datos.get("custodia")
    assert q.j.armas["pistola"] == {"cargador": 4, "reserva": 73, "ampliado": True}
    assert P.permitido(q, "armas", "pistola")

def test_transicion_a_18_desbloquea_sin_abrir_servicios_fuera_de_escena(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.j.infancia.datos["fase"] = "transicion"
    assert P.permitido(p, "armas", "pistola")
    inventario.abrir(p)
    assert p.app.pila[-1].titulo == "Tus pertenencias durante la infancia"
    assert not any(o.texto == "Tienda de campaña" for o in p.app.pila[-1].opciones)
