"""Los temblores de tierra: apagados de serie; el aviso con lo que hay que hacer; lejos de las fachadas no te da nada, junto a
una sí, y agacharse lo quita casi todo; nunca matan; las réplicas; los daños que se arreglan solos o con el seguro; el rescate
y la reconstrucción de siempre; los que pillan dentro; y una partida guardada a medias."""
import random

import pytest

from ayudas import partida
from ayudas.menus import cambiar_opcion
from juego import temblores as T
from juego.entidades import Jugador, Persona


def _pasar(p, segundos, paso=0.25):
    for _ in range(int(segundos / paso)):
        p.eventos.emitir("tiempo", minutos=0.0, dt=paso)


def _sitio(p, junto_a_pared):
    """Un punto transitable del mapa con una fachada a menos de tres metros, o con ninguna."""
    s = p.sis.temblores
    for l in p.mundo.lugares.values():
        for dx in range(-14, 15, 2):
            for dy in range(-14, 15, 2):
                p.j.x, p.j.y = l.x + dx, l.y + dy
                if p.mundo.transitable(p.j.x, p.j.y) and s._pared() is junto_a_pared:
                    return
    raise AssertionError("no hay sitio")


def _entero(p, fuerza, **kw):
    """Un temblor de principio a fin."""
    s = p.sis.temblores
    s.empezar(fuerza, **kw)
    _pasar(p, T.AJ("aviso_segundos") + T.AJ("dura_%d" % fuerza) + 1)
    assert s.fase == ""


def test_de_serie_estan_apagados_y_no_viene_ninguno(robot):
    p = partida(robot)
    assert p.cfg["temblores"] == "no"
    cambiar_opcion(robot, "temblores")
    cambiar_opcion(robot, "temblores_danos", con={"temblores": "normales"})
    for dia in range(2, 400):
        p.sis.temblores._al_dia(dia)
    assert not p.j.temblores.previsto and not p.j.temblores.replicas


@pytest.mark.parametrize("grado", ["leves", "normales", "fuertes"])
def test_vienen_de_tarde_en_tarde_y_con_su_fuerza(robot, grado):
    p = partida(robot, temblores=grado)
    azar, dias, fuerzas = random.Random(3), [], set()
    for dia in range(2, 600):
        p.sis.temblores._al_dia(dia, azar)
        st = p.j.temblores
        if st.previsto:
            dias.append(dia)
            fuerzas.add(st.previsto["fuerza"])
            st.previsto, st.ultimo = {}, dia
    assert len(dias) > 5 and min(b - a for a, b in zip(dias, dias[1:])) >= T.AJ("dias_min")
    assert fuerzas == set(T.FUERZAS[grado])


def test_avisa_dice_que_hacer_y_lejos_de_las_fachadas_no_pasa_nada(robot):
    p = partida(robot, temblores="fuertes")
    _sitio(p, False)
    q = Persona("civil", p.j.x + 5, p.j.y)
    p.personas.append(q)
    s = p.sis.temblores
    s.empezar(3)
    assert "fachadas" in robot.dicho() and "agáchate con la X" in robot.dicho() and s.fase == "aviso"
    salud = p.j.salud
    _pasar(p, T.AJ("aviso_segundos") + T.AJ("dura_3") + 1)
    assert p.j.salud == salud and q.estado == "huye" and "Has hecho lo que había que hacer" in robot.dicho()


def test_junto_a_una_fachada_caen_cascotes_y_agacharse_ayuda(robot):
    p = partida(robot, temblores="fuertes")
    _sitio(p, True)
    p.j.salud = 100.0
    _entero(p, 2)
    de_pie = 100.0 - p.j.salud
    p.j.salud, p.j.agachado = 100.0, True
    _entero(p, 2)
    assert de_pie > 2 * (100.0 - p.j.salud) > 0


def test_nunca_te_mata(robot):
    p = partida(robot, temblores="fuertes")
    _sitio(p, True)
    for _ in range(6):
        _entero(p, 3)
    assert p.j.salud == T.AJ("salud_suelo")
    p.j.salud = 5.0                                               # ya estabas peor: no te lo sube ni te lo baja
    _entero(p, 3)
    assert p.j.salud == 5.0


def test_las_replicas_son_mas_flojas_y_se_consultan(robot):
    p = partida(robot, temblores="fuertes")
    _sitio(p, False)
    _entero(p, 3)
    st = p.j.temblores
    assert 1 <= len(st.replicas) <= T.AJ("replicas_3") and all(r["fuerza"] < 3 and r["replica"] for r in st.replicas)
    assert "réplicas" in p.sis.temblores.idea() and p.sis.temblores.idea() in p.sis.avisos.ideas()
    n = len(st.replicas)
    st.replicas[0]["cuando"] = p.dia * 1440 + p.reloj
    _pasar(p, 0.25)
    assert p.sis.temblores.fase == "aviso" and p.sis.temblores.replica and len(st.replicas) == n - 1
    _pasar(p, 40)
    assert len(st.replicas) == n - 1                              # una réplica no trae más


def test_los_danos_se_arreglan_solos_o_con_el_seguro(robot):
    p = partida(robot, temblores="fuertes")
    lid = next(x.id for x in p.mundo.lugares.values() if x.tipo == "casa")
    p.j.propiedades[:] = [lid]

    class Siempre(random.Random):
        def random(self):
            return 0.0
    assert p.sis.temblores._danos(3, Siempre(1)) and p.sis.desgaste.averia_de(lid)
    hasta = p.j.temblores.danos[lid]
    assert T.AJ("arreglo_min") <= hasta - p.dia <= T.AJ("arreglo_max")
    p.sis.temblores._al_dia(hasta - 1)
    assert p.sis.desgaste.averia_de(lid)
    p.sis.temblores._al_dia(hasta)
    assert not p.sis.desgaste.averia_de(lid) and not p.j.temblores.danos and "Ya han arreglado" in robot.dicho()
    p.j.vida_mas.seguros = ["hogar"]
    assert "seguro de hogar" in p.sis.temblores._danos(3, Siempre(1))[0] and p.j.temblores.danos[lid] == p.dia + 1
    p.j.desgaste.locales.clear()
    p.cfg["temblores_danos"] = False
    assert not p.sis.temblores._danos(3, Siempre(1)) and not p.sis.desgaste.averia_de(lid)


def test_lo_que_arreglas_tu_no_se_vuelve_a_arreglar(robot):
    p = partida(robot, temblores="fuertes")
    lid = next(x.id for x in p.mundo.lugares.values() if x.tipo == "casa")
    p.j.propiedades[:] = [lid]
    p.j.temblores.danos[lid] = p.dia
    p.j.desgaste.locales[lid] = "una gotera"                      # una avería de otra cosa: no la toca
    p.sis.temblores._arreglos(p.dia)
    assert p.sis.desgaste.averia_de(lid) == "una gotera" and "Ya han arreglado" not in robot.dicho()


def test_uno_fuerte_trae_el_rescate_y_la_reconstruccion(robot):
    p = partida(robot, temblores="fuertes", catastrofes=True)
    p.j.mundo_vida.catastrofe = {}
    _sitio(p, False)
    _entero(p, 3)
    assert p.sis.mundo_vida.fase() == "rescate" and "temblor" in p.j.mundo_vida.catastrofe["cat"]
    assert any(r["tipo"] == "temblor" for r in p.pe_registro(p.dia))


def test_pasando_las_horas_lo_cuenta_y_no_mata(robot):
    p = partida(robot, temblores="fuertes")
    p.j.temblores.previsto = {"cuando": p.dia * 1440 + p.reloj + 60, "fuerza": 3, "mapa": p.mundo.id}
    p.pasar_horas(4)
    assert not p.j.temblores.previsto and p.j.temblores.ultimo == p.dia and "ha habido un temblor" in robot.dicho()
    assert p.sis.temblores.fase == ""


def test_en_una_mision_espera_y_luego_pasa_de_largo(robot):
    p = partida(robot, temblores="fuertes")
    p.j.estrellas = 2
    ahora = p.dia * 1440 + p.reloj
    p.j.temblores.previsto = {"cuando": ahora, "fuerza": 3, "mapa": p.mundo.id}
    _pasar(p, 1)
    assert p.sis.temblores.fase == "" and p.j.temblores.previsto
    p.j.temblores.previsto["cuando"] = ahora - T.AJ("plazo_minutos") - 1
    _pasar(p, 1)
    assert p.sis.temblores.fase == "" and not p.j.temblores.previsto


def test_en_un_vehiculo_deprisa_da_un_golpe_y_no_lo_rompe(robot):
    p = partida(robot, temblores="fuertes")
    v = p.crear_vehiculo("sedan", p.j.x, p.j.y, 0, "aparcado")
    p.j.veh = v
    s = p.sis.temblores
    s.fuerza = 3
    for _ in range(60):
        v.vel = 20.0
        s._golpe()
    assert v.salud == pytest.approx(v.salud_max * T.AJ("vehiculo_suelo_pct") / 100.0) and not v.muerto
    salud, v.vel = v.salud, 0.0
    s._golpe()
    assert v.salud == salud


def test_se_guarda_y_una_partida_de_antes_se_lee(robot):
    j = Jugador()
    j.temblores.replicas = [{"cuando": 5000, "fuerza": 1, "mapa": "puerto_bravo", "replica": True}]
    j.temblores.danos = {"casa_abuela": 9}
    d = j.temblores.a_dict()
    k = Jugador()
    k.temblores.de_dict(d)
    assert k.temblores.replicas == j.temblores.replicas and k.temblores.danos == j.temblores.danos
    k.temblores.de_dict({})
    assert k.temblores.previsto == {} and k.temblores.ultimo == -99


def test_el_editor_los_conoce():
    from editor import esquema as E
    claves = {x["k"] for x in E.ESQUEMAS["ajuste_temblores"]["campos"]}
    assert any(s[0] == "temblores" for s in E.SECCIONES) and set(T.AJ._n) | set(T.AJ._l) <= claves
