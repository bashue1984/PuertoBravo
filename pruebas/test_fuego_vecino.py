"""El fuego que se extiende a lo que tiene al lado: a un vehículo, a una fachada o a la calle, con su límite; la gente huye y no
muere; el helicóptero que cae deja fuego; el extintor de la armería; y con la opción en no, cada fuego se queda donde está."""
import random

import pytest

from ayudas import partida
from ayudas.menus import cambiar_opcion
from juego import fuego_vecino as F, trucos_mundo as TM
from juego.entidades import Persona
from juego.menus import Opcion


def _acera_con_pared(p):
    """Un punto de la acera con una fachada a menos del alcance del fuego."""
    m = p.mundo
    for l in m.lugares.values():
        for dx in range(-12, 13, 2):
            for dy in range(-12, 13, 2):
                x, y = l.x + dx, l.y + dy
                if m.superficie(x, y) == "acera" and any(m.superficie(x + a, y + b) == "pared" for a, b in ((5, 0), (-5, 0), (0, 5), (0, -5))):
                    return x, y
    raise AssertionError("sin acera junto a una fachada")


def _pasar(p, segundos, paso=0.5):
    for _ in range(int(segundos / paso)):
        p.eventos.emitir("tiempo", minutos=0.0, dt=paso)


def test_la_opcion_esta_en_el_menu_y_con_no_nada_salta(robot):
    p = partida(robot)
    assert p.cfg["fuego_extiende"] == "normal"
    cambiar_opcion(robot, "fuego_extiende")
    p.cfg["fuego_extiende"] = "no"
    x, y = _acera_con_pared(p)
    f = TM.prender(p, x, y, "un fuego")
    assert p.sis.fuego_vecino.saltar(f) == ""
    _pasar(p, 120)
    assert len(p.vc_fuegos) == 1
    assert p.sis.fuego_vecino.prender(x + 50, y, "otro") is None


def test_salta_al_vehiculo_parado_y_no_al_de_una_mision(robot):
    p = partida(robot, fuego_extiende="normal")
    x, y = _acera_con_pared(p)
    f = TM.prender(p, x, y, "un fuego")
    v = p.crear_vehiculo("sedan", x + 3, y, 0, "aparcado")
    v.tag = "objetivo"
    assert p.sis.fuego_vecino._vehiculo(f) is None
    v.tag = None
    assert p.sis.fuego_vecino.saltar(f) == "vehiculo"
    assert v.ardiendo >= 0


def test_salta_a_la_fachada_con_su_limite(robot):
    p = partida(robot, fuego_extiende="normal")
    x, y = _acera_con_pared(p)
    p.j.x, p.j.y = x + 20, y
    f = TM.prender(p, x, y, "un fuego")
    assert p.sis.fuego_vecino.saltar(f) == "fachada"
    hijo = p.vc_fuegos[-1]
    assert hijo is not f and hijo["salto"] == 1 and hijo["t"] <= F.AJ("hijo_segundos")
    assert "fachada" in robot.dicho() and "extintor" in robot.dicho()


@pytest.mark.parametrize("grado", ["poco", "normal", "mucho"])
def test_nunca_pasa_del_tope_y_se_acaba_apagando(robot, grado):
    random.seed(7)
    p = partida(robot, fuego_extiende=grado, bomberos_acuden=False)
    x, y = _acera_con_pared(p)
    TM.prender(p, x, y, "un fuego")
    mas = 0
    for _ in range(800):
        p.eventos.emitir("tiempo", minutos=0.0, dt=0.5)
        p._vc_fuegos_paso(0.5)
        mas = max(mas, len(p.vc_fuegos))
        assert len(p.vc_fuegos) <= F.AJ("fuegos_" + grado) and p.sis.fuego_vecino.total <= F.AJ("total_" + grado)
    assert mas >= 2 and not p.vc_fuegos


def test_con_lluvia_tarda_mas(robot):
    p = partida(robot, fuego_extiende="normal")
    x, y = _acera_con_pared(p)
    f = TM.prender(p, x, y, "un fuego")
    f["t_salta"] = 10.0
    p.lluvia = True
    _pasar(p, 3)
    con_lluvia = 10.0 - f["t_salta"]
    f["t_salta"], p.lluvia = 10.0, False
    _pasar(p, 3)
    assert 10.0 - f["t_salta"] > 2 * con_lluvia > 0


def test_la_gente_huye_y_el_fuego_no_la_mata(robot):
    p = partida(robot, fuego_extiende="normal")
    x, y = _acera_con_pared(p)
    f = TM.prender(p, x, y, "un fuego")
    f["t_salta"] = 1e9
    q = Persona("civil", x + 1, y)
    p.personas.append(q)
    _pasar(p, 60)
    assert q.estado == "huye" and not q.muerto and F.AJ("gente_suelo") <= q.salud < 50


def test_llega_a_tu_propiedad_y_queda_por_arreglar(robot):
    p = partida(robot, fuego_extiende="normal")
    l = next(x for x in p.mundo.lugares.values() if x.tipo in ("casa", "negocio") and x.id not in p.j.propiedades)
    p.sis.fuego_vecino._tuya(l)
    assert not p.sis.desgaste.averia_de(l.id)                     # no es tuya: nada
    p.j.propiedades.append(l.id)
    p.sis.fuego_vecino._tuya(l)
    assert p.sis.desgaste.averia_de(l.id) == F.AJ.lista("averia")[0] and "seguro de hogar" in robot.dicho()


def test_el_helicoptero_que_cae_deja_fuego(robot):
    p = partida(robot, fuego_extiende="normal")
    x, y = p.pos()
    p._heli_se_estrella({"x": x + 40, "y": y})
    assert len(p.vc_fuegos) == 1 and "helicóptero" in p.vc_fuegos[0]["nombre"]
    assert not p.vc_fuegos[0]["rn_jugador"]


@pytest.mark.parametrize("jugador", [True, False])
def test_incendio_de_explosion_y_saltos_conservan_el_autor(robot, monkeypatch, jugador):
    p = partida(robot, fuego_extiende="normal")
    x, y = p.pos()
    autor = None if jugador else Persona("civil", x, y, "Testigo")
    fuego = p.sis.fuego_vecino
    explosion = fuego.explosion

    class Azar:
        def random(self):
            return 0.0

    monkeypatch.setattr(fuego, "explosion", lambda x, y, **kw: explosion(x, y, Azar(), **kw))
    puntos = p.j.puntos_busqueda
    p._estallar(dict(x=x + 40, y=y, radio=1, dano=1, arma="granada", autor=autor, jugador=jugador))
    assert p.vc_fuegos
    origen = p.vc_fuegos[0]
    assert origen["rn_jugador"] is jugador and origen["rn_autor"] is autor
    assert fuego._nace(origen, (x + 45, y), "otro fuego")
    otro = p.vc_fuegos[-1]
    assert otro["rn_jugador"] is jugador and otro["rn_autor"] is autor
    if not jugador:
        assert p.j.puntos_busqueda == puntos


def test_una_explosion_deja_fuego_a_veces(robot):
    p = partida(robot, fuego_extiende="mucho")
    x, y = p.pos()

    class Azar:
        def __init__(self, v):
            self.v = v

        def random(self):
            return self.v
    assert p.sis.fuego_vecino.explosion(x + 40, y, Azar(0.99)) is None
    assert p.sis.fuego_vecino.explosion(x + 40, y, Azar(0.0)) is not None


def test_el_extintor_se_vende_y_apaga_sin_truco(robot):
    p = partida(robot, dinero=5000, fuego_extiende="normal")

    def venta():
        return [o.texto for o in TM.armeria(p, Opcion, lambda a: None, 1.0, lambda: None)]
    assert len(venta()) == 1 and venta()[0].startswith("Extintor")
    p.dar_arma("extintor", 0)
    x, y = p.pos()
    f = TM.prender(p, x + 4, y, "un fuego")
    a = p.armas_d["extintor"]
    for _ in range(3):
        TM.usar_arma(p, a)
    assert f not in p.vc_fuegos
    p.cfg["fuego_extiende"] = "no"
    assert not venta()
    TM.usar_arma(p, a)
    assert "solo funciona con su truco" in robot.dicho()


def test_el_editor_lo_conoce():
    from editor import esquema as E
    claves = {x["k"] for x in E.ESQUEMAS["ajuste_fuego_vecino"]["campos"]}
    assert any(s[0] == "fuego_vecino" for s in E.SECCIONES) and set(F.AJ._n) | set(F.AJ._l) <= claves
