"""Issue 151 (1.8.6): el manual decía que el piso de la abuela no se podía vender ni alquilar, pero alquilarlo sí se
puede, como cualquier casa tuya, si te queda otra donde vivir. Venderlo no: es tu casa de siempre y no tiene precio."""
from juego import venta_casa as VC


def _partida(robot):
    p = robot.nueva_partida()
    p.t_evento = 1e9
    otra = next(l for l in sorted(p.lugares.values(), key=lambda l: l.id)
                if l.tipo == "casa" and int(l.get("precio", 0) or 0) > 0 and l.mapa == p.mundo.id)
    return p, p.lugares["casa_abuela"], otra


def test_el_piso_de_la_abuela_no_se_vende(robot):
    p, abuela, otra = _partida(robot)
    p.j.propiedades[:] = ["casa_abuela", otra.id]
    assert not VC.se_vende(p, abuela)
    assert VC.se_vende(p, otra)


def test_el_piso_de_la_abuela_se_alquila_si_tienes_otra_casa(robot):
    p, abuela, otra = _partida(robot)
    p.j.propiedades[:] = ["casa_abuela"]
    assert p.alquiler_motivo(abuela)                             # sin otra casa no: es la única que tienes para vivir
    p.j.propiedades.append(otra.id)
    p.j.garajes.pop("casa_abuela", None)
    assert p.alquiler_motivo(abuela) == ""
    p.alquilar_casa(abuela)
    assert p.alquilada("casa_abuela")
    p.recuperar_casa(abuela)
    assert not p.alquilada("casa_abuela")
