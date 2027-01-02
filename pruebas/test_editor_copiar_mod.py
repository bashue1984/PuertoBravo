"""El editor de mods: Copiar de otro mod (editor/copiar_mod.py y dialogo_copiar_mod.py). Qué viene, qué pasa si ya existe, los
sonidos y las voces, los créditos, un mod dañado o hecho a mala idea, y las ventanas con el teclado."""
import json
import os

import pytest

from editor import copiar_mod as CM, modelo
from juego import cifrado, gestor_mods, rutas, voces

DE_SERIE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "mods")


@pytest.fixture(scope="module")
def cat():
    return modelo.Catalogo()


@pytest.fixture
def carpetas(tmp_path, monkeypatch):
    """Las carpetas de mods, sonidos y voces de quien edita, vacías, y otra con el mod ajeno."""
    monkeypatch.setattr(rutas, "MODS", str(tmp_path / "mods"))
    monkeypatch.setattr(rutas, "SONIDOS_MODS", str(tmp_path / "mods" / "sonidos"))
    monkeypatch.setattr(voces, "carpeta", lambda: str(tmp_path / "voces"))
    (tmp_path / "mods").mkdir()
    (tmp_path / "ajeno").mkdir()
    yield tmp_path
    voces.refrescar()


def _ajeno():
    return {
        "info": {"nombre": "Aldea ajena", "autor": "Ana Prueba", "version": "2.1", "licencia": "copiar citando", "voces": "Luis Voz", "creditos": "Los perros, de otra persona."},
        "mapas": [{"id": "aldea", "nombre": "Aldea", "tipo": "pueblo", "avenidas": ["A", "B", "C"], "calles": ["1", "2", "3"], "policia": False,
                   "barrios": [{"id": "al", "nombre": "Aldea", "i": [0, 1], "j": [0, 1], "ambiente": "amb_campo", "vehiculos": ["carro"], "descripcion": "Una aldea.", "banda": "Los Zorros"}],
                   "lugares": [{"id": "fuente", "nombre": "Fuente", "tipo": "monumento", "bloque": [0, 0], "lado": "N", "pos": 40}]}],
        "lugares": [{"id": "taberna", "nombre": "Taberna", "tipo": "monumento", "mapa": "aldea", "bloque": [1, 1], "lado": "S", "pos": 40, "sonido": "acordeon"}],
        "vehiculos": [{"id": "carro", "nombre": "Carro", "tipo": "coche", "vmax": 20, "acel": 2, "salud": 80, "precio": 100}],
        "armas": [{"id": "porra", "nombre": "Porra", "tipo": "cuerpo", "dano": 5, "precio": 10, "cadencia": 1}],
        "bandas": [{"id": "zorros", "nombre": "Los Zorros"}],
        "personajes": [{"id": "eva", "nombre": "Eva", "genero": "m", "desc": "Pastora.", "historia": "aldea"}],
        "capitulos": {"30": "La aldea"},
        "misiones": [
            {"id": "al1", "titulo": "La fuente", "capitulo": 30, "historia": "aldea", "lugar": "fuente", "resumen": "r",
             "pasos": [{"tipo": "dialogo", "lineas": [{"quien": "Eva", "texto": "Hola."}]},
                       {"tipo": "decision", "clave": "agua", "pregunta": "?", "opciones": [{"texto": "a"}, {"texto": "b"}]}]},
            {"id": "al2", "titulo": "El carro", "capitulo": 30, "historia": "aldea", "lugar": "taberna", "resumen": "r", "requiere_alguna": "al1 al3", "si_clave": "agua",
             "pasos": [{"tipo": "robar", "modelo": "carro", "lugar": "taberna", "texto": "t"}, {"tipo": "dar", "arma": "porra"}]},
            {"id": "al3", "titulo": "Suelta", "lugar": "oc_puerto_que_no_existe", "resumen": "r", "pasos": []}],
    }


def _escribir(carpeta, datos, nombre="ajeno.json", protegido=False):
    ruta = os.path.join(str(carpeta), nombre)
    cifrado.escribir_json(ruta, datos, cifrado=protegido)
    return ruta


def _pares(f, clave, *ids):
    return [f.indice[(clave, i)] for i in ids]


def _ids(plan):
    return {(p.clave, p.ident) for p in plan.vienen()}


def _mio(nombre="Mi mod"):
    m = modelo.Mod()
    m.info = {"nombre": nombre, "id": "mio"}
    return m


@pytest.mark.parametrize("protegido, nombre", [(False, "ajeno.json"), (True, "ajeno.pbm")])
def test_una_mision_trae_todo_lo_que_necesita(carpetas, cat, protegido, nombre):
    f = CM.Fuente(_escribir(carpetas / "ajeno", _ajeno(), nombre, protegido))
    mod = _mio()
    plan = CM.planificar(f, _pares(f, "misiones", "al2"), mod, cat)
    assert _ids(plan) == {("misiones", "al1"), ("misiones", "al2"), ("misiones", "al3"), ("lugares", "taberna"), ("mapas", "aldea"), ("vehiculos", "carro"),
                          ("armas", "porra"), ("bandas", "zorros"), ("personajes", "eva"), ("capitulos", "30")}
    avisos = "\n".join(plan.lineas())
    assert "oc_puerto_que_no_existe" in avisos and "acordeon" in avisos and "voces grabadas" in avisos
    assert next(p for p in plan.vienen() if p.clave == "vehiculos").texto().count("lo necesita")
    assert not any(mod.secciones.values()) and not mod.modificado      # planificar no toca nada
    assert CM.aplicar(plan) == 10 and mod.modificado
    assert "oc_puerto_que_no_existe" in " ".join(CM.sin_resolver(plan, cat))
    # nada de lo traído apunta a algo perdido, salvo lo que ya faltaba en el otro mod
    rotas = [e for e in modelo.comprobar(mod, cat)[0] if "apunta a" in e]
    assert rotas and all("oc_puerto_que_no_existe" in e or "acordeon" in e for e in rotas), rotas
    # los créditos: el autor, la licencia, las voces y los que ya traía
    creditos = mod.info["creditos"]
    assert "Aldea ajena" in creditos and "Ana Prueba" in creditos and "copiar citando" in creditos and "Luis Voz" in creditos and "Los perros, de otra persona." in creditos
    # se guarda, se vuelve a leer y ahí sigue
    mod.ruta = str(carpetas / "mods" / "mio.pbm")
    mod.guardar()
    otra = modelo.Mod.cargar(mod.ruta)
    assert otra.crudo() == mod.crudo() and otra.info["creditos"] == creditos
    assert CM.planificar(f, _pares(f, "misiones", "al2"), otra, cat, CM.SUSTITUIR).vienen() == []      # y traerlo otra vez no repite nada
    ficha = gestor_mods.lineas_ficha("mio.pbm")
    assert any(l.startswith("Créditos: ") and "Ana Prueba" in l for l in ficha)


def test_lo_que_ya_existe_se_deja_se_sustituye_o_viene_con_otro_nombre(carpetas, cat):
    f = CM.Fuente(_escribir(carpetas / "ajeno", _ajeno()))
    par = _pares(f, "misiones", "al2")

    def con_carro():
        m = _mio()
        m.secciones["vehiculos"].append({"id": "carro", "nombre": "El mío", "tipo": "coche"})
        m.secciones["capitulos"].append({"clave": "30", "valor": "Mi capítulo"})
        return m
    m = con_carro()
    plan = CM.planificar(f, par, m, cat, CM.SALTAR)
    assert any("se queda el tuyo" in l for l in plan.lineas())
    CM.aplicar(plan)
    assert [x["nombre"] for x in m.secciones["vehiculos"]] == ["El mío"] and len(m.secciones["capitulos"]) == 1

    m = con_carro()
    CM.aplicar(CM.planificar(f, par, m, cat, CM.SUSTITUIR))
    assert [x["nombre"] for x in m.secciones["vehiculos"]] == ["Carro"] and m.secciones["capitulos"] == [{"clave": "30", "valor": "La aldea"}]

    m = con_carro()
    plan = CM.planificar(f, par, m, cat, CM.RENOMBRAR)
    CM.aplicar(plan)
    assert [(x["id"], x["nombre"]) for x in m.secciones["vehiculos"]] == [("carro", "El mío"), ("mio_carro", "Carro")]
    al2 = next(x for x in m.secciones["misiones"] if x["id"] == "al2")
    assert al2["pasos"][0]["modelo"] == "mio_carro" and m.secciones["mapas"][0]["barrios"][0]["vehiculos"] == ["mio_carro"]
    nuevo = m.secciones["capitulos"][1]["clave"]
    assert nuevo != "30" and al2["capitulo"] == int(nuevo) and m.secciones["capitulos"][0]["valor"] == "Mi capítulo"
    # otra vez lo mismo: lo que ya está igual no se repite; las misiones, con otro nombre, se apuntan entre sí
    m2 = _mio()
    CM.aplicar(CM.planificar(f, par, m2, cat))
    assert CM.planificar(f, par, m2, cat, CM.RENOMBRAR).vienen() == []
    m2.secciones["misiones"][0]["titulo"] = m2.secciones["misiones"][1]["titulo"] = m2.secciones["misiones"][2]["titulo"] = "Retocada"
    CM.aplicar(CM.planificar(f, par, m2, cat, CM.RENOMBRAR))
    assert next(x for x in m2.secciones["misiones"] if x["id"] == "mio_al2")["requiere_alguna"] == "mio_al1 mio_al3"
    assert next(x for x in m2.secciones["misiones"] if x["id"] == "al2")["requiere_alguna"] == "al1 al3"


def test_las_misiones_con_sus_ramas_en_listas(carpetas, cat, wxapp):
    """New Calder y Rocaviva escriben así «requiere_alguna» y «si_cruce»: se copian, se renombran y el formulario no las estropea."""
    from editor.formulario import DialogoFormulario
    from juego.misiones import grupos_alguna, pares_cruce
    d = _ajeno()
    d["misiones"][1].update(requiere_alguna=[["al1", "al3"]], si_cruce=["agua:1", "agua:2"])
    f = CM.Fuente(_escribir(carpetas / "ajeno", d))
    m = _mio()
    m.secciones["misiones"].append({"id": "al1", "titulo": "La mía", "pasos": []})
    CM.aplicar(CM.planificar(f, _pares(f, "misiones", "al2"), m, cat, CM.RENOMBRAR))
    al2 = next(x for x in m.secciones["misiones"] if x["id"] == "al2")
    assert al2["requiere_alguna"] == [["mio_al1", "al3"]] and len(m.secciones["misiones"]) == 4
    dlg = DialogoFormulario(None, "mision", al2, cat, m, "Misión")
    assert dlg._recoger(False) is None
    assert grupos_alguna(dlg.datos["requiere_alguna"]) == [["mio_al1", "al3"]] and pares_cruce(dlg.datos["si_cruce"]) == [("agua", 1), ("agua", 2)]
    dlg.Destroy()


def test_quitar_algo_de_la_lista_no_lo_trae_y_dice_que_falta(carpetas, cat):
    f = CM.Fuente(_escribir(carpetas / "ajeno", _ajeno()))
    m = _mio()
    plan = CM.quitar(CM.planificar(f, _pares(f, "misiones", "al2"), m, cat), _pares(f, "vehiculos", "carro"))
    CM.aplicar(plan)
    assert not m.secciones["vehiculos"] and any("carro" in t for t in CM.sin_resolver(plan, cat))
    # un renombrado que se quita: lo demás se queda con el nombre viejo, que es el tuyo
    m = _mio()
    m.secciones["vehiculos"].append({"id": "carro", "nombre": "El mío"})
    CM.aplicar(CM.quitar(CM.planificar(f, _pares(f, "misiones", "al2"), m, cat, CM.RENOMBRAR), _pares(f, "vehiculos", "carro")))
    assert m.secciones["mapas"][0]["barrios"][0]["vehiculos"] == ["carro"] and len(m.secciones["vehiculos"]) == 1


def test_un_lugar_de_dentro_de_una_localidad_se_puede_elegir_suelto(carpetas, cat):
    f = CM.Fuente(_escribir(carpetas / "ajeno", _ajeno()))
    n = next(i for i, l in enumerate(f.elementos["lugares"]) if l["id"] == "fuente")
    m = _mio()
    plan = CM.planificar(f, [("lugares", n)], m, cat)
    assert ("mapas", "aldea") in _ids(plan) and ("lugares", "fuente") not in _ids(plan)      # viene dentro de su localidad
    CM.aplicar(CM.quitar(plan, _pares(f, "mapas", "aldea")))
    assert [l["id"] for l in m.secciones["lugares"]] == ["fuente"] and m.secciones["lugares"][0]["mapa"] == "aldea"
    # y una localidad elegida trae los suyos sueltos; uno que choca con otro tuyo, con otro nombre
    m = _mio()
    m.secciones["lugares"].append({"id": "fuente", "nombre": "La mía", "mapa": "puerto_bravo", "tipo": "monumento"})
    CM.aplicar(CM.planificar(f, _pares(f, "mapas", "aldea"), m, cat))
    assert m.secciones["mapas"][0]["lugares"][0]["id"] == "mio_fuente" and [l["id"] for l in m.secciones["lugares"]] == ["fuente", "taberna"]


def test_los_sonidos_y_las_voces_se_copian_al_guardar(carpetas, cat):
    ajeno = carpetas / "ajeno"
    (ajeno / "sonidos").mkdir()
    (ajeno / "sonidos" / "acordeon.ogg").write_bytes(b"suyo")
    (ajeno / "voces" / "aldea_es").mkdir(parents=True)
    (ajeno / "voces" / "aldea_es" / "al1_1_1.ogg").write_bytes(b"voz")
    (ajeno / "voces" / "aldea_es" / "al1_1_1@m.ogg").write_bytes(b"voz m")
    (ajeno / "voces" / "aldea_es" / "otra_1_1.ogg").write_bytes(b"no")
    mios = carpetas / "mods" / "sonidos"
    mios.mkdir()
    (mios / "acordeon.wav").write_bytes(b"el mio")                   # ya tienes otro distinto con ese nombre
    f = CM.Fuente(_escribir(ajeno, _ajeno()))
    m = _mio()
    m.secciones["misiones"].append({"id": "al1", "titulo": "La mía", "pasos": []})
    cat.refrescar_sonidos()
    CM.aplicar(CM.planificar(f, _pares(f, "misiones", "al2"), m, cat, CM.RENOMBRAR))
    assert m.secciones["lugares"][0]["sonido"] == "acordeon_2" and os.listdir(mios) == ["acordeon.wav"]      # aún no se ha escrito nada
    assert not (carpetas / "voces").exists()
    assert "acordeon_2" in dict(cat.opciones("sonido", m))           # pero el editor ya lo conoce
    assert CM.copiar_archivos(m) == [] and m.archivos == []
    assert (mios / "acordeon.wav").read_bytes() == b"el mio" and (mios / "acordeon_2.ogg").read_bytes() == b"suyo"
    assert sorted(os.listdir(carpetas / "voces" / "mod_mio_es")) == ["mio_al1_1_1.ogg", "mio_al1_1_1@m.ogg"]
    assert voces.buscar("mio_al1", 0, 0) and not voces.buscar("al1", 0, 0)
    cat.refrescar_sonidos()


def test_no_escribe_fuera_ni_se_fia_de_los_nombres(carpetas, cat):
    d = _ajeno()
    d["lugares"][0]["sonido"] = "../../fuera"
    d["misiones"][0]["id"] = "../../../fuera"
    (carpetas / "fuera.ogg").write_bytes(b"x")
    (carpetas / "ajeno" / "sonidos").mkdir()
    f = CM.Fuente(_escribir(carpetas / "ajeno", d))
    m = _mio()
    plan = CM.planificar(f, [("lugares", 0)] + _pares(f, "misiones", "../../../fuera"), m, cat, CM.RENOMBRAR)
    assert not plan.sonidos and not plan.voces and any("fuera" in t for t in plan.faltan)
    CM.aplicar(plan)
    m.archivos = [(str(carpetas / "fuera.ogg"), str(carpetas / "robado.ogg")), (str(carpetas / "fuera.ogg"), os.path.join(rutas.SONIDOS_MODS, "..", "mio.pbm"))]
    assert CM.copiar_archivos(m) == ["robado.ogg", "mio.pbm"]
    assert not (carpetas / "robado.ogg").exists() and os.listdir(carpetas / "mods") == []


def test_un_mod_danado_o_hecho_a_mala_idea_no_rompe_nada(carpetas, cat, monkeypatch):
    malos = {"vacio.json": b"", "texto.json": b"hola", "lista.json": b"[1, 2]", "hondo.json": b"[" * 200000, "binario.pbm": cifrado.MARCA + b"\x00" * 80,
             "numero.json": b"7", "utf.json": b"\xff\xfe\x00"}
    for nombre, datos in malos.items():
        ruta = carpetas / "ajeno" / nombre
        ruta.write_bytes(datos)
        with pytest.raises(ValueError):
            CM.Fuente(str(ruta))
    monkeypatch.setattr(CM, "MAX_MOD", 2000)
    with pytest.raises(ValueError):                                   # una bomba: poco en el disco y mucho al abrirla
        CM.Fuente(_escribir(carpetas / "ajeno", {"info": {"nombre": "x" * 100000}}, "bomba.pbm", True))
    monkeypatch.undo()
    d = _ajeno()
    d["info"] = {"nombre": ["no"], "autor": {"a": 1}, "creditos": 5, "requiere": "todo"}
    d["misiones"] += [5, {"id": ["x"]}, {"id": "rara", "pasos": 7}, {"id": "otra", "pasos": [{"tipo": "ir", "lugar": {"a": 1}}]}, {"id": "refs", "requiere": "al1"},
                      {"id": "nan", "orden": float("nan")}, {"id": "titulo", "titulo": ["a"]}]
    d["mapas"].append({"id": "roto", "lugares": 5, "bloques": [[1]]})
    d["armas"] = {"no": "es una lista"}
    d["capitulos"]["31"] = [1]
    ruta = carpetas / "ajeno" / "raro.json"
    ruta.write_text(json.dumps(d), encoding="utf-8")
    f = CM.Fuente(str(ruta))
    assert [x["id"] for x in f.elementos["misiones"]] == ["al1", "al2", "al3"] and f.danados["misiones"] == 7 and f.danados["armas"] == 1 and f.danados["capitulos"] == 1
    assert "mal hechos" in "\n".join(f.ficha()) and "no dice quién" in "\n".join(f.ficha())
    m = _mio()
    CM.aplicar(CM.planificar(f, [(c, n) for c, l in f.elementos.items() for n in range(len(l))], m, cat))
    modelo.comprobar(m, cat)
    assert m.crudo()["misiones"]


@pytest.mark.parametrize("archivo", sorted(x for x in os.listdir(DE_SERIE) if x.endswith(".json")))
def test_los_mods_de_serie_se_copian_enteros_sin_perder_nada(cat, archivo, monkeypatch, tmp_path):
    monkeypatch.setattr(voces, "carpeta", lambda: str(tmp_path))
    ruta = os.path.join(DE_SERIE, archivo)
    f = CM.Fuente(ruta)
    assert not f.danados
    original = modelo.Mod.cargar(ruta)
    m = modelo.Mod()
    plan = CM.planificar(f, [(c, n) for c, l in f.elementos.items() for n in range(len(l))], m, cat)
    CM.aplicar(plan)
    assert {c: len(v) for c, v in m.secciones.items()} == {c: len(v) for c, v in original.secciones.items()}
    assert m.secciones == original.secciones                          # copiado sin tocar una coma
    assert plan.faltan == [] or all("voces grabadas" in t for t in plan.faltan), plan.faltan
    assert CM.sin_resolver(plan, cat) == []


# ----------------------------------------------------------------- las ventanas
@pytest.fixture(scope="module")
def wxapp():
    wx = pytest.importorskip("wx")
    app = wx.App.Get() or wx.App(False)
    wx.HelpProvider.Set(wx.SimpleHelpProvider())
    yield app


def _sin_fallos(ventana):
    from editor.accesibilidad.revision_teclado import informe, revisar_teclado
    problemas = [p for p in revisar_teclado(ventana) if not p.aviso]
    assert not problemas, informe(problemas)


def _marcar(dlg, clave, *textos):
    import wx
    dlg.elegir_seccion(clave)
    for i in range(dlg.lista.GetCount()):
        if any(t in dlg.lista.GetString(i) for t in textos):
            dlg.lista.Check(i, True)
    ev = wx.CommandEvent(wx.wxEVT_CHECKLISTBOX, dlg.lista.GetId())
    ev.SetEventObject(dlg.lista)
    dlg.lista.GetEventHandler().ProcessEvent(ev)


def test_las_ventanas_de_principio_a_fin(wxapp, carpetas, monkeypatch):
    import wx
    from editor import dialogo_copiar_mod as D, preferencias
    from editor.esquema import SECCIONES
    from editor.ventana import VentanaEditor
    monkeypatch.setattr(preferencias, "_ruta", lambda: str(carpetas / "editor.json"))
    _escribir(carpetas / "mods", _ajeno(), "aldea.json")
    (carpetas / "mods" / "roto.json").write_bytes(b"{")
    fuera = _escribir(carpetas / "ajeno", dict(_ajeno(), info={"nombre": "De fuera"}), "fuera.pbm", True)
    v = VentanaEditor()
    _sin_fallos(v)
    assert v.panel_elementos.botones["otro_mod"].GetLabelText() == "Copiar de otro mod"
    barra = v.GetMenuBar()
    assert any("Copiar de otro mod" in i.GetItemLabelText() for i in barra.GetMenu(1).GetMenuItems())
    pasos, mensajes = [], []

    def elegir(dlg):
        _sin_fallos(dlg)
        if pasos:                                                     # al volver con Escape, las marcas siguen
            assert dlg.elegidos() == pasos[0]
            return wx.ID_OK
        assert [dlg.mods.GetString(i) for i in range(dlg.mods.GetCount())] == ["aldea", "roto"]
        assert "Ana Prueba" in dlg.ficha.GetValue() and "copiar citando" in dlg.ficha.GetValue()
        dlg.mods.SetSelection(1)
        dlg.cargar(dlg.rutas[1][1])
        assert "No se puede leer" in dlg.ficha.GetValue() and not dlg.boton_ver.IsEnabled() and dlg.lista.GetCount() == 0
        dlg.elegir_archivo(fuera)
        assert "De fuera" in dlg.ficha.GetValue() and "no dice con qué licencia" in dlg.ficha.GetValue()
        dlg.mods.SetSelection(0)
        dlg.cargar(dlg.rutas[0][1])
        _marcar(dlg, "misiones", "El carro")
        _marcar(dlg, "armas", "Porra")
        dlg.elegir_seccion("misiones")                                # lo marcado en una sección se conserva
        assert len(dlg.lista.GetCheckedItems()) == 1 and len(dlg.elegidos()) == 2
        dlg.todos()
        assert len(dlg.elegidos()) == 4
        dlg.todos()
        _marcar(dlg, "misiones", "El carro")
        pasos.append(dlg.elegidos())
        return wx.ID_OK

    def repasar(dlg):
        _sin_fallos(dlg)
        if len(pasos) == 1:
            pasos.append("Escape")
            return wx.ID_CANCEL
        textos = [dlg.lista.GetString(i) for i in range(dlg.lista.GetCount())]
        assert len(dlg.lista.GetCheckedItems()) == len(textos) == 10 and any("Carro" in t and "lo necesita" in t for t in textos)
        assert "acordeon" in dlg.notas.GetValue()
        dlg.lista.Check(next(i for i, t in enumerate(textos) if t.startswith("Vehículos")), False)
        return wx.ID_OK
    monkeypatch.setattr(D.DialogoElegir, "ShowModal", elegir)
    monkeypatch.setattr(D.DialogoRepasar, "ShowModal", repasar)
    monkeypatch.setattr(D, "mostrar_mensaje", lambda padre, texto, *a, **k: mensajes.append(texto))
    v.copiar_de_otro()
    assert len(v.mod.secciones["misiones"]) == 3 and not v.mod.secciones["vehiculos"] and v.GetTitle().startswith("*")
    assert "Todavía no está guardado" in mensajes[0] and "carro" in mensajes[0]
    assert SECCIONES[v.secciones.GetSelection()][0] == "misiones" and v.panel_elementos.lista.GetCount() == 3
    assert sorted(os.listdir(carpetas / "mods")) == ["aldea.json", "roto.json"]      # no ha guardado nada
    v.mod.ruta = str(carpetas / "mods" / "mio.pbm")
    assert v.guardar() and os.path.exists(v.mod.ruta) and not v.mod.modificado
    # cancelar no toca nada
    monkeypatch.setattr(D.DialogoElegir, "ShowModal", lambda dlg: wx.ID_CANCEL)
    antes = json.dumps(v.mod.crudo())
    v.copiar_de_otro()
    assert json.dumps(v.mod.crudo()) == antes and not v.mod.modificado
    v.Destroy()
