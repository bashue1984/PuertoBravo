"""Las etiquetas de la gestión remota describen el mapa sin viajar ni cobrar."""
import copy

import pytest

from juego import ciclo_vida as C, epocas as EP, patrimonio_epocas as P
from pruebas.test_historica import partida, pasado


@pytest.mark.parametrize("desde_pasado", [False, True])
def test_epoca_en_localidades_edificios_y_detalle_sin_viaje(robot, monkeypatch, desde_pasado):
    p = partida(robot, permitir_trucos=False)
    if desde_pasado:
        pasado(p)
    destino = next(l for l in p.lugares.values() if P.edificio(p, l)
                   and EP.epoca_mapa(p, l.mapa) == (None if desde_pasado else 1929))
    mapa = p.mapas[destino.mapa]
    # Un nombre ambiguo no decide la época: la decide el mapa nativo.
    monkeypatch.setattr(mapa, "nombre", "Localidad 1929 y presente")
    monkeypatch.setattr(destino, "nombre", "Inmueble 1929 y presente")
    esperado = "Presente" if desde_pasado else "1929 / época pasada"
    cuerpo, mundo, pos, reloj = C.cuerpo(p), p.mundo, p.pos(), p.reloj
    cuentas = copy.deepcopy((p.j.dinero, p.j.banco, p.j.propiedades, p.j.empresa))
    P.menu_mapas(p)
    localidades = p.app.pila[-1]
    opcion = next(o for o in localidades.opciones if o.texto.startswith(mapa.nombre + "."))
    assert opcion.texto == mapa.nombre + ". " + esperado + ". Gestión remota"
    opcion.accion()
    edificios = p.app.pila[-1]
    assert edificios.titulo == opcion.texto
    opcion = next(o for o in edificios.opciones if o.texto.startswith(destino.nombre + "."))
    assert opcion.texto == destino.nombre + ". " + esperado + ". Gestión remota"
    assert "sin viajar ni usar sus servicios a distancia" in opcion.ayuda
    opcion.accion()
    detalle = p.app.pila[-1]
    assert detalle.titulo == opcion.texto
    assert C.cuerpo(p) is cuerpo and p.mundo is mundo and p.pos() == pos and p.reloj == reloj
    assert (p.j.dinero, p.j.banco, p.j.propiedades, p.j.empresa) == cuentas
