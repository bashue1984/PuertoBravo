"""El editor de mods: la pestaña «Descubrir y viajar» de una localidad y lo que F5 dice de las que no se pueden alcanzar
(editor/esquema_localidades.py y editor/comprobar_localidades.py)."""
import copy

import pytest

import test_localidades_ocultas as T
from editor import modelo
from editor.esquema import ESQUEMAS, SECCIONES


@pytest.fixture(scope="module")
def cat():
    return modelo.Catalogo()


def _frases(cat, cambia=None):
    crudo = copy.deepcopy(T._mod())
    if cambia:
        cambia({m["id"]: m for m in crudo["mapas"]}, {m["id"]: m for m in crudo["misiones"]}, crudo)
    errores, avisos = modelo.comprobar(modelo.Mod.desde_crudo(crudo), cat)
    return [t for t in errores if "pz_" in t], [t for t in avisos if "Localidades y mapas" in t]


def test_los_campos_van_y_vuelven_y_las_frases_estan_en_el_editor(cat):
    crudo = T._mod()
    vuelta = modelo.Mod.desde_crudo(crudo).crudo()
    for a, b in zip(crudo["mapas"], vuelta["mapas"]):
        assert {k: a.get(k) for k in ("oculta_hasta", "conexiones_modo", "conexiones")} == {k: b.get(k) for k in ("oculta_hasta", "conexiones_modo", "conexiones")}
    assert [x[2] for x in SECCIONES if x[0] == "localidades_mods"] == ["ajuste_localidades_mods"]
    from juego import localidades_mods as LM
    assert set(LM.AJ._l) == {c["k"] for c in ESQUEMAS["ajuste_localidades_mods"]["campos"]} - {"id"}


def test_el_mod_bien_hecho_no_da_errores(cat):
    errores, avisos = _frases(cat)
    assert not errores, errores
    assert not any("no se puede llegar" in t for t in avisos), avisos


def test_una_localidad_a_la_que_no_se_llega_nunca_es_un_error_y_dice_por_que(cat):
    def dentro(ma, mi, _):
        ma["pz_aldea"]["oculta_hasta"] = "pz2"
    errores, _ = _frases(cat, dentro)
    assert any("pz_aldea" in t and "«La plaza»" in t and "antes de llegar" in t for t in errores)

    def cerrada(ma, mi, _):
        ma["pz_isla"]["conexiones"] = []
    errores, _ = _frases(cat, cerrada)
    assert any("pz_isla" in t and "conexiones que has elegido no lo dejan" in t for t in errores)

    def sin_nada(ma, mi, crudo):
        ma["pz_cala"].update(conexiones_modo="todas", lugares=[{"id": "pz_ca_plaza", "nombre": "Plaza", "tipo": "monumento", "bloque": [0, 0], "lado": "N", "pos": 20}])
        crudo["lugares"] = [l for l in crudo["lugares"] if l.get("a_mapa") != "pz_cala"]
    errores, avisos = _frases(cat, sin_nada)
    assert not any("pz_cala" in t and "llegar" in t for t in errores)                        # sin reglas propias, solo se avisa
    assert any("pz_cala" in t and "no lleva a ella ninguna carretera" in t for t in avisos)


def test_avisa_de_las_conexiones_sin_camino_y_de_las_que_la_otra_no_deja(cat):
    def f(ma, mi, _):
        ma["pz_isla"]["conexiones"][0]["medios"] = ["barco", "avion"]
        ma["pz_isla"]["conexiones"].append({"mapa": "mar"})
        ma["pz_cala"].update(conexiones_modo="solo", conexiones=[{"mapa": "puerto_bravo", "medios": ["carretera"]}])
    _, avisos = _frases(cat, f)
    assert any("pz_isla" in t and "en avión, pero hace falta un aeropuerto" in t for t in avisos)
    assert any("pz_isla" in t and "no es otra localidad" in t for t in avisos)
    assert any("pz_isla" in t and "Cala Sola no lo deja en sus conexiones" in t for t in avisos)


def test_avisa_de_una_mision_que_no_vale_para_descubrirla(cat):
    def f(ma, mi, _):
        mi["pz1"].update(si_clave="trato", repetible=True)
        mi["pz1"]["pasos"].append({"tipo": "ir", "lugar": "pz_al_plaza", "texto": "Ve."})
    _, avisos = _frases(cat, f)
    assert any("nunca cuenta como acabada" in t for t in avisos)
    assert any("según lo que se decida" in t for t in avisos)
    assert any("se descubrirá al llegar a ese paso" in t for t in avisos)


def test_cambiar_el_identificador_de_una_localidad_cambia_tambien_las_conexiones(cat):
    mod = modelo.Mod.desde_crudo(T._mod())
    modelo.renombrar_referencias_mapa(mod, "pz_cala", "pz_otra")
    isla = next(m for m in mod.secciones["mapas"] if m["id"] == "pz_isla")
    assert [x["mapa"] for x in isla["conexiones"]] == ["puerto_bravo", "pz_otra"]


def test_los_mods_de_serie_no_dan_avisos_nuevos(cat):
    import glob
    import os
    from juego import rutas
    for ruta in glob.glob(os.path.join(rutas.MODS, "*.json")):
        avisos, errores = [], []
        from editor import comprobar_localidades
        comprobar_localidades.comprobar(modelo.Mod.cargar(ruta), cat, modelo.empaquetar, errores, avisos)
        assert not errores and not avisos, (ruta, errores, avisos)
