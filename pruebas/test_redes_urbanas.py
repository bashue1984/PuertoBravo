"""La red pública no recibe los trucos del jugador ni se mezcla entre mapas."""
import json
import random

from ayudas import elegir
from juego import estado_redes as ER, redes_urbanas as R, servicios_urbanos, inventario
from juego.entidades import Jugador
from pruebas.test_182_trucos import _partida, _poner


def test_puntos_en_todos_los_mapas_y_partidas_anteriores(robot):
    p = _partida(robot)
    mundo = p.mundo
    estado = random.getstate()
    for m in p.mapas.values():
        p.mundo = m
        for k in ER.SITIOS:
            xy = ER.punto(p, k)
            assert m.transitable(*xy), (m.id, k, xy)
            assert xy == ER.punto(p, k)
        assert {"presa", "rio", "orilla"} <= R.sitios(p).keys()
        R.zona(p)["marca"] = m.id
    p.mundo = mundo
    assert random.getstate() == estado
    assert R.zona(p)["marca"] == mundo.id
    datos = json.loads(json.dumps(p.j.a_dict()))
    j = Jugador()
    j.de_dict(datos)
    assert j.redes.datos == p.j.redes.datos
    del datos["redes_municipales"]
    j = Jugador()
    j.de_dict(datos)
    assert j.redes.datos == {}


def test_personal_y_publica(robot):
    p = _partida(robot)
    assert R.suministro(p, "luz") and R.suministro(p, "internet")
    R.averias(p)[:] = ["linea", "fibra", "cobre", "presa"]
    for tipo in R.SERVICIOS:
        assert not R.suministro(p, tipo)
    _poner(p, "electricidad_infinita", "internet_infinito", "agua_infinita", "construccion_instantanea")
    antes = p.dia, p.reloj, p.j.dinero
    for tipo in R.SERVICIOS:
        assert R.suministro(p, tipo)
        assert not R.suministro(p, tipo, publico=True)
    R.instalar(p, "isla")
    assert "isla" in R.red(p)["equipo"]
    assert antes == (p.dia, p.reloj, p.j.dinero)
    p.cfg["permitir_trucos"] = False
    assert not R.construir_gratis(p)
    assert R.suministro(p, "internet") and not R.suministro(p, "agua")
    assert not R.suministro(p, "internet", publico=True)
    p.cfg["servicios_urbanos"] = False
    assert R.suministro(p, "agua")
    assert not servicios_urbanos.opciones(p)


def test_calendario_y_respaldo(robot):
    p = _partida(robot)
    p.j.dinero = 5000
    assert not R.averias(p)
    p.dia += 7
    assert R.averias(p) == ["presa"]
    assert not R.suministro(p, "agua")
    p.teletransportar(*R.punto(p, "presa"))
    R.mantener(p, "presa")
    assert R.suministro(p, "agua")
    despues = p.j.dinero
    R.mantener(p, "presa")
    assert p.j.dinero == despues
    p.dia += 7
    assert not R.suministro(p, "luz")
    R.instalar(p, "grupo")
    assert R.suministro(p, "luz") and not R.suministro(p, "luz", publico=True)
    assert p.j.dinero == despues - R.PROPIOS["grupo"][1]
    p.dia += 1
    assert R.suministro(p, "luz", publico=True)


def test_redes_otras_epocas(robot):
    p = _partida(robot)
    p.mundo.epoca = 1929
    assert "cabina" in R.sitios(p) and "fibra" not in R.sitios(p)
    assert R.suministro(p, "telefono") and not R.suministro(p, "internet")
    p.j.dinero = 20000
    R.instalar(p, "satelite")
    assert R.plan(p, "satelite") and not R.suministro(p, "internet")
    R.instalar(p, "satelite")
    assert R.suministro(p, "internet")
    p.mundo.epoca = 1500
    assert "cabina" not in R.sitios(p) and "correo" in R.sitios(p)
    assert not R.suministro(p, "luz") and not R.suministro(p, "internet")
    assert R.plan(p, "satelite")
    p.mundo.epoca = None


def test_acceso_sin_bateria_y_presa(robot):
    p = _partida(robot, movil_bateria="apaga")
    p.j.movil_vivo.bateria = 0
    p.teletransportar(*R.punto(p, "presa"))
    inventario.abrir(p)
    elegir(robot, "Servicios urbanos, agua")
    elegir(robot, "Redes y río")
    elegir(robot, "Presa, embalse")
    antes = R.potencia(p)
    elegir(robot, "Abrir compuertas")
    assert R.potencia(p) == antes - 40
    elegir(robot, "Barca hasta Río, embarcadero de aguas abajo")
    assert R.alcance(p, "orilla")


def test_servicios_del_tomo_no_mueven_el_mapa(robot):
    from pruebas.test_cronicas_mundo import tomo
    from pruebas.test_comunidades import elegir as opcion
    p = tomo(robot)
    antes = p.mundo, p.pos(), p.dia, p.reloj
    agua = p.sis.agua_campo.dotacion()
    opcion(robot, "Roma, año")
    opcion(robot, "Servicios de la época")
    for i in range(1, 5):
        opcion(robot, "Punto " + str(i) + " de cuatro")
    assert (p.mundo, p.pos(), p.dia, p.reloj) == antes
    assert p.sis.agua_campo.dotacion() == agua + 50
    assert p.app.pila[-1].opciones[0].texto == "Servicio completado hoy"


def test_un_solo_pago_para_reparacion_del_alcalde(robot):
    from pruebas.test_184_alcalde import _partida as municipio, _alcalde
    p = municipio(robot)
    mid = p.mundo.id
    l = _alcalde(p, mid)
    tesoro = l.get("arcas")
    p.teletransportar(*R.punto(p, "linea"))
    R.averias(p)[:] = ["linea"]
    servicios_urbanos.abrir(p)
    elegir(robot, "Redes y río")
    elegir(robot, "Avería.")
    menu = p.app.pila[-1]
    dinero, prestigio = p.j.dinero, p.j.ciudadania
    fila = next(o for o in menu.opciones if o.texto.startswith("Pagar la reparación"))
    fila.accion()
    fila.accion()
    assert p.j.dinero == dinero - R.regla(p, "paga", 35) * 3
    assert R.red_publica(p, "luz") and l.get("arcas") == tesoro
    assert p.j.ciudadania > prestigio
    R.mantener(p, "linea")
    assert p.j.dinero == dinero - R.regla(p, "paga", 35) * 3


def test_cargar_en_carretera_sin_red(robot):
    p = _partida(robot, combustible=True)
    p.j.dinero = 300
    v = p.crear_vehiculo("coche_electrico", *p.pos(), 0, None)
    v.litros = 10
    R.averias(p)[:] = ["linea"]
    assert not p.repostar(v, 8, precio=1)
    assert v.litros == 10 and p.j.dinero == 300
    _poner(p, "electricidad_infinita")
    assert p.repostar(v, 8, precio=1) == 8
    assert v.litros == 18 and p.j.dinero == 292
