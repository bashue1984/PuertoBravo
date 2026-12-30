"""Una entrega se paga una vez y abastece platos reales. Las tortugas solo vuelven al mar."""
import json

from ayudas import partida
from juego import contenido, cuaderno_campo, i18n, venta_marisco as V
from juego.entidades import Jugador
from pruebas.test_acuicultura import _estanque, _lonja
from pruebas.test_comunidades import elegir, fila


def test_venta_exclusiva_en_lonja_y_ultima_racion(robot, monkeypatch):
    p = partida(robot, dinero=15000, acuicultura="tranquila", acuicultura_cuidados=False)
    l = _lonja(robot, p)
    ac = p.sis.acuicultura
    _estanque(robot, p, l)
    elegir(robot, "Iniciar lote de pulpo")
    assert ac.activo() and "pulpo" in ac.estado_txt()
    assert "faltan" in ac.cosechar(restaurantes=True)
    assert not list(V.ofertas(p)) and ac.activo()
    st = ac.st()
    st.cantidad = 2
    st.dia_inicio -= ac.dias_faltan()
    assert ac.cosechar(True, restaurantes=True) == "" and ac.activo()
    saldo, pescado = p.j.dinero, list(p.j.pescado)
    pagos = []
    monkeypatch.setattr(contenido, "ingreso", lambda p, origen, n: pagos.append((origen, n)))
    ac.menu()
    anterior = fila(p, "Abastecer a los restaurantes").accion
    elegir(robot, "Abastecer a los restaurantes")
    assert "2 raciones de pulpo" in robot.dicho() and not ac.activo()
    anterior()
    ac.cosechar(restaurantes=True)
    assert len(pagos) == 1 and pagos[0] == ("pesca", p.j.dinero - saldo) and pagos[0][1] > 0
    assert p.j.pescado == pescado and list(V.ofertas(p)) == [("pulpo", "pulpo", 2, 10)]
    assert V.consumir(p, "pulpo")
    j = Jugador()
    j.de_dict(json.loads(json.dumps(p.j.a_dict())))
    assert j.redes.datos["cuaderno_campo"]["lonja"] == {"pulpo": 1}
    assert V.consumir(p, "pulpo") and not V.consumir(p, "pulpo")
    assert not list(V.ofertas(p)) and not cuaderno_campo.archivo(p)["lonja"]


def test_refugio_independiente_sin_venta(robot):
    p = partida(robot, dinero=15000, acuicultura="tranquila", acuicultura_cuidados=False)
    ac = p.sis.acuicultura
    coste = ac.especie("tortuga")["precio_alevin"]
    assert not ac.comprar("tortuga") and not ac.activo()
    ac.comprar("ostra")
    saldo = p.j.dinero
    ac.menu()
    elegir(robot, "Apadrinar una tortuga marina")
    assert p.j.dinero == saldo - coste
    ac.menu()
    elegir(robot, "Refugio de tortugas")
    assert "Faltan 7 días" in robot.dicho()
    p.dia += 7
    ac.menu()
    liberar = fila(p, "Liberar la tortuga").accion
    elegir(robot, "Liberar la tortuga")
    liberar()
    assert ac.st().stats["tortugas_liberadas"] == 1 and ac.st().especie == "ostra"
    assert p.j.dinero == saldo - coste and not list(V.ofertas(p))
    cuaderno_campo.archivo(p)["lonja"] = {"tortuga": 1}
    assert not list(V.ofertas(p)) and not V.consumir(p, "tortuga")


def test_venta_solo_local_y_existencias_reales(robot, monkeypatch):
    p = partida(robot, dinero=15000, acuicultura="tranquila", acuicultura_cuidados=False)
    ac = p.sis.acuicultura
    ac.comprar("langosta")
    ac.st().dia_inicio -= ac.dias_faltan()
    stock = cuaderno_campo.archivo(p)["lonja"] = {"gamba": 4, "osta": 3, "pulpo": -3, "atun": True, "carpa": "50"}
    assert [f[0] for f in V.ofertas(p)] == ["gamba"]
    saldo = p.j.dinero
    monkeypatch.setattr(p, "online_activo", lambda: True)
    assert not list(V.ofertas(p)) and not V.consumir(p, "gamba")
    assert not ac.cosechar(restaurantes=True) and ac.activo()
    assert stock["gamba"] == 4 and p.j.dinero == saldo


def test_todas_las_especies_comestibles_e_ingles(robot, monkeypatch):
    p = partida(robot, dinero=50000, acuicultura="tranquila", acuicultura_cuidados=False)
    ac = p.sis.acuicultura
    for sp in ac.especies():
        if sp["id"] == "tortuga":
            continue
        ac.comprar(sp["id"])
        ac.st().dia_inicio -= ac.dias_faltan()
        assert "restaurantes" in ac.cosechar(restaurantes=True)
    assert len(list(V.ofertas(p))) == 20
    anterior = i18n.actual()
    try:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", "en")
        assert i18n.cargar("en") == "en"
        nombres = {ident: nombre for ident, nombre, n, precio in V.ofertas(p)}
        assert nombres["pulpo"] == "octopus" and nombres["vieira"] == "scallop"
        ac.menu()
        assert fila(p, "Sponsor a sea turtle").ayuda
    finally:
        monkeypatch.setenv("PUERTOBRAVO_IDIOMA", anterior)
        i18n.cargar(anterior)
