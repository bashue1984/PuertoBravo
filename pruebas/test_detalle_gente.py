"""Cómo es la gente con detalle: la ropa de hoy, la voz, las manos, el olor y la forma de andar de las personas adultas; lo
fijo no cambia, la ropa sí; nada en los otros grados ni de los menores; y el editor la conoce."""
import types

from juego import aspecto_gente as A, detalle_gente as D

PERS = {"id": "noa_x", "nombre": "Noa", "genero": "m", "edad": 34}


def _p(modo="detallado", dia=1, estacion=None):
    p = types.SimpleNamespace(cfg={"aspecto_gente": modo}, dia=dia)
    p.cl_estacion = lambda: {"id": estacion} if estacion else None
    return p


def _hay(texto, lista, g="m"):
    from juego import genero as G
    return [x for x in D.AJ.lista(lista) if G.resolver(x, g) in texto]


def test_el_detallado_suma_ropa_voz_manos_olor_y_andar():
    t = A.texto(_p(), PERS)
    assert t.startswith(A.describir(PERS))
    for lista in ("ropa_m", "voces", "manos", "olores", "andares"):
        assert _hay(t, lista), (lista, t)
    assert "{" not in t and "[" not in t


def test_los_otros_grados_se_quedan_como_estaban():
    assert A.texto(_p("completo"), PERS) == A.describir(PERS)
    assert A.texto(_p("breve"), PERS) == A.describir(PERS, breve=True)
    assert A.texto(_p("no"), PERS) == ""


def test_la_voz_y_el_andar_no_cambian_y_la_ropa_si():
    textos = [A.texto(_p(dia=d), PERS) for d in range(1, 40)]
    for lista in ("voces", "manos", "olores", "andares"):
        assert len({tuple(_hay(t, lista)) for t in textos}) == 1
    assert len({tuple(_hay(t, "ropa_m")) for t in textos}) > 2


def test_la_ropa_va_con_la_estacion():
    assert _hay(A.texto(_p(estacion="invierno"), PERS), "ropa_frio")
    assert _hay(A.texto(_p(estacion="verano"), PERS), "ropa_calor")


def test_de_los_menores_nada_y_de_los_mayores_lo_suyo():
    assert D.describir(_p(), "x", "h", 17) == ""
    mayor = dict(PERS, edad=80)
    t = A.texto(_p(), mayor)
    assert _hay(t, "voces_mayor") and _hay(t, "andares_mayor")


def test_los_hijos_solo_de_adultos():
    def p_hijo(anios):
        p = _p()
        p.fam_anios = lambda h: anios
        return p
    h = {"id": 7, "genero": "h"}
    assert A.texto_hijo(p_hijo(10), h) == A.describir_hijo(h, 10)
    assert A.texto_hijo(p_hijo(25), h).startswith(A.describir_hijo(h, 25) + " ")


def test_el_editor_lo_conoce():
    from editor import esquema as E
    assert any(s[0] == "detalle_gente" for s in E.SECCIONES)
    claves = {x["k"] for x in E.ESQUEMAS["ajuste_detalle_gente"]["campos"]}
    assert set(D.AJ._n) | set(D.AJ._l) <= claves
