"""Contratos de jugadores y vecinos, inventario común y protección independiente de la del mapa."""
import pygame

from ayudas import elegir, al_juego
from juego import discos as D, proveedores as P, inventario, materiales_inventario, estado_redes as ER
from juego import emergencias_edificios as EE, conservacion_urbana as CU, riesgo_exterior as RE
from pruebas.test_bienestar_salud import preparar
from pruebas.test_182_trucos import _partida, _poner
from pruebas.test_proveedores import vecino


def test_cancelar_confirmar_y_revalidar_materiales(robot):
    p = preparar(robot)
    p.cfg["adultos"] = True
    p.teletransportar(*ER.punto(p, "selva"))
    p.j.sustancias["alcohol"] = 1
    p.j.objetos["bidon"] = 1
    almacen = p.sis.silvicultura.st().productos
    almacen["aguarras"] = 2
    inventario.abrir(p)
    elegir(robot, "Materiales inflamables")
    elegir(robot, "Bidón de gasolina")
    robot.tecla(pygame.K_ESCAPE)
    assert p.j.objetos["bidon"] == 1 and not p.vc_fuegos
    elegir(robot, "Materiales inflamables")
    elegir(robot, "Aguarrás")
    elegir(robot, "Confirmar fuego intenso")
    simple = p.vc_fuegos[-1]
    assert simple["intensidad"] == 2 and almacen["aguarras"] == 1
    p.vc_apagar(simple)
    elegir(robot, "Materiales inflamables")
    elegir(robot, "Aguarrás")
    elegir(robot, "Bidón de gasolina")
    elegir(robot, "Alcohol")
    confirmar = next(o.accion for o in p.app.pila[-1].opciones if o.texto.startswith("Confirmar fuego combinado"))
    p.j.objetos["bidon"] = 0
    confirmar()
    assert almacen["aguarras"] == 1 and not p.vc_fuegos
    p.j.objetos["bidon"] = 1
    confirmar()
    confirmar()
    f = p.vc_fuegos[-1]
    assert f["intensidad"] > simple["intensidad"] and f["fuerza"] > simple["fuerza"]
    assert not p.j.objetos["bidon"] and not almacen["aguarras"] and not p.j.sustancias["alcohol"]
    assert not p.j.efectos and not materiales_inventario.inventario(p)
    al_juego(robot)
    EE.paso(p, 6)
    assert len(p.vc_fuegos) == 2 and all(g["intensidad"] == 3 for g in p.vc_fuegos)


def test_trucos_apagados_y_encendidos_sin_borrar_archivos(robot):
    p = _partida(robot)
    p.j.dinero = 0
    q = vecino(p, 10000)
    assert not P.contratar(p, "internet", "Brisa", 250)
    D.centro(p).update(toma=1, bastidor=3, intercambiador=1)
    assert "térmica" in D.fallo(p)
    _poner(p, "servicios_personales_gratis", "refrigeracion_infinita", "almacenamiento_infinito")
    assert P.contratar(p, "internet", "Brisa", 250)
    D.contratar(p, "bahia")
    assert D.volumen(p, "nube:bahia")["renovar"] and D.capacidad(p) is None and not D.fallo(p)
    D.comprar(p, "ocho")
    D.guardar(p, "portatil", dict(nombre="a", texto="b", kb=90000))
    assert D.unidades(p, "portatil")["ext:ocho"][1] is None
    p.dia += 30
    P.dia(p)
    D.dia(p)
    assert p.j.dinero == 0 and 0 < q.dinero < 10000
    assert P.contrato(p, "internet") and D.volumen(p, "nube:bahia")["hasta"] > p.dia
    p.cfg["permitir_trucos"] = False
    assert "térmica" in D.fallo(p) and D.capacidad(p)
    assert D.ocupado(p, "interno:portatil") == 90000 and D.unidades(p, "portatil")["ext:ocho"][1] < 90000


def test_ajustes_no_cobran_a_nadie_si_se_desactivan(robot):
    p = _partida(robot, clientes_servicios=False, clientes_nube=False)
    q = vecino(p, 150)
    p.j.dinero = 5000
    P.contratar(p, "internet", "Brisa", 500)
    D.contratar(p, "bahia")
    P.dia(p)
    D.dia(p)
    antes = p.j.dinero
    assert q.dinero == 150
    p.cfg["proveedores"] = p.cfg["almacenamiento"] = False
    p.dia += 30
    P.dia(p)
    D.dia(p)
    assert p.j.dinero == antes and not D.activo(p)
    assert D.acceso(p, "interno:portatil") and D.volumen(p, "nube:bahia")["plan"]


def test_proteccion_personal_es_independiente_del_mapa(robot):
    p = _partida(robot, invulnerable=False)
    _poner(p, "refugio_personal")
    q = vecino(p, 10)
    p.j.x, p.j.y = ER.punto(p, "centralita")
    q.x, q.y = p.pos()
    assert EE.incendio(p, "centralita", *p.pos())
    CU.desgaste(p, "centralita", 100, "desastre")
    RE.aviso(p, "terremoto", ["centralita"])
    p._vc_fuegos_paso(1.)
    p._vc_fuegos_paso(30.)
    assert p.j.salud == 100 and not p.j.stats["muertes"] and q.muerto
    assert not CU.abierto(p, "centralita")
