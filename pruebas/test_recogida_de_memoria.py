"""Lo cargado al abrir el juego se aparta de los repasos de memoria de Python (app.apartar_lo_cargado), que si no paran el
juego de vez en cuando. Se cuenta lo que queda por repasar, no cuánto se tarda."""
import gc

from juego.app import apartar_lo_cargado


def test_tras_cargar_el_juego_no_queda_casi_nada_que_repasar(app):
    antes = len(gc.get_objects())
    try:
        apartar_lo_cargado()
        assert antes > 50000 and len(gc.get_objects()) < antes / 20
        assert app.datos["misiones"] and app.mapas               # lo apartado sigue ahí y se usa igual
    finally:
        gc.unfreeze()                                            # el juego de esta prueba se tiene que poder soltar
