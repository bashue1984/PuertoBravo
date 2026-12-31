"""La misma ciudad desde el ayuntamiento, la calle y una partida que se vuelve a abrir."""
from ayudas import elegir, al_juego
from juego import conservacion_urbana as CU, menus_partidas as MP, menus_trucos as MT, trucos as T
from juego import menus_alcaldia as MA, menus_conservacion as MC
from juego.combate_interiores import Recinto
from juego import estado_redes as ER, redes_urbanas as R, servicios_urbanos as SU
from pruebas.test_182_trucos import _partida
from pruebas.test_184_alcalde import _alcalde, _partida as candidato, PB
from pruebas.test_navegacion_interiores import colocar


def test_viales_e_inmuebles_desde_plantas_permanentes(robot):
    p = _partida(robot)
    entrada = colocar(p, "lyons_entrada")
    ciudad = p.mundo
    viales, inmuebles = list(CU.viales(p)), CU.inmuebles(p)
    assert viales and inmuebles
    punto = ER.punto(p, "linea")
    p.mundo = Recinto(ciudad, entrada)
    assert CU._exterior(p) is ciudad and ER.punto(p, "linea", exterior=True) == punto
    p.mundo = ciudad
    for ident in ("lyons_wimpy", "lyons_comedor"):
        lugar = colocar(p, ident)
        planta = p.mundo
        assert planta.tipo == "interior" and planta.localidad == ciudad.id
        assert list(CU.viales(p)) == viales and CU.inmuebles(p) == inmuebles
        assert ER.punto(p, "linea", exterior=True) == punto
        assert p.mundo is planta and p.pos() == (lugar.x, lugar.y)


def test_un_billon_efectivo_y_guardado(robot):
    p = _partida(robot)
    p.j.dinero = 17
    banco = p.j.banco
    MT.menu_categoria(p, next(c for c in T.categorias_con_trucos() if c["id"] == "dinero"))
    elegir(robot, "Dar un billón")
    assert p.j.dinero == 1_000_000_000_017 and p.j.banco == banco
    assert "1000000000017" in str(robot.dicho()).replace(".", "").replace(",", "").replace(" ", "")
    al_juego(robot)
    assert p.pagar(29)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    q = p.app.partida
    assert q.j.dinero == 999_999_999_988 and q.j.banco == banco
    q.truco_hacer("dar_billon")
    assert q.j.dinero == 1_999_999_999_988
    q.cfg["permitir_trucos"] = False
    q.truco_hacer("dar_billon")
    assert q.j.dinero == 1_999_999_999_988


def test_desgaste_con_y_sin_cuadrilla(robot):
    p = _partida(robot, cuadrilla_urbana=False, fenomenos_locales=False, fauna_poblados=False)
    casa = next(l for l in CU.inmuebles(p) if l.tipo == "casa")
    SU.dia(p)
    p.dia += 2
    SU.dia(p)
    vida = CU.salud(p, casa.id)
    assert 0 < vida < 100
    SU.dia(p)
    assert CU.salud(p, casa.id) == vida
    p.dia += 120
    SU.dia(p)
    assert not CU.abierto(p, casa.id) and not CU.abierto(p, "centralita")
    p.cfg["cuadrilla_urbana"] = True
    p.dia += 1
    SU.dia(p)
    assert CU.datos(p)["intervenciones"] > 0


def test_titulo_municipal_y_trucos_locales(robot):
    p = candidato(robot)
    p.cfg["permitir_trucos"] = True
    assert not MC.comprar(p)
    assert p.j.dinero == 200000
    l = _alcalde(p, PB)
    tesoro = l.get("arcas")
    MA.menu_presupuesto(p, PB)
    elegir(robot, "Conservación y obras")
    elegir(robot, "Comprar este mapa")
    elegir(robot, "Volver sin comprar")
    assert p.j.dinero == 200000
    elegir(robot, "Comprar este mapa")
    elegir(robot, "Confirmar compra")
    assert p.j.dinero == 50000 and l.get("arcas") == tesoro
    assert not MC.comprar(p) and p.j.dinero == 50000
    assert CU.desgaste(p, "linea", 150, "persona") == 100
    assert not R.red_publica(p, "luz")
    elegir(robot, "Evitar todo deterioro")
    assert CU.protegida(p) and R.red_publica(p, "luz") and not CU.renovable(p)
    for causa in ("vehiculo", "persona", "fauna", "uso", "desastre"):
        assert not CU.desgaste(p, "linea", 60, causa)
    elegir(robot, "Energía renovable ilimitada")
    assert CU.renovable(p) and p.trucos_marcada()
    al_juego(robot)
    assert MP.escribir_ranura(p, "1") and MP.cargar(p.app, "1")
    q = p.app.partida
    assert CU.protegida(q) and CU.renovable(q)
    d = CU.datos(q)
    otro = q.mapas["villaseca"]
    original = q.mundo
    q.mundo = otro
    assert not CU.protegida(q) and not CU.renovable(q)
    q.mundo = original
    q.cfg["permitir_trucos"] = False
    assert d["propiedad"] and not CU.protegida(q) and not CU.renovable(q)
    CU.dia(q)
    assert CU.salud(q, "linea") < 100


def test_precio_y_reparacion_manual_sin_teletransporte(robot):
    p = _partida(robot, trucos=False)
    d = CU.datos(p)
    p.teletransportar(*ER.punto(p, "nudo"))
    CU.desgaste(p, "nudo", 100, "vehiculo")
    dinero = p.j.dinero
    SU.abrir(p)
    elegir(robot, "Conservación y obras")
    elegir(robot, "Reparaciones pendientes")
    elegir(robot, "Fuera de servicio")
    elegir(robot, "Reparar en persona")
    assert CU.salud(p, "nudo") == 100 and p.j.dinero == dinero
    assert not d["causas"]
    al_juego(robot)
    p.j.dinero = 500
    CU.desgaste(p, "linea", 31, "vehiculo")
    CU.desgaste(p, "centralita", 42, "persona")
    MC.contratar(p, ["linea", "centralita"], 1)
    assert p.j.dinero == 500 and CU.salud(p, "linea") == 69
    SU.abrir(p)
    elegir(robot, "Conservación y obras")
    elegir(robot, "Pagar de mi bolsillo")
    assert p.j.dinero == 354 and not d["estado"]


def test_distintas_cuentas_y_causas(robot):
    p = candidato(robot)
    l = _alcalde(p, PB)
    l["arcas"] = 800
    p.j.dinero = 200
    CU.desgaste(p, "calzada", 30, "vehiculo")
    MC.contratar(p, ["calzada"], 60, municipal=True)
    assert p.j.dinero == 200 and l["arcas"] == 740
    CU.estampida(p)
    estado = CU.datos(p)["estado"]
    assert len(estado) == 1 and 88 in estado.values()
    CU.estampida(p)
    assert len(estado) == 1 and 88 in estado.values()
    aprobacion = p.alc_aprobacion(PB)
    MC.contratar(p, list(estado), 24)
    assert p.j.dinero == 176 and l["arcas"] == 740 and p.alc_aprobacion(PB) >= aprobacion
    assert not estado
    p.cfg["danos_urbanos"] = False
    assert not CU.desgaste(p, "calzada", 30, "persona")
    p.cfg["conservacion_urbana"] = False
    assert not CU.desgaste(p, "calzada", 30, "uso")
    assert not MC.comprar(p)


def test_no_se_oculta_ninguna_instalacion(robot):
    p = _partida(robot)
    items = list(MC.catalogo(p))
    claves = dict(items)
    assert len(claves) == len(items)
    assert set(CU.redes(p) + list(CU.OCIO)) <= claves.keys()
    assert all(CU.edif(l.id) in claves for l in CU.inmuebles(p))
    assert len([k for k in claves if k.startswith("via_")]) == p.mundo.NX + p.mundo.NY
    assert all(k in CU.activos(p) for k in claves)
