"""Entrar armado en casa (armas_en_casa.py): en casa de tu pareja solo cuenta si está para verlo, un bate no es una pistola,
el arma de fuego avisa antes de ser una falta, y los hijos reaccionan según su edad y su carácter; con sus opciones."""
import pytest

from editor.esquema import ESQUEMAS
from juego import armas_en_casa as AC, config, familia as F, mudanza as MU
from juego.familia_vida import crianza
from pruebas.test_183_issue83_mudanza import _pareja, _partida, _vivir_alli


def _en_su_casa(robot, monkeypatch, esta=True, **opciones):
    p = _partida(robot, mudanza_normas="normales", **opciones)
    pers, pid, r = _pareja(p)
    casa = _vivir_alli(p, pers)
    monkeypatch.setattr(MU, "normas_de", lambda _p, _x: [n for n in MU.NORMAS if n["id"] == "armas"])
    monkeypatch.setattr(p, "pareja_en_casa", lambda: esta)
    return p, pers, casa


def _arma(p, tipo):
    return next(a["id"] for a in p.armas_d.values() if a["tipo"] == tipo and a["id"] != "punos")


def test_si_no_esta_en_casa_no_dice_nada(robot, monkeypatch):
    p, pers, casa = _en_su_casa(robot, monkeypatch, esta=False)
    p.j.arma = _arma(p, "fuego")
    assert p.mud_al_entrar(casa) == "" and p.mud()["faltas"] == 0


@pytest.mark.parametrize("modo,tipo,faltas", [("segun_arma", "cuerpo", [0, 0]), ("segun_arma", "fuego", [0, 1]), ("suave", "fuego", [0, 0]),
                                              ("estricta", "cuerpo", [1, 2]), ("no", "fuego", [0, 0])])
def test_cada_arma_lo_suyo_segun_la_opcion(robot, monkeypatch, modo, tipo, faltas):
    p, pers, casa = _en_su_casa(robot, monkeypatch, armas_casa=modo)
    p.j.arma = _arma(p, tipo)
    for n in faltas:
        dicho = p.mud_al_entrar(casa)
        assert bool(dicho) == (modo != "no")
        assert p.mud()["faltas"] == n
        p.dia += 1


def test_pasado_el_plazo_vuelve_a_avisar(robot, monkeypatch):
    p, pers, casa = _en_su_casa(robot, monkeypatch)
    p.j.arma = _arma(p, "fuego")
    p.mud_al_entrar(casa)
    p.dia += AC.AJ.entero("aviso_dias") + 1
    assert p.mud_al_entrar(casa) and p.mud()["faltas"] == 0


def _hijo(robot, etapa, **rasgos):
    p = _partida(robot, tener_hijos=True)
    h = p.fam_nacer("Nora", sexo="m", via="parto", pareja="")
    h["custodia"] = "tuya"
    h["nacio"] -= p._fam_duracion(F.etapa("bebe")) + 2 + (p._fam_duracion(F.etapa("nino")) if etapa == "adolescente" else 0)
    h["etapa"] = p.fam_etapa(h)["id"]
    assert h["etapa"] == etapa
    crianza(h).update(rasgos)
    p.reloj = 20 * 60.0
    h.setdefault("hoy", {})["recoger"] = p.dia
    casa = p.fam_casa(h)
    assert casa is not None
    return p, h, casa


@pytest.mark.parametrize("etapa,rasgos,ident", [("nino", {"confianza": 10, "valores": 50}, "nino_desconfia"), ("nino", {"confianza": 90, "valores": 50}, "nino_confia"),
                                                ("adolescente", {"valores": 90}, "joven_valores"), ("adolescente", {"valores": 10}, "joven_torcido")])
def test_los_hijos_reaccionan_segun_son(robot, etapa, rasgos, ident):
    p, h, casa = _hijo(robot, etapa, **rasgos)
    assert p.sis.armas_casa.hijos_al_entrar(casa) == ""          # sin nada en la mano, nada
    p.j.arma = _arma(p, "fuego")
    antes = dict(crianza(h))
    dicho = p.sis.armas_casa.hijos_al_entrar(casa)
    r = next(x for x in p.datos["reacciones_arma_hijos"] if x["id"] == ident)
    assert any(dicho == MU.huecos(f, h) or f.split("{")[0][:12] in dicho or h["nombre"] in dicho for f in r["frases"])
    for k, n in r["efecto"].items():
        assert crianza(h)[k] == max(0, antes[k] + n)
    assert p.sis.armas_casa.hijos_al_entrar(casa) == ""          # una vez al día


def test_quien_duerme_o_esta_fuera_no_te_ve(robot):
    p, h, casa = _hijo(robot, "nino")
    p.j.arma = _arma(p, "fuego")
    p.reloj = 2 * 60.0
    assert p.sis.armas_casa.hijos_al_entrar(casa) == ""
    p.reloj = 20 * 60.0
    p.cfg["armas_casa"] = "no"
    assert p.sis.armas_casa.hijos_al_entrar(casa) == ""


def test_opcion_y_editor(robot):
    assert config.OPCIONES["armas_casa"] == list(AC.MODOS) and config.POR_DEFECTO["armas_casa"] == "segun_arma"
    assert set(AC.AJ._n) | set(AC.AJ._l) <= {x["k"] for x in ESQUEMAS["ajuste_armas_casa"]["campos"]}
    p = _partida(robot)
    campos = {x["k"] for x in ESQUEMAS["reaccion_arma_hijo"]["campos"]}
    for x in p.datos["reacciones_arma_hijos"]:
        assert set(x) <= campos, x["id"]
