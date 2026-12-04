"""1.8.4, foro: de agente, las bandas desde el otro lado. Operaciones (infiltrarte, redadas, detener al cabecilla, con
efecto en su territorio), sobornos que aceptas o denuncias, el compañero corrupto y las represalias contra ti o los tuyos
al subir de rango o al golpear a una banda. Y, del robo de vehículos, que el riesgo corra solo con el reloj."""
import random

from juego import config, policia_bandas as PB, robo_vehiculos as RB

from pruebas.test_171_tanda5 import _agente
from pruebas.test_183_policia import datos_de_serie  # noqa: F401
from pruebas.test_184_robo_vehiculos import _Siempre, _coche, _punto_en


def _poli(robot, rango=3):
    p = _agente(robot)
    assert p.ingresar_policia()
    from juego.agente import AJ as AG
    p.j.stats["serv_policia"] = AG.entero("ascenso_cada") * rango
    assert p.rango_policia() == rango
    return p


def test_opciones():
    assert config.POR_DEFECTO["policia_bandas"] is True
    assert config.POR_DEFECTO["policia_sobornos"] == "normal" and config.OPCIONES["policia_sobornos"] == ["normal", "pocos", "muchos", "nunca"]
    assert config.POR_DEFECTO["policia_represalias"] == "normal" and config.OPCIONES["policia_represalias"] == ["normal", "pocas", "muchas", "nunca"]
    for k in ("frases_redada", "frases_cabecilla_ok", "frases_soborno", "frases_corrupto", "frases_emboscada", "companeros"):
        assert PB.AJ.lista(k)


def test_la_unidad_solo_para_agentes(robot, datos_de_serie):
    from juego.menus import Opcion
    p = _agente(robot)
    assert PB.opciones_comisaria(p, Opcion) == []
    assert p.ingresar_policia()
    assert [o.texto for o in PB.opciones_comisaria(p, Opcion)] == ["Unidad contra las bandas"]
    p.cfg["policia_bandas"] = False
    assert PB.opciones_comisaria(p, Opcion) == []


def test_la_redada_pide_rango_y_aprieta_a_la_banda(robot, datos_de_serie):
    p = _poli(robot, rango=0)
    assert not p.pb_redada("Los Calaveras")
    assert "hace falta" in robot.dicho().lower()
    from juego.agente import AJ as AG
    p.j.stats["serv_policia"] = AG.entero("ascenso_cada") * 2
    assert p.pb_redada("Los Calaveras")
    m = p.mision["def"]
    assert m["operacion_policial"] and m["pasos"][0]["tipo"] == "eliminar"
    servicios, dinero = p.j.stats["serv_policia"], p.j.dinero
    p.j.rep_bandas.pop("Los Calaveras", None)
    m["al_completar"]()
    assert p.pb_banda("Los Calaveras")["presion"] >= PB.AJ("redada_presion")
    assert p.j.stats["serv_policia"] == servicios + PB.AJ.entero("servicios_operacion") and p.j.dinero > dinero
    assert p.rep_banda("Los Calaveras") < 0
    assert "Los Calaveras" in p.pb_enemigas()                    # ahora van a por ti: también tu coche (robo_vehiculos.py)
    assert "Los Calaveras" in [e["banda"] for e in p.rb_enemigos()]
    p.fallar_mision("prueba") if p.mision else None
    assert p.pb_motivo("Los Calaveras", "redada")                 # una operación al día


def test_en_la_operacion_disparar_no_es_delito(robot, datos_de_serie):
    p = _poli(robot)
    p.cfg["sin_policia"] = False
    assert p.pb_redada("Los Calaveras")
    p.delito(5, "matar a quien no te atacaba", siempre=True)
    p.delito(5, "disparos en la vía pública", siempre=True)
    assert p.j.puntos_busqueda == 0 and not p.j.estrellas


def test_el_cabecilla_desarticula_la_banda_y_calma_sus_barrios(robot, datos_de_serie):
    p = _poli(robot)
    n = "Los Calaveras"
    assert p.pb_motivo(n, "cabecilla")                           # sin información, no
    p.pb_banda(n)["intel"] = 80
    jefe = p.pb_banda(n)["jefe"]
    v = _coche(p)
    x, y = _punto_en(p, "puerto")
    antes = p.rb_riesgo(v, p.mundo, x, y, hora=12)
    assert p.pb_cabecilla(n)
    assert any(jefe in str(g.get("tipo", "")) for g in p.mision["def"]["pasos"][0]["enemigos"])
    p.mision["def"]["al_completar"]()
    assert p.pb_desarticulada(n)
    assert p.j.stats.get("bandas_desarticuladas") == 1
    assert p.rb_riesgo(v, p.mundo, x, y, hora=12) < antes        # sus calles, más tranquilas
    assert n not in p.pb_enemigas()
    assert "desarticul" in p.pb_banda_txt(n).lower()


def test_el_soborno_se_acepta_o_se_denuncia(robot, datos_de_serie):
    p = _poli(robot, rango=1)
    p.pb()["rango"] = 1
    PB.AJ.n.update(soborno_pct=100, soborno_pillado=0, corrupto_pct=0)
    try:
        p.dia_policia_bandas(rng=random.Random(3))
        s = p.pb()["soborno"]
        assert s and s["euros"] == p.pb_soborno_euros()
        from juego.menus import Opcion
        assert PB.opciones_movil(p, Opcion)                       # arriba del móvil
        dinero = p.j.dinero
        assert "euros" in p.pb_aceptar_soborno(rng=random.Random(1))
        assert p.j.dinero == dinero + s["euros"]
        assert p.pb_motivo(s["banda"])                            # unos días no vas a por ellos
        p.pb()["hoy"] = -1
        p.dia_policia_bandas(rng=random.Random(4))
        s2 = p.pb()["soborno"]
        assert s2
        PB.AJ.n["represalia_denuncia"] = 0
        assert "gratificación" in p.pb_denunciar_soborno().lower()
        assert p.j.stats["sobornos_denunciados"] == 1 and p.pb()["soborno"] is None
    finally:
        PB.AJ.configurar(p.datos)


def test_el_companero_corrupto(robot, datos_de_serie):
    p = _poli(robot, rango=2)
    p.pb()["rango"] = 2
    PB.AJ.n.update(soborno_pct=0, corrupto_pct=100, corrupto_denuncia_ok=100, represalia_denuncia=0)
    try:
        p.dia_policia_bandas(rng=random.Random(2))
        c = p.pb()["corrupto"]
        assert c and c["estado"] == "sospecha"
        assert c["nombre"].lower() in p.pb_corrupto_txt().lower()
        dinero = p.j.dinero
        assert p.pb_corrupto_denunciar(rng=random.Random(1))
        assert p.pb()["corrupto"] is None and p.j.dinero > dinero
    finally:
        PB.AJ.configurar(p.datos)


def test_la_represalia_al_ascender_puede_ser_una_emboscada(robot, datos_de_serie):
    p = _poli(robot, rango=1)
    p.pb()["rango"] = 1
    from juego.agente import AJ as AG
    p.j.stats["serv_policia"] = AG.entero("ascenso_cada") * 2       # ha subido de rango desde ayer
    p.pb_banda("Los Calaveras")["presion"] = 50
    PB.AJ.n.update(soborno_pct=0, corrupto_pct=0, represalia_ascenso=100)
    p.cfg["familia_peligro"] = "nunca"
    p.cfg["robo_vehiculos"] = "no"
    try:
        p.dia_policia_bandas(rng=random.Random(5))
    finally:
        PB.AJ.configurar(p.datos)
    e = p.pb()["emboscada"]
    assert e and e["banda"] == "Los Calaveras"
    assert "los calaveras" in robot.dicho().lower()
    l = p.lugares["ayuntamiento"]
    p.teletransportar(l.x, l.y)
    e["cuando"] = p.pb_ahora() - 1
    robot.frames(3)
    assert p.mision and p.mision["def"]["id"] == "emboscada_policia" and p.mision["def"]["operacion_policial"]


def test_la_represalia_puede_llevarse_tu_coche(robot, datos_de_serie):
    p = _poli(robot)
    v = _coche(p)
    p.cfg["familia_peligro"] = "nunca"
    random.seed(7)
    for _ in range(30):                                           # entre emboscada y coche, al final sale el coche
        p.pb()["calma"] = 0
        p.pb()["emboscada"] = None
        if v not in p.vehiculos:
            break
        p.pb_hacer_represalia("Los Calaveras", rng=random.Random(_))
    assert v not in p.vehiculos
    r = p.rb()["lista"][-1]
    assert r["quien"]["tipo"] == "represalia" and r["quien"]["banda"] == "Los Calaveras"


def test_el_robo_corre_solo_con_el_reloj(robot, datos_de_serie):
    p = _poli(robot)
    v = _coche(p)
    p.dia = 5
    RB.AJ.n.update(base_hora=100, calma_horas=0)
    try:
        d = p.rb()
        d["comprobado"] = p.rb_ahora() - 120
        random.seed(1)
        p.actualizar_robos(0.1)
    finally:
        RB.AJ.configurar(p.datos)
    assert v not in p.vehiculos and len(p.rb()["lista"]) == 1
