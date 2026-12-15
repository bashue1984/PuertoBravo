"""Una quedada con alguien con quien ya estás no acaba en plantón (aviso en GitHub, issue 157).

Quedas con una persona, te la encuentras antes de la hora y pasáis la noche juntos: se viene contigo y vais al sitio. La
quedada vieja seguía pendiente y, al pasar su hora, contaba como que no habías ido: se cansaba de esperar, perdía
afinidad y podía acabar rompiendo. Ahora, cuando empieza un plan con esa persona (se viene contigo, una cita, la noche),
su quedada de las próximas horas queda cumplida, sin castigo y con una frase que lo dice. Las quedadas con otras personas
no se tocan, y si llega la hora de una quedada mientras esa persona va contigo, también cuenta como cumplida.
"""
import contextlib

from ayudas import al_juego, elegir, partida

from juego import encuentros as EN, intimidad, menus_adultos, noches
from juego.menus import Dialogo


@contextlib.contextmanager
def _adultos(robot):
    """Una partida tranquila con el contenido para adultos y la noche contada (no paso a paso); deja las opciones como venían."""
    p = partida(robot, dinero=100000)
    claves = ("adultos", "noche_por_pasos", "escenas_directas", "vida_en_persona", "horarios")
    antes = {k: p.cfg[k] for k in claves}
    for k, v in dict(adultos=True, noche_por_pasos=False, escenas_directas=False, vida_en_persona=True, horarios="apagado").items():
        p.cfg[k] = v
    robot.app.aplicar_adultos()
    numeros, horas = dict(noches.AJ.n), EN.AJ.entero("ya_juntos_horas")
    noches.AJ.n["propone_pct"] = 0                                  # que no proponga ella una fantasía: la noche de siempre
    try:
        yield p
    finally:
        noches.AJ.n.update(numeros)
        al_juego(robot)
        for k, v in antes.items():
            p.cfg[k] = v
        robot.app.aplicar_adultos()
        assert EN.AJ.entero("ya_juntos_horas") == horas


def _en_su_sitio(robot, p, pid, afinidad=70):
    """Estás donde suele estar esa persona, con esa afinidad. Devuelve (su ficha de datos, vuestra relación)."""
    pers = p.persona_social(pid)
    l = p.lug(pers["lugar"])
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    robot.frames(5)
    r = p.relacion(pid)
    r["afinidad"] = afinidad
    return pers, r


def _quedar(p, pid, minutos, act="cena"):
    """Una quedada con esa persona dentro de tantos minutos, en un sitio que sirve para el plan y que no es el suyo."""
    pers = p.persona_social(pid)
    plan = next(a for a in p.dato_adulto("actividades") if a["id"] == act)
    sitio = EN.sitio_para(p, plan, p.lug(pers["lugar"]))
    EN.quedar(p, pid, pers["nombre"], sitio, EN.ahora(p) + minutos, act)
    return next(q for q in EN.quedadas(p) if q["con"] == pid)


def _ficha(robot, p, nombre):
    menus_adultos.vida_social(p)
    elegir(robot, nombre)


def _pasa_la_hora(robot, p, q):
    """El reloj llega a la hora de la quedada, pasa el rato que espera y se comprueba como en la partida."""
    fin = q["min"] + EN.AJ.entero("espera_minutos") + 5
    if EN.ahora(p) < fin:
        p.reloj += fin - EN.ahora(p)
    EN.actualizar(p, 2.0)
    robot.frames(3)
    EN.actualizar(p, 2.0)


def _sin_planton(r):
    return not r.get("plantones") and r.get("planton") is None


def test_quedais_os_veis_antes_y_pasais_la_noche_juntos_no_hay_planton(robot):
    with _adultos(robot) as p:
        pers, r = _en_su_sitio(robot, p, "lucia")
        q = _quedar(p, "lucia", 180)                                 # cena dentro de tres horas
        robot.app.voz.registro.clear()
        _ficha(robot, p, "Lucía")
        elegir(robot, "Pasar la noche juntos")
        if not robot.app.pila[-1].titulo.startswith("La noche con"):  # no estabais en la puerta: se viene contigo y vais juntos
            assert p.acompanante and p.acompanante["pid"] == "lucia", robot.dicho()
            sitio = noches.sitio_noche_detalle(p, "lucia")["lugar"]
            p.j.x, p.j.y = sitio.x, sitio.y
            p.acompanante["x"], p.acompanante["y"] = sitio.x, sitio.y
            elegir(robot, "Pasar la noche juntos")
        assert robot.app.pila[-1].titulo.startswith("La noche con Lucía"), robot.dicho()
        elegir(robot, intimidad.ENCUENTROS[next(iter(intimidad.ENCUENTROS))][0])
        robot.saltar_dialogos()
        al_juego(robot)
        assert q not in EN.quedadas(p) and not any(x["con"] == "lucia" for x in EN.quedadas(p))
        assert "quedada" in robot.dicho() and "Lucía" in robot.dicho()   # lo dice: la quedada ya está hecha
        afinidad = r["afinidad"]
        robot.app.voz.registro.clear()
        _pasa_la_hora(robot, p, q)
        assert _sin_planton(r) and r["afinidad"] == afinidad, robot.dicho()
        assert "esperando" not in robot.dicho() and "cansado de esperarte" not in robot.dicho()
        assert r.get("estado") != "ex" and r.get("afinidad", 0) > 0


def test_la_quedada_con_otra_persona_sigue_en_pie_y_su_planton_tambien(robot):
    with _adultos(robot) as p:
        pers, r = _en_su_sitio(robot, p, "lucia")
        r_otra = p.relacion("andres")
        r_otra["afinidad"] = 40
        q = _quedar(p, "lucia", 120)
        otra = _quedar(p, "andres", 150, act="copas")
        copia = dict(otra)
        _ficha(robot, p, "Lucía")
        elegir(robot, "Proponerle salir contigo a dar una vuelta")
        assert p.acompanante and p.acompanante["pid"] == "lucia", robot.dicho()
        assert q not in EN.quedadas(p) and "quedada" in robot.dicho()
        assert otra in EN.quedadas(p) and otra == copia                # la de Andrés, intacta: ni cerrada ni movida
        _pasa_la_hora(robot, p, otra)                                  # y si no vas a la de Andrés, es un plantón de los de siempre
        assert _sin_planton(r)
        assert r_otra.get("plantones") == 1 and r_otra["afinidad"] == 40 - EN.AJ.entero("planton_afinidad")


def test_una_quedada_lejana_no_se_cierra_por_un_paseo_de_hoy(robot):
    with _adultos(robot) as p:
        pers, r = _en_su_sitio(robot, p, "lucia")
        horas = EN.AJ.entero("ya_juntos_horas")
        q = _quedar(p, "lucia", (horas + 6) * 60)                      # más allá de las horas que se dan por hechas
        _ficha(robot, p, "Lucía")
        elegir(robot, "Proponerle salir contigo a dar una vuelta")
        assert p.acompanante and q in EN.quedadas(p) and q["estado"] == "pendiente"


def test_si_llega_la_hora_y_esa_persona_va_contigo_cuenta_como_cumplida(robot):
    with _adultos(robot) as p:
        pers, r = _en_su_sitio(robot, p, "lucia")
        _ficha(robot, p, "Lucía")
        elegir(robot, "Proponerle salir contigo a dar una vuelta")
        al_juego(robot)
        assert p.acompanante and p.acompanante["pid"] == "lucia"
        q = _quedar(p, "lucia", 60)                                    # quedáis por el móvil mientras va contigo
        p.acompanante["hasta"] = EN.ahora(p) + 600                     # y sigue contigo cuando llega la hora
        afinidad = r["afinidad"]
        robot.app.voz.registro.clear()
        p.reloj += 60 - EN.AJ.entero("espera_minutos") + 1             # empieza la hora de la quedada, lejos del sitio
        EN.actualizar(p, 2.0)
        assert q not in EN.quedadas(p) and "quedada" in robot.dicho()
        _pasa_la_hora(robot, p, q)
        assert _sin_planton(r) and r["afinidad"] == afinidad, robot.dicho()


def test_una_cita_en_su_sitio_sin_la_vida_en_persona_tambien_la_cumple(robot):
    with _adultos(robot) as p:
        p.cfg["vida_en_persona"] = False                               # la cita pasa al momento (encuentros.vivir_cita)
        interactivas = p.cfg["citas_interactivas"]
        p.cfg["citas_interactivas"] = False
        try:
            pers, r = _en_su_sitio(robot, p, "lucia")
            q = _quedar(p, "lucia", 240)
            _ficha(robot, p, "Lucía")
            elegir(robot, "Proponer una cita")
            elegir(robot, "Dar un paseo")
            cita = robot.app.pila[-1]
            assert isinstance(cita, Dialogo), robot.dicho()
            assert q not in EN.quedadas(p) and any("quedada" in texto for _quien, texto in cita.lineas)   # la escena lo cuenta
            robot.saltar_dialogos()
            afinidad = r["afinidad"]
            _pasa_la_hora(robot, p, q)
            assert _sin_planton(r) and r["afinidad"] == afinidad
        finally:
            p.cfg["citas_interactivas"] = interactivas
