"""La vivienda sigue en el barrio sin regalarle la llave al antiguo conviviente."""
import json

from juego import mudanza as MU, menus_lugar as ML
from pruebas.test_183_issue83_mudanza import _partida, _pareja, _vivir_alli, _textos


def separar(p):
    p.fin_convivencia("ruptura", callar=True)
    p.j.pareja = ""
    p.dia_mudanza()


def recargar(p):
    p.app.empezar_partida(json.loads(json.dumps(p.a_dict())))
    return p.app.partida


def test_devolver_llaves_conserva_direccion_sin_privilegios(robot):
    p = _partida(robot)
    pers, pid, _ = _pareja(p)
    casa = _vivir_alli(p, pers)
    separar(p)
    for paso in range(2):
        if paso:
            p = recargar(p)
        assert p.mud_casa_de(pid) is None and not p.mud_vive_en_su_casa()
        l = p.lugares[casa.id]
        assert p.mapas[l.mapa].lugares[l.id] is l is p.mapas[l.mapa].lugares_todos[l.id]
        assert (l.mapa, l.x, l.y, l.nombre) == (casa.mapa, casa.x, casa.y, casa.nombre)
        assert l.tipo == "casa" and not l.get("de_pareja") and not MU.es_hogar(p, l)
        assert not MU.opciones_casa(p, l) and l.id not in p.j.propiedades
    if l.mapa != p.mundo.id:
        p.cambiar_mapa(l.mapa, l.x, l.y)
    p.j.x, p.j.y = l.x, l.y
    ML.lugar(p, l)
    assert "Guardar la partida" not in _textos(p.app.pila[-1])
    p.app.pila[:] = [p]
    p.j.pareja = pid
    p.mud_propone(pers)
    otra = p.mud_casa_de(pid)
    assert otra.tipo == MU.TIPO and (otra.x, otra.y) == (casa.x, casa.y) and not MU.es_hogar(p, otra)


def test_propiedad_comprada_sigue_siendo_propia_y_no_se_filtra(robot):
    p = _partida(robot)
    pers, pid, _ = _pareja(p)
    casa = _vivir_alli(p, pers)
    p.j.propiedades.append(casa.id)
    separar(p)
    p = recargar(p)
    l = p.lugares[casa.id]
    assert l.tipo == "casa" and MU.es_hogar(p, l) and p.j.propiedades.count(l.id) == 1
    assert (l.mapa, l.x, l.y) == (casa.mapa, casa.x, casa.y)
    p.en_servidor = True
    try:
        p.mud_colocar()
        assert l.id not in p.lugares and l.id not in p.mapas[l.mapa].lugares_todos
    finally:
        p.en_servidor = False
    p.mud_colocar()
    assert MU.es_hogar(p, p.lugares[l.id])
    p.app.empezar_partida(None)
    p = p.app.partida
    assert l.id not in p.lugares and l.id not in p.mapas[l.mapa].lugares_todos
