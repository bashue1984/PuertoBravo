"""Yacimientos, turnos, refino y escasez a través de las épocas."""
import json

from juego import aparatos_casa, menus_lugar, recursos_mineros as M, reservas_locales as RL, redes_urbanas as R, servicios_urbanos
from juego.almacen_industrial import existencias
from juego.entidades import Jugador
from pruebas.ayudas import elegir
from pruebas.test_182_trucos import _partida, _poner


def test_extraccion_cuadrilla_y_guardado(robot):
    p = _partida(robot)
    d = RL.catalogo(p)["diamante"]
    p.teletransportar(*R.punto(p, "pozo_mina"))
    p.j.dinero = 1500
    servicios_urbanos.abrir(p)
    elegir(robot, "Canteras, minas")
    elegir(robot, "Diamantes")
    elegir(robot, "Trabajar una hora")
    assert RL.queda(p, d) == d["reserva"] - 1 and existencias(p)["diamante"] == 1
    elegir(robot, "Vender el lote")
    assert p.j.dinero == 1850 and not existencias(p)["diamante"]
    elegir(robot, "Contratar cuadrilla")
    p.dia += 1
    M.dia(p)
    M.dia(p)
    assert existencias(p)["diamante"] == 1 and p.j.dinero == 1850 - M._sueldo(d)
    p.j.dinero = 0
    p.dia += 1
    M.dia(p)
    assert existencias(p)["diamante"] == 1 and p.j.dinero == 0
    copia = Jugador()
    copia.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert copia.redes.datos == p.j.redes.datos


def test_plataforma_refino_y_repostaje(robot):
    p = _partida(robot, combustible=True)
    p.j.dinero = 50
    d = RL.catalogo(p)["crudo"]
    RL.estado(p)["reservas"] = {"crudo": 2}
    p.teletransportar(*R.punto(p, "plataforma"))
    M.trabajar(p, d)
    assert existencias(p)["crudo"] == 2 and not RL.publico(p, "crudo")
    v = p.crear_vehiculo("sedan", *p.pos(), 0, None)
    v.litros = 0
    assert not p.repostar(v, 4) and p.j.dinero == 50
    p.teletransportar(*R.punto(p, "refineria"))
    refino = M._trabajos(p)["combustible"]
    R.averias(p)[:] = ["linea"]
    M.trabajar(p, refino)
    assert existencias(p)["crudo"] == 2
    R.averias(p).clear()
    M.trabajar(p, refino)
    assert not existencias(p)["crudo"] and existencias(p)["combustible"] == 3
    assert p.repostar(v, 4) == 4 and existencias(p)["combustible"] == 2 and p.j.dinero == 50
    _poner(p, "combustible_infinito")
    assert p.repostar(v, 4) == 4 and existencias(p)["combustible"] == 2
    assert not RL.publico(p, "crudo")


def test_escasez_disturbios_y_donativo(robot):
    p = _partida(robot)
    antes = R.potencia(p)
    d = RL.catalogo(p)["carbon"]
    RL.estado(p)["reservas"] = {"carbon": 1}
    existencias(p)["carbon"] = 10
    M.dia(p)
    assert not RL.queda(p, d) and R.potencia(p) == antes - 50
    assert "pánico" in M._crisis(p)
    p.dia += 1
    M.dia(p)
    assert M._motin(p) and "Disturbios" in p.pe_registro(p.dia, "asunto_municipal")[-1]["texto"]
    p.teletransportar(*R.punto(p, "pozo_mina"))
    M.trabajar(p, RL.catalogo(p)["plata"])
    assert "plata" not in existencias(p)
    servicios_urbanos.abrir(p)
    elegir(robot, "Canteras, minas")
    elegir(robot, "Carbón mineral")
    elegir(robot, "Ceder el lote")
    assert not M._motin(p) and RL.queda(p, d) == 10 and not existencias(p)["carbon"]


def test_horno_y_fogones_una_carga_por_receta(robot, monkeypatch):
    p = _partida(robot)
    l = next(x for x in p.lugares.values() if x.tipo == "casa")
    if l.id not in p.j.propiedades:
        p.j.propiedades.append(l.id)
    receta = next(r for r in p.datos["recetas_aparatos"] if r["id"] == "lasana_casa")
    monkeypatch.setattr(p.mundo, "epoca", 1929)
    assert aparatos_casa.equipo(p, l, "horno")["id"] == "horno_gas"
    assert aparatos_casa.equipo(p, l, "cocina")["id"] == "fogones_gas"
    RL.estado(p)["reservas"] = {"gas": 1}
    for _ in range(2):
        p.despensa(l)[:] = [p._lote_de(p.producto(i), 1) for i in receta["ingredientes"]]
        if RL.publico(p, "gas"):
            assert p.cocinar(l, receta, mano=1)
            assert not RL.publico(p, "gas")
        else:
            assert p.cocinar(l, receta, mano=1) is None and not p.receta_falta(l, receta)
            _poner(p, "combustible_infinito")
            assert p.cocinar(l, receta, mano=1) and not RL.publico(p, "gas")
    monkeypatch.setattr(p.mundo, "epoca", 2026)
    assert RL.publico(p, "gas") and aparatos_casa.equipo(p, l, "cocina")["id"] == "vitro"


def test_historias_sin_mezclar_almacenes(robot):
    p = _partida(robot)
    assert "crudo" not in RL.catalogo(p, 410)
    assert "crudo" in RL.catalogo(p, 1912)
    menu = M.opciones_epoca(p, 410, lambda: True)
    antes = p.dia, p.reloj, p.pos()
    menu[0].accion()
    elegir(robot, "Oro")
    elegir(robot, "Trabajar un turno")
    elegir(robot, "Trabajar un turno")
    assert existencias(p, 410)["oro"] == 1 and "oro" not in existencias(p)
    assert (p.dia, p.reloj, p.pos()) == antes
    p.cfg["servicios_urbanos"] = False
    assert not M.opciones_epoca(p, 410, lambda: True)


def test_combustible_respaldo_y_queroseno(robot):
    p = _partida(robot, combustible=True, vuelo_combustible=True)
    p.j.dinero = 5000
    v = p.crear_vehiculo("helicoptero", *p.pos(), 0, None)
    v.queroseno = 15
    RL.estado(p)["reservas"] = {"crudo": 0}
    R.averias(p)[:] = ["linea"]
    R.instalar(p, "grupo")
    assert p.j.dinero == 5000 and "grupo" not in R.red(p).get("equipo", ())
    R.red(p)["equipo"] = ["grupo"]
    assert not R.suministro(p, "luz")
    assert not p.vuelo_repostar(v) and v.queroseno == 15 and p.j.dinero == 5000
    _poner(p, "combustible_infinito")
    assert R.suministro(p, "luz") and not R.suministro(p, "luz", publico=True)
    assert p.vuelo_repostar(v) and v.queroseno == 100 and p.j.dinero == 5000
    assert not RL.publico(p, "crudo") and not RL.entrega_publica(p)
    p.cfg["permitir_trucos"] = False
    assert not R.suministro(p, "luz")


def test_contrato_encadenado_y_turno_suspendido(robot):
    p = _partida(robot)
    p.j.dinero = 600
    e = RL.estado(p)
    e["empleo"] = ["crudo", "combustible"]
    R.averias(p)[:] = ["linea"]
    M.dia(p)
    assert existencias(p)["crudo"] == 11 and not existencias(p).get("combustible")
    assert p.j.dinero == 600 - M._sueldo(RL.catalogo(p)["crudo"])
    p.dia += 1
    M.dia(p)
    assert existencias(p)["crudo"] == 20 and existencias(p)["combustible"] == 3


def test_tomo_y_roma(robot):
    from pruebas.test_cronicas_mundo import tomo
    from pruebas.test_comunidades import elegir as opcion
    p = tomo(robot)
    antes = p.dia, p.reloj, p.mundo, p.pos()
    opcion(robot, "Roma, año")
    opcion(robot, "Minería de la época")
    opcion(robot, "Cobre")
    opcion(robot, "Trabajar un turno")
    assert existencias(p, 410)["cobre"] == 9 and (p.dia, p.reloj, p.mundo, p.pos()) == antes


def test_dia_urbanizacion_y_ahorro_de_combustible(robot):
    p = _partida(robot)
    p.j.dinero = 2000
    RL.estado(p)["empleo"] = ["crudo", "combustible"]
    p.dia_nuevo(p.dia + 1)
    assert existencias(p)["crudo"] == 9 and existencias(p)["combustible"] == 3
    assert RL.queda(p, RL.catalogo(p)["crudo"]) == 8500 - 11 - 1
    _poner(p, "dia_marmota")
    p._avanzar_dia()
    assert existencias(p)["combustible"] == 3


def test_bidones_sin_ventas_parciales(robot):
    p = _partida(robot, combustible=True)
    p.j.dinero = 1000
    RL.estado(p)["reservas"] = {"crudo": 1}
    l = next(l for l in p.lugares.values() if l.get("surtidor"))
    op = menus_lugar._surtidor(p, l)[2]
    antes = p.j.objetos.get("bidon", 0)
    op.varios(2)
    assert p.j.dinero == 1000 and p.j.objetos.get("bidon", 0) == antes
    op.accion()
    assert p.j.objetos["bidon"] == antes + 1 and not RL.publico(p, "crudo")
    dinero = p.j.dinero
    existencias(p)["combustible"] = 2
    op.varios(2)
    assert p.j.objetos["bidon"] == antes + 3 and p.j.dinero == dinero and not existencias(p)["combustible"]
