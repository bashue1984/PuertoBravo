"""1.8.4, foro 907: «tengo una novia que vive en otra localidad y le pido que se mude a casa de mi abuela. Ella me dice que
sí... cuando intento pasar la noche con ella, el juego no me deja porque dice que está en otra localidad, ¡a pesar de que
aparece en casa!». El juego miraba su sitio de siempre (el de los datos), no la casa donde vivís. Ahora, si vive contigo y
su sitio de antes queda en otra localidad, su sitio de cada día es vuestra casa, sea cual sea de las tuyas."""
from juego import encuentros


def _pareja_de_otra_localidad(p):
    p.cfg["adultos"] = True
    aqui = p.mundo.id
    pers = next(x for x in p.dato_adulto("personas")
                if p.lug(x.get("lugar")) is not None and p.lug(x.get("lugar")).mapa != aqui)
    j = p.j
    j.pareja = pers["id"]
    r = p.relacion(pers["id"])
    r["afinidad"] = 90
    r["citas"] = 10
    return pers


def _convivir(p, pers, casa):
    """Lo mismo que deja pedir_convivir cuando dice que sí (sin depender de si a esa persona le apetece)."""
    j = p.j
    j.convive, j.convive_casa, j.convive_desde = pers["id"], casa.id, p.dia
    j.convive_hoy = {"visto": p.dia}
    return True, ""


def _casas_mias(p):
    return [l for l in p.mundo.lugares.values() if l.tipo == "casa"]


def test_vive_contigo_y_su_sitio_es_vuestra_casa(robot):
    p = robot.nueva_partida()
    pers = _pareja_de_otra_localidad(p)
    antes = p.lug(pers["lugar"])
    assert encuentros.base(p, pers) is antes and not encuentros.misma_localidad(p, pers)
    for casa in _casas_mias(p)[:3]:                              # la de la abuela o cualquier otra casa tuya
        if casa.id not in p.j.propiedades:
            p.j.propiedades.append(casa.id)
        ok, frase = _convivir(p, pers, casa)
        assert ok, frase
        assert encuentros.base(p, pers) is casa, casa.id
        assert encuentros.sin_otro_sitio(p, pers)
        assert encuentros.misma_localidad(p, pers), casa.id
        p.j.x, p.j.y = casa.x, casa.y
        p.reloj = 23 * 60                                       # de noche está en casa
        assert p.pareja_en_casa() and encuentros.juntos(p, pers), casa.id
        assert "otra localidad" not in encuentros.donde_txt(p, pers)
    p.reloj = 11 * 60                                            # de día, sin sitio en esta localidad, tampoco «está en el trabajo» lejos
    assert not encuentros.presente(p, pers) or encuentros.base(p, pers).id == p.j.convive_casa


def test_pasar_la_noche_y_hacer_planes_en_casa(robot):
    p = robot.nueva_partida()
    pers = _pareja_de_otra_localidad(p)
    casa = p.lugares["casa_abuela"]
    ok, frase = _convivir(p, pers, casa)
    assert ok, frase
    p.j.x, p.j.y = casa.x, casa.y
    p.reloj = 22 * 60
    from juego import menus_adultos
    n = len(robot.app.voz.registro)
    menus_adultos.vida_social(p, directo=pers["id"])
    robot.frames(2)
    m = robot.app.pila[-1]
    noche = next(o for o in m.opciones if o.texto == "Pasar la noche juntos")
    noche.accion()
    robot.frames(2)
    dicho = " ".join(str(x) for x in robot.app.voz.registro[n:])
    assert "misma localidad" not in dicho, dicho


def test_si_vivis_en_otra_localidad_y_tu_estas_lejos_no_es_tu_localidad(robot):
    p = robot.nueva_partida()
    pers = _pareja_de_otra_localidad(p)
    otra = next((l for l in p.lugares.values() if l.tipo == "casa" and l.mapa != p.mundo.id), None)
    if otra is None:
        return
    p.j.propiedades.append(otra.id)
    ok, frase = _convivir(p, pers, otra)
    assert ok, frase
    assert encuentros.base(p, pers).mapa == otra.mapa
    assert not encuentros.misma_localidad(p, pers)              # vivir juntos no la trae a donde estás tú
