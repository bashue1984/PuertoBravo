"""Issue 101 (1.8.3): el juego se cerraba al mirar en el móvil, en Misiones, el objetivo de la misión en curso. Se prueba
«Objetivo actual» con cada misión de serie y de los mods, en cada uno de sus pasos."""


def test_el_objetivo_de_cada_mision_en_cada_paso(robot):
    p = robot.nueva_partida()
    malos = []
    for m in p.datos["misiones"]:
        for i in range(-1, len(m.get("pasos", []))):
            p.mision = {"def": m, "paso": i, "veh": None, "enemigos": [], "objeto": None, "limite": None, "copia": None,
                        "reloj": p.reloj, "dia": p.dia, "generado": False, "recogido": False, "restos": None, "avisos": set(),
                        "quedan": None, "repeticion": False}
            try:
                assert isinstance(p.objetivo_txt(), str)
            except Exception as e:                               # noqa: BLE001
                malos.append((m["id"], i, repr(e)[:120]))
        p.mision = None
    assert not malos, malos[:10]

