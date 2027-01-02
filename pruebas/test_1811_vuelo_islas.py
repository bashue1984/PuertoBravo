"""Dónde caen al volar las islas de los mods, con dos mares en el mundo: el de la costa y alta mar (1.8.11)."""
from types import SimpleNamespace

from juego import vuelo


def _mapa(ident, tipo, lugares=(), costero=None):
    return SimpleNamespace(id=ident, tipo=tipo, ancho=1000.0, alto=1000.0, costero=costero, lugares={l.id: l for l in lugares})


def _muelle(ident, destino, x, y):
    return SimpleNamespace(id=ident, tipo="muelle", x=x, y=y, get={"a_mapa": destino}.get)


def test_la_isla_de_un_mod_queda_donde_esta_su_muelle_en_el_mar_de_la_costa(monkeypatch):
    monkeypatch.setattr(vuelo, "MAPA_AIRE", {})
    isla = _mapa("isla_de_un_mod", "isla")
    alta = _mapa("alta_mar", "mar", costero="mar")
    costa = _mapa("mar", "mar", [_muelle("m", "isla_de_un_mod", 1300.0, 2440.0)])
    vuelo.colocar({m.id: m for m in (alta, isla, costa)})             # alta mar va antes, como al cargar los mapas
    assert vuelo.MAPA_AIRE["isla_de_un_mod"] == (24.4, 25.0)
