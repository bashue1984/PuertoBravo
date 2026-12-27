"""El turno de cocinero en la cocina y el de camarero en la sala, jugados con las teclas como una persona: comandas, tiempos,
clientela, propinas, la opción en cada grado, y guardar y cargar."""
import random

import pygame
import pytest

from juego import cocina_pasos as CP, config, oficios_jugados as OF, opciones_dep, turnos_base as TB
from juego.menus import Menu
from juego.turno_cocina import PlatoTurno
from juego.turno_sala import total
from pruebas.ayudas import al_juego, elegir, partida, texto
from pruebas.ayudas.menus import cambiar_opcion

CLAVES = ("turnos_hosteleria", "turnos_dificultad", "turnos_reloj")


def _lugar(p, tipo):
    return next(l for l in p.mundo.lugares.values() if l.tipo == tipo)


def _cocinero(robot, reloj="con_tiempo", dif="normal", semilla=4):
    p = partida(robot, turnos_reloj=reloj, turnos_dificultad=dif)
    p.sis.oficios.jornada(OF.oficio("cocinero"), random.Random(semilla))
    m = robot.app.pila[-1]
    assert isinstance(m, TB.MenuTurno)
    return p, m.turno


def _camarero(robot, reloj="con_tiempo", dif="normal", semilla=4):
    p = partida(robot, turnos_reloj=reloj, turnos_dificultad=dif)
    p.sis.turnos.sala(_lugar(p, "bar"), random.Random(semilla))
    return p, robot.app.pila[-1].turno


def _llega(t):
    """Deja pasar un instante, hasta que haya alguien."""
    t.pasa(0.01)
    return t.mesas[0]


def _plato(robot, sal=None, fuego=None):
    """Los pasos de un plato, con las teclas."""
    s = robot.app.pila[-1]
    assert isinstance(s, PlatoTurno)
    for _ in range(CP.AJ.entero("cortes")):
        robot.tecla(pygame.K_RETURN)
    if s.paso() == "fuego":
        for _ in range((fuego or s.pide_fuego) - 1):
            robot.tecla(pygame.K_RIGHT)
        robot.tecla(pygame.K_RETURN)
    for _ in range(s.pide_sal if sal is None else sal):
        robot.tecla(pygame.K_SPACE)
    robot.tecla(pygame.K_RETURN)
    if s.paso() == "punto":
        s.actualizar(s.listo_en - s.t + 0.01)
        robot.tecla(pygame.K_RETURN)
    assert s.hecho


def _cocina_mesa(robot, t, g):
    while g in t.mesas:
        n = len(g["platos"])
        elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
        if n > 1:
            robot.tecla(pygame.K_RETURN)
        _plato(robot)
        while not isinstance(robot.app.pila[-1], TB.MenuTurno):
            robot.tecla(pygame.K_ESCAPE)


def _apunta(robot, t, g, pedido=None):
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    m = robot.app.pila[-1]
    for ident, n in (pedido or t._pedido(g)).items():
        m.i = next(k for k, x in enumerate(t.carta) if x["id"] == ident)
        for _ in range(n):
            robot.tecla(pygame.K_RIGHT)


def _sirve(robot, t, g):
    while g["paso"] == "lista":
        x = g["pase"][0]
        elegir(robot, next(TB_mayus(q["quien"]) for q in g["gente"] if any(y["id"] == x["id"] for y in q["falta"])))


def TB_mayus(t):
    return t[:1].upper() + t[1:]


def _atiende(robot, t, g):
    _apunta(robot, t, g)
    elegir(robot, "Llevar la comanda")
    t._avanza(g, 999)
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    _sirve(robot, t, g)
    t._avanza(g, 999)
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    elegir(robot, "Cobrar " + TB_euros(total(g)))


def TB_euros(n):
    from juego.formato import euros
    return euros(n)


# ---------------------------------------------------------------------- las opciones
def test_las_opciones_y_su_ayuda(robot):
    assert [config.POR_DEFECTO[k] for k in CLAVES] == ["pasos", "normal", "con_tiempo"]
    assert (config.OPCIONES[CLAVES[0]], config.OPCIONES[CLAVES[1]], config.OPCIONES[CLAVES[2]]) == (list(TB.MODOS), list(TB.DIFICULTADES), list(TB.RELOJES))
    assert set(CLAVES) <= set(opciones_dep.FOTO)
    partida(robot)
    for k in CLAVES:
        c = cambiar_opcion(robot, k)
        assert c.antes != c.despues and len(c.ayuda) > 80


def test_con_casos_todo_sigue_como_antes(robot):
    p = partida(robot, turnos_hosteleria="casos")
    bar = _lugar(p, "bar")
    assert not p.sis.turnos.opciones_lugar(bar) and not p.sis.turnos.opciones_empleo()
    o = OF.oficio("cocinero")
    p.sis.oficios.jornada(o, random.Random(1))
    m = robot.app.pila[-1]
    assert type(m) is Menu and m.titulo in [c["texto"] for c in o["casos"]]


# ---------------------------------------------------------------------- el cocinero
def test_un_turno_de_cocinero_perfecto(robot):
    p, t = _cocinero(robot)
    dinero = p.j.dinero + p.j.banco
    assert t.n == TB.AJ.entero("mesas_normal")
    while t.quedan():
        _cocina_mesa(robot, t, _llega(t))
    assert t.cuenta() == {"bien": t.n, "regular": 0, "mal": 0} and "No queda nadie por atender" in robot.dicho()
    elegir(robot, "Terminar el turno", refrescar=True)
    assert robot.app.pila[-1] is p and "Acaba tu jornada de cocinero" in robot.dicho()
    assert p.j.dinero + p.j.banco - dinero == OF.oficio("cocinero")["paga"] * t.n
    p.sis.oficios.jornada(OF.oficio("cocinero"))
    assert robot.app.pila[-1] is p and "Hoy ya has trabajado" in robot.dicho()


def test_en_el_restaurante_sale_y_se_empieza_con_intro(robot):
    p = partida(robot)
    l = p.mundo.lugares[OF.oficio("cocinero")["lugares"][0]] if OF.oficio("cocinero")["lugares"][0] in p.mundo.lugares else p.mundo.lugares["pb_restaurante"]
    robot.app.abrir(Menu(robot.app, "El sitio", lambda: p.sis.oficios.opciones_lugar(l)))
    m = elegir(robot, "Trabajar de cociner")
    assert "cocinas cada plato" in m.opciones[m.i].ayuda and isinstance(robot.app.pila[-1], TB.MenuTurno)


def test_la_sal_y_el_fuego_cuentan(robot):
    p, t = _cocinero(robot)
    g = _llega(t)
    g["platos"][:] = [x for x in TB.carta(False) if x["fuego"] == "freir"][:1]
    g["sin_sal"] = True
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    _plato(robot, sal=2, fuego=1)
    assert t.notas == [100 - 2 * (100 - TB.AJ.entero("nota_plato_normal"))] and "sin sal" in robot.dicho() and "Salado" in robot.dicho()


def test_un_plato_quemado_se_repite(robot):
    p, t = _cocinero(robot)
    g = _llega(t)
    g["platos"][:] = [x for x in TB.carta(False) if x["fuego"] == "freir"][:1]
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    s = robot.app.pila[-1]
    s.k = s.pasos.index("punto") - 1
    s._siguiente()
    g["falta"] = 1e6
    s.actualizar(s.listo_en + 0.01)
    s.actualizar(99 * t.factor)
    assert s.quemado and g in t.mesas and len(g["platos"]) == 1 and g["errores"] == 1 and "hay que repetirlo" in robot.dicho()


def test_dejar_un_plato_a_medias_no_pierde_la_mesa(robot):
    p, t = _cocinero(robot, reloj="sin_prisa")
    g = _llega(t)
    n = len(g["platos"])
    t.atender(g) if n == 1 else (t.atender(g), robot.tecla(pygame.K_RETURN))
    robot.tecla(pygame.K_ESCAPE)
    assert g in t.mesas and len(g["platos"]) == n and "lo sigue esperando" in robot.dicho()


def test_se_impacientan_y_se_van_y_la_cocina_se_cierra(robot):
    p, t = _cocinero(robot)
    g = _llega(t)
    t.por_venir = 0
    t.app.abrir(PlatoTurno(t, g, g["platos"][0]))
    s = robot.app.pila[-1]
    s.actualizar(g["total"] * 0.6)
    assert g["avisos"] == 1 and ("impacienta" in robot.dicho() or "miran el reloj" in robot.dicho())
    robot.app.pila[-1].actualizar(g["total"])
    assert not t.mesas and robot.app.pila[-1] is t.menu and t.notas == [0] and "se cansa de esperar" in robot.dicho()


@pytest.mark.parametrize("reloj,espera", [("con_tiempo", 1.0), ("mucho", 2.0), ("sin_prisa", None)])
def test_cada_reloj(robot, reloj, espera):
    p, t = _cocinero(robot, reloj=reloj)
    g = _llega(t)
    if espera is None:
        t.pasa(100000)
        assert t.mesas == [g] and not g["avisos"] and "Aguanta" not in texto(t._opcion(g))      # ni se van ni llega otra encima
        assert not PlatoTurno(t, g, g["platos"][0]).con_tiempo
        return
    serie = t._paciencia(g) * g["cliente"]["paciencia_pct"] / 100.0
    assert g["total"] == pytest.approx(serie * espera) and "Aguanta" in texto(t._opcion(g))
    assert PlatoTurno(t, g, g["platos"][0]).factor() == pytest.approx(espera)


def test_el_tiempo_de_mas_de_accesibilidad_se_suma(robot):
    p = partida(robot, turnos_reloj="mucho", tiempo_extra=200)
    assert TB.Turno(p, None).factor == pytest.approx(4.0)


@pytest.mark.parametrize("dif", TB.DIFICULTADES)
def test_cada_dificultad(robot, dif):
    p, t = _cocinero(robot, dif=dif)
    assert t.n == TB.AJ.entero("mesas_" + dif)
    g = _llega(t)
    g["sin_sal"] = True
    assert ("sin sal" in texto(t._opcion(g))) == (dif != "dificil")      # en difícil hay que acordarse
    al_juego(robot)
    p.j.jornada_dia = -1
    p.sis.turnos.sala(_lugar(p, "bar"), random.Random(2))
    s = robot.app.pila[-1].turno
    g = _llega(s)
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    assert ("piden" in texto(robot.app.pila[-1].opciones[0])) == (dif == "facil")


# ---------------------------------------------------------------------- el camarero
def test_un_turno_de_camarero_perfecto(robot):
    p, t = _camarero(robot, semilla=7)
    dinero, dia = p.j.dinero + p.j.banco, p.j.stats.get("jornadas_jugadas", 0)
    while t.quedan():
        _atiende(robot, t, _llega(t))
    assert t.cuenta()["bien"] == t.n and t.propinas > 0 and not t.falta and "de propina" in robot.dicho()
    elegir(robot, "Terminar el turno", refrescar=True)
    assert robot.app.pila[-1] is p and p.j.dinero + p.j.banco - dinero == p.sis.turnos.paga_sala() + t.propinas
    assert p.j.stats["jornadas_jugadas"] == dia + 1 and "Tu nota de hoy: 100" in robot.dicho()
    assert p.sis.turnos.sala(_lugar(p, "bar")) is None and "Hoy ya has trabajado una jornada" in robot.dicho()


def test_apuntar_mal_se_nota_y_leer_la_nota_avisa(robot):
    p, t = _camarero(robot)
    g = _llega(t)
    ident = next(x["id"] for x in t.carta if x["id"] not in t._pedido(g))
    _apunta(robot, t, g, {ident: 1})
    elegir(robot, "Leerles la nota")
    assert "No, no es eso" in robot.dicho()
    elegir(robot, "Llevar la comanda")
    t._avanza(g, 999)
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    assert g["errores"] == 1 and g["paso"] == "cocina" and "lo rehacen" in robot.dicho()
    t._avanza(g, 999)
    assert g["paso"] == "lista" and sorted(x["id"] for x in g["pase"]) == sorted(y["id"] for q in g["gente"] for y in q["pide"])


def test_la_libreta_en_blanco_no_se_lleva(robot):
    p, t = _camarero(robot)
    g = _llega(t)
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    elegir(robot, "Llevar la comanda")
    assert g["paso"] == "pedir" and "en blanco" in robot.dicho()


def test_dar_el_plato_a_quien_no_es_y_preguntar(robot):
    p, t = _camarero(robot)
    g = _llega(t)
    a, b = [x for x in t.carta if x.get("fuego")][:2]
    g["gente"][:] = [{"quien": "la mujer de rojo", "pide": [a], "falta": [a]}, {"quien": "el hombre de azul", "pide": [b], "falta": [b]}]
    g["paso"], g["pase"] = "lista", [a, b]
    falta = g["falta"]
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    elegir(robot, "Preguntar para quién")
    assert "Levanta la mano la mujer de rojo" in robot.dicho() and g["falta"] < falta
    elegir(robot, "El hombre de azul")
    assert g["errores"] == 1 and "Eso no es mío" in robot.dicho() and len(g["pase"]) == 2
    elegir(robot, "La mujer de rojo")
    elegir(robot, "El hombre de azul")
    assert g["paso"] == "comiendo" and t.nota_de(g) == 100 - TB.AJ.entero("nota_error")


def test_cobrar_de_mas_y_de_menos(robot):
    p, t = _camarero(robot)
    g = _llega(t)
    g["paso"] = "cuenta"
    elegir(robot, f"Mesa {g['mesa']},", refrescar=True)
    m, bien = robot.app.pila[-1], total(g)
    cifras = [int(texto(o).split()[1]) for o in m.opciones if texto(o).startswith("Cobrar")]
    assert bien in cifras and len(cifras) == 4
    mas = [n for n in cifras if n > bien]
    if mas:
        elegir(robot, "Cobrar " + TB_euros(mas[0]))
        assert g in t.mesas and g["errores"] == 1 and "mal sumado" in robot.dicho()
    menos = [n for n in cifras if n < bien]
    assert menos or mas
    elegir(robot, "Cobrar " + TB_euros(menos[0] if menos else bien))
    assert g not in t.mesas and t.falta == (bien - menos[0] if menos else 0)


def test_terminar_antes_se_pregunta_y_se_cobra_lo_hecho(robot):
    p, t = _camarero(robot)
    dinero = p.j.dinero + p.j.banco
    _atiende(robot, t, _llega(t))
    robot.tecla(pygame.K_ESCAPE)
    assert "a medias" in robot.app.pila[-1].titulo
    elegir(robot, "No, seguir")
    assert robot.app.pila[-1] is t.menu
    robot.tecla(pygame.K_ESCAPE)
    elegir(robot, "Sí, terminar")
    assert robot.app.pila[-1] is p
    assert p.j.dinero + p.j.banco - dinero == int(p.sis.turnos.paga_sala() / t.n) + t.propinas


def test_donde_se_trabaja(robot):
    p = partida(robot)
    tu = p.sis.turnos
    bar = _lugar(p, "bar")
    assert "Trabajar aquí de camarer" in texto(tu.opciones_lugar(bar)[0]) and not tu.opciones_lugar(_lugar(p, "banco"))
    assert any("Trabajar aquí de camarer" in texto(o) for o in OF.extras(p, bar))
    empleo = tu.opciones_empleo()[0]
    empleo.accion()
    assert robot.app.pila[-1] is p
    p.j.estrellas = 2
    assert tu.sala(bar) is None and "policía buscándote" in robot.dicho()


def test_cuenta_para_el_contrato_y_se_guarda(robot):
    p, t = _camarero(robot)
    vistos = []
    p.hon_turno = vistos.append
    _atiende(robot, t, _llega(t))
    t.fin()
    assert vistos == ["jornada:camarero"]
    from juego.entidades import Jugador
    j = Jugador()
    j.de_dict(p.j.a_dict())
    assert j.jornada_dia == p.dia and j.stats["jornadas_jugadas"] == p.j.stats["jornadas_jugadas"]


def test_los_datos(robot):
    partida(robot)
    assert len(TB.carta(False)) >= 8 and len(TB.carta(True)) >= 4 and len(TB.clientes()) >= 6
    assert {x["fuego"] for x in TB.carta(False)} == {"hervir", "freir", "no"} and all(c["contento"] and c["enfado"] for c in TB.clientes())
    TB.configurar({})                                            # unos datos antiguos, sin las secciones
    assert TB.carta(False) and TB.carta(True) and TB.clientes()
