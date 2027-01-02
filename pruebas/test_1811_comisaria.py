"""La comisaría por dentro (calabozo.py y turno_comisaria.py, foro 1657): sacar a los detenidos del coche y que puedan correr,
el apoyo, el camino hasta la celda, y los turnos en el mostrador con lo que cuentan."""
import random

import pygame
import pytest

from juego import agente as AG, calabozo as C, config, mundo as M, turno_comisaria as T
from juego.entidades import Jugador
from juego.menus import Menu, Opcion

from pruebas.test_171_tanda5 import _elegir, _solo_avisos, _texto, _todo
from pruebas.test_183_policia import _hasta
from pruebas.test_190_policia_refuerzos_traslado import _esposar, _robo, _turno

INTRO = pygame.K_RETURN


@pytest.fixture
def datos_de_serie():
    yield
    M.cargar_datos()


def _frase(robot, aj, clave):
    return any(f.split("{")[0].strip() in _todo(robot) or f.split("}")[-1].strip() in _todo(robot) for f in aj.lista(clave))


def _en_la_puerta(robot, n=1, **opciones):
    """De servicio, con n detenidos atrás y la patrulla parada junto a la comisaría, al volante."""
    p = _turno(robot, policia_traslado="tu", **dict({"policia_calabozo": "entero"}, **opciones))
    p.cfg["policia_companero"] = "no"
    a = _robo(robot, p, n=n, plan="quieto")
    for _ in range(n):
        _esposar(robot, p, a)
    robot.frames(2)
    c, v, l = p.trabajo["custodia"], p.trabajo["patrulla"], p.lugares["comisaria"]
    assert len(c) == n
    for e in c:
        e["bordo"] = True
        p.personas.remove(e["p"])
        e["ficha"] = {"c": C.CARACTERES[0], "a": {"id": "x", "pct": 0, "nombre": "no tiene antecedentes"}, "antes": False, "objeto": ""}
    v.x, v.y, v.vel = l.x + 5, l.y, 0.0
    p._subir(v, False, callar=True)
    robot.frames(3)
    return p, c, v, l


def _baja(p, v):
    p.j.veh = None
    p.j.x, p.j.y = p.mundo.punto_libre(v.x + 1, v.y + 1)


def _corre(p, e):
    """Ya en la calle y corriendo, a tu lado."""
    e.update(huye=True, t_huye=0.0, bordo=False)
    e["p"].x, e["p"].y = p.pos()
    p.personas.append(e["p"])


def _opcion(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if _texto(o).startswith(empieza))
    robot.tecla(INTRO)


def _hasta_menu(robot, trozo, n=900):
    """Deja correr la escena hasta que el menú de encima lleva ese trozo."""
    for _ in range(n):
        m = robot.app.pila[-1]
        if isinstance(m, Menu) and any(_texto(o).startswith(trozo) for o in m.opciones):
            return m
        robot.frames(1)
    raise AssertionError(f"no ha salido «{trozo}»")


# ---------------------------------------------------------------------- sacarles del coche
def test_al_parar_no_se_entregan_solos_y_se_les_saca_con_intro(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot, policia_fugas="no")
    assert len(c) == 1 and not p.j.policia.get("traslados")
    assert "no tiene antecedentes" in _todo(robot) and "Bájate y pulsa Intro" in _todo(robot)
    resta = c[0]["resta"]
    robot.frames(60)
    assert c[0]["resta"] == resta                                # ya has llegado: el plazo no corre
    assert "Bájate" in p.trabajo["texto"]                        # y la O lo dice
    _baja(p, v)
    robot.tecla(INTRO)
    _opcion(robot, "Sacar a")
    assert not c[0]["bordo"] and c[0]["p"] in p.personas and not c[0].get("huye")


def test_puede_correr_y_se_le_agarra_con_intro(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot)
    c[0]["ficha"]["a"] = {"id": "x", "pct": 500, "nombre": "ya se escapó"}
    C.AJ.n["fuga_tope"] = 100
    _baja(p, v)
    p.sis.calabozo.bajar(c[0])
    s = c[0]["p"]
    assert c[0]["huye"]
    d = s.dist(*p.pos())
    robot.frames(40)
    assert s.dist(*p.pos()) > d + 1                              # corre de verdad
    assert "se te escapa esposado" in p.trabajo["texto"]
    p.j.x, p.j.y = s.x, s.y
    robot.tecla(INTRO)
    assert not c[0]["huye"] and _frase(robot, C.AJ, "frases_agarras") and len(c) == 1


def test_el_alto_con_la_h_le_puede_parar(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot)
    _baja(p, v)
    _corre(p, c[0])
    C.AJ.n["alto_pct"] = 100
    robot.tecla(pygame.K_h)
    assert not c[0]["huye"]


def test_si_se_va_cuenta_como_fuga_y_sin_apoyo_puede_haber_apercibimiento(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot)
    C.AJ.n.update(fuga_apercibe_pct=100, fuga_segundos=1)
    c[0]["ficha"]["a"] = {"id": "x", "pct": 60, "nombre": "ya se escapó"}
    _baja(p, v)
    _corre(p, c[0])
    dinero = p.j.dinero
    assert _hasta(robot, lambda: not p.trabajo["custodia"], 10)
    assert p.j.policia["fugas"] == 1 and p.j.policia["apercibimientos"] == 1 and p.j.dinero == dinero


def test_el_riesgo_sube_con_el_caracter_y_los_antecedentes_y_baja_con_apoyo(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot)
    k, e = p.sis.calabozo, c[0]
    poco = k.prob_fuga(e)
    e["ficha"] = {"c": next(x for x in C.CARACTERES if x["id"] == "violento"), "a": next(x for x in C.ANTECEDENTES if x["id"] == "fugas"), "antes": True, "objeto": ""}
    mucho = k.prob_fuga(e)
    assert mucho > poco + 30
    p.cfg["policia_fugas"] = "pocas"
    assert k.prob_fuga(e) < mucho
    p.cfg["policia_fugas"] = "no"
    assert k.prob_fuga(e) == 0
    p.cfg["policia_fugas"] = "normal"
    assert any("pedir apoyo" in _texto(o) for o in k.opciones_emisora(Opcion, lambda f: f))
    assert k.pedir_apoyo() and not k.apoyo_listo() and k.factor() < 1
    p.trabajo["apoyo_traslado"] = p.t
    assert k.prob_fuga(e) < mucho / 2
    assert k.opciones_emisora(Opcion, lambda f: f) == [] and not k.pedir_apoyo()


def test_con_apoyo_otro_le_corta_el_paso(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot)
    C.AJ.n["apoyo_caza"] = 1
    _baja(p, v)
    p.trabajo["apoyo_traslado"] = p.t
    _corre(p, c[0])
    assert _hasta(robot, lambda: not c[0]["huye"], 5) and len(p.trabajo["custodia"]) == 1


# ---------------------------------------------------------------------- hasta la celda
def _dentro(robot, **opciones):
    p, c, v, l = _en_la_puerta(robot, policia_fugas=opciones.pop("policia_fugas", "no"), **opciones)
    C.AJ.n["pasillo_pct"] = 0
    _baja(p, v)
    p.sis.calabozo.bajar(c[0])
    p.j.x, p.j.y = l.x, l.y
    c[0]["p"].x, c[0]["p"].y = l.x + 1, l.y
    robot.tecla(INTRO)
    return p, c, l


def test_hasta_la_celda_bien_hecho_paga_algo_mas(robot, datos_de_serie):
    p, c, l = _dentro(robot)
    assert isinstance(robot.app.pila[-1], C.HastaLaCelda)
    dinero = p.j.dinero
    _hasta_menu(robot, "Registrarle")
    _opcion(robot, "Registrarle")
    _hasta_menu(robot, "Abrir la reja")
    for cosa in ("Abrir la reja", "Hacerle entrar", "Quitarle las esposas", "Cerrar con llave", "Volver al mostrador"):
        _opcion(robot, cosa)
    assert _hasta(robot, lambda: robot.app.pila[-1] is p, 20)
    assert not p.trabajo.get("custodia") and p.j.policia["traslados"] == 1 and p.j.policia.get("apercibimientos", 0) == 0
    assert p.j.dinero - dinero == AG.AJ.entero("traslado_extra") + C.AJ.entero("celda_extra")


def test_dejarse_la_celda_abierta_puede_acabar_en_fuga(robot, datos_de_serie):
    p, c, l = _dentro(robot)
    p.cfg["policia_fugas"] = "muchas"
    C.AJ.n["mal_cerrada_pct"] = 1000
    _hasta_menu(robot, "Registrarle")
    _opcion(robot, "Seguir hacia")
    _hasta_menu(robot, "Abrir la reja")
    _opcion(robot, "Hacerle entrar")
    assert "cerrada" in _todo(robot)[-200:]                      # con la reja cerrada no se puede
    for cosa in ("Abrir la reja", "Hacerle entrar", "Quitarle las esposas", "Volver al mostrador"):
        _opcion(robot, cosa)
    assert _hasta(robot, lambda: robot.app.pila[-1] is p, 20)
    assert p.j.policia["fugas"] == 1 and p.j.policia["apercibimientos"] == 1


def test_salir_antes_le_entrega_otro_por_menos(robot, datos_de_serie):
    p, c, l = _dentro(robot)
    dinero = p.j.dinero
    robot.tecla(pygame.K_ESCAPE)
    robot.frames(2)
    assert not p.trabajo.get("custodia") and p.j.dinero - dinero == int(AG.AJ("traslado_extra") * C.AJ("otros_pct") / 100)


def test_en_corto_se_acaba_en_la_puerta_y_con_no_al_parar(robot, datos_de_serie):
    p, c, l = _dentro(robot, policia_calabozo="corto")
    assert robot.app.pila[-1] is p and not p.trabajo.get("custodia") and p.j.policia["traslados"] == 1


def test_desde_el_menu_de_la_comisaria_les_bajan_otros(robot, datos_de_serie):
    p, c, v, l = _en_la_puerta(robot, n=2)
    ops = p.sis.policia_servicio.opciones_comisaria(l, Menu, Opcion)
    o = next(x for x in ops if _texto(x).startswith("Que otros agentes bajen"))
    dinero = p.j.dinero
    o.accion()
    assert not p.trabajo["custodia"] and p.j.dinero - dinero == int(AG.AJ("traslado_extra") * 2 * C.AJ("otros_pct") / 100)


# ---------------------------------------------------------------------- los turnos en el mostrador
def _agente_libre(robot, **opciones):
    p = _turno(robot, **opciones)
    p.terminar_turno()
    robot.frames(2)
    return p


def _jugar(robot, p, nota):
    """Un turno entero, eligiendo siempre la respuesta con esa nota."""
    montar, hechos = p.sis.turno_comisaria.montar, []
    p.sis.turno_comisaria.montar = lambda c: hechos.append(montar(c)) or hechos[-1]
    try:
        assert p.sis.turno_comisaria.empezar()
    finally:
        del p.sis.turno_comisaria.montar
    for c in hechos:
        _opcion(robot, "Decides: " + next(o["t"] for o in c["opciones"] if o["nota"] == nota))
    return hechos


def test_un_turno_bueno_paga_suma_para_ascender_y_no_se_repite_en_el_dia(robot, datos_de_serie):
    p = _agente_libre(robot)
    j = p.j
    j.policia["apercibimientos"] = 0
    dinero, servicios, hora = j.dinero, int(j.stats.get("serv_policia", 0)), p.reloj
    l = p.lugares["comisaria"]
    ops = p.sis.turno_comisaria.opciones_comisaria(l)
    assert _texto(ops[0]).startswith("Hacer un turno dentro de la comisaría: 5 casos")
    hechos = _jugar(robot, p, "bien")
    assert len(hechos) == 5 and len({c["id"] for c in hechos}) == 5
    assert j.dinero > dinero and j.stats["serv_policia"] > servicios and p.reloj != hora
    assert j.turno_comisaria.turnos == 1 and not p.sis.turno_comisaria.empezar()
    assert _texto(ops[0]).endswith(T.AJ.lista("frases_hoy")[0])


def test_un_turno_malo_acaba_en_queja_y_apercibimiento(robot, datos_de_serie):
    p = _agente_libre(robot)
    T.AJ.n["queja_pct"] = 100
    antes = int(p.j.stats.get("serv_policia", 0))
    _jugar(robot, p, "mal")
    assert p.j.policia["apercibimientos"] == 1 and p.j.stats.get("serv_policia", 0) == antes
    assert p.j.turno_comisaria.meritos < 0


def test_con_solo_se_cobra_no_cuenta_nada_mas(robot, datos_de_serie):
    p = _agente_libre(robot, policia_decisiones="no", policia_turno_dentro="corto")
    T.AJ.n["queja_pct"] = 100
    assert len(_jugar(robot, p, "mal")) == 3
    st = p.j.turno_comisaria
    assert not p.j.policia.get("apercibimientos") and st.meritos == 0 and st.soplos == st.rencores == 0 and st.luego == []


def test_las_preguntas_se_acaban_y_se_puede_repasar(robot, datos_de_serie):
    p = _agente_libre(robot)
    random.seed(4)
    assert p.sis.turno_comisaria.empezar()
    m = robot.app.pila[-1]
    for _ in range(T.AJ.entero("preguntas")):
        assert not _texto(m.opciones[0]).startswith("Decides")
        m.i = 0
        robot.tecla(INTRO)
    assert _texto(m.opciones[0]).startswith("Decides") and len(m.opciones) == 4
    assert T.AJ.lista("frases_sin_preguntas")[0] in _todo(robot)
    robot.tecla(pygame.K_ESCAPE)
    assert robot.app.pila[-1] is m                               # a medias no se deja a nadie
    _opcion(robot, "Repasar")


def test_lo_decidido_llega_a_los_avisos_y_unos_dias_despues(robot, datos_de_serie, monkeypatch):
    p = _agente_libre(robot)
    st = p.j.turno_comisaria
    monkeypatch.setattr(T.random, "random", lambda: 0.0)
    st.soplos, st.rencores = 1, 1
    a = {"tipo": "robo", "def": {"tipo": "robo"}, "paga_mult": 1.0}
    p.sis.turno_comisaria.al_aviso(a)
    assert a["n_mas"] == 1 and st.rencores == 0 and a["nota_comisaria"]
    b = {"tipo": "robo", "def": {"tipo": "robo"}, "paga_mult": 1.0}
    p.sis.turno_comisaria.al_aviso(b)
    assert b["paga_mult"] == pytest.approx(1.2) and st.soplos == 0
    st.luego = [{"dia": p.dia + 1, "texto": "Alguien ha vuelto a casa."}]
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert st.luego                                              # todavía no
    p.dia += 1
    p.eventos.emitir("dia_nuevo", dia=p.dia)
    assert not st.luego and "Alguien ha vuelto a casa." in str(p.j.a_dict())


def test_el_aviso_de_verdad_dice_el_soplo(robot, datos_de_serie, monkeypatch):
    p = _agente_libre(robot)
    p.j.turno_comisaria.soplos = 1
    assert p.empezar_turno(p.lugares["comisaria"])
    _solo_avisos(p, "robo")
    monkeypatch.setattr(T.random, "random", lambda: 0.0)
    p._aviso_nuevo()
    assert p.j.turno_comisaria.soplos == 0 and T.AJ.lista("frases_soplo")[0] in _todo(robot)


def test_se_guarda_y_una_partida_antigua_carga(robot, datos_de_serie):
    p = _agente_libre(robot)
    st = p.j.turno_comisaria
    st.turnos, st.soplos, st.luego = 3, 2, [{"dia": 9, "texto": "Algo"}]
    d = p.j.a_dict()
    j = Jugador.de_dict(d) if hasattr(Jugador, "de_dict") and isinstance(Jugador.__dict__["de_dict"], (classmethod, staticmethod)) else None
    if j is None:
        j = Jugador()
        j.de_dict(d)
    assert (j.turno_comisaria.turnos, j.turno_comisaria.soplos, j.turno_comisaria.luego) == (3, 2, [{"dia": 9, "texto": "Algo"}])
    viejo = {k: v for k, v in d.items() if not k.startswith("comisaria_")}
    k = type(j).de_dict(viejo) if isinstance(type(j).__dict__["de_dict"], (classmethod, staticmethod)) else (lambda q: (q.de_dict(viejo), q)[1])(Jugador())
    assert k.turno_comisaria.turnos == 0 and k.turno_comisaria.ultimo == -1


# ---------------------------------------------------------------------- los datos
def test_hay_muchos_casos_y_todos_estan_completos():
    M.cargar_datos()
    assert len(T.CASOS) >= 35 and {c["tipo"] for c in T.CASOS} == set(T.TIPOS)
    assert sum(1 for c in T.CASOS if c.get("variantes")) >= 10
    for c in T.CASOS:
        for v in c.get("variantes") or [c]:
            assert sorted(o["nota"] for o in v["opciones"]) == ["bien", "mal", "regular"], c["id"]
            assert len(v["preguntas"]) > T.AJ.entero("preguntas"), c["id"]       # no da tiempo a todas
    assert {x["trato"] for x in C.CARACTERES} == set(C.TRATOS)


def test_los_casos_no_dejan_huecos_ni_marcas_sin_rellenar(robot, datos_de_serie):
    p = _agente_libre(robot)
    for c in T.CASOS:
        for _ in range(4):
            m = p.sis.turno_comisaria.montar(c)
            todo = " ".join([m["texto"]] + [x[k] for x in m["preguntas"] + m["opciones"] for k in ("t", "r")] + [x["luego"] for x in m["opciones"]])
            assert "{" not in todo and "[" not in todo and "|" not in todo, todo


def test_no_salen_repetidos_hasta_verlos_todos(robot, datos_de_serie):
    p = _agente_libre(robot)
    vistos = []
    for _ in range(len(T.CASOS) // 5):
        vistos += [c["id"] for c in p.sis.turno_comisaria._sacar(5)]
    assert len(vistos) == len(set(vistos))
    assert len(p.sis.turno_comisaria._sacar(5)) == 5


def test_las_opciones_de_serie():
    assert [config.POR_DEFECTO[k] for k in ("policia_calabozo", "policia_fugas", "policia_turno_dentro", "policia_decisiones")] == ["entero", "normal", "normal", "cuentan"]
