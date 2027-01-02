"""Las secciones del editor en árbol (editor/arbol_secciones.py y selector_secciones.py): que no se quede ninguna fuera, la
búsqueda, el teclado en las dos vistas y lo que se recuerda de una vez para otra."""
import fnmatch
import json

import pytest

from editor import arbol_secciones as A, preferencias
from editor.esquema import SECCIONES

NUMERO = {x[0]: n for n, x in enumerate(SECCIONES)}


@pytest.fixture(scope="module")
def wxapp():
    wx = pytest.importorskip("wx")
    app = wx.App(False)
    wx.HelpProvider.Set(wx.SimpleHelpProvider())
    yield app


@pytest.fixture
def archivo(monkeypatch, tmp_path):
    ruta = tmp_path / "config" / "editor.json"
    monkeypatch.setattr(preferencias, "_ruta", lambda: str(ruta))
    return ruta


def _ventana(archivo, **pref):
    from editor.ventana import VentanaEditor
    preferencias.guardar(dict(preferencias.DE_SERIE, **pref))
    return VentanaEditor()


def _cerrar(v):
    v.mod.modificado = False
    v.Close()


# ---------------------------------------------------------------- el reparto
def test_todas_las_secciones_estan_una_sola_vez():
    numeros = [n for _, subs in A.arbol(SECCIONES) for _, ns in subs for n in ns]
    assert sorted(numeros) == list(range(len(SECCIONES)))


def test_cada_seccion_tiene_su_sitio_escrito_y_ninguno_sobra():
    enteras, patrones = A._donde()
    sin_sitio = [k for k in NUMERO if k not in enteras and not any(fnmatch.fnmatchcase(k, p) for p, _ in patrones)]
    assert not sin_sitio, f"Pon estas secciones en GRUPOS de editor/arbol_secciones.py: {sin_sitio}"
    assert not [k for k in enteras if k not in NUMERO] and not [p for p, _ in patrones if not fnmatch.filter(NUMERO, p)]
    escritas = [k for _, subs in A.GRUPOS for _, claves in subs for k in claves.split() if "*" not in k]
    assert len(escritas) == len(set(escritas))


def test_una_seccion_nueva_sale_con_la_de_su_tema():
    nuevas = list(SECCIONES)
    nuevas.insert(NUMERO["misiones"] + 1, ("zz_nueva", "Nueva", "mision"))
    donde = {nuevas[n][0]: (g, s) for g, subs in A.arbol(nuevas) for s, ns in subs for n in ns}
    assert donde["zz_nueva"] == donde["misiones"]


def test_buscar_sin_tildes_por_nombre_grupo_o_identificador():
    assert A.buscar(SECCIONES, "VEHICULOS barcos")[0] == NUMERO["vehiculos"]
    assert A.buscar(SECCIONES, "misiones")[0] == NUMERO["misiones"]
    assert NUMERO["jueces"] in A.buscar(SECCIONES, "justicia carcel") and NUMERO["jueces"] not in A.buscar(SECCIONES, "zapatos")
    assert NUMERO["peinados"] in A.buscar(SECCIONES, "peinados")
    assert A.buscar(SECCIONES, "xyzzy") == [] and len(A.buscar(SECCIONES, "  ")) == len(SECCIONES)


# ---------------------------------------------------------- las preferencias
def test_preferencias_de_serie_guardadas_y_danadas(archivo):
    assert preferencias.leer() == {"vista_secciones": "lista", "grupos_abiertos": [], "seccion": ""}
    assert preferencias.guardar({"vista_secciones": "arbol", "grupos_abiertos": ["misiones"], "seccion": "armas"})
    assert preferencias.leer() == {"vista_secciones": "arbol", "grupos_abiertos": ["misiones"], "seccion": "armas"}
    archivo.write_text("{roto", encoding="utf-8")
    assert preferencias.leer()["vista_secciones"] == "lista"
    archivo.write_text(json.dumps({"vista_secciones": "rara", "grupos_abiertos": 3}), encoding="utf-8")
    assert preferencias.leer() == preferencias.DE_SERIE


# ------------------------------------------------------------------ ventanas
def test_de_serie_la_lista_de_siempre(wxapp, archivo):
    import wx
    from editor.ventana import VentanaEditor
    v = VentanaEditor()
    try:
        assert isinstance(v.secciones, wx.ListBox) and v.secciones.GetCount() == len(SECCIONES) and v.secciones.GetSelection() == 0
        assert all(not i.IsEnabled() for i in v.solo_arbol) and v.vistas["lista"].IsChecked()
    finally:
        _cerrar(v)


@pytest.mark.parametrize("vista", preferencias.VISTAS)
def test_teclado_correcto_en_las_dos_vistas(wxapp, archivo, vista):
    from editor.accesibilidad.revision_teclado import afirmar_teclado_correcto
    from editor.selector_secciones import DialogoBuscarSeccion
    v = _ventana(archivo, vista_secciones=vista)
    try:
        afirmar_teclado_correcto(v)
        assert v.secciones.GetHelpText()
        d = DialogoBuscarSeccion(v)
        afirmar_teclado_correcto(d)
        d.Destroy()
    finally:
        _cerrar(v)


def test_arbol_nativo_con_sus_niveles(wxapp, archivo):
    import wx
    v = _ventana(archivo, vista_secciones="arbol")
    try:
        a = v.secciones
        assert type(a) is wx.TreeCtrl                                     # el control de Windows, no uno dibujado
        hoja = a.GetSelection()
        assert a.GetItemText(hoja) == SECCIONES[0][1]
        subgrupo = a.GetItemParent(hoja)
        grupo = a.GetItemParent(subgrupo)
        assert a.GetItemParent(grupo) == a.GetRootItem() and a.IsExpanded(grupo) and a.IsExpanded(subgrupo)
        v.selector.elegir(NUMERO["misiones"])
        assert v.selector.elegida == NUMERO["misiones"] and v.panel_elementos.nombre_esq == "mision"
        assert "Misiones" in v.panel_elementos.etiqueta.GetLabel()
        a.SelectItem(a.GetItemParent(a.GetSelection()))                   # pasar por un grupo no cambia lo que se edita
        assert v.selector.elegida == NUMERO["misiones"] and v.panel_elementos.nombre_esq == "mision"
        hoja = v.selector._hojas[NUMERO["armas"]]
        a.SelectItem(hoja)
        assert v.panel_elementos.nombre_esq == "arma"
        v.selector.abrir_todo(False)
        assert not any(a.IsExpanded(r) for r in v.selector._ramas.values()) and v.selector.elegida == NUMERO["armas"]
        v.selector.abrir_todo(True)
        assert all(a.IsExpanded(r) for r in v.selector._ramas.values())
    finally:
        _cerrar(v)


def test_intro_en_un_grupo_lo_abre_y_lo_cierra(wxapp, archivo):
    import wx
    v = _ventana(archivo, vista_secciones="arbol")
    try:
        a, rama = v.secciones, v.selector._ramas["+misiones"]
        for abierto in (True, False):
            e = wx.TreeEvent(wx.wxEVT_TREE_ITEM_ACTIVATED, a, rama)
            a.GetEventHandler().ProcessEvent(e)
            assert a.IsExpanded(rama) is abierto
    finally:
        _cerrar(v)


def test_se_recuerda_la_vista_lo_abierto_y_la_seccion(wxapp, archivo):
    v = _ventana(archivo)
    v.selector.elegir(NUMERO["misiones"])
    v.poner_vista("arbol")                                               # al cambiar de vista sigue en la misma sección
    assert v.selector.elegida == NUMERO["misiones"] and v.secciones.GetItemText(v.secciones.GetSelection()) == "Misiones"
    assert all(i.IsEnabled() for i in v.solo_arbol)
    v.selector.abrir_todo(False)
    v.secciones.Expand(v.selector._ramas["+vehiculos"])
    v.selector.elegir(NUMERO["armas"])
    _cerrar(v)
    otra = _ventana_guardada()
    try:
        abiertos = {k for k, r in otra.selector._ramas.items() if otra.secciones.IsExpanded(r)}
        assert otra.selector.elegida == NUMERO["armas"] and otra.panel_elementos.nombre_esq == "arma"
        assert "+vehiculos" in abiertos and "+misiones" not in abiertos
        otra.poner_vista("lista")
        assert otra.secciones.GetSelection() == NUMERO["armas"] and otra.secciones.GetCount() == len(SECCIONES)
        assert preferencias.leer()["vista_secciones"] == "lista"
    finally:
        _cerrar(otra)


def _ventana_guardada():
    from editor.ventana import VentanaEditor
    return VentanaEditor()


def test_buscar_en_la_ventana(wxapp, archivo):
    import wx
    from editor.selector_secciones import DialogoBuscarSeccion
    marco = wx.Frame(None)
    d = DialogoBuscarSeccion(marco)
    assert d.lista.GetCount() == len(SECCIONES)
    d.texto.SetValue("misiones")
    assert d.elegida() == NUMERO["misiones"] and "Misiones e historia" in d.lista.GetString(0)
    d.texto.SetValue("xyzzy")
    assert d.elegida() is None and not d.boton.IsEnabled()
    d.Destroy()
    marco.Destroy()
