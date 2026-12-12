"""Foro (1.8.6), tres fallos:
- 1111: tras firmar el divorcio, la opción de firmar seguía en el menú del juzgado y, al pulsarla, se anunciaba otro reparto
  mayor y una pensión (no se cobraba, pero lo parecía).
- 1121: una misión saltada tras tres fallos se repetía desde el diario sin recompensa, aunque nunca se cobró.
- 1123: el coche de prácticas de la autoescuela y los que te dejan en una misión contaban como robados al subir."""
from juego import menus_mejoras as MM
from juego.menus import Menu, Opcion


def _partida(robot):
    p = robot.nueva_partida()
    p.t_evento = 1e9
    return p


# ------------------------------------------------------------------ 1111: el divorcio no se firma dos veces
def test_firmar_sin_divorcio_pendiente_no_anuncia_otro_reparto(robot):
    p = _partida(robot)
    pers = next(x for x in p.dato_adulto("personas"))
    r = p.relacion(pers["id"])
    r.pop("sep", None)
    antes = len(robot.app.pila)
    MM.firma(p, pers["id"], pers)
    assert len(robot.app.pila) == antes                          # no abre la escena
    assert "Ya no tienes ningún divorcio pendiente de firmar" in robot.dicho()


def test_las_opciones_del_juzgado_se_recalculan_al_leer_el_menu(robot):
    _partida(robot)
    estado = {"firma": True}
    salir = Opcion("Salir", None)
    m = Menu(robot.app, "Juzgado", [Opcion("Leer el tablón", None), salir])
    MM._insertar(m, [], lambda: [Opcion("Firmar el divorcio", None)] if estado["firma"] else [])
    assert [o.texto for o in m.opciones] == ["Leer el tablón", "Firmar el divorcio", "Salir"]
    estado["firma"] = False                                      # ya firmado
    m.refrescar(False)
    assert "Firmar el divorcio" not in [o.texto for o in m.opciones]


# ------------------------------------------------------------------ 1121: la misión saltada se cobra al hacerla
def test_la_mision_saltada_se_cobra_al_hacerla_desde_el_diario(robot):
    p = _partida(robot)
    m = next(x for x in p.datos["misiones"] if not x.get("repetible") and (x.get("recompensa") or {}).get("dinero"))
    p.completadas.append(m["id"])
    p.saltadas.append(m["id"])
    p.iniciar_mision(m, repeticion=True)
    assert "cobras la recompensa que quedó pendiente" in robot.dicho()
    dinero = p.j.dinero
    p._completar_mision()
    assert p.j.dinero > dinero and m["id"] not in p.saltadas
    assert p.completadas.count(m["id"]) == 1
    # y la segunda vez ya es una repetición sin pago
    p.iniciar_mision(m, repeticion=True)
    dinero = p.j.dinero
    p._completar_mision()
    assert p.j.dinero == dinero


# ------------------------------------------------------------------ 1123: el coche prestado no es robado
def _coche_junto(p, prestado):
    j = p.j
    v = p.crear_vehiculo("utilitario", j.x + 1.5, j.y, 0, "aparcado", "el coche de prácticas", "mision")
    v.cerrado = False
    v.prestado = prestado
    return v


def test_el_coche_prestado_de_una_mision_no_cuenta_como_robado(robot):
    p = _partida(robot)
    robados = p.j.stats["vehiculos_robados"]
    v = _coche_junto(p, True)
    p._entrar_salir()
    assert p.j.veh is v
    assert p.j.stats["vehiculos_robados"] == robados and not getattr(v, "robado", False)
    assert not getattr(v, "puente", False)                       # la llave está puesta


def test_un_coche_ajeno_abierto_sigue_siendo_robado(robot):
    p = _partida(robot)
    robados = p.j.stats["vehiculos_robados"]
    v = _coche_junto(p, False)
    p._entrar_salir()
    assert p.j.veh is v and p.j.stats["vehiculos_robados"] == robados + 1


def test_las_misiones_marcan_prestado_el_coche_abierto(robot):
    p = _partida(robot)
    m = next(x for x in p.datos["misiones"] if any(paso.get("tipo") == "robar" and paso.get("abierto") for paso in x.get("pasos", [])))
    k = next(i for i, paso in enumerate(m["pasos"]) if paso.get("tipo") == "robar" and paso.get("abierto"))
    p.iniciar_mision(m)
    p.mision["paso"] = k - 1
    p._siguiente_paso()
    v = p.mision["veh"]
    assert v is not None and v.prestado
