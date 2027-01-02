"""La armería y el armero de la banda por categorías, las protecciones y los accesorios del armero, y qué arma va en cada número."""
import json

import pygame

from juego import armas_categorias as C, menus_juego, menus_lugar
from ayudas import partida


def _abrir(m, categoria):
    """Entra en una categoría del menú y devuelve su menú."""
    next(o for o in m.opciones if o.texto.startswith(categoria + ":")).accion()
    return m.app.pila[-1]


def _armeria(p):
    menus_lugar._armeria(p, next(l for l in p.lugares.values() if l.tipo == "armeria"))
    return p.app.pila[-1]


def _textos(m):
    return [o.texto for o in m.opciones]


def _banda(p):
    p.j.banda = 1
    p.j.banda_gente = [{"id": 1, "n": "Marcos", "g": "h", "punteria": 5, "conduccion": 5, "nervios": 5, "lealtad": 60, "exp": 0, "rango": "soldado"}]
    return p.banda_fichas()[0]


def test_la_armeria_por_categorias_compra_y_se_pone_al_dia(robot):
    p = partida(robot, dinero=100000)
    m = _armeria(p)
    assert [t.split(":")[0] for t in _textos(m)[:4]] == [C.ARMAS, C.MUNICION, C.PROTECCIONES, C.ACCESORIOS]
    armas = _abrir(m, C.ARMAS)
    next(o for o in armas.opciones if o.texto.startswith("Pistola nueve milímetros:")).accion()
    assert "pistola" in p.j.armas and any(t.startswith("Pistola nueve milímetros: ya la tienes, número 4") for t in _textos(armas))
    robot.tecla(pygame.K_ESCAPE)
    assert p.app.pila[-1] is m
    municion = _abrir(m, C.MUNICION)
    antes = p.j.armas["pistola"]["reserva"]
    next(o for o in municion.opciones if o.texto.startswith("Munición para Pistola")).accion()
    assert p.j.armas["pistola"]["reserva"] > antes
    robot.tecla(pygame.K_ESCAPE)
    accesorios = _abrir(m, C.ACCESORIOS)
    next(o for o in accesorios.opciones if o.texto.startswith("Silenciador para Pistola")).accion()
    assert p.j.armas["pistola"]["silenciador"] and not any(t.startswith("Silenciador para Pistola") for t in _textos(accesorios))
    robot.tecla(pygame.K_ESCAPE)
    assert any("chaleco" in t.lower() for t in _textos(_abrir(m, C.PROTECCIONES)))


def test_sin_categorias_todo_va_seguido(robot):
    p = partida(robot, dinero=100000, armas_categorias=False)
    textos = _textos(_armeria(p))
    assert any(t.startswith("Pistola nueve milímetros:") for t in textos) and any("anzúa" in t for t in textos) and not any(t.startswith(C.MUNICION + ":") for t in textos)


def test_el_armero_guarda_protecciones_y_las_llevan_los_tuyos(robot):
    p = partida(robot, dinero=100000)
    f, st, ars = _banda(p), p.j.arsenal, p.sis.arsenal
    ars.menu_armero()
    m = p.app.pila[-1]
    prot = _abrir(m, C.PROTECCIONES)
    dinero = p.j.dinero
    next(o for o in prot.opciones if o.texto.startswith("Encargar") and "chaleco antibalas" in o.texto).accion()
    assert len(st.protecciones) == 1 and p.j.dinero < dinero
    assert "se pone" in ars.proteger(f, st.protecciones[0]) and not st.protecciones
    a = p.crear_aliado()
    a.bid, a.de_banda, a.nombre = f["id"], True, "Marcos"
    a.salud = 95.0
    p.sis.heridos.herir(a, 20.0)
    con = 95.0 - a.salud
    assert abs(con - 8.0) < 0.01                                   # para el 60 por ciento
    st.equipo["1"]["prot"]["estado"] = 1.0
    p.sis.heridos.herir(a, 20.0)
    assert st.equipo["1"]["prot"]["estado"] == 0 and "se le ha roto la protección" in " ".join(str(x) for x in robot.app.voz.registro)
    a.salud = 95.0
    p.sis.heridos.herir(a, 20.0)
    assert abs(a.salud - 75.0) < 0.01                              # rota, ya no para nada
    assert "vuelve al armero" in ars.desproteger(f) and len(st.protecciones) == 1
    prot.refrescar(False)
    next(o for o in prot.opciones if o.texto.startswith("Coger para ti")).accion()
    assert not st.protecciones and p.j.proteccion.encima
    next(o for o in prot.opciones if o.texto.startswith("Dejar en el armero")).accion()
    assert len(st.protecciones) == 1 and not p.j.proteccion.encima


def test_los_accesorios_no_se_pierden_al_dejar_el_arma(robot):
    p = partida(robot, dinero=100000)
    f, st, ars = _banda(p), p.j.arsenal, p.sis.arsenal
    p.j.armas["pistola"] = {"cargador": 5, "reserva": 100, "silenciador": True, "silenciador_usos": 7, "ampliado": True}
    ars.menu_armero()
    m = p.app.pila[-1]
    armas = _abrir(m, C.ARMAS)
    next(o for o in armas.opciones if o.texto.startswith("Dejar en el armero tu pistola")).accion()
    assert st.accesorios["silenciador"]["pistola"] == [7] and st.accesorios["ampliado"]["pistola"] == [-1]
    ars.dar(f, "pistola")
    eq = st.equipo["1"]
    assert eq["municion"]["pistola"]["c"] == int(p.armas_d["pistola"]["cargador"] * 1.5) and not st.accesorios["ampliado"]["pistola"]
    ars.quitar(f, "pri")
    assert st.accesorios["ampliado"]["pistola"] == [-1]
    armas.refrescar(False)
    next(o for o in armas.opciones if o.texto.startswith("Coger para ti pistola")).accion()
    robot.tecla(pygame.K_ESCAPE)
    acc = _abrir(m, C.ACCESORIOS)
    next(o for o in acc.opciones if o.texto.startswith("Silenciador para pistola nueve milímetros: hay 1")).accion()
    assert p.j.armas["pistola"]["silenciador"] and p.j.armas["pistola"]["silenciador_usos"] == 7


def test_encargar_un_arma_para_el_armero_cuesta_mas_y_llega(robot):
    p = partida(robot, dinero=100000)
    p.sis.arsenal.menu_armero()
    armas = _abrir(p.app.pila[-1], C.ARMAS)
    o = next(o for o in armas.opciones if o.texto.startswith("Encargar pistola nueve milímetros para el armero"))
    o.accion()
    assert p.j.arsenal.armas == {"pistola": 1} and p.j.dinero < 100000


def test_cada_numero_su_arma(robot):
    p = partida(robot)
    na = p.sis.numeros_armas
    assert na.orden() == p.orden_armas[:9] and p.j.numeros_armas.orden == []      # de serie, como siempre
    p.j.armas["pistola"] = {"cargador": 5, "reserva": 0}
    p.j.armas["katana"] = {"cargador": 0, "reserva": 0}
    robot.tecla(pygame.K_4)
    assert p.j.arma == "pistola"
    menus_juego.menu_armas(p)
    next(o for o in p.app.pila[-1].opciones if o.texto.startswith("Elegir qué arma va")).accion()
    m = p.app.pila[-1]
    m.opciones[1].accion()                                          # el número 2
    next(o for o in p.app.pila[-1].opciones if o.texto.startswith(p.armas_d["pistola"]["nombre"] + ",")).accion()
    assert p.app.pila[-1] is m and m.opciones[1].texto.startswith("2: Pistola") and m.opciones[3].texto.startswith("4: Navaja")      # se cambian el sitio
    na.poner(8, "katana")
    assert na.numero("katana") == 9 and na.numero("machete") == 0
    while p.app.pila[-1] is not p:
        p.app.cerrar(p.app.pila[-1])
    p.j.arma = "punos"
    robot.tecla(pygame.K_2)
    assert p.j.arma == "pistola"
    robot.tecla(pygame.K_9)
    assert p.j.arma == "katana"
    guardado = json.loads(json.dumps(p.j.numeros_armas.orden))
    assert guardado[1] == "pistola" and guardado[8] == "katana"
    p.j.numeros_armas.orden[0] = "arma_de_un_mod_quitado"
    assert na.arma_de(0) is None and na.arma_de(1) == "pistola"
    p.j.numeros_armas.orden[0] = "punos"
    na.poner(1, "navaja")
    na.poner(8, "machete")
    assert p.j.numeros_armas.orden == []                            # otra vez como de serie: no se guarda nada


def test_los_numeros_tambien_en_un_boton_del_mando():
    from juego import mando
    vistas = [a for _t, _q, acciones in mando.por_categorias() for a in acciones]
    assert all(mando.ACCIONES[f"arma_{n}"][1] == getattr(pygame, f"K_{n}") and f"arma_{n}" in vistas for n in range(1, 10))
