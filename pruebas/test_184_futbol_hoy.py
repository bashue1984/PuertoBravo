"""Ir al fútbol con la pareja el mismo día del partido (1.8.4): quedar desde el móvil el día de un partido del Atlético en
casa, cuando ya falta poco para el pitido, ofrecía «no juega en casa estos días; el próximo es hoy a las 6». Ahora se puede
quedar en la puerta en cuanto se pueda llegar, y si ya no da tiempo, lo dice tal cual."""
from juego import encuentros


def _partida(robot):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", horarios="apagado").items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    return p


def _casa(p, despues=0):
    for k in range(p.est_jornadas()):
        par = p.est_partido_propio(k)
        if par and par[0] == 0 and p.est_dia(k) >= despues:
            return k, par[0], par[1]
    raise AssertionError("sin partidos en casa")


def _futbol(p):
    return next(a for a in p.dato_adulto("actividades") if a["id"] == "futbol")


def _pareja(p):
    pers = next(x for x in p.dato_adulto("personas") if x["id"] == "andres")
    p.relacion(pers["id"])["afinidad"] = 80
    p.j.pareja = pers["id"]
    return pers


def test_el_partido_de_hoy_cuenta_aunque_falte_poco(robot):
    p = _partida(robot)
    k, a, b = _casa(p, despues=p.dia + 1)
    pers = _pareja(p)
    m = p.est_minuto()
    p.dia = p.est_dia(k)
    for antes in (240, 40, 25, 16):                               # por la mañana, y ya a menos de media hora del pitido
        p.reloj = float(m - antes)
        lista = encuentros.huecos_plan(p, pers, _futbol(p))
        assert lista, antes
        txt, cita = lista[0]
        assert txt.startswith("Hoy a las"), txt
        assert p.dia * 1440 + p.reloj < cita <= p.dia * 1440 + m


def test_si_ya_no_da_tiempo_no_dice_que_no_hay_partido(robot):
    p = _partida(robot)
    k, a, b = _casa(p, despues=p.dia + 1)
    pers = _pareja(p)
    p.dia, p.reloj = p.est_dia(k), float(p.est_minuto() - 5)
    assert not [x for x in encuentros.huecos_plan(p, pers, _futbol(p)) if x[0].startswith("Hoy")]
    txt = encuentros.sin_futbol_txt(p, pers)
    assert "no juega en casa estos días" not in txt, txt
    assert "hoy" in txt, txt


def test_el_partido_de_hoy_se_vive_al_llegar_con_la_cita(robot):
    """La quedada de última hora encuentra el partido de hoy al llegar (encuentros._propone_futbol usa la misma búsqueda)."""
    p = _partida(robot)
    k, a, b = _casa(p, despues=p.dia + 1)
    pers = _pareja(p)
    p.dia, p.reloj = p.est_dia(k), float(p.est_minuto() - 20)
    txt, cita = encuentros.huecos_plan(p, pers, _futbol(p))[0]
    partido = next((x for x in p.est_casa_proximos(cita) if x[3] - cita <= 90), None)
    assert partido is not None and partido[0] == k
    p.reloj = float(cita % 1440)
    assert p.est_cita_partido() is not None
