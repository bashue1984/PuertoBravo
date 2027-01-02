"""Un grupo pequeño para dar golpes, sin barrios ni guerra de bandas (grupo_golpes.py, grupo_traslados.py, menus_grupo.py) y la
asociación de bandas al quedarte sin banda (asociacion_bandas.py): 1.8.11, foro."""
import random

import pytest

from ayudas import al_juego, elegir, partida, texto
from juego import golpes, grupo_datos as GG, grupo_traslados as GT, menus_grupo, menus_juego, sistemas
from juego.menus import Menu, Opcion


class Siempre(random.Random):
    """Un azar que da siempre lo mismo."""

    def __init__(self, v):
        super().__init__(1)
        self.v = v

    def random(self):
        return self.v


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _gente(p, n):
    for k in range(n):
        p.j.banda += 1
        p.banda_alta(f"Persona {k}", "hm"[k % 2], lealtad=50)
    return p.banda_fichas()


def _grupo(robot, n=2, **cfg):
    p = partida(robot, dinero=50000, **cfg)
    p.mision = None
    ok, t = p.sis.grupo.formar("Los Discretos")
    assert ok, t
    _gente(p, n)
    return p


def _banda(robot, barrios=2, n=6, **cfg):
    p = partida(robot, dinero=500000, **cfg)
    p.mision = None
    p.j.territorios = [b["id"] for b in p.mundo.barrios[:barrios]]
    p.j.banda_nombre = "Los Nuestros"
    _gente(p, n)
    return p


# ====================================================================== formar y crecer
def test_se_forma_sin_ningun_barrio_desde_el_movil(robot):
    p = partida(robot, dinero=50000)
    p.mision = None
    menus_juego.movil(p)
    elegir(robot, "Tu banda o tu grupo: no tienes")
    elegir(robot, "Formar un grupo pequeño, sin barrios")
    robot.app.pila[-1].al_aceptar("Los Discretos")
    assert p.sis.grupo.es() and not p.j.territorios and p.j.banda_nombre == "Los Discretos"
    assert "Los Discretos" in robot.dicho()
    al_juego(robot)


def test_entra_gente_y_cabe_mas_con_cada_trabajo(robot):
    p = _grupo(robot, 0)
    g = p.sis.grupo
    assert g.plazas() == GG.AJ.entero("plazas_empiezan")
    for f in g.ofrecidos()[:2]:
        dinero = p.j.dinero
        ok, t = g.fichar(f)
        assert ok and f["n"] in t and p.j.dinero == dinero - f["precio"]
    assert p.j.banda == 2 == len(p.banda_fichas())
    ok, t = g.fichar(g.ofrecidos()[0])
    assert not ok and "cabéis 2" in t                            # el que ya ha entrado no se ofrece otra vez, y no cabe nadie más
    g.tras_trabajo(True, p.banda_fichas())
    assert g.plazas() == 3
    for _ in range(20):
        g.tras_trabajo(True, [])
    assert g.plazas() == GG.AJ.entero("plazas_normal")
    p.cfg["grupo_tamano"] = "grande"
    assert g.plazas() == GG.AJ.entero("plazas_grande")


def test_con_la_opcion_caben_todos_desde_el_principio(robot):
    p = _grupo(robot, 0, grupo_crecer="directo", grupo_tamano="pequeno")
    assert p.sis.grupo.plazas() == GG.AJ.entero("plazas_pequeno")


def test_un_conocido_se_apunta_o_no_segun_su_caracter(robot):
    p = _grupo(robot, 0)
    g = p.sis.grupo
    from juego import gente as G
    orden = sorted(G.CARACTERES, key=lambda c: G.caracter(c)["valor"])
    p.j.conocidos = [{"nombre": "Ana Ruiz", "genero": "m", "caracter": orden[-1]}, {"nombre": "Leo Sanz", "genero": "h", "caracter": orden[0]}]
    ok, t = g.pedir_a_conocido(p.j.conocidos[0])
    assert ok and p.banda_fichas()[0]["lealtad"] == GG.AJ.entero("leal_conocido")
    dinero = p.j.dinero
    ok, t = g.pedir_a_conocido(p.j.conocidos[1])
    assert not ok and "Leo Sanz" in t and p.j.dinero == dinero
    assert g.conocidos() == []                                   # ni a una ni a otro se les vuelve a pedir


def test_sin_la_opcion_no_se_forma_pero_el_que_tienes_sigue(robot):
    p = partida(robot, grupo_golpes=False)
    ok, t = p.sis.grupo.formar("X")
    assert not ok and "apagado" in t and not p.sis.grupo.es()
    p.cfg["grupo_golpes"] = True
    assert p.sis.grupo.formar("X")[0]
    p.cfg["grupo_golpes"] = False
    assert p.sis.grupo.es()


# ====================================================================== se mantiene solo
def test_entre_golpe_y_golpe_no_pide_nada(robot):
    p = _grupo(robot, 2)
    dinero, leales = p.j.dinero, [f["lealtad"] for f in p.banda_fichas()]
    for _ in range(5):
        p.dia += 1
        sistemas.paga(p)
        p.dia_banda_propia()
        p.dia_capo()
        p.sis.grupo._al_dia(p.dia)
    assert p.j.banda == 2 and p.sis.grupo.es(), "una banda sin barrios se disolvería"
    assert p.j.dinero == dinero, "nadie cobra paga"
    assert [f["lealtad"] for f in p.banda_fichas()] == leales
    assert not p.bp_de_verdad() and not p.sis.banda_viva.activo() and not p.sis.estilos.vigente("banda")


def test_si_la_lealtad_se_enfria_al_final_se_van(robot):
    p = _grupo(robot, 1, grupo_lealtad="enfria")
    f = p.banda_fichas()[0]
    f["lealtad"] = GG.AJ.entero("enfria_se_va") + 2
    for _ in range(GG.AJ.entero("enfria_dias")):
        p.dia += 1
        p.sis.grupo._al_dia(p.dia)
    assert p.j.banda == 1
    for _ in range(3):
        p.dia += 1
        p.sis.grupo._al_dia(p.dia)
    assert p.j.banda == 0 and "se ha cansado de esperar" in robot.dicho()


def test_la_lealtad_cambia_con_los_trabajos_y_el_reparto_o_no_cambia(robot):
    p = _grupo(robot, 2)
    g, fs = p.sis.grupo, p.banda_fichas()
    g.tras_trabajo(True, fs[:1])
    assert [f["lealtad"] for f in fs] == [50 + GG.AJ.entero("leal_bien"), 50]
    p.cfg["grupo_reparto"] = "generoso"
    g.tras_trabajo(True, fs[1:])
    assert fs[1]["lealtad"] == 50 + GG.AJ.entero("leal_bien") + GG.AJ.entero("leal_generoso")
    p.cfg["grupo_lealtad"] = "fija"
    antes = [f["lealtad"] for f in fs]
    g.tras_trabajo(False, fs)
    assert [f["lealtad"] for f in fs] == antes


# ====================================================================== los golpes
def test_cada_reparto_da_lo_suyo(robot):
    p = _grupo(robot, 3)
    assert p.golpe_partes([10, 20]) == [10, 20]
    p.cfg["grupo_reparto"] = "iguales"
    assert p.golpe_partes([10, 20]) == pytest.approx([100 / 3, 100 / 3])
    p.cfg["grupo_reparto"] = "generoso"
    assert p.golpe_partes([10, 20]) == pytest.approx([13, 26])
    p.cfg["grupo_reparto"] = "tacano"
    assert p.golpe_partes([10, 20]) == pytest.approx([6, 12])


def test_el_reparto_de_una_banda_no_cambia_con_la_opcion_del_grupo(robot):
    p = _banda(robot, grupo_reparto="iguales")
    assert p.golpe_partes([10, 20]) == [10, 20]
    assert sum(p.golpe_partes([40, 50])) == pytest.approx(golpes.AJ("reparto_tope"))


def test_planear_un_golpe_y_que_cada_uno_sepa_lo_suyo_al_llegar(robot):
    p = _grupo(robot, 2)
    menus_grupo.abrir(p)
    elegir(robot, "Planear un golpe")
    sitio = p.sis.grupo.sitios_de_golpe()[0]
    elegir(robot, sitio.nombre)
    assert len([t for t in _textos(robot) if t.startswith("Persona")]) == 2
    elegir(robot, "Listo: guardar el plan")
    assert robot.app.pila[-1] is p and "Golpe planeado" in robot.dicho()
    plan = p.sis.grupo.plan_de(sitio)
    assert len(plan) == 2 and set(plan) == {f["id"] for f in p.banda_fichas()}
    vistos = []
    golpes.preparar(p, sitio, vistos.append, "atraco")
    t = " ".join(_textos(robot))
    for b, papel in plan.items():
        assert p.banda_ficha(b)["n"] in t and golpes.papel(papel)["nombre"].lower() in t.lower(), t
    al_juego(robot)


def test_en_la_puerta_dice_tu_grupo_y_sin_gente_dice_donde_buscarla(robot):
    from juego import atracos
    p = _grupo(robot, 1)
    assert "con tu grupo" in atracos.texto_golpe(p)
    p.banda_echar(p.banda_fichas()[0]["id"])
    assert "Buscar a alguien de confianza" in p.golpe_bloqueo()


def test_la_ficha_de_alguien_del_grupo_no_habla_de_rangos_ni_tareas(robot):
    p = _grupo(robot, 1)
    f = p.banda_fichas()[0]
    assert "méritos" not in p.ficha_banda_txt(f)
    golpes.menu_miembro(p, f)
    assert not any(t.startswith("Tarea:") for t in _textos(robot))
    al_juego(robot)
    p.j.grupo.activo = False
    p.j.territorios = [p.mundo.barrios[0]["id"]]
    assert "méritos" in p.ficha_banda_txt(f)


# ====================================================================== los traslados
def test_un_traslado_se_cobra_se_reparte_y_cuenta(robot):
    p = _grupo(robot, 2)
    g = p.sis.grupo
    x, paga = GT.ofertas(g)[0]
    m = GT.empezar(g, x, paga, Siempre(0.999))                   # sin emboscada ni control
    assert [s["tipo"] for s in m["pasos"]] == ["recoger", "ir"]
    assert GT.ofertas(g) == []                                   # no hay otro hasta dentro de unos días
    assert len(m["van"]) == 2
    dinero = p.j.dinero
    p._completar_mision()
    parte = GG.AJ("traslado_parte")
    assert p.j.dinero == dinero + paga - 2 * int(paga * parte / 100)
    assert p.j.grupo.golpes == 1 and g.plazas() == 3
    assert all(f["lealtad"] == 50 + GG.AJ.entero("leal_bien") for f in p.banda_fichas())
    al_juego(robot)
    p.dia += GG.AJ.entero("traslado_cada")
    assert GT.ofertas(g)


def test_en_un_traslado_puede_haber_emboscada_o_control(robot):
    p = _grupo(robot, 1)
    x = dict(GG.TRASLADOS[0], emboscada=50, control=50)
    m = GT.empezar(p.sis.grupo, x, 1000, Siempre(0.1))
    assert [s["tipo"] for s in m["pasos"]] == ["recoger", "eliminar", "ir"] and len(m["pasos"][1]["enemigos"]) == x["gente"]
    p.mision = None
    m = GT.empezar(p.sis.grupo, x, 1000, Siempre(0.7))
    assert [s["tipo"] for s in m["pasos"]] == ["recoger", "policia", "ir"]


def test_dejar_un_traslado_a_medias_les_sienta_mal(robot):
    p = _grupo(robot, 1)
    g = p.sis.grupo
    GT.empezar(g, *GT.ofertas(g)[0], Siempre(0.999))
    al_juego(robot)
    g._al_tiempo(0, 5.0)
    p.mision = None
    g._al_tiempo(0, 5.0)
    assert p.banda_fichas()[0]["lealtad"] == 50 - GG.AJ.entero("leal_mal") and "a medias" in robot.dicho()
    assert p.j.grupo.golpes == 0


def test_avisa_de_los_traslados_una_vez_y_con_la_opcion_no_hay(robot):
    p = _grupo(robot, 1)
    g = p.sis.grupo
    p.dia += 1
    g._al_dia(p.dia)
    p.dia += 1
    g._al_dia(p.dia)
    assert robot.dicho().count("Hay un traslado para tu grupo") == 1
    p.cfg["grupo_traslados"] = "no"
    assert GT.ofertas(g) == []


# ====================================================================== de grupo a banda y al revés
def test_al_ganar_un_barrio_se_elige_ser_banda(robot):
    p = _grupo(robot, 2)
    al_juego(robot)
    p.j.territorios = [p.mundo.barrios[0]["id"]]
    p.sis.grupo._al_tiempo(0, 5.0)
    elegir(robot, "Sí: Los Discretos pasa a ser una banda")
    assert not p.j.grupo.activo and p.bp_de_verdad() and p.j.banda == 2 and p.j.banda_nombre == "Los Discretos"


def test_o_se_deja_el_barrio_y_se_sigue_en_grupo(robot):
    p = _grupo(robot, 2)
    al_juego(robot)
    p.j.territorios = [p.mundo.barrios[0]["id"]]
    p.sis.grupo._al_tiempo(0, 5.0)
    elegir(robot, "No: dejo el barrio")
    assert p.sis.grupo.es() and p.j.territorios == [] and p.j.banda == 2
    p.sis.grupo._al_tiempo(0, 5.0)
    p.j.territorios = [p.mundo.barrios[1]["id"]]
    p.sis.grupo._al_tiempo(0, 5.0)
    assert isinstance(robot.app.pila[-1], Menu)                  # con otro barrio se pregunta otra vez
    al_juego(robot)
    p.dia += 1
    p.sis.grupo._al_dia(p.dia)                                   # sin contestar, a medianoche sois una banda
    assert not p.j.grupo.activo and p.bp_de_verdad()


def test_una_banda_deja_sus_barrios_y_se_queda_en_grupo(robot):
    p = _banda(robot, 2, 6)
    p.banda_fichas()[5]["lealtad"] = 90
    p.bp()["caja"] = 1000
    dinero = p.j.dinero
    menus_grupo.menu_quedarse(p)
    assert sum("casilla marcada" in t for t in _textos(robot)) == GG.AJ.entero("plazas_normal")
    elegir(robot, "Dejar 2 barrios y quedaros en grupo")
    assert p.sis.grupo.es() and p.j.territorios == [] and p.j.banda == len(p.banda_fichas()) == GG.AJ.entero("plazas_normal")
    assert "Persona 5" in [f["n"] for f in p.banda_fichas()]
    assert p.j.dinero >= dinero + 1000 and p.bp()["caja"] == 0 and p.j.sedes.lista == []
    assert p.j.banda_nombre == "Los Nuestros"
    p.dia += 1
    sistemas.paga(p)
    assert p.j.banda == GG.AJ.entero("plazas_normal")


@pytest.mark.parametrize("modo, quedan", [("disuelve", 0), ("grupo", 5)])
def test_perder_todos_los_barrios_segun_la_opcion(robot, modo, quedan):
    p = _banda(robot, 1, 6, grupo_sin_barrios=modo)
    p.j.territorios = []
    sistemas.paga(p)
    assert p.j.banda == quedan and p.sis.grupo.es() == (modo == "grupo")


def test_deshacer_el_grupo(robot):
    p = _grupo(robot, 2)
    menus_grupo.abrir(p)
    elegir(robot, "Deshacer el grupo")
    elegir(robot, "Sí, deshacerlo")
    assert p.j.banda == 0 and p.j.banda_gente == [] and not p.sis.grupo.es() and "se deshace" in robot.dicho()
    assert p.sis.grupo.formar("Otro")[0]                         # se puede formar otro cuando se quiera


# ====================================================================== guardar, servidor y atajo
def test_se_guarda_y_una_partida_de_antes_carga_sin_grupo(robot):
    from juego.entidades import Jugador
    p = _grupo(robot, 2)
    p.j.grupo.golpes = 2
    d = p.j.a_dict()
    otro, viejo = Jugador(), Jugador()
    otro.de_dict(d)
    assert otro.grupo.activo and otro.grupo.golpes == 2 and GG.es_grupo(otro) and otro.banda == 2
    viejo.de_dict({k: v for k, v in d.items() if not k.startswith(("gr_", "lp_"))})
    assert not viejo.grupo.activo and viejo.locales_perdidos.lista == []


def test_alt_b_va_directo_a_lo_que_tengas(robot):
    import pygame
    p = _grupo(robot, 1)
    al_juego(robot)
    assert p.sis.grupo.tecla_alt(pygame.K_b) and any(t.startswith("Planear un golpe") for t in _textos(robot))
    al_juego(robot)
    p.j.grupo.activo, p.j.territorios = False, [p.mundo.barrios[0]["id"]]
    menus_grupo.abrir(p)
    assert any(t.startswith("Dejar los barrios y quedaros en grupo") for t in _textos(robot))
    al_juego(robot)
    p.j.banda, p.j.banda_gente, p.j.territorios = 0, [], []
    menus_grupo.abrir(p)
    assert any(t.startswith("Formar un grupo") for t in _textos(robot))
    al_juego(robot)
    assert not p.sis.grupo.tecla_alt(pygame.K_x)


def test_alt_b_jugando_con_el_teclado(robot):
    import pygame
    p = _grupo(robot, 1)
    al_juego(robot)
    robot.tecla(pygame.K_b, mod=pygame.KMOD_LALT)
    assert robot.app.pila[-1] is not p and any(t.startswith("Planear un golpe") for t in _textos(robot))


# ====================================================================== la asociación, al quedarte sin banda
def _inscrita(robot):
    p = _banda(robot, 2, 3)
    assert p.sis.asociacion.inscribir("mensual").startswith("Firmas")
    return p


def _disolver(robot, p):
    from juego import menus_banda
    menus_banda.confirmar_disolver(p, Menu, Opcion)
    elegir(robot, "Sí")


@pytest.mark.parametrize("sale", [True, False])
def test_al_disolver_se_pregunta_si_sales_de_la_asociacion(robot, sale):
    p = _inscrita(robot)
    _disolver(robot, p)
    assert p.j.banda == 3, "hasta contestar, no se disuelve nada"
    elegir(robot, "Sí, salgo también" if sale else "No: conservo mi silla")
    assert p.j.banda == 0 and p.j.territorios == []
    assert p.j.asociacion.miembro is (not sale)
    al_juego(robot)
    p.sis.asociacion._al_tiempo(0, 5.0)
    assert p.j.asociacion.sin_banda == ("" if sale else "silla"), "no se pregunta dos veces"


def test_se_puede_volver_atras_y_no_se_disuelve_nada(robot):
    p = _inscrita(robot)
    _disolver(robot, p)
    elegir(robot, "Volver, no disuelvo nada")
    assert p.j.banda == 3 and p.j.asociacion.miembro


def test_si_te_quedas_sin_banda_de_otra_forma_pregunta_el_movil_y_la_siguiente_ocupa_la_silla(robot):
    p = _inscrita(robot)
    al_juego(robot)
    p.j.banda, p.j.banda_gente, p.j.territorios = 0, [], []
    a = p.sis.asociacion
    a._al_tiempo(0, 5.0)
    assert p.j.asociacion.sin_banda == "pregunta" and "¿Sales de ella?" in robot.dicho()
    a.abrir_peticion("silla")
    elegir(robot, "No: conservo")
    assert p.j.asociacion.miembro and p.j.asociacion.sin_banda == "silla"
    al_juego(robot)
    p.sis.grupo.formar("Pocos")                                  # un grupo no es una banda: la silla sigue esperando
    a._al_tiempo(0, 5.0)
    assert p.j.asociacion.sin_banda == "silla"
    p.j.grupo.activo = False
    p.j.territorios = [p.mundo.barrios[0]["id"]]
    a._al_tiempo(0, 5.0)
    assert p.j.asociacion.sin_banda == "" and "ocupa la silla" in robot.dicho()
