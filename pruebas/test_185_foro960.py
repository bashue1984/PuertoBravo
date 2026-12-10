"""Foro, mensaje 960 (1.8.4): el juego se cerraba al pasar junto a un sitio. Las marcas de misión de los lugares contaban
también las misiones «de explicación», que no se empiezan en el sitio; si en un lugar solo había una de esas (por
ejemplo, de un mod propio), el sitio salía marcado, no había misión que dar y mision_vehiculo recibía None."""
import copy


def test_un_sitio_con_solo_una_mision_de_explicacion_no_cierra_el_juego(robot):
    p = robot.nueva_partida()
    p.cfg["anunciar_lugares"] = True
    p.mision = None
    l = next(l for l in p.mundo.lugares.values() if l.tipo == "periodico")
    m = copy.deepcopy(p.datos["misiones"][0])
    m.update(id="mi_mod_explicacion", lugar=l.id, explicacion=True, tutorial=False, requiere=[], requiere_alguna=None)
    m.pop("si_clave", None)
    m.pop("si_cruce", None)
    p.datos["misiones"].append(m)
    try:
        assert m in p.misiones_disponibles() and p.mision_en_lugar(l.id) is None
        p.j.x, p.j.y = l.x, l.y
        p.lugar_act = None
        p._lugares_cercanos(l.x, l.y)                            # antes: AttributeError en mision_vehiculo
        assert p.lugar_act is l
        assert "m:" + l.id not in p.canales_lugar               # tampoco suena como sitio con misión
    finally:
        p.datos["misiones"].remove(m)
