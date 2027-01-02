"""El patio de tus casas (patio_casa.py), y quitar de una casa los muebles y el laboratorio (venta_casa.py)."""
import json

import pytest

from juego import config, cultivo, laboratorio, menus_juego, sistemas, venta_casa
from juego import patio_casa as PC
from juego import trabajos_mundo as TM
from juego.estado_tiendas_casa import EstadoPatioCasa
from pruebas.ayudas import al_juego, elegir, partida, texto
from pruebas.ayudas.menus import cambiar_opcion


def _casa(robot, **cfg):
    p = partida(robot, dinero=20000, **cfg)
    casa = p.lugares["casa_abuela"]
    if casa.id not in p.j.propiedades:
        p.j.propiedades.append(casa.id)
    p.j.x, p.j.y = casa.x, casa.y
    p.lluvia = False
    return p, casa, p.sis.patio_casa


def _dias(p, n):
    for _ in range(n):
        p.dia += 1
        p.sis.patio_casa._al_dia(p.dia)


def _textos(robot):
    return [texto(o) for o in robot.app.pila[-1].opciones]


def _de_temporada(p):
    pt = p.sis.patio_casa
    return next(h for h, _ in pt.cultivos() if TM.estacion(p) in h["siembra"] and TM.estacion(p) in cultivo.estaciones_crece(h) and h["dias"] <= 7)


@pytest.mark.parametrize("genero", ["h", "m"])
def test_se_prepara_se_planta_se_riega_y_la_cosecha_va_a_la_bolsa(robot, genero):
    p, casa, pt = _casa(robot)
    p.j.genero = genero
    assert config.POR_DEFECTO["patio_casa"] == "normal"
    menus_juego.lugar(p, casa)
    dinero = p.j.dinero
    elegir(robot, "Preparar el patio de la casa")
    assert p.j.dinero == dinero - PC.AJ.entero("precio") and len(pt.bancales(casa)) == PC.AJ.entero("bancales")
    h = _de_temporada(p)
    elegir(robot, "Bancal 1: vacío")
    elegir(robot, h["nombre"] + ": semilla")
    assert pt.bancales(casa)[0]["cultivo"] == h["id"] and "Siembras" in robot.dicho()
    for _ in range(h["dias"]):
        elegir(robot, "Regar y quitar las malas hierbas")
        _dias(p, 1)
    assert "para coger" in robot.dicho() and pt.bancales(casa)[0]["salud"] == 100
    antes = p._total(p.encima())
    elegir(robot, "Bancal 1")
    assert p._total(p.encima()) == antes + max(1, int(h["kg"] * PC.AJ("cosecha_pct") / 100)) and pt.bancales(casa)[0]["cultivo"] is None
    assert "[" not in robot.dicho()[-800:]
    al_juego(robot)


def test_sin_regar_se_seca_y_en_facil_se_riega_solo(robot):
    p, casa, pt = _casa(robot)
    pt.preparar(casa)
    h = _de_temporada(p)
    pt.sembrar(casa, 0, h)
    pt.bancales(casa)[0]["salud"] = 12.0
    dia = p.dia
    _dias(p, 12)
    assert pt.bancales(casa)[0]["cultivo"] is None and "se ha secado un bancal" in robot.dicho()
    p.cfg["patio_casa"], p.dia = "facil", dia                     # el mismo día, en la misma estación
    pt.sembrar(casa, 0, h)
    _dias(p, h["dias"])
    assert pt.bancales(casa)[0]["salud"] == 100 and cultivo.lista(pt.bancales(casa)[0], h, p.dia)


def test_lo_que_no_cabe_en_la_bolsa_se_queda_en_el_bancal(robot):
    p, casa, pt = _casa(robot, patio_casa="facil")
    pt.preparar(casa)
    h = max((h for h, _ in pt.cultivos()), key=lambda x: x["kg"])
    pt.bancales(casa)[0] = {"cultivo": h["id"], "siembra": p.dia - h["dias"], "salud": 100.0, "agua": 100.0, "hierba": 0.0}
    hay = int(h["kg"] * PC.AJ("cosecha_pct") / 100)
    prod = p.producto("huevos")
    p._meter(p.j.encima, p._lote_de(prod, p.encima_cabe() - 1))
    pt.coger(casa, 0)
    assert p.encima_cabe() == 0 and pt.bancales(casa)[0]["quedan"] == hay - 1
    pt.coger(casa, 0)
    assert "Guárdala antes" in robot.dicho() and pt.bancales(casa)[0]["quedan"] == hay - 1
    p.j.encima.clear()
    pt.coger(casa, 0)
    assert p._total(p.encima()) == hay - 1 and pt.bancales(casa)[0]["cultivo"] is None


def test_las_gallinas_ponen_si_comen_y_sin_grano_no_les_pasa_nada(robot):
    p, casa, pt = _casa(robot)
    pt.preparar(casa)
    pt.menu(casa)
    elegir(robot, "Montar un gallinero")
    for _ in range(2):
        elegir(robot, "Comprar una gallina")
    _dias(p, 2)
    assert pt.patio(casa)["huevos"] == 0 and robot.dicho().count("se han quedado sin grano") == 1      # se avisa una vez, no cada día
    elegir(robot, "Echar grano a las gallinas", refrescar=True)
    _dias(p, 3)
    assert pt.patio(casa)["huevos"] == 6 and pt.gallinas(casa) == 2
    elegir(robot, "Coger los huevos: hay 6", refrescar=True)
    assert pt.patio(casa)["huevos"] == 0 and any(x["id"] == "huevos" and x["n"] == 1 for x in p.encima())
    elegir(robot, "Darle las gallinas a un vecino")
    assert texto(robot.app.pila[-1].opciones[0]).startswith("No")
    elegir(robot, "Sí, que se las lleve")
    assert pt.gallinas(casa) == 0 and pt.patio(casa)["gallinero"]


def test_sentarse_sube_el_animo_una_vez_al_dia_y_mas_con_flores(robot):
    p, casa, pt = _casa(robot)
    pt.preparar(casa)
    pt.poner_flores(casa)
    p.j.animo = 40
    pt.descansar(casa)
    pt.descansar(casa)
    assert p.j.animo == 40 + PC.AJ.entero("animo_patio") + PC.AJ.entero("animo_flores")


def test_se_desmonta_preguntando_y_se_puede_volver_a_preparar(robot):
    p, casa, pt = _casa(robot)
    menus_juego.lugar(p, casa)
    elegir(robot, "Preparar el patio de la casa")
    dinero = p.j.dinero
    elegir(robot, "Desmontar el patio")
    elegir(robot, "No, déjalo como está")
    assert pt.patio(casa) is not None and p.j.dinero == dinero
    elegir(robot, "Desmontar el patio")
    elegir(robot, "Sí, desmontarlo")
    assert pt.patio(casa) is None and p.j.dinero == dinero + int(PC.AJ("precio") * PC.AJ("desmontar_pct") / 100)
    assert any(t.startswith("Preparar el patio") for t in map(texto, pt.opciones_casa(casa)))


def test_con_no_o_alquilada_se_queda_quieto_y_al_perder_la_casa_se_va(robot):
    p, casa, pt = _casa(robot)
    pt.preparar(casa)
    h = _de_temporada(p)
    pt.sembrar(casa, 0, h)
    faltan = cultivo.faltan(pt.bancales(casa)[0], h, p.dia)
    c = cambiar_opcion(robot, "patio_casa", deshacer=False)
    assert c.antes == "normal" and c.despues == "no" and "que es lo de serie" in c.ayuda
    assert pt.opciones_casa(casa) == []
    _dias(p, 4)
    assert cultivo.faltan(pt.bancales(casa)[0], h, p.dia) == faltan and pt.bancales(casa)[0]["agua"] == 100
    p.cfg["patio_casa"] = "normal"
    p.j.propiedades.remove(casa.id)
    _dias(p, 1)
    assert p.j.patio_casa.casas == {}


def test_se_guarda_con_la_partida_y_en_un_servidor_no_sale(robot, monkeypatch):
    p, casa, pt = _casa(robot)
    pt.preparar(casa)
    guardado = json.loads(json.dumps(p.j.a_dict()))
    p.j.patio_casa = EstadoPatioCasa()
    p.j.patio_casa.de_dict(guardado)
    assert len(pt.bancales(casa)) == PC.AJ.entero("bancales") and pt.opciones_casa(casa)
    monkeypatch.setattr(p, "en_servidor", True, raising=False)
    assert pt.opciones_casa(casa) == [] and venta_casa.lo_que_dan(p, 600, "muebles_pct") == 0


# ====================================================================== quitar muebles y el laboratorio
def test_un_mueble_se_quita_preguntando_y_te_dan_una_parte(robot):
    p, casa, _ = _casa(robot)
    sofa = next(m for m in sistemas.MUEBLES if m[0] == "sofa")
    p.j.muebles[casa.id] = ["sofa", "cama"]
    menus_juego.lugar(p, casa)
    elegir(robot, "Amueblar la casa")
    dinero = p.j.dinero
    elegir(robot, sofa[2])
    elegir(robot, "No, déjalo como está")
    assert "sofa" in p.j.muebles[casa.id] and p.j.dinero == dinero
    elegir(robot, sofa[2])
    elegir(robot, "Sí, quitarlo")
    assert p.j.muebles[casa.id] == ["cama"] and p.j.dinero == dinero + int(sofa[3] * venta_casa.AJ("muebles_pct") / 100)
    assert any(t.startswith(f"{sofa[2]}: {sofa[3]} euros") for t in _textos(robot))      # y se puede volver a comprar


def test_el_laboratorio_se_desmonta_y_se_vuelve_a_montar(robot):
    p, casa, _ = _casa(robot, contenido_adulto=True)
    p.modo_adulto = lambda: True
    p.j.laboratorios.append(casa.id)
    p.j.material = 3
    menus_juego.lugar(p, casa)
    dinero = p.j.dinero
    elegir(robot, "Desmontar el laboratorio")
    elegir(robot, "Sí, quitarlo")
    assert casa.id not in p.j.laboratorios and p.j.material == 3 and p.j.dinero > dinero
    assert any(t.startswith("Montar un laboratorio") for t in _textos(robot))
    assert p.j.dinero - dinero < laboratorio.PRECIO_LAB                       # quitarlo y ponerlo no da dinero


# ---------------------------------------------------------------------- los gallos, los pollitos y el gallinero ampliado
class _Azar:
    """Un azar que siempre sale: la clueca se pone, nacen los más posibles y sale gallo una vez sí y otra no."""
    def __init__(self, *tiradas):
        self.tiradas = list(tiradas)

    def random(self):
        return self.tiradas.pop(0) if self.tiradas else 0.0

    def randint(self, a, b):
        return b


def _gallinero(robot, **cfg):
    p, casa, pt = _casa(robot, **cfg)
    pt.preparar(casa)
    pt.poner_gallinero(casa)
    pt.patio(casa)["grano"] = 1000
    return p, casa, pt


def test_el_gallinero_se_amplia_dos_veces(robot):
    p, casa, pt = _gallinero(robot)
    for _ in range(8):
        pt.comprar_gallina(casa)
    assert pt.gallinas(casa) == 6 == pt.caben(casa)
    menus_juego.lugar(p, casa)
    elegir(robot, "El patio:")
    dinero = p.j.dinero
    elegir(robot, "Ampliar el gallinero")
    assert pt.caben(casa) == 12 and p.j.dinero == dinero - PC.AJ.entero("ampliar_precio_1")
    elegir(robot, "Comprar un gallo")
    elegir(robot, "Ampliar el gallinero")
    assert pt.caben(casa) == 20 and pt.gallos(casa) == 1 and pt.aves(casa) == 7
    assert not [t for t in _textos(robot) if "Ampliar el gallinero" in t]
    al_juego(robot)


def test_con_gallo_nacen_pollitos_y_crecen(robot, monkeypatch):
    p, casa, pt = _gallinero(robot)
    monkeypatch.setattr(PC.TM, "estacion", lambda p: "primavera")
    pt.patio(casa).update(gallinas=2, gallos=1)
    pt._dia_cria(casa, True, _Azar())
    dias = pt.patio(casa)["clueca"]
    assert dias == PC.AJ.entero("incubar_dias") and "clueca" in robot.dicho()
    pt._dia_cria(casa, False, _Azar())
    assert pt.patio(casa)["clueca"] == dias                       # sin grano no avanza
    for _ in range(dias):
        pt._dia_cria(casa, True, _Azar())
    assert len(pt.pollitos(casa)) == 3 and pt.aves(casa) == 6      # cuatro serían más de los que caben
    pt.patio(casa)["pollitos"] = [1, 1, 5]
    pt._dia_cria(casa, True, _Azar(0.1, 0.9))
    assert (pt.gallinas(casa), pt.gallos(casa), pt.pollitos(casa)) == (3, 2, [4])


@pytest.mark.parametrize("cria,estacion,nace", [("normal", "invierno", False), ("facil", "invierno", True), ("no", "primavera", False)])
def test_la_cria_segun_la_opcion_y_la_estacion(robot, monkeypatch, cria, estacion, nace):
    p, casa, pt = _gallinero(robot, patio_cria=cria)
    monkeypatch.setattr(PC.TM, "estacion", lambda p: estacion)
    pt.patio(casa).update(gallinas=2, gallos=1)
    pt._dia_cria(casa, True, _Azar())
    assert bool(pt.patio(casa).get("clueca")) is nace
    pt.patio(casa).update(gallos=0, clueca=0)
    pt._dia_cria(casa, True, _Azar())
    assert not pt.patio(casa).get("clueca")                       # sin gallo, nunca


@pytest.mark.parametrize("canto,canta,queja", [("normal", True, True), ("sin_quejas", True, False), ("no", False, False)])
def test_el_canto_y_las_quejas(robot, monkeypatch, canto, canta, queja):
    p, casa, pt = _gallinero(robot, patio_gallo=canto)
    pt.patio(casa)["gallos"] = 1
    sonidos = []
    monkeypatch.setattr(p, "son", lambda n, *a, **k: sonidos.append(n))
    p.eventos.emitir("hora", hora=5)
    assert "gallo" not in sonidos
    p.eventos.emitir("hora", hora=6)
    assert ("gallo" in sonidos) is canta
    sonidos.clear()
    p.j.x += 5000
    p.eventos.emitir("hora", hora=6)
    assert "gallo" not in sonidos
    monkeypatch.setattr(PC, "_AZAR", _Azar())
    pt._dia_gallinas(casa)
    dicho = robot.dicho()
    assert ("se queja del gallo" in dicho or "Ese gallo" in dicho) is queja


def test_un_patio_de_la_1_8_10_sigue_valiendo(robot):
    p, casa, pt = _casa(robot)
    viejo = {"bancales": [{"cultivo": None}], "gallinero": True, "gallinas": 4, "huevos": 3, "grano": 8, "flores": False}
    p.j.patio_casa.de_dict({"patios_casas": {casa.id: viejo}, "patio_descanso": 0})
    menus_juego.lugar(p, casa)
    elegir(robot, "El patio:")
    assert pt.aves(casa) == 4 and pt.caben(casa) == 6 and pt.dias_de_grano(casa) == 2
    _dias(p, 1)
    assert pt.patio(casa)["huevos"] == 7 and pt.patio(casa)["grano"] == 4
    al_juego(robot)
