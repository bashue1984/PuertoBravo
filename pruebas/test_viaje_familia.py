"""Viajar con los tuyos (viaje_familia.py): quién va, en qué y lo que cuesta por persona; la escena con sus planes y sus
imprevistos; y lo que deja a la vuelta en los hijos, la pareja, las clases, el trabajo, los animales y la casa."""
import json

import pytest

from ayudas import elegir, partida, texto
from juego import encuentros, menus_familia
from juego.menus import Menu
from juego.viaje_familia import AJ, DESTINOS, PLANES, SUCESOS, TRANSPORTES, _sirven


def _casa(robot, pareja="lucia", hijos=True, **cfg):
    p = partida(robot, dinero=50000, pareja_familiar=True, tener_hijos=True, **cfg)
    casa = p.lugares["casa_abuela"]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.teletransportar(casa.x, casa.y)
    if pareja:
        p.j.pareja = p.j.convive = pareja
        p.j.convive_casa = casa.id
        p.relacion(pareja).update(estado="pareja", afinidad=60, ultimo=p.dia)
    v = p.sis.viaje_familia
    v.azar.seed(4)
    lista = []
    if hijos:
        lista = [p.fam_nacer("Leo", "h", via="adopcion", edad=1), p.fam_nacer("Alba", "m", via="adopcion", edad=9)]
        for h in lista:
            h["carino"] = h["cuidado"] = 50
    return p, v, lista


def _lunes(p):
    while encuentros.dia_semana(p, p.dia) != 0:
        p.dia += 1


def _jugar(robot, e, elige=0):
    for _ in range(300):
        if e.acabado:
            return
        m = robot.app.pila[-1]
        if isinstance(m, Menu):
            m.opciones[min(elige, len(m.opciones) - 1)].accion()
        else:
            e.t = 0
            e.actualizar(0.01)
    raise AssertionError("el viaje no acaba")


def test_los_datos_cuadran():
    from juego import viaje_familia
    from juego.mundo import cargar_datos
    viaje_familia.configurar(cargar_datos(con_mods=False))
    destinos, medios = {d["id"] for d in DESTINOS}, {t["id"] for t in TRANSPORTES}
    for d in DESTINOS:
        assert d["llegada"] and set(d["transportes"]) <= medios
        suyos = [x for x in PLANES if d["id"] in x["destinos"]]
        assert len([x for x in suyos if not x["etapas"]]) >= 2, d["id"]
    for x in PLANES + SUCESOS:
        assert set(x["destinos"]) <= destinos and set(x["etapas"]) <= {"bebe", "nino", "adolescente"}
    for x in PLANES:                                             # también sin hijos ni pareja hay algo que contar
        assert x.get("con_hijos") or _sirven(x["frases"], False, False), x["id"]
    for s in SUCESOS:                                            # quien se nombra, viene
        todo = json.dumps(s, ensure_ascii=False)
        assert ("{n}" not in todo or s["etapas"]) and ("{pareja}" not in todo or s.get("con_pareja")), s["id"]


def test_se_paga_por_persona_y_los_ninos_menos(robot):
    p, v, (leo, alba) = _casa(robot)
    x = v.nuevo()
    assert x["pareja"] and len(x["hijos"]) == 2 and v.personas(x) == 4

    def cuesta(**kw):
        return sum(n for q, n in v.factura(dict(x, **kw)) if "niñera" not in q)
    todos = cuesta()
    assert cuesta(hijos=[alba["id"]]) == todos                   # el bebé no paga
    dos, solo = cuesta(hijos=[]), cuesta(pareja=False, hijos=[])
    assert solo == pytest.approx(dos / 2, abs=2) and todos - dos == pytest.approx(solo / 2, abs=2)
    assert any("niñera" in q for q, _ in v.factura(dict(x, hijos=[])))
    assert not any("niñera" in q for q, _ in v.factura(dict(x, pareja=False, hijos=[])))      # se quedan con tu pareja


def test_el_coche_sirve_si_cabeis_y_la_huelga_para_lo_demas(robot, monkeypatch):
    p, v, _ = _casa(robot)
    sierra = next(d for d in DESTINOS if d["id"] == "sierra")
    x = v.nuevo()
    v._poner_destino(x, sierra)
    motivos = {t["id"]: m for t, m in v.transportes(x)}
    assert motivos["coche"] and not motivos["tren"] and "avion" not in motivos
    p.j.garajes["casa_abuela"] = [{"modelo": "deportivo"}]
    assert v.coche(4) is None
    p.j.garajes["casa_abuela"].append({"modelo": "sedan"})
    assert v.coche(4) == "sedan" and v.coche(6) is None
    monkeypatch.setattr(type(p.sis.mundo_vida), "huelga_transporte", lambda s: True)
    v._ajustar(x)
    assert x["transporte"] == "coche" and "huelga" in {t["id"]: m for t, m in v.transportes(x)}["tren"]


@pytest.mark.parametrize("pareja", ["lucia", None])
def test_el_viaje_entero_cuenta_para_todos(robot, pareja):
    p, v, (leo, alba) = _casa(robot, pareja)
    _lunes(p)
    p.reloj = 9 * 60.0
    p.j.animo, p.j.salud = 40.0, 30.0
    c = p.sis.cursos_hijos.curso(alba)
    c["edad"] = 99                                               # que no acabe el curso a mitad del viaje
    x = v.nuevo()
    dia, dinero, afinidad = p.dia, p.j.dinero + p.j.banco, p.relacion("lucia")["afinidad"]
    e = v.salir(x)
    _jugar(robot, e)
    assert p.dia == dia + x["dias"] and p.j.dinero + p.j.banco < dinero
    assert leo["carino"] > 50 and alba["carino"] > 50 and alba["cuidado"] >= AJ("cuidado") - 1
    assert c["faltas"] == x["dias"] and p.j.animo > 40 and p.j.salud > 90
    assert not pareja or p.relacion("lucia")["afinidad"] > afinidad
    hecho = p.j.viajes_familia.hechos[-1]
    assert "Alba" in hecho["quienes"] and hecho["recuerdo"] and p.j.mundo_vida.viajes == 1
    assert "{" not in robot.dicho()
    for t in ("antes de que acabe el día", "no te veo", "no pasas por casa", "no sabe de ti"):      # están contigo
        assert t not in robot.dicho()


def test_el_segundo_viaje_seguido_deja_menos(robot):
    p, v, (leo, alba) = _casa(robot, viajes_familia="tranquilos")
    gana = []
    for _ in range(2):
        alba["carino"] = 20
        v.volver(v.nuevo(), DESTINOS[0], 4, None, [alba], [leo], [], {"carino": 5, "afinidad": 0, "animo": 0, "salud": 0, "desarrollo": {}, "planes": [], "dias": 4})
        gana.append(alba["carino"] - 20)
    assert 0 < gana[1] < gana[0]


def test_volver_antes_corta_los_dias(robot):
    p, v, _ = _casa(robot, viajes_familia="tranquilos")
    dia = p.dia
    e = v.salir(v.nuevo())
    while e.hechos < 4:
        m = robot.app.pila[-1]
        if isinstance(m, Menu):
            m.opciones[0].accion()
        else:
            e.t = 0
            e.actualizar(0.01)
    while isinstance(robot.app.pila[-1], Menu) and not e.acabado and e.esperando:
        robot.app.pila[-1].opciones[0].accion()
    e.salir()
    assert p.dia == dia + 1 and "antes de tiempo" in str(e.final) + robot.dicho()


def test_los_imprevistos_segun_la_opcion(robot):
    p, v, hijos = _casa(robot)
    x, tren = v.nuevo(), next(t for t in TRANSPORTES if t["id"] == "tren")
    p.cfg["viajes_familia"] = "tranquilos"
    assert all(v._suceso(x, tren, hijos, None)[0] is None for _ in range(40))
    p.cfg["viajes_familia"] = "movidos"
    vistos = {v._suceso(x, tren, hijos, None)[0]["id"] for _ in range(300)}
    assert {"maleta", "fiebre", "perdido"} <= vistos and not vistos & {"pinchazo", "amor", "discusion"}


def test_el_trabajo_se_cubre_con_vacaciones_y_se_piden_desde_el_viaje(robot):
    p, v, _ = _casa(robot, vida_honrada=True, vacaciones_trabajo="generosas")
    assert p.hon_firmar(next(c for c in p.hon_empleos() if c["id"] == "comercio"))
    vac = p.sis.vacaciones
    vac.contrato()
    vac.st.saldo = 10
    x = v.nuevo()
    assert "sin vacaciones" in v.trabajo_txt(x)
    v.preparar()
    elegir(robot, "En el trabajo te pillan")
    assert vac.cubre(p.dia, x["dias"]) == x["dias"] and "estás de vacaciones" in v.trabajo_txt(x)


def test_el_menu_cambia_el_sitio_y_quien_va_y_sale(robot):
    p, v, (leo, alba) = _casa(robot, viajes_familia="tranquilos")
    menus_familia.menu_familia(p)
    elegir(robot, "Irte de viaje con los tuyos")
    m = robot.app.pila[-1]
    textos = [texto(o) for o in m.opciones]
    assert any("Lucía" in t and "viene" in t for t in textos) and any(t.startswith("Cuesta") for t in textos)
    elegir(robot, "Alba: viene")
    assert any(texto(o) == "Alba: se queda" for o in m.opciones)
    antes = texto(m.opciones[0])
    m.i = 0
    m.opciones[0].ajuste(1)
    assert texto(m.opciones[0]) != antes
    dia = p.dia
    elegir(robot, "Salir ahora")
    _jugar(robot, robot.app.pila[-1])
    assert p.dia > dia
    menus_familia.menu_familia(p)
    elegir(robot, "Recuerdos de vuestros viajes")
    assert "Leo" in texto(robot.app.pila[-1].opciones[0])


def test_no_se_puede_con_la_policia_detras_ni_a_punto_de_parir_ni_si_tu_pareja_no_quiere(robot):
    p, v, _ = _casa(robot)
    x = v.nuevo()
    p.j.estrellas = 2
    assert "policía" in v.salir(x)
    p.j.estrellas = 0
    p.fam()["embarazo"] = {"pareja": "lucia", "quien": "pareja", "inicio": p.dia - 5, "parto": p.dia + 2}
    assert "bebé" in v.salir(x)
    p.fam().pop("embarazo")
    p.relacion("lucia")["afinidad"] = 10
    dinero = p.j.dinero
    assert "Lucía" in v.salir(x) and p.j.dinero == dinero


def test_apagado_sin_los_viajes_solo_o_en_un_servidor_no_se_ofrece(robot, monkeypatch):
    p, v, _ = _casa(robot)
    assert v.opciones_menu()
    p.cfg["viajes_familia"] = "no"
    assert not v.opciones_menu()
    p.cfg["viajes_familia"] = "normal"
    monkeypatch.setattr(type(p), "en_servidor", property(lambda s: True))
    assert not v.opciones_menu()


def test_los_animales_de_casa_se_quedan_con_alguien(robot):
    p, v, _ = _casa(robot)
    p.j.mascotas_mas.gato = {"nombre": "Nube", "hambre": 0, "vinculo": 50}
    animales = v._animales()
    assert animales == ["Nube"] and any("Nube" in q for q, _ in v.factura(v.nuevo()))
    _jugar(robot, v.salir(v.nuevo()))
    assert p.j.mascotas_mas.gato["hambre"] == 0


def test_se_guarda(robot):
    p, v, _ = _casa(robot)
    _jugar(robot, v.salir(v.nuevo()))
    d = json.loads(json.dumps(p.a_dict()))
    robot.app.empezar_partida(d)
    assert robot.p.j.viajes_familia.hechos == p.j.viajes_familia.hechos and robot.p.j.viajes_familia.ultimo == p.j.viajes_familia.ultimo
