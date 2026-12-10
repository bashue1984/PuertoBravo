"""Issue 63: qué trae cada versión de un componente (idioma, voces, pack de sonidos, mod), antes de instalarlo y en su historial."""
import json
import os
import sys

import pygame

from juego import componentes as C, edicion_comunidad as E

URL = "https://ejemplo.invalid/componentes/componentes.json"
RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _comp(**k):
    d = {"id": "mod-y", "tipo": "mod", "nombre": "Mod Y", "version": 3, "file": "mod-y_3.zip", "sha256": "a" * 64, "size": 200 * 1024,
         "url": "https://ejemplo.invalid/mod-y_3.zip", "requiere_juego": "1.0",
         "novedades": [{"version": 2, "juego": "1.7.7", "texto": "Dos misiones nuevas.", "textos": {"en": "Two new missions."}},
                       {"version": 3, "juego": "1.8.0", "texto": "Arreglado el final.", "textos": {"en": "The ending is fixed."}},
                       {"version": "mal"}, "nada"]}
    d.update(k)
    url = URL
    # Las notas usan el canal permitido de esta edición; aquí no se consulta la red.
    if E.activa():
        url = E.BASE_URL + C.ARCHIVO
        if "url" not in k:
            d["url"] = E.BASE_URL + d["file"]
    return C.Componente(d, url, "servidor")


def test_el_componente_lee_sus_novedades_de_la_mas_nueva_a_la_mas_antigua():
    c = _comp()
    assert [n[0] for n in c.novedades] == [3, 2]                          # lo que viene mal se salta
    assert c.novedades_desde(2) == [(3, "1.8.0", "Arreglado el final.")]
    txt = C.novedades_txt(c, 0)
    assert txt.index("Versión 3, con el juego 1.8.0: Arreglado el final.") < txt.index("Versión 2, con el juego 1.7.7: Dos misiones nuevas.")
    assert C.novedades_txt(c, 3) == ""
    assert _comp(novedades=None).novedades == []                          # un manifiesto de antes, sin novedades, vale igual


def test_las_novedades_salen_en_el_idioma_del_juego(monkeypatch):
    from juego import i18n
    monkeypatch.setattr(i18n, "actual", lambda: "en")
    assert _comp().novedades[0][2] == "The ending is fixed."
    monkeypatch.setattr(i18n, "actual", lambda: "pt")                    # sin su idioma, el texto español
    assert _comp().novedades[0][2] == "Arreglado el final."


def test_f1_dice_lo_que_traen_las_versiones_que_no_tienes_y_el_historial_las_abre(robot, monkeypatch):
    from juego import menus_componentes as MC
    app = robot.app
    c = _comp()
    otro = _comp(id="sonidos-x", tipo="sonidos", nombre="Pack X", file="sonidos-x_1.zip", version=1, novedades=[])
    publicados = {c.id: c, otro.id: otro}
    monkeypatch.setattr(C, "instalados", lambda: {"mod-y": 2, "sonidos-x": 1})
    app.cfg["comp_sin_interes"] = []
    mc = MC.categoria(app, publicados, "mod")
    ayuda = next(o.ayuda for o in mc.opciones if "Mod Y" in o.texto)
    assert "Novedades: Versión 3" in ayuda and "Dos misiones" not in ayuda   # la 2 ya la tienes
    app.cerrar(mc)
    m = MC.lista(app, publicados)
    assert any(o.texto == "Novedades de los componentes" for o in m.opciones)
    h = MC.historial(app, publicados)
    textos = [o.texto for o in h.opciones]
    assert any("Mod Y, versión 3, tienes la versión 2" in t for t in textos) and any("Pack X, versión 1, lo tienes al día" in t for t in textos), textos
    assert textos[-1] == "Volver"
    h.i = next(k for k, t in enumerate(textos) if "Mod Y" in t)
    robot.tecla(pygame.K_RETURN)
    v = app.pila[-1]
    assert [o.texto for o in v.opciones][:2] == ["Versión 3, con el juego 1.8.0: Arreglado el final.", "Versión 2, con el juego 1.7.7: Dos misiones nuevas."]
    app.cerrar(v)
    h.i = next(k for k, t in enumerate(textos) if "Pack X" in t)
    robot.tecla(pygame.K_RETURN)
    assert app.pila[-1] is h and "no trae notas" in robot.dicho()


def test_esta_en_opciones_actualizaciones_y_en_datos_del_mod(robot, monkeypatch):
    from juego import menus_componentes
    from ayudas.menus import elegir, entrar_en_opciones
    buscadas = []
    monkeypatch.setattr(menus_componentes, "buscar_novedades", buscadas.append)
    entrar_en_opciones(robot, "Actualizaciones")
    elegir(robot, "Novedades de los componentes")
    assert buscadas == [robot.app]
    from editor import esquema
    assert any(c[0] == "novedades" if isinstance(c, tuple) else getattr(c, "clave", None) == "novedades" or (isinstance(c, dict) and c.get("clave") == "novedades")
               for c in esquema.ESQUEMAS["info"]["campos"]) or "novedades" in str(esquema.ESQUEMAS["info"]["campos"])


def test_al_publicar_cada_version_nueva_lleva_sus_novedades_en_cada_idioma(monkeypatch, tmp_path):
    sys.path.insert(0, os.path.join(RAIZ, "herramientas"))
    import publicar_componentes as PC
    notas = tmp_path / "notas.json"
    notas.write_text(json.dumps({"sonidos-a": {"es": "Diez sonidos nuevos.", "en": "Ten new sounds."}, "sonidos-b": "=sonidos-a"}), encoding="utf-8")
    monkeypatch.setattr(PC, "NOVEDADES", str(notas))
    monkeypatch.setattr(PC, "idiomas_del_menu", lambda base=None: ["es", "en", "pt"])
    e = PC.entrada_novedades("sonidos-b", "sonidos", 4)
    assert e["version"] == 4 and e["texto"] == "Diez sonidos nuevos." and e["textos"]["en"] == "Ten new sounds." and e["textos"]["pt"]
    g = PC.entrada_novedades("idioma-xx", "idioma", 5)                   # sin notas: la frase de su tipo, con la versión del juego
    from juego import VERSION
    assert VERSION in g["texto"] and "Textos nuevos" in g["texto"] and g["textos"]["en"] != g["texto"]
    assert PC.entrada_novedades("idioma-xx", "idioma", 1)["texto"] == C.NOVEDADES_PRIMERA
    assert json.load(open(os.path.join(RAIZ, "herramientas", "componentes_novedades.json"), encoding="utf-8"))
