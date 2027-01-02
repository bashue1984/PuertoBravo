"""El gas pimienta (1.8.1): un espray de defensa que se compra en farmacias y tiendas, con unas pocas pulverizaciones;
lo que hace (tose, no ve, no ataca, sin daño), lo que le llega a uno mismo, quien aguanta más, la ley (defenderte no es
delito y rociar sin motivo sí), el servidor, el suceso «De noche, alguien te sigue» con el 112, el grito y la huida, el
atraco por la calle, el editor y los sonidos."""
import json
import os

import pygame
import pytest

import ayudas
from juego import catalogo_sonidos, defensa as D, enlinea, menus_juego, mundo as M, rutas, sintesis
from juego.entidades import Persona
from juego.menus import Menu

NUEVOS = ("espray", "espray_vacio", "tos", "escozor", "acecho")
GAS = "gas_pimienta"


@pytest.fixture
def aj():
    """Los ajustes del gas, para tocarlos en una prueba y dejarlos como estaban."""
    copia = dict(D.AJ.n)
    D.AJ.n.update(rebote_cerca_pct=0, viento_pct=0, ebrio_noche_pct=0, acosador_ebrio_pct=0)
    yield D.AJ.n
    D.AJ.n.clear()
    D.AJ.n.update(copia)


def _partida(robot, **opciones):
    p = ayudas.partida(robot, **dict(dict(punteria="completa"), **opciones))
    p.armas_d[GAS]["precision"] = 1.0                        # que el chorro dé siempre: el fallo se prueba aparte
    return p


@pytest.fixture
def partida(robot, aj):
    p = _partida(robot)
    yield p
    p.armas_d[GAS]["precision"] = 0.9


def _con_espray(p, n=None):
    p.dar_arma(GAS)
    if n is not None:
        p.j.armas[GAS]["cargador"] = n
    p.j.arma = GAS


def _junto(p, tipo="enemigo", d=2.0, **attr):
    x, y = p.pos()
    q = Persona(tipo, x + d, y, attr.pop("nombre", None))
    q.salud = 60.0
    for k, v in attr.items():
        setattr(q, k, v)
    p.personas.append(q)
    return q


def _elegir(robot, empieza):
    m = robot.app.pila[-1]
    assert isinstance(m, Menu), m
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto.startswith(empieza))
    robot.tecla(pygame.K_RETURN)


# ====================================================================== datos, editor y servidor
def test_los_datos_traen_el_espray_el_suceso_y_sus_ajustes():
    d = M.cargar_datos(con_mods=False, traducir=False)
    a = next(x for x in d["armas"] if x["id"] == GAS)
    assert a["tipo"] == "defensa" and a["dano"] == 0 and a["alcance"] <= 3.5 and D.cargas(a) == 5 and D.aturde(a) == 12
    assert a["donde"] == "farmacia" and a["tambien_en"] == ["tienda"]
    s = next(x for x in d["sucesos"] if x["id"] == "te_siguen")
    assert s["clase"] == "acoso" and s["ayuda"] and "{situar}" in s["aviso"]
    serie = d["defensa"][0]
    assert set(D.AJ._n) | set(D.AJ._l) <= set(serie)                    # cada ajuste del código tiene su dato
    vende = {l["id"]: l.get("vende") for l in M._leer_json(os.path.join(rutas.DATOS, "ciudad.json"))["lugares"]}
    assert GAS in vende["ferreteria"] and GAS in vende["bazar"] and GAS not in vende["tienda_paco"]


def test_el_editor_lo_edita_todo():
    from editor import esquema
    from editor.modelo import Catalogo
    claves = [s[0] for s in esquema.SECCIONES]
    assert "defensa" in claves and claves.index("defensa") == claves.index("sucesos") + 1
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_defensa"]["campos"]}
    d = M.cargar_datos(con_mods=False, traducir=False)
    assert set(d["defensa"][0]) <= campos                                # cada dato del archivo tiene su campo
    arma = {c["k"]: c for c in esquema.ESQUEMAS["arma"]["campos"]}
    assert "defensa" in {v for v, _ in arma["tipo"]["ops"]} and "farmacia" in {v for v, _ in arma["donde"]["ops"]}
    assert arma["aturde"]["si"]({"tipo": "defensa"}) and not arma["aturde"]["si"]({"tipo": "fuego"}) and arma["cargador"]["si"]({"tipo": "defensa"})
    assert arma["tambien_en"]["ref"] == "donde_arma"
    assert {k for k, _ in Catalogo(d).opciones("donde_arma")} >= {"tienda", "farmacia"}
    suceso = {c["k"]: c for c in esquema.ESQUEMAS["suceso"]["campos"]}
    assert "acoso" in {v for v, _ in suceso["clase"]["ops"]} and suceso["enemigo"]["si"]({"clase": "acoso"}) and "ayuda" in suceso


def test_un_mod_cambia_el_espray_y_los_ajustes():
    d = M.cargar_datos(con_mods=False, traducir=False)
    d["defensa"][0] = dict(d["defensa"][0], sigue_dist=15, frases_vacio=["Sin gas: {n}."])
    D.AJ.configurar(d)
    try:
        assert D.AJ("sigue_dist") == 15 and D.AJ.frase("frases_vacio", n=5) == "Sin gas: 5."
    finally:
        M.cargar_datos()


def test_la_huella_del_servidor_no_cambia():
    """El espray no lo arbitra el servidor: ni entra en su mundo ni cambia la huella."""
    d = M.cargar_datos(traducir=False)
    guardado = json.load(open(os.path.join(rutas.base(), "servidor", "mundo.json"), encoding="utf-8"))
    assert enlinea.huella_datos(d) == guardado["huella"]
    assert GAS not in enlinea.mundo_servidor()["armas"]


# ====================================================================== comprarlo
def test_se_compra_en_la_farmacia_y_se_repone_comprando_otro(robot, partida):
    p = partida
    p.j.dinero = 500
    menus_juego._farmacia(p, p.lugares["farmacia"])
    _elegir(robot, "Espray de defensa de gas pimienta: 25 euros")
    assert p.j.armas[GAS]["cargador"] == 5 and p.j.dinero == 475
    robot.tecla(pygame.K_ESCAPE)
    menus_juego._farmacia(p, p.lugares["farmacia"])
    _elegir(robot, "Otro espray de defensa de gas pimienta, lleno")
    assert "está lleno" in robot.dicho() and p.j.dinero == 475            # lleno, no te lo cobran
    p.j.armas[GAS]["cargador"] = 1
    robot.tecla(pygame.K_RETURN)
    assert p.j.armas[GAS]["cargador"] == 5 and p.j.dinero == 450 and "Compras otro espray" in robot.dicho()


def test_lo_venden_la_ferreteria_y_no_la_armeria(robot, partida):
    p = partida
    p.j.dinero = 500
    menus_juego._tienda(p, p.lugares["ferreteria"])
    assert any(o.texto.startswith("Espray de defensa") for o in robot.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    menus_juego._tienda(p, p.lugares["tienda_paco"])                     # una tienda que dice lo que vende, y no lo tiene
    assert not any(o.texto.startswith("Espray de defensa") for o in robot.app.pila[-1].opciones)
    robot.tecla(pygame.K_ESCAPE)
    p.cfg["armas_categorias"] = False                      # todo seguido; por categorías, en test_armas_por_categorias.py
    menus_juego._armeria(p, p.lugares["armeria_centro"])
    assert not any("gas pimienta" in o.texto for o in robot.app.pila[-1].opciones)


def test_la_ficha_lo_explica_y_el_inventario_dice_lo_que_queda(partida):
    p = partida
    a = p.armas_d[GAS]
    from juego.combate import ayuda_arma, ficha_corta, municion_txt
    assert "Daño: ninguno" in ayuda_arma(a) and "legal" in ayuda_arma(a) and ficha_corta(a).startswith("sin daño")
    _con_espray(p, 3)
    assert municion_txt(a, p.j.armas[GAS]) == "quedan 3 pulverizaciones"
    p.j.armas[GAS]["cargador"] = 0
    assert municion_txt(a, p.j.armas[GAS]) == "vacío"


# ====================================================================== lo que hace
def test_quien_lo_recibe_tose_no_ve_no_ataca_y_no_pierde_vida(robot, partida, aj):
    p = partida
    aj["suelta_pct"] = 100
    _con_espray(p)
    e = _junto(p, nombre="Matón", hostil=True, estado="ataca", arma="navaja", agresor=True)
    salud = p.j.salud
    robot.tecla(pygame.K_SPACE)                                          # el ataque de siempre, con el espray en la mano
    robot.frames(1)
    assert e.t_gas > 10 and e.salud == 60.0 and e.arma == "punos"
    assert p.j.armas[GAS]["cargador"] == 4
    assert "no ve" in robot.dicho() and "lo que llevaba en la mano: Navaja" in robot.dicho()
    robot.frames(60)
    assert p.j.salud == salud                                            # en dos segundos no te ha tocado
    assert p.j.puntos_busqueda == 0                                      # te defendías: no es delito
    e.t_gas = 0.05
    aj["huye_pct"] = 100
    robot.frames(3)
    assert e.t_gas == 0 and e.estado == "huye" and not e.hostil


def test_a_quemarropa_te_llega_a_ti(robot, partida, aj):
    p = partida
    aj["rebote_cerca_pct"] = 100
    _con_espray(p)
    _junto(p, d=0.8, hostil=True, agresor=True)
    p.atacar()
    assert p._tos_propia > 0 and "te llega también a ti" in robot.dicho()
    robot.frames(10)
    assert p._tos_propia < D.AJ("tos_propia")


def test_quien_va_muy_borracho_aguanta_mas(partida):
    p = partida
    _con_espray(p)
    e = _junto(p, hostil=True, agresor=True, ebrio=True)
    p.atacar()
    assert e.t_gas == pytest.approx(D.aturde(p.armas_d[GAS]) * D.AJ("factor_ebrio"))


def test_vacio_lejos_y_sin_nadie(robot, partida):
    p = partida
    _con_espray(p, 1)
    p.atacar()
    assert "No hay nadie a tu alcance" in robot.dicho() and p.j.armas[GAS]["cargador"] == 1      # no gasta nada
    e = _junto(p, d=8.0, hostil=True, agresor=True)
    p.objetivo = e
    p.j.t_ataque = 0
    p.atacar()
    assert "Demasiado lejos" in robot.dicho() and p.j.armas[GAS]["cargador"] == 1
    e.x -= 6.5
    p.j.t_ataque = 0
    p.atacar()
    assert p.j.armas[GAS]["cargador"] == 0 and "la última" in robot.dicho().lower()
    p.j.t_ataque = 0
    e.t_gas = 0
    p.atacar()
    assert "está vacío" in robot.dicho() and e.t_gas == 0


def test_el_chorro_puede_fallar(robot, partida):
    p = partida
    p.armas_d[GAS]["precision"] = 0.0
    _con_espray(p)
    e = _junto(p, hostil=True, agresor=True)
    p.atacar()
    assert not getattr(e, "t_gas", 0) and "se aparta a tiempo" in robot.dicho() and p.j.armas[GAS]["cargador"] == 4


# ====================================================================== la ley
def test_rociar_sin_motivo_a_un_vecino_es_delito_leve(robot, partida):
    p = partida
    _con_espray(p)
    v = _junto(p, "civil", nombre="Vecina")
    p.atacar()
    assert v.t_gas > 0 and getattr(v, "provocado", False)
    assert 0 < p.j.puntos_busqueda < 4                                   # una estrella como mucho
    robot.frames(2)
    assert p.j.estrellas <= 1


def test_rociar_a_un_agente_es_mas_grave(partida):
    p = partida
    _con_espray(p)
    _junto(p, "policia")
    p.atacar()
    assert p.j.puntos_busqueda >= D.AJ("delito_agente") * 0.5


def test_en_un_servidor_no_afecta_a_otros_jugadores_ni_a_la_gente_del_servidor(robot, partida):
    p = partida
    _con_espray(p)
    otro = Persona("jugador", 0, 0, "Otro jugador")
    assert not p.rociar_a(otro, p.armas_d[GAS]) and "no afecta a los otros jugadores" in robot.dicho()
    comun = _junto(p, "civil", pe_id=7)
    assert not p.rociar_a(comun, p.armas_d[GAS]) and "la gente que lleva el servidor" in robot.dicho()
    assert p.j.armas[GAS]["cargador"] == 5 and not getattr(comun, "t_gas", 0)


def test_si_te_detienen_no_te_lo_quitan(robot, partida):
    p = partida
    _con_espray(p)
    p.dar_arma("pistola", 10)
    p.detener(sin_trato=True)
    robot.frames(2)
    robot.saltar_dialogos()
    assert GAS in p.j.armas and "pistola" not in p.j.armas


# ====================================================================== el suceso: de noche, alguien te sigue
def _de_noche(p):
    p.reloj = (p.reloj // 1440) * 1440 + 23 * 60
    p.cfg["sucesos"] = True
    p.cfg["sucesos_apagados"] = []


def _suceso(p):
    return next(s for s in p.datos["sucesos"] if s["id"] == "te_siguen")


def test_solo_sale_de_noche_a_pie_y_se_puede_quitar(partida):
    p = partida
    p.reloj = (p.reloj // 1440) * 1440 + 12 * 60
    p.cfg["sucesos_apagados"] = []
    assert "te_siguen" not in {s["id"] for s in p.sucesos_posibles()}
    _de_noche(p)
    assert "te_siguen" in {s["id"] for s in p.sucesos_posibles()}
    p.cfg["sucesos_apagados"] = ["te_siguen"]
    assert "te_siguen" not in {s["id"] for s in p.sucesos_posibles()}


def test_en_opciones_tiene_su_si_o_no_con_su_ayuda(robot, partida):
    menus_juego.menu_sucesos(robot.app)
    o = next(o for o in robot.app.pila[-1].opciones if o.texto.startswith("De noche, alguien te sigue"))
    assert "llamar al 112" in o.ayuda


def _empieza(robot, p, aj, segundos=0.3):
    aj["sigue_segundos"] = segundos
    _de_noche(p)
    p.empezar_acoso(_suceso(p))
    q = p.evento["personas"][0]
    assert p.evento["clase"] == "acoso" and q.acoso and q.agresor and "alguien te sigue" in robot.dicho()
    return q


def test_te_sigue_se_acerca_y_te_corta_el_paso_y_el_espray_le_para(robot, partida, aj):
    p = partida
    _con_espray(p)
    q = _empieza(robot, p, aj)
    assert 3 < q.dist(*p.pos()) < 30                                    # unos pasos por detrás (o al otro lado de la esquina)
    for _ in range(200):
        robot.frames(1)
        if isinstance(robot.app.pila[-1], Menu):
            break
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and not m.escapable and p.evento["fase"] == "encara"
    assert [o.texto.split(":")[0] for o in m.opciones][:3] == ["Rociarle con el gas pimienta", "Gritar pidiendo ayuda", "Darle lo que llevas"]
    aj["acosador_huye_pct"] = 100
    _elegir(robot, "Rociarle con el gas pimienta")
    assert q.t_gas > 0 and "aléjate, o llama al 112" in robot.dicho()
    robot.frames(2)
    assert p.evento["fase"] == "cegado"
    q.t_gas = 0.05
    robot.frames(3)
    assert p.evento["fase"] == "huye"
    for _ in range(400):
        robot.frames(1)
        if p.evento is None:
            break
    assert p.evento is None and q not in p.personas and p.j.puntos_busqueda == 0


def test_gritar_con_gente_cerca_le_espanta(robot, partida, aj):
    p = partida
    aj["grito_base_pct"] = 100
    q = _empieza(robot, p, aj)
    q.x, q.y = p.j.x + 1.5, p.j.y
    p.evento["fase"] = "acerca"
    robot.frames(2)
    _elegir(robot, "Gritar pidiendo ayuda")
    assert p.evento["fase"] == "huye" and "se va a toda prisa" in robot.dicho()


def test_si_nadie_te_oye_hay_que_defenderse(robot, partida, aj):
    p = partida
    aj["grito_base_pct"] = 0
    aj["grito_testigo_pct"] = 0
    q = _empieza(robot, p, aj)
    q.x, q.y = p.j.x + 1.5, p.j.y
    p.evento["fase"] = "acerca"
    robot.frames(2)
    _elegir(robot, "Gritar pidiendo ayuda")
    assert p.evento["fase"] == "pelea" and q.hostil and not q.acecha
    _con_espray(p)
    p.atacar()                                                           # en plena pelea, el espray también vale
    robot.frames(2)
    assert p.evento["fase"] == "cegado" and p.j.puntos_busqueda == 0


def test_el_112_manda_una_patrulla(robot, partida, aj):
    p = partida
    q = _empieza(robot, p, aj, segundos=60)
    p.llamar_112()
    assert "Una patrulla va para allá" in robot.dicho()
    p.llamar_112()
    assert "Ya has llamado al 112" in robot.dicho()
    p._t_112 = 0.05
    robot.frames(3)
    assert p.evento is None and "Llega una patrulla" in robot.dicho() and q not in p.personas
    p.llamar_112()                                                       # después, lo cuentas y toman nota
    assert "Toman nota y patrullarán la zona" in robot.dicho()
    p.llamar_112()
    assert "no pasa nada urgente" in robot.dicho()


def test_alejarse_o_llegar_a_un_sitio_con_gente(robot, partida, aj):
    p = partida
    _empieza(robot, p, aj, segundos=60)
    p.j.x += 80
    robot.frames(2)
    assert p.evento is None and "ya no te sigue nadie" in robot.dicho()
    _empieza(robot, p, aj, segundos=60)
    l = p.lugares["comisaria"]
    p.cambiar_mapa(l.mapa, l.x, l.y)
    robot.frames(2)
    assert p.evento is None or p.evento.get("clase") != "acoso"


def test_el_movil_tiene_el_112(robot, partida):
    menus_juego.movil(partida)
    o = next(o for o in robot.app.pila[-1].opciones if o.texto == "Llamar al 112, emergencias")
    assert "patrulla" in o.ayuda


def test_en_el_atraco_por_la_calle_se_puede_usar(robot, partida, aj):
    p = partida
    p.j.dinero = 1000
    p.atraco_a_ti()
    assert not any(o.texto.startswith("Rociarle") for o in robot.app.pila[-1].opciones)       # sin espray, no sale
    robot.app.cerrar(robot.app.pila[-1])
    _con_espray(p)
    p.atraco_a_ti()
    aj["acosador_huye_pct"] = 100
    _elegir(robot, "Rociarle con el gas pimienta")
    q = next(x for x in p.personas if x.nombre == "Atracador")
    assert q.t_gas > 0 and p.j.dinero == 1000 and p.j.puntos_busqueda == 0
    q.t_gas = 0.05
    robot.frames(3)
    assert q.estado == "huye"


# ====================================================================== sonidos
def test_los_sonidos_nuevos_estan_en_todos_los_packs_y_en_aprender_los_sonidos():
    S = sintesis.generar()
    assert set(NUEVOS) <= set(S)
    for s in NUEVOS:
        assert s in catalogo_sonidos.FICHAS and catalogo_sonidos.DESCRIPCIONES[s]
    for carpeta in ("por_defecto", "realista", "alternativo", "retro", "envolvente"):
        assert set(NUEVOS) <= set(sintesis.archivos_de(os.path.join(rutas.PACKS, carpeta))), carpeta
    genny = os.path.join(rutas.base(), "componentes_extra", "sonidos_genny", "pack")
    assert set(NUEVOS) <= set(sintesis.archivos_de(genny))
    assert sintesis.VERSION_CACHE >= 33


def test_con_el_espray_no_se_atraca_a_nadie(robot, partida):
    p = partida
    _con_espray(p)
    v = _junto(p, "civil", d=1.5, nombre="Vecino")
    dinero = p.j.dinero
    p.atracar_peaton()
    assert "no para atracar a nadie" in robot.dicho() and not getattr(v, "atracado", False) and p.j.dinero == dinero
