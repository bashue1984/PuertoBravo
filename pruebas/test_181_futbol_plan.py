"""Ir al fútbol como plan de Vida social (1.8.1): quedar para ver al Atlético Bravo en el Estadio Municipal, solo a la hora
de un partido en casa; que la otra persona lo proponga en sus invitaciones; vivir el partido juntos al llegar con la cita
en curso, que cuenta como una cita; ir con quien va contigo; sin partido en casa, cuándo es el próximo; la opción del
estadio apagada; el servidor; los datos y el editor."""
import os

import pygame

import ayudas
from juego import ciudad_viva, encuentros, estadio as E, menus_juego, mundo as M, rutas, sistemas
from juego.menus import Dialogo, Menu


def _partida(robot, **opciones):
    return ayudas.partida(robot, **dict(dict(horarios="apagado", pareja_familiar=True, estadio_lesiones="no", estadio_lluvia="no"), **opciones))


def _ir(robot, p, ident, hora=None, dia=None):
    l = p.lugares[ident]
    if p.mundo.id != l.mapa:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    if dia is not None:
        p.dia = dia
    if hora is not None:
        p.reloj = float(hora)
    robot.frames(1)
    return l


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    idx = next((k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza)), None)
    assert idx is not None, (empieza, [o.texto for o in m.opciones])
    m.i = idx
    robot.tecla(pygame.K_RETURN)


def _textos(robot):
    return [o.texto for o in robot.app.pila[-1].opciones]


def _hasta_el_final(robot, tope=200):
    """Pasa el partido entero: Intro adelanta y, en cada momento de elegir, la primera opción."""
    for _ in range(tope):
        cima = robot.app.pila[-1]
        if isinstance(cima, ciudad_viva.Escena):
            robot.tecla(pygame.K_RETURN)
            robot.frames(1)
        elif isinstance(cima, Menu) and any(isinstance(x, ciudad_viva.Escena) for x in robot.app.pila):
            cima.i = 0
            robot.tecla(pygame.K_RETURN)
            robot.frames(1)
        else:
            return cima
    return robot.app.pila[-1]


def _cerrar_dialogos(robot):
    for _ in range(30):
        if not isinstance(robot.app.pila[-1], Dialogo):
            return
        robot.tecla(pygame.K_RETURN)
        robot.frames(1)


def _casa(p, despues=0):
    """La primera jornada en casa del Atlético a partir del día `despues`: (jornada, local, visitante)."""
    for k in range(p.est_jornadas()):
        par = p.est_partido_propio(k)
        if par and par[0] == 0 and p.est_dia(k) >= despues:
            return k, par[0], par[1]
    raise AssertionError("sin partidos en casa")


def _fuera_sin_casa_cerca(p):
    """Un día de partido fuera."""
    for k in range(p.est_jornadas()):
        par = p.est_partido_propio(k)
        if par and par[1] == 0:
            return k
    raise AssertionError("sin partidos fuera")


def _futbol(p):
    return next(a for a in p.dato_adulto("actividades") if a["id"] == "futbol")


def _persona(p, afinidad=40):
    pers = next(x for x in p.dato_adulto("personas") if x["id"] == "andres")
    r = p.relacion(pers["id"])
    r["afinidad"] = afinidad
    return pers, r


# ====================================================================== quedar y vivirlo
def test_quedar_para_el_futbol_y_vivir_el_partido_juntos(robot):
    p = _partida(robot)
    k, a, b = _casa(p, despues=p.dia + 1)
    pers, r = _persona(p)
    p.dia, p.reloj = p.est_dia(k) - 1, 10 * 60.0
    encuentros.menu_quedar(p, pers)
    precio = p.est_liga()["precio"] * 2
    assert "Ir al fútbol: {n} euros".format(n=precio) in _textos(robot)
    _elegir(robot, "Ir al fútbol")
    textos = _textos(robot)
    from juego.iglesias import hora_dicha
    hora = hora_dicha(p.est_minuto())
    assert textos[0].startswith("Mañana a las " + hora + ", Atlético Bravo contra ") and textos[0].endswith(" en la puerta"), textos
    _elegir(robot, "Mañana a las")
    q = encuentros.quedadas(p)[-1]
    assert q["act"] == "futbol" and q["lugar"] == "estadio" and q["min"] == p.est_dia(k) * 1440 + 18 * 60 - E.AJ.entero("cita_antes")
    while robot.app.pila[-1] is not p:
        robot.app.cerrar()
    # el día del partido, en la puerta a la hora
    p.j.dinero = 500
    _ir(robot, p, "estadio", hora=17 * 60 + 30, dia=p.est_dia(k))
    p._t_quedadas = 0
    encuentros.actualizar(p, 1.0)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and pers["nombre"] in m.titulo and hora in m.titulo, m
    assert not encuentros.quedadas(p)
    _elegir(robot, "Entrar juntos: dos entradas")
    assert p.j.dinero == 500 - precio
    assert isinstance(robot.app.pila[-1], ciudad_viva.Escena) and abs(p.reloj - p.est_minuto()) < 1
    antes = r["afinidad"]
    fin = _hasta_el_final(robot)
    assert isinstance(fin, Dialogo), fin
    _cerrar_dialogos(robot)
    assert r.get("citas", 0) == 1 and r["hoy"]["cita"] == p.dia
    assert r["afinidad"] >= antes + E.AJ.entero("afinidad_partido") + 5
    assert f"{p.est()['temporada']}:{k}" in p.est()["vistos"] and p.j.stats.get("partidos_vistos") == 1
    registro = " | ".join(robot.app.voz.registro)
    assert any(x.replace("{n}", pers["nombre"]) in registro for x in E.AJ.lista("frases_cita_grada"))
    assert "Ir al fútbol con " + pers["nombre"] in registro and "Con este resultado, el Atlético Bravo va" in registro


def test_si_os_vais_antes_no_cuenta(robot):
    p = _partida(robot)
    k, a, b = _casa(p)
    pers, r = _persona(p)
    _ir(robot, p, "estadio", hora=17 * 60 + 40, dia=p.est_dia(k))
    p.j.dinero = 500
    assert encuentros.iniciar_cita(p, pers, _futbol(p), p.lugares["estadio"])
    _elegir(robot, "Entrar juntos")
    assert isinstance(robot.app.pila[-1], ciudad_viva.Escena)
    robot.frames(2)
    for _ in range(10):
        if not any(isinstance(x, ciudad_viva.Escena) for x in robot.app.pila):
            break
        robot.tecla(pygame.K_ESCAPE)
    assert not any(isinstance(x, ciudad_viva.Escena) for x in robot.app.pila)
    assert r.get("citas", 0) == 0 and p.j.stats.get("partidos_vistos", 0) == 0


def test_ahora_no_no_cobra(robot):
    p = _partida(robot)
    k, a, b = _casa(p)
    pers, r = _persona(p)
    _ir(robot, p, "estadio", hora=17 * 60 + 40, dia=p.est_dia(k))
    p.j.dinero = 500
    assert encuentros.iniciar_cita(p, pers, _futbol(p), p.lugares["estadio"])
    _elegir(robot, "Ahora no")
    assert p.j.dinero == 500 and r.get("citas", 0) == 0 and robot.app.pila[-1] is p


def test_con_quien_va_contigo_el_plan_pasa_al_llegar_al_estadio(robot):
    p = _partida(robot)
    k, a, b = _casa(p)
    pers, r = _persona(p)
    act = _futbol(p)
    l = _ir(robot, p, "estadio", hora=16 * 60, dia=p.est_dia(k))
    assert sistemas.empezar_paseo(p, pers, plan=act)
    while robot.app.pila[-1] is not p:
        robot.app.cerrar()
    p.j.dinero = 500
    menus_juego.lugar(p, l)
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and pers["nombre"] in m.titulo and _textos(robot)[0].startswith("Entrar juntos"), m.titulo
    _elegir(robot, "Ahora no")                               # sin entrar, el plan sigue pendiente
    assert p.acompanante and p.acompanante.get("plan") == "futbol"


# ====================================================================== que lo proponga la otra persona
class _Azar:
    def random(self):
        return 0.0

    def shuffle(self, x):
        pass

    def choice(self, x):
        return list(x)[0]


def test_la_otra_persona_te_invita_al_futbol(robot, monkeypatch):
    p = _partida(robot)
    k, a, b = _casa(p)
    pers, r = _persona(p, afinidad=60)
    monkeypatch.setitem(pers, "gustos", ["futbol"])
    p.dia, p.reloj = p.est_dia(k), 9 * 60.0
    r["ultimo"] = p.dia - 2
    for otro in [x for x in p.j.relaciones if x != pers["id"]]:
        p.j.relaciones.pop(otro)
    assert encuentros.invitacion_diaria(p, _Azar()) == pers["id"]
    plan = r["invitacion"]
    assert plan["act"] == "futbol" and plan["lugar"] == "estadio" and plan["min"] == p.dia * 1440 + 18 * 60 - E.AJ.entero("cita_antes")
    encuentros.atender_invitacion(p, pers)
    m = robot.app.pila[-1]
    rival = p.est_rival(a, b)
    assert "Ir al fútbol, en Estadio Municipal" in m.titulo and rival in m.titulo, m.titulo
    assert any(x.replace("{rival}", rival) in m.titulo for x in E.AJ.lista("frases_cita_propone"))
    _elegir(robot, "Aceptar")
    q = encuentros.quedadas(p)[-1]
    assert q["act"] == "futbol" and q["lugar"] == "estadio"


def test_sin_partido_en_casa_no_te_invita_al_futbol(robot, monkeypatch):
    p = _partida(robot)
    pers, r = _persona(p, afinidad=60)
    monkeypatch.setitem(pers, "gustos", ["futbol", "cena"])
    monkeypatch.setitem(E.AJ.n, "plan_dias", 0)
    k = _fuera_sin_casa_cerca(p)
    p.dia, p.reloj = p.est_dia(k), 9 * 60.0
    r["ultimo"] = p.dia - 2
    for otro in [x for x in p.j.relaciones if x != pers["id"]]:
        p.j.relaciones.pop(otro)
    assert encuentros.invitacion_diaria(p, _Azar()) == pers["id"]
    assert r["invitacion"]["act"] == "cena"


# ====================================================================== sin partido, opción apagada, servidor
def test_sin_partido_en_casa_se_dice_cuando_es_el_proximo(robot, monkeypatch):
    p = _partida(robot)
    pers, r = _persona(p)
    monkeypatch.setitem(E.AJ.n, "plan_dias", 0)
    k = _fuera_sin_casa_cerca(p)
    p.dia, p.reloj = p.est_dia(k), 9 * 60.0
    assert encuentros.huecos_plan(p, pers, _futbol(p)) == []
    encuentros.menu_quedar(p, pers)
    _elegir(robot, "Ir al fútbol")
    assert robot.app.pila[-1].titulo.startswith("Quedar con ")
    assert "El próximo partido en el Municipal es " in robot.dicho()
    # una cita en persona en un día sin partido en casa, tampoco
    _ir(robot, p, "estadio", hora=12 * 60, dia=p.est_dia(k))
    assert encuentros.iniciar_cita(p, pers, _futbol(p), p.lugares["estadio"])
    assert r.get("citas", 0) == 0 and "El próximo partido en el Municipal es " in robot.dicho()
    # acabada la temporada, ya no quedan partidos en casa
    p.dia = p.est_dia(p.est_jornadas() - 1) + 1
    assert "ya no le quedan partidos en casa" in p.est_sin_partido_txt()


def test_con_la_opcion_apagada_el_plan_no_sale(robot):
    p = _partida(robot, vida_estadio=False)
    pers, r = _persona(p)
    assert "futbol" not in [a["id"] for a in encuentros.planes(p)]
    assert "museo" in [a["id"] for a in encuentros.planes(p)]
    encuentros.menu_quedar(p, pers)
    assert not any(t.startswith("Ir al fútbol") for t in _textos(robot))
    robot.app.cerrar()
    r["invitacion"] = {"act": "futbol", "min": int(encuentros.ahora(p)) + 600, "lugar": "estadio"}
    assert encuentros.invitacion_valida(p, r) is None and "invitacion" not in r
    assert not E.es_plan({"lugares": ["museo"]}) and E.es_plan(_futbol(p))


def test_en_un_servidor_la_entrada_es_gratis(robot):
    p = _partida(robot)
    k, a, b = _casa(p)
    pers, r = _persona(p)
    _ir(robot, p, "estadio", hora=17 * 60 + 40, dia=p.est_dia(k))
    p.en_servidor = True
    try:
        assert encuentros.precio_plan(p, _futbol(p)) == 0
        p.j.dinero = 5
        assert encuentros.iniciar_cita(p, pers, _futbol(p), p.lugares["estadio"])
        assert _textos(robot)[0] == "Entrar juntos al partido"
        assert encuentros.invitacion_diaria(p, _Azar()) is None
    finally:
        p.en_servidor = False


def test_partida_antigua_sin_estadio_carga(robot):
    p = _partida(robot)
    p.j.estadio = None                                       # una partida de antes del estadio
    pers, r = _persona(p)
    assert encuentros.huecos_plan(p, pers, _futbol(p)) is not None
    assert p.est()["temporada"] == 1


# ====================================================================== los datos y el editor
def test_los_datos_y_el_editor(robot):
    d = M.cargar_datos(con_mods=False, traducir=False)
    act = next(a for a in d["adultos"]["actividades"] if a["id"] == "futbol")
    assert act["lugares"] == ["estadio"] and act["nombre"] == "Ir al fútbol" and act["cita_escenas"]
    assert "futbol" in next(x for x in d["adultos"]["personas"] if x["id"] == "andres")["gustos"]
    serie = M._leer_json(os.path.join(rutas.DATOS, "estadio_universidad.json"))["vida_estadio"][0]
    for clave in ("cita_antes", "plan_dias", "frases_cita_propone", "frases_cita_puerta", "frases_cita_grada", "frases_cita_sin_partido", "frases_cita_sin_temporada"):
        assert clave in serie and clave in (set(E.AJ._n) | set(E.AJ._l)), clave
    from editor import esquema, modelo
    ks = {cp["k"] for cp in esquema.ESQUEMAS["actividad"]["campos"]}
    assert set(act) <= ks
    campos = {cp["k"] for cp in esquema.ESQUEMAS["ajuste_estadio"]["campos"]}
    assert {"cita_antes", "plan_dias", "frases_cita_puerta", "frases_cita_propone"} <= campos
    cat = modelo.Catalogo(d)
    assert dict(cat.opciones("actividad"))["futbol"] == "Ir al fútbol"
    assert any(x["id"] == "futbol" for x in cat.elementos_base("actividades"))
