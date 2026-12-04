"""Oleadas nativas, cuerpos finitos y autor real del golpe que mata al jugador."""
import copy

import pytest

from juego import guerras_persistentes as GP, menus_juego, sistemas, trucos_mundo
from juego.entidades import Persona, Vehiculo
from pruebas.test_182_trucos import _partida, _poner


def _escena(robot, proteger=False):
    p = _partida(robot, guerra_calle=True, vida_realista=False, atropellos_realistas=False)
    _poner(p, "guerras_persistentes")
    if proteger:
        _poner(p, "territorios_protegidos")
    b = p.mundo.barrio(*p.pos())
    assert p.empezar_guerra(b)
    p._oleada()
    assert len(p.guerra["vivos"]) >= 2
    return p, b


def _guardar_cargar(robot, p):
    assert menus_juego.escribir_ranura(p, "8")
    d = menus_juego.leer_ranura("8")
    assert d["jugador"]["trucos"]["guerra"]["version"] == 2
    robot.app.empezar_partida(d)
    return robot.p, d


def _propios(p, b):
    otro = next(x["id"] for x in p.mundo.barrios if x["id"] != b["id"])
    p.j.territorios = [b["id"], otro]
    return otro


def test_oleada_real_guardada_conserva_supervivientes_bolsillo_y_causa(robot):
    p, b = _escena(robot)
    g = p.guerra
    muerto, vivo = g["vivos"][:2]
    p.danar_persona(muerto, 1000000)
    vivo.salud, vivo.t_disparo = 17., .73
    vivo.tr_bolsillo = {"dinero": 0, "objetos": []}
    vivo.tr_robo_tomado, vivo.agresor, vivo.provocado = True, True, False
    vivo.hambre, vivo.suciedad = 53., 91.
    vivo.equipo_especial = {"aturdido": 2.5}
    ids = {q._gp_id for q in g["vivos"] if not q.muerto}
    p2, d = _guardar_cargar(robot, p)
    g2 = p2.guerra
    assert g2 is not None and g2["barrio"] == b["id"] and g2["oleada"] == g["oleada"]
    assert {q._gp_id for q in g2["vivos"]} == ids
    q = next(q for q in g2["vivos"] if q._gp_id == vivo._gp_id)
    assert (q.salud, q.t_disparo, q.hambre, q.suciedad) == (17., .73, 53., 91.)
    assert q.tr_bolsillo == {"dinero": 0, "objetos": []} and q.tr_robo_tomado
    assert q.agresor and not q.provocado and q.equipo_especial == vivo.equipo_especial
    from juego import trucos_robo
    dinero = p2.j.dinero
    trucos_robo._tomar(p2, q, manual=True)
    assert p2.j.dinero == dinero
    assert all(p2.personas.count(q) == 1 for q in g2["vivos"])
    # Reutilizar el objeto al cargar tampoco duplica los cuerpos anteriores.
    p2.cargar_dict(copy.deepcopy(d))
    assert {q._gp_id for q in p2.guerra["vivos"]} == ids
    assert len([q for q in p2.personas if getattr(q, "_gp_id", None) in ids]) == len(ids)


def test_cambio_mapa_reagrupa_los_mismos_y_no_resucita_vehiculo_ni_pasajeros(robot):
    p, b = _escena(robot)
    g, origen = p.guerra, p.mundo.id
    muerto, vivo = g["vivos"][:2]
    p.danar_persona(muerto, 1000000)
    vivo.salud = 13.
    v = Vehiculo(p.modelos["sedan"], vivo.x, vivo.y, 0, "enemigos")
    v.pasajeros, v.ocupado = [vivo], True
    p.personas.remove(vivo)
    p.vehiculos.append(v)
    g["veh"].append(v)
    otro = next(m for m in p.mapas.values() if m.id != origen and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id, *otro.punto_libre(30, 30))
    GP.paso(p, .05)
    assert p.guerra is g and (g["mapa"], g["barrio"]) == (origen, b["id"])
    assert vivo.salud == 13. and p.personas.count(vivo) == 1 and vivo not in v.pasajeros
    assert muerto.muerto and muerto not in p.personas
    assert v.muerto and v not in p.vehiculos and not g["veh"]
    p.bajar_enemigos(v)
    GP.paso(p, 2.)
    assert p.personas.count(vivo) == 1 and v.muerto


@pytest.mark.parametrize("tipo", ["banda", "policia", "ambiental", "banda_no_letal"])
def test_solo_golpe_letal_real_banda_quita_un_barrio_y_no_abre_plazos(robot, tipo):
    p, b = _escena(robot, True)
    otro = _propios(p, b)
    q = p.guerra["vivos"][0]
    banda = q.banda
    if tipo == "policia":
        q = Persona("policia", *p.pos(), "Policía")
        q.banda = banda                 # la etiqueta no convierte a un policía en pandillero
    if tipo == "banda_no_letal":
        p.danar_jugador(1, None, atacante=q)
        assert p.j.salud > 0
    p.danar_jugador(1000000, None, atacante=q if tipo in ("banda", "policia") else None)
    if tipo == "banda":
        assert p.guerra is None and p.j.territorios == [otro]
        assert p.j.barrios_banda[b["id"]] == banda
        assert p.j.stats["barrios_perdidos"] == 1
    else:
        assert p.guerra is not None and p.j.territorios == [b["id"], otro]
    assert p.j.stats["muertes"] == 1
    p.j.amenaza = {"dia": p.dia - 1, "territorio": otro, "banda": banda}
    sistemas.sucesos_territorio(p)
    assert otro in p.j.territorios


def test_disparo_nativo_de_miembro_aporta_el_autor_letal(robot, monkeypatch):
    p, b = _escena(robot, True)
    otro = _propios(p, b)
    q = p.guerra["vivos"][0]
    for e in p.guerra["vivos"]:
        e.t_disparo = 1000
    q.x, q.y = p.j.x + 1, p.j.y
    q.arma, q.t_disparo, q.estado = "pistola", 0., "ataca"
    p.j.salud, p.j.blindaje = 1., 0.
    from juego import combate
    monkeypatch.setattr(combate.random, "random", lambda: 0.)
    p.actualizar_personas(.05)
    assert p.j.stats["muertes"] == 1 and p.j.territorios == [otro]


def test_causa_de_vehiculo_letal_se_captura_y_no_reutiliza_golpe_no_fatal(robot):
    p, _ = _escena(robot)
    q = p.guerra["vivos"][0]
    v = Vehiculo(p.modelos["sedan"], p.j.x + 3, p.j.y, 0, "aparcado")
    p.vehiculos.append(v)
    p.danar_vehiculo(v, 1, responsable=False, autor=q)
    assert v.ardiendo < 0 and not getattr(v, "_gp_causa", None)
    p.danar_vehiculo(v, 1000000, responsable=False, autor=None)
    assert v._gp_causa == {"tipo": "otro"}
    v.ardiendo, v.salud = -1, v.salud_max
    p.danar_vehiculo(v, 1000000, responsable=False, autor=q)
    c = copy.deepcopy(v._gp_causa)
    q.banda = "Otra banda posterior"
    assert GP.causa(p, c) == c and c["banda"] != q.banda


def test_lesion_real_conserva_su_causa_hasta_sangrado_fatal(robot):
    p, b = _escena(robot, True)
    otro = _propios(p, b)
    q = p.guerra["vivos"][0]
    c = GP.causa(p, q)
    p.vc_lesionar("herida", causa=c)
    assert p.j.lesion["causa"] == c
    p.j.salud = .000001
    p._vc_lesion_paso(60.)
    assert p.j.stats["muertes"] == 1 and p.j.territorios == [otro]


def test_victoria_tras_viaje_gana_origen_una_vez_y_fin_explicito_no_reinicia(robot):
    p, b = _escena(robot)
    g = p.guerra
    otro = next(m for m in p.mapas.values() if m.id != p.mundo.id and m.tipo == "ciudad")
    p.cambiar_mapa(otro.id, *otro.punto_libre(30, 30))
    GP.paso(p, .05)
    g["total"] = g["oleada"]
    for q in g["vivos"]:
        p.danar_persona(q, 1000000)
    p.actualizar_guerra(.05)
    assert p.guerra is None and b["id"] in p.j.territorios
    dinero, conquistas = p.j.dinero, p.j.stats["conquistas"]
    p._guerra_ganada()
    trucos_mundo._guerra_pendiente(p)
    assert p.guerra is None and p.j.dinero == dinero and p.j.stats["conquistas"] == conquistas
    assert "guerra" not in p.tru()
    assert p.empezar_guerra(p.mundo.barrio(*p.pos()))
    p.guerra_retirada(callar=True, definitiva=True)
    trucos_mundo._guerra_pendiente(p)
    assert p.guerra is None and "guerra" not in p.tru()


def test_cero_apagado_y_mision_no_borran_ni_duplican_oleadas(robot):
    p, _ = _escena(robot)
    g = p.guerra
    q = g["vivos"][0]
    q.x += 300
    xy = q.x, q.y
    GP.paso(p, 0.)
    assert (q.x, q.y) == xy
    assert p.iniciar_mision({"id": "no_se_debe_iniciar"}) is False
    assert p.guerra is g and not p.mision
    p.truco_alternar("guerras_persistentes")
    assert GP.guardar(p) is None and "guerra" not in p.tru()
    p.guerra_retirada(callar=True)
    assert p.guerra is None


@pytest.mark.parametrize("red", ["servidor", "pendiente", "amigos"])
def test_persistencia_nunca_simula_red(robot, monkeypatch, red):
    p, _ = _escena(robot)
    d = GP.guardar(p)
    if red == "servidor":
        p.en_servidor = True
    elif red == "pendiente":
        monkeypatch.setattr(p.app, "enlace", object())
    else:
        monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not GP.activo(p) and GP.guardar(p) is None
    assert GP.causa(p, p.guerra["vivos"][0]) == {"tipo": "otro"}
    assert p.tru()["guerra"] == d


def test_registro_invalido_no_crea_media_oleada_ni_acepta_ids_repetidos(robot):
    p, _ = _escena(robot)
    d = GP.guardar(p)
    d["personas"].append(copy.deepcopy(d["personas"][0]))
    p.tru()["guerra"] = d
    assert not GP.cargar(p) and p.guerra is None
    assert not any(q.tag == "guerra" for q in p.personas)
