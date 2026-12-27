"""Las opciones «La alarma en los atracos» y «El botín de los atracos» (alarma_golpes.py): de serie todo va como siempre; con
margen, cuanto más limpio, más tarda la policía, y se dice por qué; sin margen, la alarma salta nada más empezar; y un botín
más alto trae una búsqueda más dura."""
import json
import os

import pytest

from juego import alarma_golpes as AG, config, golpes as GO, menus_juego, opciones_dep, rutas, tactica
from juego.entidades import Persona
from pruebas.ayudas import elegir, partida
from pruebas.ayudas.menus import cambiar_opcion


def _armada(robot, **opciones):
    p = partida(robot, dinero=0, testigos="no", **opciones)
    p.cfg["sin_policia"] = False
    p.dar_arma("pistola", 200)
    p.j.arma = "pistola"
    p.reloj = 12 * 60.0
    return p


def _tienda(p):
    """La tienda, contigo en la puerta."""
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "tienda" and p.local_atracable(l))
    p.j.x, p.j.y = l.x, l.y
    return l


def _atracar(robot, p, l):
    menus_juego.lugar(p, l)
    elegir(robot, "Atracar la tienda" if l.tipo == "tienda" else "Atracar este local", contiene=True)


def _gente(p, l, n, tipo="civil"):
    for k in range(n):
        p.personas.append(Persona(tipo, l.x + 3 + k, l.y, "Alguien"))


def _sin_suerte(monkeypatch):
    monkeypatch.setitem(AG.AJ.n, "redondo_pct", 0.0)


def test_opciones_datos_y_foto():
    assert config.POR_DEFECTO["golpes_alarma"] == config.POR_DEFECTO["golpes_botin"] == "como_ahora"
    assert config.OPCIONES["golpes_alarma"] == list(AG.ALARMAS) and config.OPCIONES["golpes_botin"] == list(AG.BOTINES)
    assert {"golpes_alarma", "golpes_botin"} <= set(opciones_dep.FOTO)
    with open(os.path.join(rutas.DATOS, "policia_golpes.json"), encoding="utf-8") as f:
        d = json.load(f)["alarma_golpes"][0]
    assert set(d) == {"id"} | set(AG.AJ._n) | set(AG.AJ._l)


def test_se_cambian_en_opciones(robot):
    partida(robot)
    for clave in ("golpes_alarma", "golpes_botin"):
        c = cambiar_opcion(robot, clave)
        assert c.antes == "como_ahora" and "lo de serie" in c.ayuda and "La calle" in c.seccion


@pytest.mark.parametrize("genero", ["h", "m"])
def test_de_serie_te_buscan_en_el_acto_con_el_botin_de_siempre(robot, genero):
    p = _armada(robot)
    p.j.genero = genero
    l = _tienda(p)
    caja = p.caja_de_local(l)
    assert 150 <= caja["dinero"] <= 500 and caja["busqueda"] == 2
    _atracar(robot, p, l)
    robot.frames(2)
    assert p.j.dinero == caja["dinero"] and p.j.estrellas == 2 and not p.j.alarma_golpes.pendiente
    assert tactica.despiste_total(p, 2) == 13


def test_con_margen_y_limpio_tardan_y_lo_dice(robot, monkeypatch):
    _sin_suerte(monkeypatch)
    p = _armada(robot, golpes_alarma="margen")
    l = _tienda(p)
    _atracar(robot, p, l)
    robot.frames(2)
    assert p.j.estrellas == 0 and p.j.dinero > 0
    assert p.j.alarma_golpes.pendiente["falta"] == pytest.approx(AG.AJ("margen_local"), abs=1)
    assert "La policía tardará unos 60 segundos" in robot.dicho()
    assert p.pd_estado() is not None                             # sigue siendo un golpe: si te cogen, lo de siempre
    p.sis.alarma_golpes._al_tiempo(0, AG.AJ("margen_local"))
    robot.frames(2)
    assert p.j.estrellas == 2 and not p.j.alarma_golpes.pendiente
    assert any(f in robot.dicho() for f in AG.AJ.lista("frases_salta"))


def test_los_testigos_los_agentes_y_los_heridos_quitan_margen(robot, monkeypatch):
    _sin_suerte(monkeypatch)
    p = _armada(robot, golpes_alarma="margen")
    l = _tienda(p)
    ag = p.sis.alarma_golpes
    assert ag.limpieza(l) == (100.0, [])
    _gente(p, l, 3)
    puntos, motivos = ag.limpieza(l)
    assert puntos == 100 - 3 * AG.AJ("testigo") and motivos == ["testigos"]
    p.danar_persona(p.personas[0], 1)
    assert ag.limpieza(l)[1] == ["heridos", "testigos"]
    p.personas = []
    _gente(p, l, 1, "policia")
    assert "agentes" in ag.limpieza(l)[1]
    _atracar(robot, p, l)
    assert p.j.alarma_golpes.pendiente["falta"] <= 0.4 * AG.AJ("margen_local") and "policía cerca" in robot.dicho()


def test_un_tiro_en_la_espera_acaba_con_la_ventaja_y_con_silenciador_no(robot, monkeypatch):
    _sin_suerte(monkeypatch)
    p = _armada(robot, golpes_alarma="margen", armas_a_la_vista="no")
    l = _tienda(p)
    _atracar(robot, p, l)
    p.j.armas["pistola"]["silenciador"] = True
    p.atacar()
    robot.frames(2)
    assert p.j.estrellas == 0 and p.j.alarma_golpes.pendiente
    p.j.armas["pistola"]["silenciador"] = False
    p.j.t_ataque = 0
    p.atacar()
    robot.frames(3)
    assert p.j.estrellas == 2 and any(f in robot.dicho() for f in AG.AJ.lista("frases_tiro_espera"))


def test_un_golpe_redondo_en_un_local_pequeno_no_lo_sabe_nadie(robot, monkeypatch):
    monkeypatch.setitem(AG.AJ.n, "redondo_pct", 100.0)
    p = _armada(robot, golpes_alarma="margen")
    l = _tienda(p)
    _atracar(robot, p, l)
    robot.frames(3)
    assert p.j.estrellas == 0 and not p.j.alarma_golpes.pendiente and p.j.stats["golpes_redondos"] == 1
    assert any(f in robot.dicho() for f in AG.AJ.lista("frases_nadie"))
    banco = next(x for x in p.lugares.values() if x.tipo == "banco")
    assert not p.sis.alarma_golpes._redondo(banco, 100, 1)       # en un banco, nunca


def test_sin_margen_la_patrulla_sale_enseguida(robot):
    p = _armada(robot, golpes_alarma="sin_margen")
    _atracar(robot, p, _tienda(p))
    robot.frames(2)
    assert p.j.estrellas == 2 and p.t_policia <= AG.AJ("sin_margen_patrulla")


def _banco(p):
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "banco")
    p.j.x, p.j.y = l.x, l.y
    return l


def _al_paso_de_la_policia(robot, p):
    """Los vigilantes caen y coges el botín."""
    robot.saltar_dialogos()
    robot.frames(3)
    for e in p.mision["enemigos"]:
        e.muerto = True
    robot.frames(3)
    p.recoger(p.mision["objeto"])
    robot.frames(3)
    assert p.mision["def"]["pasos"][p.mision["paso"]]["tipo"] == "policia"


def test_el_banco_con_margen_tarda_segun_lo_limpio(robot):
    p = _armada(robot, golpes_alarma="margen")
    p.empezar_atraco_banco(_banco(p))
    _al_paso_de_la_policia(robot, p)
    assert p.j.estrellas == 0 and p.mision["policia_en"] - p.t == pytest.approx(AG.AJ("margen_grande"), abs=2)
    assert "La policía tardará unos" in robot.dicho()
    p.sis.alarma_golpes.ruido()
    robot.frames(3)
    assert p.j.estrellas >= 3 and p.mision["policia_en"] is None


def test_el_banco_de_serie_no_da_ventaja_y_sin_margen_llegan_con_los_vigilantes_en_pie(robot):
    p = _armada(robot)
    p.empezar_atraco_banco(_banco(p))
    _al_paso_de_la_policia(robot, p)
    robot.frames(2)
    assert p.j.estrellas >= 3 and not any(f in robot.dicho() for f in AG.AJ.lista("frases_limpio"))


def test_sin_margen_en_el_banco_la_alarma_salta_al_empezar(robot):
    p = _armada(robot, golpes_alarma="sin_margen")
    p.empezar_atraco_banco(_banco(p))
    robot.saltar_dialogos()
    robot.frames(3)
    ag = p.sis.alarma_golpes
    assert p.j.estrellas == 0
    ag.t0 = p.t - AG.AJ("sin_margen_alarma") - AG.AJ("sin_margen_llegan") - 1
    robot.frames(3)
    assert p.mision["paso"] == 0 and p.j.estrellas == 3          # un nivel menos que con el botín en la mano
    assert any(f in robot.dicho() for f in AG.AJ.lista("frases_sin_margen"))


def test_mas_botin_mas_busqueda_y_en_un_banco_mas(robot):
    p = _armada(robot)
    tienda, banco = _tienda(p), _banco(p)
    base = {l.id: p.caja_de_local(l) for l in (tienda, banco)}
    antes = {l.id: 0 for l in (tienda, banco)}
    for grado in ("alto", "muy_alto"):
        p.cfg["golpes_botin"] = grado
        despiste = {}
        for l in (tienda, banco):
            c = p.caja_de_local(l)
            assert c["dinero"] == round(base[l.id]["dinero"] * AG.AJ("botin_" + grado) / 100.0) > antes[l.id]
            assert base[l.id]["busqueda"] <= c["busqueda"] <= 5
            antes[l.id] = c["dinero"]
            p.sis.alarma_golpes.empezar(l)
            despiste[l.id] = tactica.despiste_total(p, 3)
        assert 16 < despiste[tienda.id] < despiste[banco.id]
        assert p.caja_de_local(banco)["busqueda"] == 5
    assert p.caja_de_local("proveedor")["dinero"] <= 4000


def test_el_botin_alto_se_cobra_y_al_despistarlos_se_olvida(robot):
    p = _armada(robot, golpes_botin="muy_alto")
    l = _tienda(p)
    caja = p.caja_de_local(l)
    _atracar(robot, p, l)
    robot.frames(3)
    assert p.j.dinero == caja["dinero"] and p.j.estrellas == 3 and p.j.alarma_golpes.duro == AG.AJ("despiste_muy_alto")
    assert any(f in robot.dicho() for f in AG.AJ.lista("frases_botin"))
    p.limpiar_busqueda()
    robot.frames(2)
    assert p.j.alarma_golpes.duro == 0


def test_se_guarda_con_la_partida_y_una_antigua_no_tiene_nada(robot):
    from juego.entidades import Jugador
    p = _armada(robot, golpes_alarma="margen")
    p.j.alarma_golpes.pendiente = {"nivel": 2, "falta": 20.0}
    p.j.alarma_golpes.duro = 35.0
    d = json.loads(json.dumps(p.j.a_dict()))
    j = Jugador()
    j.de_dict(d)
    assert j.alarma_golpes.pendiente == {"nivel": 2, "falta": 20.0} and j.alarma_golpes.duro == 35.0
    del d["ag_pendiente"], d["ag_duro"]
    j = Jugador()
    j.de_dict(d)
    assert j.alarma_golpes.pendiente == {} and j.alarma_golpes.duro == 0


def test_en_un_servidor_no_cuenta(robot, monkeypatch):
    p = _armada(robot, golpes_alarma="margen", golpes_botin="muy_alto")
    monkeypatch.setattr(type(p), "en_servidor", property(lambda self: True))
    ag = p.sis.alarma_golpes
    assert ag.alarma() == ag.botin() == "como_ahora" and ag.factor_botin("tienda") == 1.0


# ---------------------------------------------------------------------- los golpes preparados con la banda
def _golpe(robot, monkeypatch, **opciones):
    from test_171_golpes import _banda, _plan, _sin_azar
    _sin_azar(monkeypatch)
    p = _armada(robot, **opciones)
    fichas = _banda(p, n=2)
    l = _tienda(p)
    for e, _ in p.banda_ligar():
        e.x, e.y = l.x + 2, l.y
    assert p.atracar_local(l, _plan(fichas, vigilante=0))
    robot.saltar_dialogos()
    robot.frames(3)
    assert p.golpe
    return p, l


def test_el_margen_se_suma_al_del_vigilante(robot, monkeypatch):
    _sin_suerte(monkeypatch)
    p, l = _golpe(robot, monkeypatch, golpes_alarma="margen")
    r = p._golpe_de("vigilante")
    solo = GO.AJ("vigilante_retraso") * (0.5 + 0.75 * p.aptitud(r["ficha"], r["papel"]["atributo"]))
    p._golpe_alarma(p.golpe)
    assert p.golpe["llegan"] - p.t == pytest.approx(solo + AG.AJ("margen_local"), abs=1)
    p.cfg["golpes_alarma"] = "como_ahora"
    p._golpe_alarma(p.golpe)
    assert p.golpe["llegan"] - p.t == pytest.approx(solo, abs=1)


def test_un_golpe_preparado_redondo_se_cobra_sin_busqueda(robot, monkeypatch):
    monkeypatch.setitem(AG.AJ.n, "redondo_pct", 100.0)
    p, l = _golpe(robot, monkeypatch, golpes_alarma="margen")
    p.mision["abierto"] = True
    p.recoger(p.mision["objeto"])
    robot.frames(60)
    assert p.mision is None and p.golpe is None and p.j.estrellas == 0 and p.j.dinero > 0
    assert p.j.stats["golpes_preparados"] == 1


def test_sin_margen_el_vigilante_no_entretiene_a_nadie(robot, monkeypatch):
    p, l = _golpe(robot, monkeypatch, golpes_alarma="sin_margen")
    p.sis.alarma_golpes.t0 = p.t - AG.AJ("sin_margen_alarma") - 0.1
    robot.frames(1)
    g = p.golpe
    assert g["alarma"] is not None and g["llegan"] - p.t <= AG.AJ("sin_margen_llegan")
