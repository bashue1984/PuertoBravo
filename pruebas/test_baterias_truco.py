"""Baterías personales por compras, menús, reloj, títulos y carga nativos."""
import copy
import json

import pygame
import pytest

from juego import baterias_truco as BI, portatil as P, energia_vehiculos as EV
from juego import ciclo_vida as C, nucleo_estado as NE, posesion_estado as PE
from juego import patrimonio_epocas as PA, trucos as T
from juego.menus import Menu
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_184_portatil import _cerrar
from pruebas.test_movilidad_ocio_mayores import base as movilidad
from pruebas.test_necesidades_npc import _persona
from pruebas.test_recursos_oficios import iniciar_npc
from pruebas.test_espiritu_acciones import preparar as espiritu
from pruebas.test_posesion_limites import _persona as huesped


TRUCO = "baterias_infinitas"


def preparar(robot):
    p = _partida(robot, vida_realista=True, combustible=True, movil_bateria="apaga",
                 portatil_bateria="normal", llamadas_desconocidos="no")
    p.mision = p.trabajo = None
    p.app.pila[:] = [p]
    p.j.dinero = 10000
    C.cuerpo(p)["edad_dias"] = 30 * C.ANIO
    return p


def al_aire_libre(p):
    """Busca un punto nativo sin enchufe; no sustituye las reglas del aparato."""
    for x in range(20, int(p.mundo.ancho), 40):
        for y in range(20, int(p.mundo.alto), 40):
            p.j.x, p.j.y = p.mundo.punto_libre(x, y)
            if P.enchufe_aqui(p) is None:
                return
    pytest.fail("El mapa de prueba necesita un punto real sin enchufe.")


def comprar_portatil(p, externa=False):
    tienda = p.lugares["bazar"]
    opciones = P.opciones_tienda(p, tienda)
    precio = P.precio(p, P.modelo_def(p, "teclea_14"), tienda)
    dinero = p.j.dinero
    next(o for o in opciones if "Teclea 14" in o.texto).accion()
    assert P.estado(p)["modelo"] == "teclea_14" and p.j.dinero == dinero - precio
    if externa:
        next(o for o in P.opciones_tienda(p, tienda) if o.texto.startswith("Batería externa")).accion()
        assert P.estado(p)["externa"] == P.AJ.entero("externa_cargas")
    al_aire_libre(p)
    return P.estado(p)


def coche(p, *, propio=False, dx=0):
    v = p.crear_vehiculo("flotador_leche", p.j.x + dx, p.j.y, 0)
    assert EV.electrico(v)
    if propio:
        assert p.hacer_mio(v, callar=True) and p.es_mio(v)
    else:
        assert not p.es_mio(v)
    return v


def test_interruptor_empieza_quitado_y_no_reescribe_ajustes_ni_crea_aparatos(robot):
    p = preparar(robot)
    assert T.POR_ID[TRUCO]["tipo"] == "interruptor"
    assert not p.truco_guardado(TRUCO) and not p.truco(TRUCO)
    cfg = copy.deepcopy(p.cfg.v)
    portatil = copy.deepcopy(p.j.portatil)
    apoyos = copy.deepcopy(p.sis.apoyos_movilidad.estado())
    dinero, coches = p.j.dinero, list(p.vehiculos)
    _poner(p, TRUCO)
    assert p.cfg.v == cfg and p.j.portatil == portatil
    assert p.sis.apoyos_movilidad.estado() == apoyos
    assert p.j.dinero == dinero and p.vehiculos == coches
    assert not P.tiene(p)
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_m, pygame.KMOD_SHIFT)
    assert p.app.pila[-1] is p and "No tienes ordenador portátil" in robot.dicho()
    assert not P.tiene(p) and P.estado(p)["externa"] == 0
    p.truco_alternar(TRUCO)
    assert not p.truco(TRUCO) and p.cfg.v == cfg


def test_movil_agotado_enciende_con_m_y_no_emite_avisos_falsos(robot):
    p = preparar(robot)
    st = p.j.movil_vivo
    st.bateria = 0.
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_m)
    assert p.app.pila[-1] is p and "no enciende" in robot.dicho()
    _poner(p, TRUCO)
    assert st.bateria == 100.
    robot.app.voz.registro.clear()
    robot.tecla(pygame.K_m)
    assert isinstance(p.app.pila[-1], Menu)
    assert any(o.texto.startswith("Ajustes del móvil:") and "100" in o.texto
               for o in p.app.pila[-1].opciones)
    p.sis.movil.gastar(1000)
    assert st.bateria == 100 and not p.sis.movil.sin_bateria()
    assert "poca batería" not in robot.dicho() and "no enciende" not in robot.dicho()
    _cerrar(robot)
    p.truco_alternar(TRUCO)
    st.bateria = 21.
    robot.app.voz.registro.clear()
    p.sis.movil.gastar(2)
    assert st.bateria == 19 and "poca batería" in robot.dicho()
    p.sis.movil.gastar(50)
    assert st.bateria == 0 and p.sis.movil.sin_bateria()
    robot.tecla(pygame.K_m)
    assert p.app.pila[-1] is p and "no enciende" in robot.dicho()


def test_movil_consume_tiempo_normal_al_quitar_el_truco(robot):
    p = preparar(robot)
    _poner(p, TRUCO)
    p.eventos.emitir("tiempo", minutos=30., dt=0.)
    assert p.j.movil_vivo.bateria == 100
    p.truco_alternar(TRUCO)
    p.eventos.emitir("tiempo", minutos=30., dt=0.)
    assert 0 < p.j.movil_vivo.bateria < 100
    assert p.cfg["movil_bateria"] == "apaga" and p.cfg["vida_realista"]


def test_portatil_agotado_arranca_y_su_reloj_nativo_no_gasta_ni_usa_la_externa(robot):
    p = preparar(robot)
    st = comprar_portatil(p, externa=True)
    cargas, dinero = st["externa"], p.j.dinero
    st.update(bateria=0., apagado=True, cerrado=None)
    _poner(p, TRUCO)
    st["bateria"] = 0.  # También se recupera al usarlo, no solo al poner el interruptor.
    robot.tecla(pygame.K_m, pygame.KMOD_SHIFT)
    m = p.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo.startswith("Portátil") and m.enchufe is None
    assert st["bateria"] == 100 and st["externa"] == cargas and not st["apagado"]
    m.t -= 120
    m.al_entrar()  # El mismo reloj monotónico que usa el menú al volver de una aplicación.
    assert p.app.pila[-1] is m and st["bateria"] == 100 and st["externa"] == cargas
    assert p.j.dinero == dinero
    p.truco_alternar(TRUCO)
    m.t -= 60
    m.al_entrar()
    assert 0 < st["bateria"] < 100 and st["externa"] == cargas
    _cerrar(robot)
    st.update(bateria=100., apagado=True, cerrado=None)
    robot.tecla(pygame.K_m, pygame.KMOD_SHIFT)
    assert p.app.pila[-1].titulo.startswith("Portátil") and st["bateria"] < 100
    assert p.cfg["portatil_bateria"] == "normal"


def test_accion_externa_ya_abierta_no_gasta_cargas_tras_activar(robot):
    p = preparar(robot)
    st = comprar_portatil(p, externa=True)
    st["bateria"] = 40.
    m = P.abrir(p)
    assert m is p.app.pila[-1]
    accion = next(o.accion for o in m.opciones if o.texto == "Cargar con la batería externa")
    cargas, dinero = st["externa"], p.j.dinero
    _poner(p, TRUCO)
    accion()
    assert st["bateria"] == 100 and st["externa"] == cargas and p.j.dinero == dinero
    assert not any(o.texto == "Cargar con la batería externa" for o in m.opciones)
    p.truco_alternar(TRUCO)
    st["bateria"] = 40.
    m.refrescar(False)
    next(o for o in m.opciones if o.texto == "Cargar con la batería externa").accion()
    assert 40 < st["bateria"] <= 100 and st["externa"] == cargas - 1


def test_silla_comprada_recupera_motor_y_vuelve_a_consumir_al_apagar(robot):
    p, l = movilidad(robot)
    p.cfg["permitir_trucos"] = True
    s = p.sis.apoyos_movilidad
    assert s.comprar(l, "silla_motor")
    e = s.actual()[1]
    stock = s._stock(l, s.ficha("silla_motor"))["cantidad"]
    dinero = p.j.dinero
    e["carga"] = 0.
    lento = s.factor()
    _poner(p, TRUCO)
    assert e["carga"] == 100 and s.factor() > lento
    p.j.x, p.j.y, p.j.dir = p.mundo.plaza_junto_a(l)
    antes = p.pos()
    robot.frames(20, mantener=(pygame.K_UP,))
    assert p.pos() != antes and e["carga"] == 100 and p.j.veh is None
    s._gastar(p.j, .25)
    p.j.x += 1
    s._gastar(p.j, .25)
    assert e["carga"] == 100
    p.truco_alternar(TRUCO)
    p.j.x += 1
    s._gastar(p.j, .25)
    assert 0 < e["carga"] < 100
    assert p.j.dinero == dinero and s._stock(l, s.ficha("silla_motor"))["cantidad"] == stock


@pytest.mark.parametrize("nucleo", [False, True])
def test_silla_real_npc_y_nucleo_conserva_bateria_finita(robot, nucleo):
    p, l = movilidad(robot, realista=True)
    p.cfg["permitir_trucos"] = True
    q = _persona(p, lugar=l, dinero=3000)
    C.cuerpo(p, q)["edad_dias"] = 70 * C.ANIO
    p.sis.salud_social.estado(q)["afecciones"] = {
        "artritis": dict(dias=0, desde=p.dia, medicada=-1, severidad=60)}
    s = p.sis.apoyos_movilidad
    s._npc(q)
    assert s.actual(q)[0]["id"] == "silla_motor" and q.dinero == 500
    if nucleo:
        q.ficha = {"confianza": 100}
        assert p.sis.nucleo.agregar(q) and NE.miembro(p, q)
    e = s.actual(q)[1]
    e["carga"] = 12.
    _poner(p, TRUCO)
    assert e["carga"] == 12 and s.actual(q)[1] is e
    s._gastar(q, .25)
    q.x += 1
    s._gastar(q, .25)
    assert 0 < e["carga"] < 12 and q.dinero == 500
    e["carga"] = 0.
    BI.sincronizar(p)
    assert s.actual(q)[1]["carga"] == 0 and s.factor(q) < 1


def test_electrico_con_titulo_nativo_se_recarga_aun_aparcado_y_sin_pago(robot):
    p = preparar(robot)
    v = coche(p, propio=True)
    v.bateria = 0.
    p.j.movil_vivo.bateria = 0.
    _poner(p, TRUCO)
    assert p.j.veh is None and v.bateria == EV.capacidad(v) and p.es_mio(v)
    capacidad, dinero = EV.capacidad(v), p.j.dinero
    v.bateria = 0.
    assert "Batería:" in p.combustible_txt(v) and v.bateria == capacidad
    assert p.gastar_combustible(v, 10., metros=1000) and v.bateria == capacidad
    assert p.j.dinero == dinero
    p.truco_alternar(TRUCO)
    assert p.gastar_combustible(v, 10., metros=1000) and 0 < v.bateria < capacidad


@pytest.mark.parametrize("ocupado", [False, True])
def test_electrico_ajeno_no_se_recarga_por_estar_ocupado(robot, ocupado):
    p = preparar(robot)
    v = coche(p)
    if ocupado:
        p._subir(v, True, callar=True)
        assert p.j.veh is v and not p.es_mio(v)
    v.bateria = 5.
    _poner(p, TRUCO)
    assert v.bateria == 5 and EV.bateria(v, p) == 5
    assert p.gastar_combustible(v, 10., metros=1000)
    assert 0 < v.bateria < 5
    v.bateria = 0.
    assert not p.gastar_combustible(v, .1, metros=1) and v.bateria == 0


def test_flota_de_negocio_propio_sigue_finita_sin_titulo_del_vehiculo(robot, monkeypatch):
    p, l, s, r, _ = iniciar_npc(robot, monkeypatch)
    p.cfg["permitir_trucos"] = True
    p.j.dinero = 1000000
    assert PA.comprar(p, l) and l.id in p.j.propiedades
    v = s._npc_vehiculo
    assert v in p.vehiculos and not p.es_mio(v)
    v.bateria = 5.
    _poner(p, TRUCO)
    BI.sincronizar(p)
    assert EV.bateria(v, p) == 5.
    assert p.gastar_combustible(v, 10., metros=1000) and 0 < v.bateria < 5
    assert l.id in p.j.propiedades and not p.es_mio(v)


def test_combustible_infinito_conserva_su_regla_independiente(robot):
    p = preparar(robot)
    v = coche(p)
    p._subir(v, True, callar=True)
    assert p.j.veh is v and not p.es_mio(v)
    v.bateria = 5.
    _poner(p, "combustible_infinito")
    assert not p.truco(TRUCO)
    assert p.gastar_combustible(v, 10., metros=1000) and v.bateria == 5
    _poner(p, TRUCO)
    assert v.bateria == 5
    p.truco_alternar(TRUCO)
    assert p.truco("combustible_infinito")
    assert p.gastar_combustible(v, 10., metros=1000) and v.bateria == 5
    p.truco_alternar("combustible_infinito")
    assert p.gastar_combustible(v, 10., metros=1000) and v.bateria < 5


@pytest.mark.parametrize("nucleo", [False, True])
def test_posesion_conserva_baterias_del_alma_sin_recargar_equipo_ajeno(robot, nucleo):
    p = espiritu(robot, True)
    p.cfg["combustible"] = True
    p.cfg["portatil_bateria"], p.cfg["movil_bateria"] = "normal", "apaga"
    q = huesped(p, "civil")
    if nucleo:
        q.ficha = {"confianza": 100}
        assert p.sis.nucleo.agregar(q)
    P.estado(p).update(modelo="teclea_14", bateria=12., externa=2)
    v = coche(p, propio=True)
    ajeno = coche(p, dx=10)
    _poner(p, TRUCO)
    assert p.sis.posesion.entrar(q) and PE.activa(p)
    assert p.truco_guardado(TRUCO) and not p.truco(TRUCO) and p.truco_fuente(TRUCO)
    assert BI.activo(p) and not BI.activo(p, q)
    p.j.movil_vivo.bateria = 12.
    p.j.portatil["bateria"] = 12.
    v.bateria = ajeno.bateria = 5.
    BI.sincronizar(p)
    assert (p.j.movil_vivo.bateria, p.j.portatil["bateria"], v.bateria) == (100., 100., EV.capacidad(v))
    assert ajeno.bateria == 5. and not p.es_mio(ajeno)
    p.sis.movil.gastar(1)
    P.gastar(p, 1.)
    p.gastar_combustible(v, 1., metros=10)
    p.gastar_combustible(ajeno, 1., metros=10)
    assert p.j.movil_vivo.bateria == 100 and p.j.portatil["bateria"] == 100
    assert v.bateria == EV.capacidad(v) and 0 < ajeno.bateria < 5
    assert p.j.portatil["externa"] == 2
    assert p.sis.posesion.liberar() and p.truco(TRUCO)
    assert p.sis.movil.st().bateria == 100 and P.estado(p)["bateria"] == 100
    assert EV.bateria(v, p) == EV.capacidad(v)


def test_interruptor_guardado_recupera_aparatos_al_abrir_en_partida_nueva(robot):
    p = preparar(robot)
    st = comprar_portatil(p, externa=True)
    _poner(p, TRUCO)
    cfg = copy.deepcopy(p.cfg.v)
    cargas, cuerpo = st["externa"], C.cuerpo(p)["id"]
    guardado = json.loads(json.dumps(p.a_dict()))
    p.app.empezar_partida(guardado)
    p = p.app.partida
    assert C.cuerpo(p)["id"] == cuerpo and p.truco_guardado(TRUCO) and p.truco(TRUCO)
    assert p.cfg.v == cfg and P.estado(p)["externa"] == cargas
    p.j.movil_vivo.bateria = p.j.portatil["bateria"] = 0.
    al_aire_libre(p)
    robot.tecla(pygame.K_m)
    assert isinstance(p.app.pila[-1], Menu) and p.j.movil_vivo.bateria == 100
    _cerrar(robot)
    robot.tecla(pygame.K_m, pygame.KMOD_SHIFT)
    assert p.app.pila[-1].titulo.startswith("Portátil") and p.j.portatil["bateria"] == 100
    assert p.j.portatil["externa"] == cargas
