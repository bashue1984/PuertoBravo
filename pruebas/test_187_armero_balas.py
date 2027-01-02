"""Foro 1053 (1.8.6): el armero de la banda recibe munición: tus balas de reserva o comprada para él."""
from juego.menus import Menu


def test_dejar_y_comprar_balas_para_el_armero(robot):
    p = robot.nueva_partida()
    p.cfg["arsenal_banda"] = "municion"
    p.dar_arma("pistola", 60)
    p.j.dinero = 10000
    p.cfg["armas_categorias"] = False      # todo seguido; por categorías, en test_armas_por_categorias.py
    p.sis.arsenal.menu_armero()
    m = robot.app.pila[-1]
    assert isinstance(m, Menu)
    next(o for o in m.opciones if o.texto.startswith("Dejar tus balas de reserva de")).accion()
    st = p.j.arsenal
    assert st.municion.get("pistola", 0) > 0 and p.j.armas["pistola"]["reserva"] == 0
    antes = st.municion["pistola"]
    o = next(o for o in m.opciones if o.texto.startswith("Comprar") and "pistola" in o.texto.lower())
    o.varios(3)
    assert st.municion["pistola"] > antes and p.j.dinero < 10000
