"""Durante una espera larga, un fracaso idéntico no recorre la ciudad cada cuarto de hora."""
import copy

import pytest

from juego import comercio_catalogo, necesidades_npc as N
from pruebas.test_comercio_local import comprar, tienda as tienda
from pruebas.test_necesidades_npc import _persona


@pytest.fixture
def mostrador(tienda, monkeypatch):
    p, l, c = tienda
    # Una sola tienda abierta, con sus precios, existencias y caja reales.
    abierto = N._abierto
    monkeypatch.setattr(N, "_abierto", lambda partida, sitio: sitio is l and abierto(partida, sitio))
    consultas, original = [], comercio_catalogo.consulta

    def contar(partida):
        consultas.append((partida.dia, partida.reloj))
        return original(partida)

    monkeypatch.setattr(comercio_catalogo, "consulta", contar)
    q = _persona(p, lugar=l, dinero=0)
    q.hambre = 100.
    q.sed = q.sueno = q.suciedad = 0.
    return p, l, c, q, consultas


def _comprobar_espera(mostrador, monkeypatch, minutos):
    p, _, c, q, consultas = mostrador
    antes = copy.deepcopy((p.j.dinero, c.datos, q.tr_bolsillo))
    tramos, original = [], N._cuerpo

    def contar(partida, actor, tramo):
        if actor is q:
            tramos.append(tramo)
        original(partida, actor, tramo)

    monkeypatch.setattr(N, "_cuerpo", contar)
    N.avanzar(p, minutos, catchup=True)
    assert tramos == [15.] * (minutos // 15)
    assert consultas == [(p.dia, p.reloj)], "BUSQUEDA_UNICA"
    assert q.necesidades_npc == {"espera": 0.}
    assert (p.j.dinero, c.datos, q.tr_bolsillo) == antes
    assert not hasattr(p, "_consulta_catalogo_comercio")


def test_dia_completo_conserva_los_96_tramos_y_no_persiste_el_fallo(mostrador, monkeypatch):
    p, _, _, q, consultas = mostrador
    _comprobar_espera(mostrador, monkeypatch, 1440)
    assert q.salud == 10 and q.sed > 0 and q.suciedad > 0 and q.sueno > 0
    N.avanzar(p, 22, catchup=True)
    assert len(consultas) == 2 and q.necesidades_npc == {"espera": 8.}
    assert not N.persona(p, q, .05) and len(consultas) == 2
    N.avanzar(p, 8)
    assert not N.persona(p, q, .05) and len(consultas) == 3


def test_control_detecta_repeticion_de_busquedas(mostrador, monkeypatch):
    original = N.persona

    def sin_memoria(p, q, dt, salto=False, **kw):
        return original(p, q, dt, salto=salto)

    monkeypatch.setattr(N, "persona", sin_memoria)
    with pytest.raises(AssertionError, match="BUSQUEDA_UNICA"):
        _comprobar_espera(mostrador, monkeypatch, 60)


def test_cada_persona_comprueba_su_propio_bolsillo_aunque_coincidan(mostrador):
    p, l, _, q, consultas = mostrador
    otro = _persona(p, lugar=l, dinero=0)
    otro.hambre = 100
    N.avanzar(p, 60, catchup=True)
    assert len(consultas) == 2 and q.hambre == otro.hambre == 100
    assert q.necesidades_npc == otro.necesidades_npc == {"espera": 0.}
    assert q.necesidades_npc is not otro.necesidades_npc


def test_un_precio_nuevo_se_ve_sin_mover_el_reloj(mostrador, monkeypatch):
    p, l, c, q, consultas = mostrador
    q.tr_bolsillo["dinero"] = q.dinero = 1
    monkeypatch.setattr(p, "precio_producto", lambda local, producto: 2)
    N.avanzar(p, 30, catchup=True)
    assert q.hambre == 100 and q.dinero == 1
    monkeypatch.setattr(p, "precio_producto", lambda local, producto: 1)
    N.avanzar(p, 30, catchup=True)
    assert consultas == [(p.dia, p.reloj)] * 2
    assert q.hambre < 100 and q.dinero == 0 and c.caja(l)["saldo"] == 1


def test_comprador_distinto_agota_la_ultima_racion_y_obliga_a_revisar(mostrador):
    p, l, c, q, consultas = mostrador
    p.datos["comercios_historicos"][0]["existencias"] = 1
    otro = _persona(p, lugar=l, dinero=100)
    otro.hambre = 100
    N.avanzar(p, 30, catchup=True)
    # El primero vuelve a comprobar tras la venta. El segundo ya ha comido.
    assert len(consultas) == 3
    assert q.hambre == 100 and q.dinero == q.tr_bolsillo["dinero"] == 0
    assert otro.hambre < 100 and otro.necesidades_compras == 1
    assert c.caja(l)["saldo"] == 100 - otro.dinero > 0
    assert c.datos["almacenes"]["mostrador"]["stock"]["sandwich"] == 0


@pytest.mark.parametrize("cambio", ["hora", "dia", "ayuda", "necesidad", "dinero", "existencias"])
def test_cambio_durante_el_mismo_salto_repite_la_consulta(mostrador, monkeypatch, cambio):
    p, l, c, q, consultas = mostrador
    if cambio == "existencias":
        assert comprar(p, l, c, 3)["ok"]
        q.tr_bolsillo["dinero"] = q.dinero = 100

    original = N._cuerpo

    def cambiar(partida, actor, tramo):
        original(partida, actor, tramo)
        if actor is not q or len(consultas) != 1:
            return
        if cambio == "hora":
            p.reloj += 1
        elif cambio == "dia":
            p.dia += 1
        elif cambio == "ayuda":
            q.necesidades_ayuda_dia = p.dia
        elif cambio == "necesidad":
            q.hambre, q.sed = 0., 100.
        elif cambio == "dinero":
            q.tr_bolsillo["dinero"] = q.dinero = 100
        else:
            datos = copy.deepcopy(c.datos)
            datos["almacenes"]["mostrador"]["stock"]["sandwich"] = 1
            p.j.comercio_local.datos = datos

    monkeypatch.setattr(N, "_cuerpo", cambiar)
    N.avanzar(p, 30, catchup=True)
    assert len(consultas) == 2
    if cambio in ("dinero", "existencias"):
        assert q.hambre < 100 and q.necesidades_compras == 1
        assert 0 < q.dinero == q.tr_bolsillo["dinero"] < 100
    else:
        assert not c.datos and q.necesidades_npc == {"espera": 0.}
