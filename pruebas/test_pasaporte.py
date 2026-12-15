"""El intercambio local jamás abre una partida ni acepta referencias a rutas."""
import json

import pytest

from enlace_frente import pasaporte as P


def test_perfil_completo_no_se_duplica_ni_se_pierde_al_cambiar_de_juego(tmp_path):
    r = P.ruta_frente(tmp_path)
    assert P.leer(r) is None
    d = P.nuevo("María", "Del Mar", "m")
    d.update(dinero=7000000001, objetos={"botiquin": 2, "fs_torre": 1},
             habilidades={"conduccion": 6.25}, armas={"punos": {"cargador": 0, "reserva": 0}})
    antes = P.guardar(r, d, "pb", 0)
    assert P.leer(r) == antes and antes["revision"] == 1 and antes["origen"] == "pb"
    x = P.leer(r)
    x["dinero"] += 25
    x["fs"]["robos"] = 1
    vuelta = P.guardar(r, x, "fs", 1)
    with pytest.raises(ValueError):
        P.guardar(r, antes, "pb", 1)
    with pytest.raises(ValueError):
        P.guardar(r, antes, "pb", 2)
    assert P.leer(r) == vuelta and vuelta["revision"] == 2 and vuelta["dinero"] == 7000000026
    assert vuelta["objetos"] == antes["objetos"] and vuelta["armas"] == antes["armas"]
    nuevo = P.nuevo("Sol")
    with pytest.raises(ValueError):
        P.guardar(r, nuevo, "fs", 2)
    assert P.guardar(r, nuevo, "fs", 2, reemplazar=True)["revision"] == 3


@pytest.mark.parametrize("cambio", [
    {"dinero": -1}, {"salud": 0}, {"version": True}, {"fs": {"robos": float("nan")}},
    {"objetos": {"../perfil": 1}}, {"fs": {"premios": True}}, {"nombre": "M\nV"},
    {"misiones": []}, {"armas": {"abc": {"cargador": -3, "reserva": 0}}},
    {"habilidades": {"resistencia": float("inf")}}, {"objetos": {"a" + str(i): 0 for i in range(513)}},
])
def test_registro_invalido(tmp_path, cambio):
    r = P.ruta_frente(tmp_path)
    r.parent.mkdir()
    r.write_text(json.dumps(dict(P.nuevo("Sol"), **cambio)), encoding="utf-8")
    with pytest.raises(ValueError):
        P.leer(r)


def test_fallo_al_sustituir_conserva_la_version_anterior(tmp_path, monkeypatch):
    r = P.ruta_frente(tmp_path)
    d = P.guardar(r, P.nuevo("Sol"), "fs", 0)
    def interrupcion(*args):
        raise OSError("interrupcion")
    monkeypatch.setattr(P.os, "replace", interrupcion)
    with pytest.raises(OSError):
        P.guardar(r, dict(d, dinero=10), "pb", 1)
    assert not list(r.parent.glob("*.tmp"))
    assert P.leer(r) == d
