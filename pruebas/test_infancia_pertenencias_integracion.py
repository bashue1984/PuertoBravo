"""El inventario real conserva la edad y libera la custodia de partidas antiguas."""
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


def test_el_menu_no_ofrece_confiscar_y_conserva_la_pertenencia(robot):
    p = nueva(robot)
    p.j.objetos["jetpack"] = 1
    p.j.infancia.datos["custodia"] = [
        dict(categoria="objetos", id="jetpack", cantidad=1, lugar="", guardian_id="madre")]
    antes = copy.deepcopy(p.j.objetos)
    inventario.abrir(p)
    assert not any("tutor" in o.texto for o in p.app.pila[-1].opciones)
    escoger(p.app.pila[-1], "Tus pertenencias")
    seccion = p.app.pila[-1]
    fila = next(f for f in P.listado(p) if f["id"] == "jetpack")
    escoger(seccion, M.nombre(p, fila))
    detalle = p.app.pila[-1]
    assert not any("tutor" in o.texto or "Entregar" in o.texto for o in detalle.opciones)
    assert not p.j.infancia.datos.get("custodia")
    assert p.j.objetos == antes
    assert fila["bloqueado"] and not fila["custodia"]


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


def test_menu_mochila_antiguo_no_abre_el_mundo_fuera_de_la_escena(robot):
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 20 * C.ANIO
    p.j.infancia.datos["fase"] = "completa"
    p.j.mochila = [{"id": "reloj", "robado": False}]
    mochila.menu_mochila(p)
    m = p.app.pila[-1]
    soltar = next(o.accion for o in m.opciones if "reloj" in o.texto and o.accion)
    C.cuerpo(p)["edad_dias"] = 15 * C.ANIO
    p.j.infancia.datos["fase"] = "infancia"
    antes = copy.deepcopy(p.j.mochila)
    soltar()
    assert p.j.mochila == antes


def test_cargar_custodia_antigua_conserva_ammo_y_desbloquea_a18(robot):
    p = nueva(robot)
    p.j.armas["pistola"] = {"cargador": 4, "reserva": 73, "ampliado": True}
    p.j.infancia.datos["custodia"] = [
        dict(categoria="armas", id="pistola", cantidad=1, lugar="", guardian_id="madre")]
    guardado = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(guardado)
    q = p.app.partida
    assert P.retenidas(q, "armas", "pistola") == 0
    assert not P.permitido(q, "armas", "pistola")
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


def test_botiquin_de_custodia_antigua_esta_disponible_sin_copias(robot):
    p = nueva(robot)
    p.j.objetos["botiquin"] = 2
    p.j.salud = 35
    p.j.infancia.datos["custodia"] = [
        dict(categoria="objetos", id="botiquin", cantidad=2, lugar="", guardian_id="madre")]
    p.usar_botiquin()
    assert p.j.objetos["botiquin"] == 1 and p.j.salud > 35
    assert not p.j.infancia.datos.get("custodia")


def test_la_escena_conserva_lotes_y_caducidades_sin_custodia(robot):
    p = nueva(robot)
    p.j.salud = 30
    p.j.encima = [{"plato": "sopa", "nombre": "Sopa", "n": 2, "cad": 5, "salud": 10},
                  {"plato": "sopa", "nombre": "Sopa", "n": 3, "cad": 10, "salud": 20}]
    antes = copy.deepcopy(p.j.encima)
    destino = []
    for lote in list(p.j.encima):
        assert p.comer_lote(p.j.encima, lote) is None
        assert p.pasar_lote(p.j.encima, destino, lote, 1, 99) == 0
    assert p.j.encima == antes and destino == [] and p.j.salud == 30
    assert p.cocinar(None, {"ingredientes": []}) is None


def test_callback_de_cocina_anterior_no_tira_comida_en_el_prologo(robot):
    from juego import menus_cocina
    p = nueva(robot)
    C.cuerpo(p)["edad_dias"] = 20 * C.ANIO
    p.j.infancia.datos["fase"] = "completa"
    casa = p.lug("casa_abuela")
    p.j.despensa[casa.id] = [{"plato": "sopa", "nombre": "Sopa", "n": 3, "cad": 0, "salud": 10}]
    menus_cocina.menu_sitio(p, casa, "nevera")
    next(o.accion for o in p.app.pila[-1].opciones if "Sopa" in o.texto and o.accion)()
    tirar = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Tirarlo todo"))
    C.cuerpo(p)["edad_dias"] = 13 * C.ANIO
    p.j.infancia.datos["fase"] = "infancia"
    antes = copy.deepcopy(p.j.despensa)
    tirar()
    assert p.j.despensa == antes


def test_vuelo_repostaje_e_hiperimpulso_no_eluden_las_restricciones(robot):
    from juego import movilidad_personal as V, hiperimpulso as H
    p = nueva(robot)
    p.j.objetos.update(jetpack=1, hiperimpulsor=1, bidon=2)
    antes = copy.deepcopy((p.j.objetos, p.j.dinero, p.j.x, p.j.y))
    assert not V.despegar(p, "jetpack")
    assert not V.despegar(p, "libre")
    assert not V.repostar(p)
    assert not V.repostar(p, tienda=True)
    assert not V.puede_viajar(p)
    assert not H.disponible(p)
    p.usar_bidon()
    assert (p.j.objetos, p.j.dinero, p.j.x, p.j.y) == antes
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    p.j.infancia.datos["fase"] = "transicion"
    assert P.permitido(p, "objetos", "hiperimpulsor")
    assert not H.disponible(p) and not V.despegar(p)
    assert (p.j.objetos, p.j.dinero, p.j.x, p.j.y) == antes


def test_mascara_sigue_pudiendo_alternarse_sin_afectar_a_npcs(robot):
    from juego import equipo_especial as E
    from juego.entidades import Persona
    p = nueva(robot)
    p.j.objetos["mascara_gas"] = 1
    E.estado(p.j)["mascara_gas"] = True
    opciones = E.opciones_proteccion(p)
    alternar = next(o.accion for o in opciones if "Máscara" in o.texto)
    alternar()
    assert not E.estado(p.j).get("mascara_gas")
    assert not E._protegido(p, p.j, "mascara_gas")
    npc = Persona("enemigo", 0, 0)
    E.estado(npc)["mascara_gas"] = True
    assert E._protegido(p, npc, "mascara_gas")


def test_equipo_disponible_no_permite_salir_del_prologo(robot):
    from juego import pecios, movilidad_personal as V
    p = nueva(robot)
    p.j.equipo_buceo = True
    p.j.paracaidas = 2
    p.buceando = True
    assert pecios.equipo_disponible(p)
    assert p.con_propulsor()
    p.buceando = False
    antes = copy.deepcopy((p.caida, p.j.paracaidas, p.j.stats))
    p.empezar_caida(50, "edificio")
    assert not V.paracaidas(p)
    assert (p.caida, p.j.paracaidas, p.j.stats) == antes
    C.cuerpo(p)["edad_dias"] = 18 * C.ANIO
    assert pecios.equipo_disponible(p)
    assert p.j.paracaidas == 2
