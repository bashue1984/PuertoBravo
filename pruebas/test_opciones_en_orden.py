"""Las opciones de una sección van junto a las que tratan de lo mismo, y siempre detrás de la que las enciende (F31)."""
from ayudas import partida
from juego import menus_juego, opciones_dep, opciones_mas


class _O:
    def __init__(self, clave):
        self.clave = clave


def test_ordenar_pone_cada_una_detras_de_la_suya():
    ops = [_O("combustible"), _O(None), _O("carga_en_casa"), _O("perfil_juego")]
    assert [o.clave for o in opciones_mas.ordenar(ops)] == ["perfil_juego", "combustible", "carga_en_casa", None]
    sin = [_O(None), _O("carga_en_casa")]                          # sin la de delante, se queda donde estaba
    assert [o.clave for o in opciones_mas.ordenar(sin)] == [None, "carga_en_casa"]


def test_las_opciones_van_en_su_sitio_y_ninguna_se_pierde(robot):
    p = partida(robot)
    secciones = {o.texto: [h for h in o.hijas if getattr(h, "clave", None)]
                 for o in menus_juego.opciones(p.app, abrir=False).opciones if getattr(o, "hijas", None)}
    de = {h.clave: (t, i) for t, hijas in secciones.items() for i, h in enumerate(hijas)}
    assert sum(len(h) for h in secciones.values()) == len(de), "una opción sale dos veces"
    for delante, suyas in opciones_mas.DETRAS_DE.items():
        primera = de[delante][1] + 1 if delante else 0
        for k, c in enumerate(suyas):
            assert c in de, c
            assert de[c][1] == primera + k, (delante, c)
            assert not delante or de[c][0] == de[delante][0], (delante, c)
    for t, hijas in secciones.items():                             # ninguna sale antes que la que la enciende
        for h in hijas:
            for madre in getattr(getattr(h, "depende", None), "madres", ()) or ():
                if madre in de and de[madre][0] == t:
                    assert de[madre][1] <= de[h.clave][1], (h.clave, madre)
