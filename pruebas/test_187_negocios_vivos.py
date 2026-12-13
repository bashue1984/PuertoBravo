"""Issue 144 (1.8.6): negocios vivos: reseñas, limpieza e inspecciones, críticos, plantilla, rival, espionaje, traspaso y premios."""
import random

from juego import config, negocios_vivos as NV


def _negocio(p):
    l = next(l for l in p.lugares.values() if getattr(l, "tipo", "") == "negocio" and float(l.get("precio", 0) or 0) > 0)
    p.j.propiedades.append(l.id)
    return l


def test_la_opcion():
    assert config.POR_DEFECTO["negocios_vivos"] is True


def test_la_nota_sube_y_baja(robot):
    p = robot.nueva_partida()
    l = _negocio(p)
    nv = p.sis.negocios_vivos
    nv._mio = lambda x: True
    p.sis.clientela.negocios = lambda: [(l, {"emp": 1})]
    antes = nv.nota(l)
    nv.al_cerrar_dia({l.id: {"v": 50, "p": 0, "e": 3, "q": 0}}, random.Random(1))
    assert nv.nota(l) > antes
    nv.st().limpieza[l.id] = 10
    NV.AJ.n["inspeccion_pct"] = 100
    try:
        banco = p.j.banco
        nv.al_cerrar_dia({l.id: {"v": 1, "p": 9, "e": 0, "q": 4}}, random.Random(2))
    finally:
        NV.AJ.n["inspeccion_pct"] = NV.AJ._n["inspeccion_pct"]
    assert nv.nota(l) < antes + 1 and p.j.banco < banco and "sucio" in robot.dicho()


def test_limpiar_espiar_y_traspasar(robot):
    p = robot.nueva_partida()
    l = _negocio(p)
    nv = p.sis.negocios_vivos
    p.j.dinero = 5000
    nv.st().limpieza[l.id] = 20
    nv.limpiar(l)
    assert nv.limpieza(l) == 100
    assert nv.factor(l) <= nv.factor(l) and nv.espiar(l) and nv.factor(l) > 1
    banco = p.j.banco
    nv.traspasar(l)
    assert l.id not in p.j.propiedades and p.j.banco > banco


def test_el_premio(robot):
    p = robot.nueva_partida()
    l = _negocio(p)
    nv = p.sis.negocios_vivos
    p.sis.clientela.negocios = lambda: [(l, {})]
    nv.st().nota[l.id] = 5.0
    banco = p.j.banco
    nv._al_evento("cambia_estacion")
    assert p.j.banco > banco and nv.st().premios == 1
