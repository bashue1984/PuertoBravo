"""La pausa conserva cada calendario y las marcas personales; los bienes tienen su contabilidad propia."""
from juego import config, encuentros, epocas, presente_pausa, reloj_epocas as RE
from juego.entidades import Jugador

from pruebas.test_184_epocas import _a_new_calder, _a_puerto_bravo, _oir, _partida


def _contar_dias(p, monkeypatch):
    dias = []
    monkeypatch.setattr(p, "_cobrar_negocios", lambda: dias.append(p.dia))
    return dias


def test_la_opcion_y_su_valor_de_serie():
    assert config.POR_DEFECTO["epoca_presente"] == "pausa" and config.OPCIONES["epoca_presente"] == ["pausa", "sigue"]


def test_en_1929_no_pasan_los_dias_del_presente(robot, monkeypatch):
    p = _partida(robot)
    dias = _contar_dias(p, monkeypatch)
    p.dia_nuevo(p.dia + 1)
    assert len(dias) == 1                                        # en el presente, como siempre
    _a_new_calder(p)
    assert presente_pausa.pausado(p)
    for _ in range(4):
        p.dia_nuevo(p.dia + 1)
    assert len(dias) == 1                                        # en 1929, nada del presente: ni despidos, ni pagos, ni la pareja
    _a_puerto_bravo(p)
    assert not presente_pausa.pausado(p)
    p.dia_nuevo(p.dia + 1)
    assert len(dias) == 2


def test_con_sigue_su_curso_el_presente_corre_como_antes(robot, monkeypatch):
    p = _partida(robot, epoca_presente="sigue")
    dias = _contar_dias(p, monkeypatch)
    _a_new_calder(p)
    assert not presente_pausa.pausado(p)
    p.dia_nuevo(p.dia + 1)
    assert len(dias) == 1


def test_en_1929_no_avisa_la_agenda_ni_llama_tu_gente(robot):
    p = _partida(robot)
    from juego.agenda import ahora
    presente = ahora(p)
    p.agenda_poner("Cita con el dentista", presente + 120)
    avisos = []
    p._agenda_aviso = lambda clave, texto: avisos.append(texto)
    _a_new_calder(p)
    assert not encuentros.puede_sonar(p)
    p.pasar_horas(4)
    p._t_agenda = 0
    p.actualizar_agenda(0.1)
    assert not avisos
    _a_puerto_bravo(p)
    assert ahora(p) == presente
    p._t_agenda = 0
    p.actualizar_agenda(0.1)
    assert not avisos                         # estar fuera no vence una cita del presente
    p.pasar_horas(2)
    p._t_agenda = 0
    p.actualizar_agenda(0.1)
    assert avisos                            # la cita vence al vivir esas dos horas


def test_al_volver_los_dias_fuera_no_cuentan_como_ausencia(robot):
    p = _partida(robot)
    j = p.j
    j.relaciones["alguien"] = {"estado": "pareja", "afinidad": 80, "ultimo": p.dia}
    j.convive_hoy = {"visto": p.dia}
    j.empresa["un_negocio"] = {"visto": p.dia}
    j.locales["un_local"] = {"visto": p.dia}
    j.reconquista["barrios"] = {"b1": {"pisado": p.dia}}
    dia0 = p.dia
    _a_new_calder(p)
    assert j.presente.desde is None
    assert RE.reloj(p, "presente")["dia"] == dia0
    for _ in range(6):
        p.dia_nuevo(p.dia + 1)
    _oir(robot)
    _a_puerto_bravo(p)
    assert j.presente.desde is None
    assert p.dia == dia0
    assert RE.reloj(p, "1929")["dia"] == dia0 + 6
    assert j.relaciones["alguien"]["ultimo"] == p.dia and j.convive_hoy["visto"] == p.dia
    assert j.empresa["un_negocio"]["visto"] == p.dia and j.locales["un_local"]["visto"] == p.dia
    assert j.reconquista["barrios"]["b1"]["pisado"] == p.dia


def test_con_sigue_su_curso_las_marcas_no_se_corren(robot):
    p = _partida(robot, epoca_presente="sigue")
    p.j.relaciones["alguien"] = {"estado": "pareja", "afinidad": 80, "ultimo": p.dia}
    dia0 = p.dia
    _a_new_calder(p)
    for _ in range(3):
        p.dia_nuevo(p.dia + 1)
    _a_puerto_bravo(p)
    assert p.j.relaciones["alguien"]["ultimo"] == dia0


def test_el_reloj_se_guarda_y_la_marca_antigua_sigue_cargando(robot):
    p = _partida(robot)
    fecha = {"dia": p.dia, "reloj": p.reloj}
    _a_new_calder(p)
    p.pasar_horas(3)
    d = p.a_dict()["jugador"]
    assert d["empresa_temporal"]["relojes"]["epocas"]["presente"] == dict(fecha, minutos=0.)
    assert d["presente_desde"] is None and "presente" not in d
    antiguo = dict(p.j.a_dict(), presente_desde=fecha["dia"])
    j = Jugador()
    j.de_dict(antiguo)
    assert j.presente.desde == fecha["dia"]    # el formato 1.8.5 no se invalida
    antiguo.pop("presente_desde")
    j2 = Jugador()
    j2.de_dict(antiguo)
    assert j2.presente.desde is None


def test_el_subsistema_esta_apuntado(robot):
    p = _partida(robot)
    assert p.sis.presente._al_cambiar in p.eventos.oyentes("epoca_cambia")
    assert epocas.AJ.frase("frases_presente_vuelta")
