"""1.8.5, foro, mensajes 1012 y 1013, y el estudio de otros juegos accesibles: las joyas que llevas puestas y tu elegancia
(joyas_puestas.py), el armero de tu banda y el arma de cada uno (arsenal_banda.py), el taller de armas por modelos
(taller_modelos.py), los que esperan un ascenso que no cabe (ascensos.py) y los intereses del banco con tope
(banco_intereses.py)."""
from juego import banco_intereses, joyeria as J
from juego.menus import Menu


def _joya(p, pieza="reloj", metal="oro", cert="C-1"):
    pz = J.nueva_pieza(p, pieza, metal, calidad=80, cert=cert)
    J.estado(p)["piezas"].append(pz)
    return pz


# ---------------------------------------------------------------------- las joyas
def test_las_joyas_del_joyero_se_ponen_en_su_sitio_y_suben_la_elegancia(robot):
    p = robot.nueva_partida()
    antes = p.sis.joyas.elegancia()
    reloj, sortija, otra = _joya(p, "reloj"), _joya(p, "sortija"), _joya(p, "sortija")
    assert "muñeca" in p.sis.joyas.poner(reloj["uid"])
    p.sis.joyas.poner(sortija["uid"])
    p.sis.joyas.poner(otra["uid"])
    sitios = dict((r, pz["uid"]) for r, pz in p.sis.joyas.puestas())
    assert sitios.get("muneca_izquierda") == reloj["uid"] and {sitios.get("mano_derecha"), sitios.get("mano_izquierda")} == {sortija["uid"], otra["uid"]}
    assert p.sis.joyas.elegancia() > antes
    assert "Joyas:" in p.aspecto_txt() and "reloj" in p.aspecto_txt()
    p.sis.joyas.quitar(reloj["uid"])
    assert p.sis.joyas.lleva(reloj["uid"]) is None
    J.estado(p)["piezas"].remove(sortija)                        # vendida o regalada: deja de llevarse sola
    assert all(pz["uid"] != sortija["uid"] for _, pz in p.sis.joyas.puestas())


def test_demasiadas_joyas_restan_y_sin_ducharte_mucho_mas(robot):
    p = robot.nueva_partida()
    for _ in range(4):
        p.sis.joyas.poner(_joya(p, "sortija")["uid"])
    poco = p.sis.joyas.elegancia()
    for pieza in ("pulsera", "collar", "pendientes", "gemelos", "reloj"):
        p.sis.joyas.poner(_joya(p, pieza)["uid"])
    assert len(p.sis.joyas.puestas()) == 7                       # un sitio cada una: no se apilan
    p.j.suciedad = 100
    assert p.sis.joyas.elegancia() < poco + 40


def test_lo_que_regalas_lo_lleva_y_sale_en_su_ficha(robot):
    p = robot.nueva_partida()
    pz = _joya(p, "collar")
    pers = {"id": "persona_x", "nombre": "Alma", "regalo": "joya"}
    p.sis.joyas.al_regalar("persona_x", pz)
    assert "collar" in p.sis.joyas.lleva_txt("persona_x")
    assert p.sis.joyas.opciones_ficha("persona_x")
    from juego.joyas_puestas import AJ
    AJ.n["recuerda_pct"] = 100
    try:
        assert "collar" in p.sis.joyas.en_cita("persona_x", pers)
    finally:
        AJ.n["recuerda_pct"] = AJ._n["recuerda_pct"]


def test_el_tiron_se_lleva_lo_mas_caro_y_la_policia_a_veces_lo_devuelve(robot):
    from juego.joyas_puestas import AJ
    p = robot.nueva_partida()
    barata, cara = _joya(p, "sortija", "plata"), _joya(p, "reloj", "oro")
    p.sis.joyas.poner(barata["uid"])
    p.sis.joyas.poner(cara["uid"])
    assert "reloj" in p.sis.joyas.tiron()
    assert cara not in J.estado(p)["piezas"] and p.sis.joyas.lleva(barata["uid"])
    AJ.n["recupera_pct"] = 100
    try:
        p.sis.joyas._al_dia(p.dia + int(AJ("recupera_dias")))
    finally:
        AJ.n["recupera_pct"] = AJ._n["recupera_pct"]
    assert any(x["uid"] == cara["uid"] for x in J.estado(p)["piezas"])


def test_solo_elegancia_no_da_tirones_y_adorno_no_da_nada(robot):
    p = robot.nueva_partida()
    p.sis.joyas.poner(_joya(p, "reloj")["uid"])
    p.cfg["joyas_puestas"] = "adorno"
    assert p.sis.joyas.bono_cita({"nombre": "Alma"}) == (0, "") and p.sis.joyas.bono_vendedor() == 0
    p.cfg["joyas_puestas"] = "elegancia"
    p.j.joyas.t_robo = 0
    p.reloj = 23 * 60
    p.sis.joyas._al_tiempo(61)
    assert p.j.joyas.puestas


def test_el_menu_de_vestirte_lleva_a_tus_joyas(robot):
    from juego import vestuario
    p = robot.nueva_partida()
    _joya(p, "pulsera")
    vestuario.menu_vestirte(p)
    m = robot.app.pila[-1]
    op = next(o for o in m.opciones if str(o.texto).startswith("Tus joyas puestas"))
    op.accion()
    joyas = robot.app.pila[-1]
    assert isinstance(joyas, Menu) and joyas.titulo == "Tus joyas puestas"
    ponerse = next(o for o in joyas.opciones if str(o.texto).startswith("Ponerte"))
    ponerse.accion()
    assert p.sis.joyas.puestas()


# ---------------------------------------------------------------------- el armero de la banda
def _banda(p, n=2):
    p.j.banda = n
    p.j.banda_nombre = "Los Nuestros"
    p.j.territorios = ["puerto"]
    p.j.banda_gente = [{"id": k + 1, "n": nombre, "g": "h", "punteria": 5, "conduccion": 5, "nervios": 5, "lealtad": 60, "exp": 0, "rango": "soldado"}
                       for k, nombre in enumerate(["Marcos", "Rafa", "Tomás"][:n])]
    return p.banda_fichas()


def test_el_armero_guarda_lo_que_dejas_y_cada_uno_lleva_lo_suyo(robot):
    p = robot.nueva_partida()
    f = _banda(p)[0]
    p.j.armas["rifle"] = {"cargador": 5, "reserva": 20}
    p.cfg["armas_categorias"] = False      # todo seguido; por categorías, en test_armas_por_categorias.py
    p.sis.arsenal.menu_armero()
    m = robot.app.pila[-1]
    next(o for o in m.opciones if "rifle" in str(o.texto).lower() and str(o.texto).startswith("Dejar en el armero tu")).accion()
    assert "rifle" not in p.j.armas and p.j.arsenal.armas["rifle"] == 1 and p.j.arsenal.municion["rifle"] == 25
    assert "rifle" in p.sis.arsenal.dar(f, "rifle")
    assert p.sis.arsenal.arma_de(f) == "rifle" and "rifle" not in p.j.arsenal.armas
    assert "rifle" in p.sis.arsenal.equipo_txt(f).lower()


def test_pelean_con_su_arma_y_gastan_balas_del_armero(robot):
    p = robot.nueva_partida()
    f = _banda(p)[0]
    p.sis.arsenal.meter("escopeta", 1, 2)
    p.sis.arsenal.meter("navaja", 1)
    p.sis.arsenal.dar(f, "escopeta", "pri")
    p.sis.arsenal.dar(f, "navaja", "sec")
    a = p.crear_aliado()
    a.bid, a.de_banda, a.arma, a.nombre = f["id"], True, "escopeta", "Marcos, de Los Nuestros"
    e = p.crear_aliado()                                          # cualquiera vale de blanco
    e.x, e.y = a.x + 5, a.y
    for _ in range(2):
        dano, sonido, _ = p.sis.arsenal.ataque(a, e, 0.1)
        assert sonido == "disparo_escopeta" and dano > 40
    assert p.j.arsenal.municion["escopeta"] == 0
    p.sis.arsenal.ataque(a, e, 0.1)                               # sin balas: pasa a la navaja
    assert a.arma == "navaja"
    p.cfg["arsenal_banda"] = "no"
    assert p.sis.arsenal.ataque(a, e, 0.1)[1] == "disparo_pistola"      # como antes


def test_j_con_uno_de_los_tuyos_al_lado_abre_su_menu(robot):
    p = robot.nueva_partida()
    f = _banda(p)[0]
    a = p.crear_aliado()
    a.bid, a.de_banda, a.nombre = f["id"], True, "Marcos, de Los Nuestros"
    a.x, a.y = p.pos()
    p.hablar()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu) and m.titulo == "Marcos"
    next(o for o in m.opciones if o.texto == "Espérame aquí").accion()
    assert a.espera is not None


def test_si_lo_detienen_pierdes_su_equipo(robot):
    p = robot.nueva_partida()
    f = _banda(p)[0]
    p.sis.arsenal.meter("pistola", 1, 12)
    p.sis.arsenal.dar(f, "pistola")
    f["detenido"] = True
    p.sis.arsenal._al_dia(p.dia + 1)
    assert not p.sis.arsenal.equipo(f["id"])


# ---------------------------------------------------------------------- el taller por modelos
def test_el_banco_fabrica_por_modelos_y_los_pedidos_exigen_el_suyo(robot):
    p = robot.nueva_partida()
    arm = p.arm()
    arm["material"] = 40
    p.sis.taller_armas.encargar("rifle", 2)
    p.sis.taller_armas.encargar("pistola", 2)
    avisos = p.sis.taller_armas.fabricar(None, 30)                # una noche: 6 horas, un rifle
    assert p.j.taller_armas.stock == {"rifle": 1} and arm["armas"] == 1 and avisos
    for _ in range(3):
        p.sis.taller_armas.fabricar(None, 30)
    assert p.j.taller_armas.stock.get("rifle") == 2 and p.j.taller_armas.stock.get("pistola") == 2 and not p.j.taller_armas.cola
    pedido = {"banda": "Los Tiburones", "arma": "rifle", "n": 3, "precio": 1200}
    assert p.sis.taller_armas.reservar(pedido) is False and "Los Tiburones" in p.sis.taller_armas.falta_txt(pedido)
    pedido["n"] = 2
    assert p.sis.taller_armas.reservar(pedido) is True and "rifle" not in p.j.taller_armas.stock


def test_lo_que_haces_puede_ir_solo_al_armero_y_vender_arma_a_la_banda(robot):
    p = robot.nueva_partida()
    p.arm()["material"] = 10
    p.j.taller_armas.destino["pistola"] = "banda"
    p.sis.taller_armas.encargar("pistola", 1)
    p.sis.taller_armas.fabricar(None, 30)
    assert p.j.arsenal.armas.get("pistola") == 1 and not p.j.taller_armas.stock
    fuerza = p.rec_banda("Los Tiburones")["fuerza"]
    p.sis.taller_armas.vendido({"banda": "Los Tiburones", "arma": "rifle", "n": 5})
    assert p.rec_banda("Los Tiburones")["fuerza"] > fuerza
    assert p.sis.taller_armas.factor_precio({"banda": "Los Tiburones"}) > 1.0      # cliente que repite


def test_una_redada_vacia_las_existencias_y_lo_antiguo_pasa_a_pistolas(robot):
    p = robot.nueva_partida()
    arm = p.arm()
    arm["armas"] = 4                                              # una partida de antes: armas sin modelo
    p.sis.taller_armas.sincronizar()
    assert sum(p.j.taller_armas.stock.values()) == 4
    arm["armas"] = 0                                              # la redada
    p.sis.taller_armas.sincronizar()
    assert not p.j.taller_armas.stock


# ---------------------------------------------------------------------- los ascensos
def test_quien_no_cabe_espera_y_se_le_puede_contentar(robot):
    p = robot.nueva_partida()
    fichas = _banda(p, 3)
    for f in fichas:
        f["meritos"], f["lealtad"] = 40, 80
    fichas[0]["rango"] = "lugarteniente"
    fichas[1]["rango"] = "capo"
    fichas[2]["rango"] = "capo"                                   # con tres, no cabe ningún capo más ni otro lugarteniente
    p.j.banda = 3
    esperan = p.sis.ascensos.esperan()
    assert esperan and all(r["id"] in ("lugarteniente", "capo") for _, r, _ in esperan)
    f = esperan[0][0]
    sueldo = p.bp_sueldo(f)
    p.sis.ascensos.dar_grado(f)
    assert p.bp_sueldo(f) > sueldo and p.sis.ascensos.grado_txt(f)
    p.sis.ascensos.prometer(f)
    assert str(f["id"]) in p.j.ascensos.promesa


# ---------------------------------------------------------------------- el banco
def test_los_intereses_van_por_tramos_con_tope(robot):
    p = robot.nueva_partida()
    AJ = banco_intereses.AJ
    assert banco_intereses.interes(p, 10000, 0) == int(10000 * AJ("tasa_1") / 100)
    sin_tope = int(AJ("tramo_1") * AJ("tasa_1") / 100 + (AJ("tramo_2") - AJ("tramo_1")) * AJ("tasa_2") / 100)
    assert banco_intereses.interes(p, 100_000_000, 0) == sin_tope < AJ.entero("tope_dia")      # lo que pasa del segundo tramo no da nada
    assert banco_intereses.interes(p, 100_000_000, 90) == AJ.entero("tope_dia")               # con mucho prestigio, hasta el tope
    p.cfg["intereses_banco"] = "generosos"
    assert banco_intereses.interes(p, 100_000_000, 0) == 500_000
    p.cfg["intereses_banco"] = "no"
    assert banco_intereses.interes(p, 100_000, 0) == 0
    p.cfg["intereses_banco"] = "realistas"
    p.j.banco, p.j.ciudadania = 1_000_000, 90
    p.cobrar_banco()
    assert p.j.banco == 1_000_000 + AJ.entero("tope_dia")
