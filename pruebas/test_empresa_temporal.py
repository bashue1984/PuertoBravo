"""Resultados nativos, carga única y recibos ligados a los dos cuerpos."""
import copy
import json

import pygame
import pytest

from juego import empresa_temporal as ET, carga_epocas as CE, viajes_temporales as VT
from juego import ciclo_vida as C, vidas_epocas as V, epocas, menus_empresa_temporal as UI
from juego.entidades import Persona
from pruebas.test_historica import partida, pasado, ir
from pruebas.test_182_trucos import _poner


def ident(p, categoria):
    if categoria == "arma":
        return "pistola"
    if categoria == "vehiculo":
        return next(iter(p.modelos))
    if categoria == "objeto":
        return "botiquin"
    if categoria == "producto":
        return "tomates"
    return next(d["id"] for d in p.datos["adultos"]["sustancias"])


@pytest.mark.parametrize("categoria", sorted(ET.CATEGORIAS))
def test_consulta_pura_y_resultado_bidireccional(robot, categoria):
    p = partida(robot)
    clave = ident(p, categoria)
    antes = copy.deepcopy(p.j.comunidad.empresa_temporal)
    assert ET.definicion(p, categoria, clave) is not None
    assert not ET.conocido(p, categoria, clave)
    assert p.j.comunidad.empresa_temporal == antes
    r = ET.preparar(p, categoria, clave, evento="salida-real")
    assert r and ET.vigente(p, r) and not ET.conocido(p, categoria, clave)
    assert ET.confirmar(p, r, 2)
    assert not ET.vigente(p, r) and not ET.confirmar(p, r, 2)
    assert all(ET.conocido(p, categoria, clave, era) for era in ET.EPOCAS)
    plano = copy.deepcopy(ET.consultar(p))
    assert not ET.confirmar(p, ET.preparar(p, categoria, clave, evento="salida-real"), 2)
    assert ET.consultar(p) == plano


@pytest.mark.parametrize("cantidad", [0, -1, True, float("nan"), float("inf"), "1", None])
def test_cantidad_invalida_no_descubre(robot, cantidad):
    p = partida(robot)
    r = ET.preparar(p, "arma", "pistola")
    assert not ET.confirmar(p, r, cantidad)
    assert not ET.conocido(p, "arma", "pistola")
    assert not ET.confirmar(p, r, 1)


def test_cancelacion_y_definiciones_inexistentes(robot):
    p = partida(robot)
    antes = copy.deepcopy(ET.consultar(p))
    assert ET.preparar(p, "arma", "no-existe") is None
    assert ET.preparar(p, "categoria-falsa", "pistola") is None
    r = ET.preparar(p, "arma", "pistola")
    assert r and ET.vigente(p, r)
    assert ET.consultar(p) == antes  # La consulta no cambia las cuentas ya existentes.
    assert not ET.conocido(p, "arma", "pistola")


@pytest.mark.parametrize("cambio", ["mapa", "cuerpo", "red", "partida", "muerte"])
def test_recibo_caducado_no_descubre(robot, monkeypatch, cambio):
    p = partida(robot)
    r = ET.preparar(p, "arma", "pistola")
    if cambio == "mapa":
        pasado(p)
    elif cambio == "cuerpo":
        p.j.comunidad.ciclo_vida["jugador"] = copy.deepcopy(C.cuerpo(p))
    elif cambio == "red":
        monkeypatch.setattr(p, "online_activo", lambda: True)
    elif cambio == "partida":
        monkeypatch.setattr(p.app, "partida", None)
    else:
        C.estado(p)["muerte_pendiente"] = True
    assert not ET.vigente(p, r)
    assert not ET.confirmar(p, r)
    assert not ET.conocido(p, "arma", "pistola")


def test_trabajador_real_y_muerto_no_producen_dos_veces(robot):
    p = partida(robot)
    q = Persona("peaton", p.j.x, p.j.y, "Trabajador")
    p.personas.append(q)
    r = ET.preparar(p, "arma", "pistola", actor=q)
    assert r and ET.confirmar(p, r)
    otro = ET.preparar(p, "objeto", "botiquin", actor=q)
    q.salud = 0
    assert not ET.confirmar(p, otro)
    assert not ET.conocido(p, "objeto", "botiquin")


def test_observador_no_produce_pero_trabajador_real_si(robot):
    p = partida(robot, trucos=False)
    assert p.sis.espiritu.desbloquear_1929()
    assert p.sis.espiritu.entrar()
    assert ET.preparar(p, "arma", "pistola") is None
    q = Persona("peaton", p.j.x, p.j.y, "Trabajador")
    p.personas.append(q)
    r = ET.preparar(p, "objeto", "botiquin", actor=q)
    assert r and ET.confirmar(p, r)


def test_catalogo_venta_se_abre_y_guardado_conserva_un_solo_plano(robot):
    p = partida(robot)
    d = p.armas_d["pistola"]
    pasado(p)
    assert not epocas.vale_en(d, 1929, "arma")
    assert not epocas.se_vende_aqui(p, d)
    assert ET.confirmar(p, ET.preparar(p, "arma", "pistola"))
    assert epocas.se_vende_aqui(p, d)
    original = copy.deepcopy(ET.consultar(p)["planos"])
    datos = copy.deepcopy(p.a_dict())
    json.dumps(datos, allow_nan=False)
    p.app.empezar_partida(datos)
    q = robot.p
    assert ET.consultar(q)["planos"] == original
    ir(q, "casa_abuela")
    assert ET.consultar(q)["planos"] == original
    assert "empresa_temporal" not in V.capturar(q)


def poner_carga(p, tipo):
    if tipo == "arma":
        clave, pieza = "pistola", {"cargador": 3, "reserva": 17, "desgaste": 42, "marca": "única"}
        p.j.armas[clave] = pieza
    elif tipo == "objeto":
        clave, pieza = "botiquin", 7
        p.j.objetos[clave] = pieza
    elif tipo == "sustancia":
        clave, pieza = ident(p, tipo), 7
        p.j.sustancias[clave] = pieza
    elif tipo == "valor":
        clave, pieza = "reloj", {"id": "reloj", "robado": True, "marca": "única"}
        p.j.mochila.append(pieza)
    else:
        clave, pieza = "tomates", {"id": "tomates", "n": 3, "cad": p.dia + 12, "marca": "única"}
        p.j.encima.append(pieza)
    return clave, pieza


def contenido(p, tipo, clave):
    if tipo == "arma":
        return p.j.armas.get(clave)
    if tipo in ("objeto", "sustancia"):
        return (p.j.objetos if tipo == "objeto" else p.j.sustancias).get(clave, 0)
    return [x for x in (p.j.mochila if tipo == "valor" else p.j.encima) if x.get("id") == clave]


@pytest.mark.parametrize("tipo", ["arma", "objeto", "sustancia", "valor", "producto"])
def test_carga_mueve_pieza_real_y_no_reaparece_en_origen(robot, tipo):
    p = partida(robot)
    _poner(p, "capacidad_ilimitada")
    clave, pieza = poner_carga(p, tipo)
    guardado = copy.deepcopy(pieza)
    assert CE.guardar(p, tipo, clave, pieza=pieza)
    assert not contenido(p, tipo, clave)
    assert len(CE.consultar(p)) == 1
    pasado(p)
    actual = contenido(p, tipo, clave)
    if tipo in ("valor", "producto"):
        assert actual == [guardado]
    elif tipo == "objeto":
        assert actual >= guardado
    else:
        assert actual == guardado
    assert not CE.consultar(p)
    assert not ET.conocido(p, "objeto" if tipo == "valor" else tipo, clave)
    ir(p, "casa_abuela")
    assert not contenido(p, tipo, clave)


def test_arma_duplicada_queda_en_carga_sin_destruir_condicion(robot):
    p = partida(robot)
    pasado(p)
    p.j.armas["pistola"] = {"cargador": 1, "reserva": 2}
    ir(p, "casa_abuela")
    clave, pieza = poner_carga(p, "arma")
    assert CE.guardar(p, "arma", clave, pieza=pieza)
    pasado(p)
    assert p.j.armas["pistola"] == {"cargador": 1, "reserva": 2}
    paquete = CE.consultar(p)[0]
    assert not CE.retirar(p, paquete["id"])
    del p.j.armas["pistola"]
    assert CE.retirar(p, paquete["id"])
    assert p.j.armas["pistola"] == pieza
    assert not CE.retirar(p, paquete["id"])


def test_carga_guardada_conserva_condicion_y_caducidad(robot):
    p = partida(robot)
    clave, pieza = poner_carga(p, "producto")
    assert CE.guardar(p, "producto", clave, pieza=pieza)
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = robot.p
    paquete = CE.consultar(q)[0]
    assert CE.retirar(q, paquete["id"])
    assert q.j.encima[-1] == pieza
    assert not CE.consultar(q)


def test_menu_carga_no_mueve_nada_y_callback_de_otro_cuerpo_no_actua(robot):
    p = partida(robot)
    clave, pieza = poner_carga(p, "arma")
    UI.carga(p)
    m = p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if "pistola" in o.texto.lower())
    assert not CE.consultar(p) and p.j.armas[clave] is pieza
    pasado(p)
    p.app.pila.append(m)  # Un menú antiguo no adquiere autoridad sobre otro cuerpo.
    accion()
    assert not CE.consultar(p)
    p.app.pila[:] = [p]
    UI.carga(p)
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is p


def test_cruces_reales_unicos_y_repetir_llegada_no_emite(robot):
    p = partida(robot)
    salidas, llegadas = [], []
    def salir(viaje):
        assert VT.salida_vigente(p, viaje) and not VT.vigente(p, viaje)
        salidas.append(copy.deepcopy(viaje))
    def llegar(viaje):
        assert VT.vigente(p, viaje) and not VT.salida_vigente(p, viaje)
        llegadas.append(copy.deepcopy(viaje))
    p.eventos.escuchar("viaje_temporal_preparar", salir)
    p.eventos.escuchar("viaje_temporal_completado", llegar)
    for _ in range(2):
        pasado(p)
        ir(p, "casa_abuela")
    assert len(salidas) == len(llegadas) == 4
    assert [v["numero"] for v in llegadas] == [1, 2, 3, 4]
    assert len({v["id"] for v in llegadas}) == 4
    ultimo = llegadas[-1]
    assert VT.vigente(p, ultimo, completado=True)
    assert not VT.llegar(p, ultimo) and len(llegadas) == 4
    falso = dict(ultimo, id="inventado")
    assert not VT.vigente(p, falso, completado=True)
    datos = copy.deepcopy(p.a_dict())
    p.app.empezar_partida(datos)
    q = robot.p
    assert ET.consultar(q)["viajes"]["ultimo"] == ultimo
    assert not VT.llegar(q)


def test_plato_conserva_calidad_y_caducidad_al_cruzar(robot):
    p = partida(robot)
    pieza = {"plato": "tortilla", "n": 2, "nombre": "Tortilla especial", "cad": p.dia + 3,
             "hambre": 70, "sed": 0, "salud": 13, "animo": 4}
    p.j.encima.append(pieza)
    assert CE.guardar(p, "plato", "tortilla", pieza=pieza)
    assert pieza not in p.j.encima
    pasado(p)
    assert p.j.encima.count(pieza) == 1
    assert not CE.consultar(p)


def test_llegada_reentrante_se_rechaza_sin_duplicar_eventos(robot):
    p = partida(robot)
    llamadas = []
    def reentrar(viaje):
        llamadas.append(viaje["id"])
        assert not VT.llegar(p, viaje)
    p.eventos.escuchar("viaje_temporal_completado", reentrar)
    pasado(p)
    assert len(llamadas) == 1
    assert not getattr(p, "_llegada_temporal_en_curso", False)
    assert ET.consultar(p)["viajes"]["pendiente"] is None


def test_salida_revalida_cuerpo_despues_de_callbacks(robot, monkeypatch):
    p = partida(robot)
    linea = V.crear_linea(p)
    original = copy.deepcopy(linea["perfiles"])
    def cambiar(viaje):
        p.j.comunidad.ciclo_vida["jugador"] = copy.deepcopy(C.cuerpo(p))
    def captura_prohibida():
        pytest.fail("Una salida obsoleta no prepara el reemplazo de cuerpo")
    p.eventos.escuchar("viaje_temporal_preparar", cambiar)
    monkeypatch.setattr(p.sis.espiritu, "preparar_cambio", captura_prohibida)
    assert not p.sis.historica.preparar_mapa(p.lugares["pb1929_casa_familiar"].mapa)
    assert linea["perfiles"] == original
    assert p.sis.historica.pendiente is None


def test_cocinero_registrado_rechaza_copias_bajas_y_roster_obsoleto(robot):
    p = partida(robot)
    f = {"id": "cocinero-real", "n": "Cocinero", "baja": 0, "tarea": "cocinero"}
    p.j.banda_gente.append(f)
    assert ET.preparar(p, "arma", "pistola", actor=dict(f)) is None
    r = ET.preparar(p, "arma", "pistola", actor=f)
    assert r and ET.confirmar(p, r)
    f["baja"] = p.dia + 1
    assert ET.preparar(p, "objeto", "botiquin", actor=f) is None
    f["baja"] = 0
    r = ET.preparar(p, "objeto", "botiquin", actor=f)
    assert r
    p.j.banda_gente.remove(f)
    assert not ET.confirmar(p, r) and not ET.conocido(p, "objeto", "botiquin")


def test_jetpack_transfiere_su_combustible_sin_rellenar_otro(robot):
    from juego import movilidad_personal as MP
    p = partida(robot)
    p.j.objetos["jetpack"] = 1
    MP._estado(p)["combustible"] = 37.5
    assert CE.guardar(p, "objeto", "jetpack", pieza=1)
    assert MP._estado(p)["combustible"] == 0
    pasado(p)
    assert p.j.objetos["jetpack"] == 1 and MP._estado(p)["combustible"] == 37.5
    assert not CE.consultar(p)
    assert CE.guardar(p, "objeto", "jetpack", pieza=1)
    paquete = CE.consultar(p)[0]
    p.j.objetos["jetpack"] = 1
    MP._estado(p)["combustible"] = 12
    assert not CE.retirar(p, paquete["id"])
    assert MP._estado(p)["combustible"] == 12 and paquete in CE.consultar(p)


def test_jetpack_en_uso_no_se_desmonta_desde_carga(robot):
    from juego import movilidad_personal as MP
    p = partida(robot)
    p.j.objetos["jetpack"] = 1
    MP._estado(p).update(modo="jetpack", fase="vuelo", alt=25, combustible=42,
                        mapa=p.mundo.id, x=p.j.x, y=p.j.y)
    p._movilidad_jugador = p.j
    p.interior = False
    assert MP.activo(p)
    assert not CE.guardar(p, "objeto", "jetpack", pieza=1)
    assert p.j.objetos["jetpack"] == 1 and MP._estado(p)["combustible"] == 42


@pytest.mark.parametrize("premio", [False, True])
def test_carga_no_queda_atrapada_en_cuerpo_anterior(robot, premio):
    p = partida(robot)
    clave, pieza = poner_carga(p, "objeto")
    anterior = C.cuerpo(p)["id"]
    assert CE.guardar(p, "objeto", clave, pieza=pieza)
    if premio:
        assert p.sis.espiritu.desbloquear_1929() and p.sis.espiritu.entrar()
        assert p.sis.espiritu.reencarnar()
    else:
        assert p.sis.espiritu.renacer_hospital()
    actual = C.cuerpo(p)["id"]
    assert actual != anterior
    entrada = CE.consultar(p)[0]
    assert entrada["cuerpo"] == actual
    assert CE.relevar(p, anterior) == 0
    assert CE.retirar(p, entrada["id"]) and p.j.objetos[clave] == pieza


def test_carga_no_se_transfiere_desde_persona_viva_por_su_nombre(robot):
    p = partida(robot)
    clave, pieza = poner_carga(p, "objeto")
    anterior = C.cuerpo(p)["id"]
    assert CE.guardar(p, "objeto", clave, pieza=pieza)
    antes = copy.deepcopy(CE.consultar(p))
    assert CE.relevar(p, anterior) == 0
    assert CE.relevar(p, "persona-inventada") == 0
    assert CE.consultar(p) == antes


def test_heredero_real_recibe_la_carga_empaquetada(robot):
    from pruebas.test_continuacion_vida import preparar
    from pruebas.test_herencia_personaje import hijo, elegir
    p = preparar(robot, trucos=False, velocidad_edad=1)
    hijo(p)
    clave, pieza = poner_carga(p, "objeto")
    anterior = C.cuerpo(p)["id"]
    assert CE.guardar(p, "objeto", clave, pieza=pieza)
    p.j.salud = 0
    p.morir()
    elegir(robot, "Continuar como Elena")
    robot.saltar_dialogos()
    assert C.cuerpo(p)["id"] != anterior
    entrada = CE.consultar(p)[0]
    assert entrada["cuerpo"] == C.cuerpo(p)["id"]
    assert CE.retirar(p, entrada["id"]) and p.j.objetos[clave] == pieza
