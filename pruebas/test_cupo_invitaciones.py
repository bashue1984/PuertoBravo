"""Turnos del núcleo con vecinos pacíficos, límites por mapa e invitados no disponibles."""
from juego import ciclo_vida as C, cupo_vecinos, invitaciones_nucleo as I, nucleo_estado as NE, policia_personal
from pruebas.test_amistad_estrella import _amistad
from pruebas.test_invitaciones_nucleo import _encuentro
from pruebas.test_nucleo_leal import miembro, persona


def test_mapa_lleno_no_consume_comidas_ni_avanza_el_vinculo(robot, monkeypatch):
    p, a, b = _amistad(robot, monkeypatch)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    antes = a.hambre, a.sed, b.hambre, b.sed
    assert not I.paso(p, 5) and not I.paso(p, 10)
    assert (a.hambre, a.sed, b.hambre, b.sed) == antes
    assert not I.confianza(p, a, b) and not b.ciclo_vida.get("encuentros_estrella")
    p.j.comunidad.nucleo["cupo_mapa"] = 16
    assert "comida" in I.paso(p, 5)
    assert "juntos" in I.paso(p, 5)
    assert not NE.miembro(p, b) and I.confianza(p, a, b) == 40


def test_preferencia_por_el_vecino_pacifico_aunque_haya_otro_mas_cerca(robot):
    p, a, b = _encuentro(robot, 100)
    c = persona(p, nombre="Mila")
    c.x = a.x + 2
    assert cupo_vecinos.registrar(p, c, "peatones")
    assert "Mila" in I.paso(p, 5)
    assert NE.miembro(p, c) and not NE.miembro(p, b)


def test_otro_anfitrion_puede_invitar_al_agente_pacifico_sin_saltar_la_afinidad(robot):
    p, a, b = _encuentro(robot, 100)
    otro = miembro(p, nombre="Mario")
    agente = persona(p, tipo="policia", nombre="Rosa", confianza=0)
    agente.x = otro.x + 1
    agente.estado = "quieto"
    policia_personal.marcar(p, agente)
    assert agente.policia_pacifico and a.dist(agente.x, agente.y) > 3
    for n in range(1, 5):
        assert not I.paso(p, 5)
        assert I.confianza(p, otro, agente) == 20 * n and not NE.miembro(p, agente)
    assert "Mario invita a Rosa" in I.paso(p, 5)
    assert NE.miembro(p, agente) and not NE.miembro(p, b)


def test_al_cubrirse_el_cupo_se_busca_a_quien_conserva_su_papel_de_historia(robot):
    p, a, b = _encuentro(robot, 100)
    p.j.comunidad.nucleo["cupo_mapa"] = 0
    visita = persona(p, nombre="Encarna")
    visita.x = a.x + 2
    visita.ciclo_vida = C.nuevo_cuerpo(p, 45, "locutorio:encarna")
    p.jus().setdefault("familia_locutorio", {})["locutorio:encarna"] = {
        "cuerpo": visita.ciclo_vida, "afecto": 100}
    assert not cupo_vecinos.puede_socializar(p, b) and cupo_vecinos.puede_socializar(p, visita)
    assert "Encarna" in I.paso(p, 5)
    assert NE.miembro(p, visita) and not NE.miembro(p, b) and not I.confianza(p, a, b)


def test_otro_anfitrion_aprovecha_el_turno_sin_adelantar_el_reloj(robot):
    p, a, b = _encuentro(robot, 100)
    a.de_mision = True
    otro = miembro(p, nombre="Mario")
    otro.x = a.x
    assert not I.paso(p, 4)
    assert I.paso(p, 1) == "Mario invita a Ciro, que acepta unirse al núcleo leal."
    assert NE.miembro(p, b) and not I.paso(p, 1)


def test_se_salta_a_quienes_no_aceptan_y_no_limita_la_busqueda_a_ocho(robot):
    p, a, b = _encuentro(robot, 100)
    b.x = a.x + 2
    otros = [persona(p, nombre="Vecino") for _ in range(9)]
    for q in otros:
        q.x = a.x + 1
        C.cuerpo(p, q)["bando_alienigena"] = "captura"
    assert "Ciro" in I.paso(p, 5)
    assert NE.miembro(p, b)
    assert all(not NE.miembro(p, q) and not I.confianza(p, a, q) for q in otros)
