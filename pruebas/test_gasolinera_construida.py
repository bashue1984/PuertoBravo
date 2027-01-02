"""La gasolinera que te construyes en una parcela (constructor.py) es una gasolinera de verdad: al entrar repostas,
pagando, y compras en su tienda como en las de serie, sin el atraco porque es tuya; y como negocio tuyo cuenta como
tienda de comida, con sus pasillos de gasolinera, su género y su stock. Antes era un negocio sin más: el surtidor solo
servía para que el GPS te mandara allí."""
import json

from juego import constructor as C, locales, menus_lugar


class _Azar:
    def random(self):
        return 0.99

    def uniform(self, a, b):
        return (a + b) / 2.0

    def randint(self, a, b):
        return (a + b) // 2

    def choice(self, xs):
        return xs[0]


GASOLINERA = {"ancho": 5, "fondo": 4, "plantas": [["UUUUU", "UUUUU", "TTTWA", "TTOOA"]], "puertas": [[0, 2, 0]], "ventanas": [[1, 3, 0]]}


def _gasolinera(robot):
    p = robot.nueva_partida()
    for k, v in dict(sucesos=False, patrullas_calle=False, ambulancias=False, charla_peatones="nada", combustible=True).items():
        p.cfg[k] = v
    p.t_evento = 1e9
    p.personas = []
    p.t_poblar = 1e9
    p.j.dinero = 1000000
    p.reloj = 10 * 60
    C.colocar(p, forzar=True)
    pid = "par_pb_poligono"
    assert C.comprar_parcela(p, pid)
    pr = C.proyecto(p, pid)
    pr["edificio"] = "gasolinera"
    pr["plano"] = json.loads(json.dumps(GASOLINERA))
    assert C.empezar_obra(p, pid, "media", rng=_Azar())
    for _ in range(80):
        if not C.proyecto(p, pid).get("obra"):
            break
        p.dia += 1
        C.dia(p, _Azar())
    assert C.proyecto(p, pid)["hecho"]
    C.colocar(p, forzar=True)
    l = next(l for l in p.lugares.values() if l.get("parcela") == pid and l.tipo == "negocio")
    assert l.id in p.j.propiedades
    return p, l


def test_al_entrar_en_tu_gasolinera_repostas_y_compras_como_en_cualquiera(robot):
    p, l = _gasolinera(robot)
    textos = [o.texto for o in menus_lugar.opciones_tienda(p, l)]
    assert any(t.startswith("Llenar el depósito") for t in textos)
    assert any(t.startswith("Bidón de gasolina") for t in textos)
    assert any(t.startswith("Botiquín") for t in textos), textos
    assert "Atracar la tienda" not in textos                       # es tuya
    menus_lugar.lugar(p, l)
    m = robot.app.pila[-1]
    todos = [o.texto for o in (m.opciones() if callable(m.opciones) else m.opciones)]
    assert any(t.startswith("Llenar el depósito") for t in todos) and any(t.startswith("Es tuyo") for t in todos), todos


def test_repostar_en_tu_gasolinera_se_paga(robot):
    p, l = _gasolinera(robot)
    v = p.crear_vehiculo("sedan", l.x, l.y, 0, None)
    p._subir(v, False, callar=True)
    v.litros = 5.0
    antes = p.j.dinero
    op = next(o for o in menus_lugar.opciones_tienda(p, l) if o.texto.startswith("Llenar el depósito"))
    op.accion()
    assert p.j.dinero < antes and v.litros > 5.0


def test_como_negocio_tuyo_es_una_tienda_de_gasolinera_con_genero(robot):
    p, l = _gasolinera(robot)
    assert (locales.clase_de(p, l) or {}).get("id") == "tienda"
    assert (p.tipo_tienda(l) or {}).get("id") == "gasolinera"
    textos = [o.texto for o in locales.opciones_negocio(p, l, lambda: None)]
    assert any(t.startswith("Encargar género") for t in textos), textos
