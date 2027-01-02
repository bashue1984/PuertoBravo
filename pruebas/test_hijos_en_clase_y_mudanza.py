"""Con un hijo en clase, en la guardería o con sus amigos no se puede hacer nada que pida estar juntos (instituto.no_esta):
ni su cumpleaños, ni los momentos de casa, ni su ceremonia, ni una tarde o una salida. Y la casa en la que viven tus hijos
contigo (familia.fam_casa_propia): la de siempre si dejas de vivir con alguien, o la que elijas."""
import pytest

from ayudas import partida, texto
from juego import familia as F, familia_vida as FV, menus_familia as MF, ocio_mesa
from juego.encuentros import dia_semana


def _partida(robot, etapa="nino", custodia="tuya"):
    p = partida(robot, dinero=50000, tener_hijos=True, pareja_familiar=True)
    p.j.convive = p.j.convive_casa = ""
    h = p.fam_nacer("Nora", sexo="m", via="parto", pareja="")
    h["custodia"] = custodia
    if etapa != "bebe":
        h["nacio"] -= p._fam_duracion(F.etapa("bebe")) + 2
    if etapa == "adolescente":
        h["nacio"] -= p._fam_duracion(F.etapa("nino"))
    h["cumple"], h["etapa"] = p.fam_anios(h), p.fam_etapa(h)["id"]
    assert h["etapa"] == etapa
    while dia_semana(p) != 1:
        p.dia += 1
    while custodia == "compartida" and p.fam_contigo(h):
        p.dia += 7
    return p, h


def _casas(p):
    return [l for l in p.lugares.values() if l.tipo == "casa"]


@pytest.mark.parametrize("etapa", ["nino", "adolescente"])
def test_en_clase_no_hay_cumple_ni_momentos(robot, etapa):
    p, h = _partida(robot, etapa)
    h["cumple_hoy"] = p.dia
    h.setdefault("hoy", {})["colegio"] = p.dia
    p.reloj = 11 * 60.0
    momentos = dict((m["id"], motivo) for m, motivo in p.fam_momentos(h, en_casa=True))
    cumple = next(m["id"] for m in F.MOMENTOS if m["especial"] == "cumple")
    assert "sale a las" in momentos[cumple] and all(momentos.values())
    assert FV.motivo_salida(p, h)
    h["hoy"]["recoger"] = p.dia
    p.reloj = 19 * 60.0
    assert dict((m["id"], motivo) for m, motivo in p.fam_momentos(h, en_casa=True))[cumple] == ""


def test_sin_recoger_del_colegio_no_esta_en_casa(robot):
    p, h = _partida(robot)
    h.setdefault("hoy", {})["colegio"] = p.dia
    p.reloj = 18 * 60.0                                          # acabó a las cinco y aún no has ido a por ella
    assert "recógele" in p.sis.instituto.no_esta(h) and "recógele" in FV.motivo_salida(p, h)
    assert any(m["especial"] == "recoger" and not motivo for m, motivo in p.fam_momentos(h))


def test_en_la_guarderia_tampoco(robot):
    p, h = _partida(robot, "bebe")
    p.reloj = 11 * 60.0
    assert p.sis.instituto.no_esta(h) == ""
    h["cuida"] = {"dia": p.dia, "tipo": "guarderia"}
    assert "guardería" in p.sis.instituto.no_esta(h)
    assert all(motivo for _, motivo in p.fam_momentos(h, en_casa=True))


def test_la_tarde_con_quien_no_vive_contigo_espera_a_que_salga(robot):
    p, h = _partida(robot, custodia="pareja")
    p.reloj = 11 * 60.0
    alto = len(p.app.pila)
    MF.visita(p, h)
    assert len(p.app.pila) == alto and "colegio" in robot.dicho()
    p.reloj = 19 * 60.0
    MF.visita(p, h)
    assert len(p.app.pila) == alto + 1


def test_ni_ceremonia_ni_juegos_de_mesa_ni_vestirle(robot):
    p, h = _partida(robot)
    h.setdefault("hoy", {})["colegio"] = p.dia
    p.reloj = 11 * 60.0
    casa = p.fam_casa(h)
    cer = next(c for c in p.datos["ceremonias"] if c.get("para") == "hijo")
    dinero = p.j.dinero
    assert p.sis.padrinos.celebrar(f"hijo:{h['id']}", cer, h) is False and p.j.dinero == dinero

    def nombres():
        return [x.get("nombre") for x in ocio_mesa.candidatos_casa(p, casa)]
    assert h["nombre"] not in nombres()
    h["hoy"]["recoger"] = p.dia
    p.reloj = 19 * 60.0
    assert h["nombre"] in nombres()


def test_los_hijos_siguen_en_la_casa_de_siempre(robot):
    """Vivíais en la segunda casa; al quedarte sin pareja, tus hijos no aparecen de pronto en la primera."""
    p, h = _partida(robot)
    una, otra = _casas(p)[:2]
    p.j.propiedades = [una.id, otra.id]
    p.j.pareja = p.j.convive = "lucia"
    p.relacion("lucia").update(estado="pareja", afinidad=80)
    p.j.convive_casa = otra.id
    p.dia += 1
    p.dia_familia()
    p.j.pareja = p.j.convive = p.j.convive_casa = ""
    assert p.fam_casa(h).id == otra.id


def test_mudarte_con_tus_hijos_a_otra_casa_tuya(robot):
    p, h = _partida(robot)
    una, otra = _casas(p)[:2]
    p.j.propiedades = [una.id, otra.id]
    assert p.fam_casa(h).id == una.id and not p.fam_en_casa(h, otra)
    o = next(o for o in MF.opciones_casa(p, otra) if texto(o).startswith("Mudarte aquí con Nora"))
    o.accion()
    assert p.fam_casa(h).id == otra.id and p.fam_en_casa(h, otra) and not p.fam_en_casa(h, una)
    assert not any(texto(x).startswith("Mudarte") for x in MF.opciones_casa(p, otra))
    p.j.alquiladas = {otra.id: {"renta": 1}}
    assert p.fam_casa(h).id == una.id                            # alquilada, no puede ser vuestra casa
    p.j.alquiladas = {}
    p.j.propiedades = [una.id]
    assert p.fam_casa(h).id == una.id                            # ni vendida
