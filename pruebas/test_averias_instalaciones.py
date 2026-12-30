"""Los incendios de la red y los turnos mineros pasan por mecanismos de juego reales."""
from ayudas import elegir, al_juego
from juego import conservacion_urbana as CU, estado_redes as ER, menus_conservacion as MC
from juego import menus_partidas as MP, redes_urbanas as R, recursos_mineros as M, reservas_locales as RL
from juego import servicios_urbanos as SU
from juego.almacen_industrial import existencias
from pruebas.test_182_trucos import _partida, _enemigo


def test_lineas_centralita_y_centrales_arden_sin_autor(robot, monkeypatch):
    p = _partida(robot, cuadrilla_urbana=False, emergencias_edificios=True, bomberos_acuden=False)
    monkeypatch.setitem(p.datos["conservacion_urbana"][0], "riesgo_incendio", 100)
    CU.dia(p)
    assert not p.vc_fuegos
    for k in ("linea", "nudo", "cobre", "fibra", "centralita", "repetidor", *R.CENTRALES):
        p.dia += 1
        CU.desgaste(p, k, 50, "uso")
        CU.dia(p)
        CU.dia(p)
        assert len(p.vc_fuegos) == 1, k
        f = p.vc_fuegos[0]
        assert f["averia_urbana"] == k and (f["x"], f["y"]) == ER.punto(p, k)
        assert not f["rn_jugador"] and f["rn_autor"] is None
        assert not CU.abierto(p, k) and CU.datos(p)["causas"][k] == "incendio"
        assert p.pe_registro(p.dia, "asunto_municipal")[-1]["que"] == "incendio"
        if k == "linea":
            assert not R.red_publica(p, "luz")
            q = _enemigo(p, f["x"], f["y"], salud=1)
            p._vc_fuegos_paso(.1)
            assert q.salud <= 0
        CU.reparar(p, k)
        assert CU.abierto(p, k) and not p.vc_fuegos


def test_proteccion_y_averia_sin_repeticion(robot, monkeypatch):
    p = _partida(robot, cuadrilla_urbana=False, emergencias_edificios=False)
    monkeypatch.setitem(p.datos["conservacion_urbana"][0], "riesgo_incendio", 100)
    CU.desgaste(p, "centralita", 100, "uso")
    CU.dia(p)
    assert not p.vc_fuegos
    p.cfg["emergencias_edificios"] = True
    CU.datos(p).update(propiedad=True, blindaje=True)
    p.dia += 1
    CU.dia(p)
    assert not p.vc_fuegos
    p.cfg["permitir_trucos"] = False
    p.dia += 1
    CU.dia(p)
    assert len(p.vc_fuegos) == 1 and not R.red_publica(p, "telefono")
    p.vc_apagar(p.vc_fuegos[0])
    p.dia += 1
    CU.dia(p)
    assert not p.vc_fuegos


def test_averia_compartida_y_reparacion(robot):
    p = _partida(robot, cuadrilla_urbana=False)
    p.teletransportar(*R.punto(p, "plataforma"))
    p.j.dinero = 800
    d = RL.catalogo(p)["crudo"]
    assert CU.desgaste(p, "equipo:gas", 100, "uso") == 100
    assert RL.publico(p, "crudo") and not RL.publico(p, "gas")
    M.trabajar(p, d)
    assert CU.salud(p, "equipo:crudo") == CU.salud(p, "plataforma") == 98
    assert RL.queda(p, d) == 8489
    CU.desgaste(p, "plataforma", 98, "uso")
    assert not RL.entrega_publica(p) and not RL.repostar(p, 80)
    assert "Avería" in M.trabajar(p, d)
    RL.estado(p)["empleo"] = ["crudo", "gas"]
    M.dia(p)
    assert p.j.dinero == 800 and RL.queda(p, d) == 8489
    assert existencias(p) == {"crudo": 11}
    SU.abrir(p)
    elegir(robot, "Canteras, minas")
    elegir(robot, "Petróleo crudo")
    elegir(robot, "Reparar en persona. Plataforma")
    assert RL.publico(p, "crudo") and not RL.publico(p, "gas") and p.j.dinero == 800
    al_juego(robot)
    MC.contratar(p, ["equipo:gas"], 200)
    assert RL.publico(p, "gas") and p.j.dinero == 600
    CU.desgaste(p, "refineria", 100, "uso")
    p.dia += 1
    RL.estado(p)["empleo"] = ["combustible"]
    M.dia(p)
    assert existencias(p) == {"crudo": 11} and p.j.dinero == 600


def test_propiedad_individual_y_guardado(robot):
    p = _partida(robot, cuadrilla_urbana=False)
    p.j.dinero = 6000
    d = RL.catalogo(p)["crudo"]
    assert not M._mantener(p, d, None, "equipo:crudo", "blindar")
    SU.abrir(p)
    elegir(robot, "Canteras, minas")
    elegir(robot, "Petróleo crudo")
    elegir(robot, "Comprar Torre de perforación")
    assert p.j.dinero == 3000 and not CU.datos(p).get("propiedad")
    assert CU.desgaste(p, "equipo:crudo", 90, "uso") == 90
    elegir(robot, "Evitar averías de Torre")
    assert p.trucos_marcada() and CU.salud(p, "equipo:crudo") == 100
    CU.dia(p)
    assert not CU.desgaste(p, "equipo:crudo", 100, "desastre")
    assert CU.salud(p, "equipo:crudo") == 100 and CU.salud(p, "plataforma") == 99
    al_juego(robot)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    q = p.app.partida
    assert CU.protegido(q, "equipo:crudo") and not CU.protegida(q)
    assert not CU.protegido(q, "equipo:crudo", 1912)
    q.cfg["permitir_trucos"] = False
    assert CU.desgaste(q, "equipo:crudo", 100, "uso") == 100
    assert not RL.publico(q, "crudo")
    q.cfg["conservacion_urbana"] = False
    assert RL.publico(q, "crudo")


def test_mar_y_viajes_por_turnos(robot):
    p = _partida(robot, cuadrilla_urbana=False)
    p.mundo = next(m for m in p.mapas.values() if m.tipo == "mar")
    CU.dia(p)
    assert CU.salud(p, "plataforma") == 99 and CU.salud(p, "carbon") == 100
    CU.desgaste(p, "plataforma", 100, "uso")
    assert not RL.publico(p, "gas") and not RL.publico(p, "crudo")
    p.j.dinero = 500
    assert M._mantener(p, RL.catalogo(p)["crudo"], None, "plataforma", "reparar", 200)
    assert RL.publico(p, "gas") and p.j.dinero == 300
    d = RL.catalogo(p, 1912)["carbon"]
    CU.desgaste(p, "equipo:carbon", 100, "uso", 1912)
    assert "Avería" in M.trabajar(p, d, 1912)
    assert RL.publico(p, "carbon") and not existencias(p, 1912)
    assert M._mantener(p, d, 1912, "equipo:carbon", "reparar", 200)
    M.trabajar(p, d, 1912)
    assert existencias(p, 1912)["carbon"] == 16 and CU.salud(p, "equipo:carbon", 1912) == 98
