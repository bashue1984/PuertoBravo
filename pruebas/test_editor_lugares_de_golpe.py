"""Añadir muchos lugares de golpe en el editor (editor/lugares_de_golpe.py y su ventana): leer la lista, los errores de cada
línea, que ninguno pise a otro, que el mod quede bien y deshacer."""
import copy
import math

import pytest

from editor import lugares_de_golpe as L, modelo
from juego import mundo as M


@pytest.fixture(scope="module")
def cat():
    return modelo.Catalogo()


@pytest.fixture(scope="module")
def wxapp():
    wx = pytest.importorskip("wx")
    app = wx.App(False)
    wx.HelpProvider.Set(wx.SimpleHelpProvider())
    yield app


def _mod(**secciones):
    mod = modelo.Mod()
    mod.info["id"] = "mi"
    mod.secciones.update(secciones)
    return mod


def _errores(plan):
    return dict(plan.errores)


def _mundo(cat, mod, mapa="puerto_bravo"):
    """La localidad como la monta el juego, con los lugares del mod."""
    crudo = copy.deepcopy(next(m for m in cat.base["mapas"] if m["id"] == mapa))
    crudo["lugares"] += [{k: v for k, v in modelo.empaquetar("lugar", l).items() if k != "mapa"} for l in mod.secciones["lugares"] if l["mapa"] == mapa]
    return M.Mundo(crudo)


# ------------------------------------------------------------- leer la lista
@pytest.mark.parametrize("linea", ["Pan Bueno; tienda; El Centro; Huele bien; precio_litro=2", "Pan Bueno\ttienda\tcentro\tHuele bien", "Pan Bueno | Tienda | el centro | Huele bien",
                                   "Pan Bueno, tienda, EL CENTRO, Huele bien"])
def test_separadores_y_nombres_escritos_de_cualquier_forma(cat, linea):
    plan = L.analizar(linea.replace("; precio_litro=2", "; surtidor=sí; precio_litro=2,5"), "puerto_bravo", cat, _mod())
    assert not plan.errores, plan.errores
    d = plan.nuevos[0].datos
    assert (d["nombre"], d["tipo"], d["desc"], d["id"]) == ("Pan Bueno", "tienda", "Huele bien", "mi_pan_bueno")
    assert "precio_litro" not in linea or d["precio_litro"] == 2.5 and d["surtidor"] is True
    assert "El Centro" in plan.nuevos[0].donde


def test_cabecera_de_hoja_de_calculo_comentarios_y_lineas_vacias(cat):
    texto = "# mis tiendas\n\nlocalidad,tipo,nombre,Descripción,precio\n,casa,La Casona,\"Grande, vieja\",120.000\nCala Brava,tienda,Ultramarinos,,\n"
    plan = L.analizar(texto, "puerto_bravo", cat, _mod())
    assert not plan.errores, plan.errores
    a, b = (x.datos for x in plan.nuevos)
    assert a["desc"] == "Grande, vieja" and a["precio"] == 120000 and a["mapa"] == "puerto_bravo"
    assert b["mapa"] == "cala_brava" and "desc" not in b and [x.linea for x in plan.nuevos] == [4, 5]


def test_la_descripcion_con_comas_no_se_corta(cat):
    d = L.analizar("Pan, tienda, centro, Huele bien, a pan, y a café", "puerto_bravo", cat, _mod()).nuevos[0].datos
    assert d["desc"] == "Huele bien, a pan, y a café"


def test_errores_por_linea_dichos_claramente(cat):
    texto = "\n".join(["Uno; tiendita; centro", "Dos; tienda; barrio inventado", "; tienda", "Cuatro", "Cinco; tienda; 99,1", "Seis; tienda; ; colores=3", "Siete; monumento; ; precio=3",
                       "Ocho; casa; ; precio=mucho", "Nueve; tienda; ; pos=100", "Diez; tienda; ; id=Con Espacios", "Once; tienda; ; id=hospital", "Doce; tienda; ; una; otra", "Trece; tienda; centro"])
    plan = L.analizar(texto, "puerto_bravo", cat, _mod())
    e = _errores(plan)
    assert sorted(e) == list(range(1, 13)) and [x.datos["nombre"] for x in plan.nuevos] == ["Trece"]
    for linea, trozo in ((1, "tiendita"), (2, "El Centro"), (3, "nombre"), (4, "tipo"), (5, "99,1"), (6, "colores"), (7, "Precio"), (8, "mucho"), (9, "72"), (10, "Con Espacios"), (11, "hospital"), (12, "otra")):
        assert trozo in e[linea], (linea, e[linea])
    escrito = L.en_texto(plan, cat, _mod())
    assert "Línea 2: " in escrito and "Trece" in escrito and escrito.index("Línea 1:") < escrito.index("Trece")


def test_archivos_de_texto_en_cualquier_codificacion(tmp_path):
    for n, datos in enumerate(("Panadería; tienda".encode("utf-8-sig"), "Panadería; tienda".encode("cp1252"), "Panadería; tienda".encode("utf-16"))):
        ruta = tmp_path / f"{n}.txt"
        ruta.write_bytes(datos)
        assert L.leer_archivo(str(ruta)).strip() == "Panadería; tienda"
    (tmp_path / "x.xlsx").write_bytes(b"PK\x03\x04\0\0")
    with pytest.raises(ValueError):
        L.leer_archivo(str(tmp_path / "x.xlsx"))


# ------------------------------------------------------------------ colocar
def test_sesenta_lugares_sin_pisarse_y_como_los_ve_el_juego(cat):
    mod = _mod(lugares=[{"id": "mi_ya", "nombre": "Ya estaba", "tipo": "monumento", "mapa": "puerto_bravo", "bloque": [5, 2], "lado": "S", "pos": 36}])
    barrios = ["centro", "Barrio Viejo", ""]
    plan = L.analizar("\n".join(f"Sitio {n}; monumento; {barrios[n % 3]}" for n in range(60)), "puerto_bravo", cat, mod)
    assert len(plan.nuevos) == 60 and not plan.errores
    L.crear(plan, mod)
    mm = _mundo(cat, mod)
    puestos = list(mm.lugares.values())
    for x in plan.nuevos:
        l = mm.lugares[x.datos["id"]]
        assert mm.transitable(l.x, l.y) and l.y == M.Lugar({k: v for k, v in x.datos.items() if k != "mapa"}, mm).y       # el juego no lo ha tenido que correr
        assert min(math.hypot(o.x - l.x, o.y - l.y) for o in puestos if o is not l) >= L.SEPARACION - 0.01, x
    errores, _ = modelo.comprobar(mod, cat)
    assert not errores, errores


def test_la_manzana_escrita_se_respeta_y_lo_ocupado_se_dice(cat):
    plan = L.analizar("Suelto; monumento; 3,2\nFijo; monumento; 3,2; lado=S; pos=36\nOtro; monumento; 3,2; lado=S; pos=36", "puerto_bravo", cat, _mod(lugares=[]))
    d = {x.datos["nombre"]: x.datos for x in plan.nuevos}
    assert all(x["bloque"] == [3, 2] for x in d.values())
    if "Fijo" in d:                                              # con esa fachada libre en el juego, se queda el que la pide
        assert (d["Fijo"]["lado"], d["Fijo"]["pos"]) == ("S", 36)
    assert "Fijo" in _errores(plan).get(3, "") or 2 in _errores(plan)


def test_barrio_lleno_cerca_de_otro_lugar_otra_localidad_y_mar(cat):
    plan = L.analizar("Kiosco; monumento; hospital\nFaro; monumento; Cala Brava\nBoya; monumento; mar\nBoya 2; monumento; mar\nRoca; monumento; mar: 300,310", "puerto_bravo", cat, _mod())
    assert not plan.errores, plan.errores
    d = [x.datos for x in plan.nuevos]
    mm = _mundo(cat, _mod())
    k = M.Lugar({a: b for a, b in d[0].items() if a != "mapa"}, mm)
    assert math.hypot(k.x - mm.lugares["hospital"].x, k.y - mm.lugares["hospital"].y) < 2 * M.B
    assert d[1]["mapa"] == "cala_brava" and d[2]["mapa"] == d[3]["mapa"] == "mar" and d[2]["xy"] != d[3]["xy"] and d[4]["xy"] == [300, 310]
    lleno = L.analizar("\n".join(f"S{n}; monumento; 3,2" for n in range(40)), "puerto_bravo", cat, _mod())
    assert lleno.errores and "manzana 3,2" in lleno.errores[0][1] and 4 < len(lleno.nuevos) < 40


def test_avisos_de_siempre_con_su_linea_y_nombres_repetidos(cat):
    plan = L.analizar("Casa sin precio; casa; centro\nHospital; monumento; centro\nSalida rara; salida; centro; a_mapa=no_existe", "puerto_bravo", cat, _mod())
    assert any(n == 1 and "precio" in t for n, t in plan.avisos)
    assert 3 in _errores(plan)


def test_localidad_del_mod_y_sin_tocar_el_mod_al_mirar(cat):
    aldea = {"id": "aldea", "nombre": "Aldea", "tipo": "pueblo", "avenidas": ["A", "B", "C"], "calles": ["1", "2", "3"], "policia": False,
             "barrios": [{"id": "al", "nombre": "Alto", "i": [0, 1], "j": [0, 1], "ambiente": "amb_campo", "vehiculos": [], "descripcion": "Una aldea."}]}
    mod = _mod(mapas=[modelo.desempaquetar("mapa", aldea)])
    antes = copy.deepcopy(mod.secciones)
    plan = L.analizar("Fuente; monumento; alto\nPozo; monumento", "aldea", cat, mod)
    assert [x.datos["mapa"] for x in plan.nuevos] == ["aldea", "aldea"] and not plan.errores
    assert mod.secciones == antes


# ----------------------------------------------------------------- deshacer
def test_deshacer_quita_solo_lo_suyo_y_avisa_de_lo_cambiado_y_lo_usado(cat):
    mod = _mod(lugares=[{"id": "mi_ya", "nombre": "Ya", "tipo": "monumento", "mapa": "puerto_bravo", "bloque": [5, 2], "lado": "S", "pos": 36}])
    una = L.crear(L.analizar("Uno; monumento\nDos; monumento\nTres; monumento", "puerto_bravo", cat, mod), mod)
    otra = L.crear(L.analizar("Uno; monumento", "puerto_bravo", cat, mod), mod)
    assert otra[0]["id"] == "mi_uno_2"
    mod.secciones["lugares"][1]["nombre"] = "Uno cambiado"
    del mod.secciones["lugares"][3]
    mod.secciones["misiones"].append({"id": "m", "titulo": "M", "lugar": "mi_dos", "pasos": []})
    siguen, cambiados, usados = L.estado(una, mod)
    assert [l["id"] for l in siguen] == ["mi_uno", "mi_dos"] and [l["id"] for l in cambiados] == ["mi_uno"] and [l["id"] for l in usados] == ["mi_dos"]
    assert L.quitar(una, mod) == 2 and [l["id"] for l in mod.secciones["lugares"]] == ["mi_ya", "mi_uno_2"]


# ----------------------------------------------------------------- ventanas
def test_ventanas_con_el_teclado_correcto(wxapp, cat, tmp_path):
    import wx
    from editor.accesibilidad.revision_teclado import afirmar_teclado_correcto
    from editor.dialogo_lugares_de_golpe import DialogoLista, DialogoVistaPrevia
    mod, marco = _mod(), wx.Frame(None)
    d = DialogoLista(marco, cat, mod, "cala_brava", "Uno; monumento")
    afirmar_teclado_correcto(d)
    assert d.localidad() == "cala_brava"
    (tmp_path / "l.txt").write_text("Dos; tiendita\nTres; monumento", encoding="utf-8")
    d.poner_archivo(str(tmp_path / "l.txt"))
    assert [f[1]["nombre"] for f in L.filas(d.texto.GetValue())] == ["Uno", "Dos", "Tres"]
    for texto, boton in ((d.texto.GetValue(), "2 que están bien"), ("Uno; monumento", "Crear el lugar"), ("x", None)):
        plan = L.analizar(texto, "cala_brava", cat, mod)
        v = DialogoVistaPrevia(d, plan, cat, mod)
        afirmar_teclado_correcto(v)
        aceptar = v.FindWindow(wx.ID_OK)
        assert (aceptar is None) if boton is None else boton in aceptar.GetLabel().replace("&", "")
        assert not v.texto.IsEditable() and v.texto.GetValue()
        v.Destroy()
    d.ir_a_linea(3)
    assert d.texto.PositionToXY(d.texto.GetInsertionPoint())[1:] == (0, 2)
    d.Destroy()
    marco.Destroy()


def test_la_guia_de_la_lista_trae_barrios_tipos_y_campos(cat):
    g = L.guia("puerto_bravo", cat, _mod())
    assert "El Centro" in g and "panader" in g.lower() and "farmacia: " in g and "precio_noche: " in g
    ejemplos = [l for l in g.split("\n") if l.count(";") >= 2]
    plan = L.analizar("\n".join(ejemplos), "puerto_bravo", cat, _mod())
    assert len(ejemplos) == 3 and not plan.errores, plan.errores       # los ejemplos valen tal cual


def test_anadir_y_deshacer_desde_la_ventana(wxapp, cat, monkeypatch, tmp_path):
    import wx
    from editor import preferencias, ventana
    monkeypatch.setattr(preferencias, "_ruta", lambda: str(tmp_path / "editor.json"))
    v = ventana.VentanaEditor()
    v.selector.elegir(1)
    monkeypatch.setattr(ventana.dialogo_lugares_de_golpe, "anadir", lambda padre, c, mod: L.crear(L.analizar("Uno; monumento\nDos; monumento", "puerto_bravo", c, mod), mod))
    v.muchos_lugares()
    assert v.panel_elementos.lista.GetCount() == 2 and v.selector.elegida == 0 and v.mod.modificado
    preguntas = []
    monkeypatch.setattr(ventana, "confirmar", lambda padre, texto, *a, **k: preguntas.append(texto) or wx.ID_NO)
    v.deshacer_lugares()
    assert "Uno, Dos" in preguntas[0] and len(v.mod.secciones["lugares"]) == 2 and v.tandas
    monkeypatch.setattr(ventana, "confirmar", lambda *a, **k: wx.ID_YES)
    v.deshacer_lugares()
    assert v.mod.secciones["lugares"] == [] and v.panel_elementos.lista.GetCount() == 0 and not v.tandas
    dicho = []
    monkeypatch.setattr(ventana, "mostrar_mensaje", lambda padre, texto, *a: dicho.append(texto))
    v.deshacer_lugares()
    assert dicho
    v.mod.modificado = False
    v.Destroy()
