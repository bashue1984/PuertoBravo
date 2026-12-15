"""Los sueños al dormir (suenos_noche.py, suenos_noche_escena.py y suenos_noche_mundo.py), las sustancias que quitan la
voluntad (voluntad.py) y el tiempo real (tiempo_real.py): foro, mensajes 1151 y 1152.

Lo importante: nada de lo soñado cuenta en la partida de verdad (dinero, búsqueda, salud, relaciones, lo que se guarda),
los eróticos solo con el contenido para adultos, cada cosa con su opción, y la voluntad y el reloj como se piden."""
import json
import random

import pygame
import pytest

from juego import cifrado, config, duracion_dia, menus_partidas, opciones_dep, tiempo_real
from juego import suenos_noche as SN
from juego.suenos_noche_escena import PantallaSueno
from ayudas import partida

OPCIONES = ("suenos_noche", "suenos_modo", "suenos_mundo", "suenos_pesadillas", "suenos_sin_logica", "suenos_cortes", "suenos_ruidos",
            "suenos_huella", "suenos_diario", "suenos_eroticos", "suenos_humedos", "drogas_voluntad", "reloj_sistema", "viajes_reales")


def _foto(d):
    """La partida guardada sin lo que cambia solo por el paso del tiempo real ni lo que se apunta del sueño."""
    d = json.loads(json.dumps(d, default=str))
    d.pop("momento", None)
    d["jugador"] = {k: v for k, v in d["jugador"].items() if not k.startswith("sno_")}
    return d


def _sin_lugar(d):
    d = _foto(d)
    d.pop("lugar", None)
    return d


def _distintas(a, b):
    """Las claves que cambian entre dos fotos, para que el fallo diga cuáles."""
    out = [k for k in set(a) | set(b) if k != "jugador" and a.get(k) != b.get(k)]
    ja, jb = a.get("jugador", {}), b.get("jugador", {})
    return out + ["jugador." + k for k in set(ja) | set(jb) if ja.get(k) != jb.get(k)]


def _hasta_cerrar(robot, tecla=pygame.K_RETURN, maximo=60):
    for _ in range(maximo):
        if not any(isinstance(x, PantallaSueno) for x in robot.app.pila):
            return True
        robot.tecla(tecla)
    return False


def test_hay_suenos_de_los_cuatro_tonos_y_las_tres_clases(robot):
    p = partida(robot)
    todos = SN.catalogo(p)
    assert len(todos) >= 30
    assert {s["tono"] for s in todos} == set(SN.TONOS)
    assert {s["clase"] for s in todos} == set(SN.CLASES)
    for s in todos:                                               # los sonidos de los pasos existen en el juego
        for paso in s.get("pasos") or []:
            for k in ("sonido", "bucle"):
                assert not paso.get(k) or paso[k] in p.mez.sonidos, (s["id"], paso[k])
    for n in ("sueno_entrar", "sueno_salir", "sueno_sobresalto", "sueno_giro", "amb_sueno", "amb_pesadilla",
              "voluntad_pierde", "amb_sin_voluntad", "voluntad_vuelve"):
        assert n in p.mez.sonidos, n


def test_un_sueno_contado_no_cambia_nada_de_la_partida(robot):
    p = partida(robot, dinero=321, suenos_huella="nada")
    p.j.estrellas = 0
    antes = _foto(p.a_dict())
    assert p.sis.suenos_noche.sonar("vuelo_tranquilo", modo="jugar", rng=random.Random(3))
    assert isinstance(robot.app.pila[-1], PantallaSueno) and p.sis.suenos_noche.sonando()
    assert _hasta_cerrar(robot)
    assert robot.app.pila[-1] is p and not p.sis.suenos_noche.sonando()
    assert _foto(p.a_dict()) == antes, _distintas(_foto(p.a_dict()), antes)      # ni un euro, ni la hora, ni la salud: nada
    st = p.j.suenos_noche
    assert st.noches == 1 and st.ultima == p.dia and st.diario[-1]["id"] == "vuelo_tranquilo" and "vuelo_tranquilo" in st.vistos
    assert "Te despiertas" in robot.dicho() or "Abres los ojos" in robot.dicho() or "despierta" in robot.dicho()


def test_un_sueno_que_se_suena_solo_avanza_y_elige_solo(robot):
    p = partida(robot, suenos_cortes="no", suenos_ruidos=False)
    antes = _foto(p.a_dict())
    assert p.sis.suenos_noche.sonar("tren_mar", modo="solo")
    for _ in range(120):
        if not p.sis.suenos_noche.sonando():
            break
        robot.frames(1, dt=1.0)
    assert not p.sis.suenos_noche.sonando()
    assert "En el sueño, eliges" in robot.dicho()
    assert _foto(p.a_dict()) == antes, _distintas(_foto(p.a_dict()), antes)


def test_escape_abre_la_pausa_del_sueno_y_f1_dice_las_teclas(robot):
    p = partida(robot)
    p.sis.suenos_noche.sonar("examen", modo="jugar")
    robot.tecla(pygame.K_F1)
    assert "Estás soñando" in robot.app.voz.registro[-1] or "Estás soñando" in robot.dicho()
    robot.tecla(pygame.K_ESCAPE)
    m = robot.app.pila[-1]
    assert m.titulo == "El sueño, en pausa"
    m.i = next(k for k, o in enumerate(m.opciones) if o.texto == "Despertar ahora")
    robot.tecla(pygame.K_RETURN)
    assert robot.app.pila[-1] is p and not p.sis.suenos_noche.sonando()


def test_al_despertar_se_repite_lo_dicho_al_dormir(robot):
    p = partida(robot, suenos_ruidos=False, suenos_cortes="no")
    p.decir("Duermes ocho horas. Salud al máximo.", True)
    p.sis.suenos_noche.sonar("padre_muelle", modo="jugar")
    _hasta_cerrar(robot)
    assert "Al despertar: Duermes ocho horas" in robot.dicho()


def test_un_sueno_en_el_mundo_no_cuenta_y_guardar_guarda_lo_de_verdad(robot, tmp_path):
    p = partida(robot, dinero=77)
    app = robot.app
    robot.frames(5)                                                # lo que la partida prepara en sus primeros fotogramas
    antes = _sin_lugar(p.a_dict())
    assert p.sis.suenos_noche.sonar("lluvia_dinero", modo="jugar")
    s = app.partida
    assert s is not p and s.sis.suenos_noche.mundo_activo() is not None
    assert s.j.dinero == 77 + 5000                                 # en el sueño, llueve dinero
    assert "Estás soñando" in s.objetivo_txt()
    # guardar soñando escribe la partida de verdad; el guardado automático no hace nada
    assert menus_partidas.escribir_ranura(s, "9")
    guardada = cifrado.leer_json(menus_partidas._archivo("9"))
    assert guardada["jugador"]["dinero"] == 77 and "77 euros" in guardada["resumen"]
    assert guardada["jugador"]["empresa_temporal"] == antes["jugador"]["empresa_temporal"]
    n = len(app.voz.registro)
    menus_partidas.autoguardar(s)
    assert not any("guardada automáticamente" in x for x in app.voz.registro[n:])
    robot.frames(3)
    s.sis.suenos_noche.despertar_ahora()
    robot.frames(3)
    r = app.partida
    assert r is not s and r is not p and getattr(app, "sueno_mundo", None) is None
    ahora = _sin_lugar(r.a_dict())
    reloj_real = antes.pop("reloj")
    avance = ahora.pop("reloj") - reloj_real
    assert 0 <= avance < 2                                       # solo los fotogramas jugados al despertar
    ca = antes["jugador"]["empresa_temporal"]["relojes"]
    cb = ahora["jugador"]["empresa_temporal"]["relojes"]
    era = ca["actual"]
    assert ca["epocas"][era]["reloj"] == pytest.approx(reloj_real)
    assert cb["epocas"][era]["reloj"] == pytest.approx(reloj_real + avance)
    assert cb["total"] - ca["total"] == pytest.approx(avance)
    assert cb["epocas"][era]["minutos"] - ca["epocas"][era]["minutos"] == pytest.approx(avance)
    # Comprobados esos tres contadores, todo el resto de la empresa y las épocas debe ser idéntico.
    for calendario in (ca, cb):
        calendario.pop("total")
        calendario["epocas"][era].pop("reloj")
        calendario["epocas"][era].pop("minutos")
    for d in (ahora, antes):                                       # y lo que corre con cada fotograma jugado: la batería, el tiempo...
        for k in ("mv2_bateria", "jp_t_robo"):
            d["jugador"].pop(k, None)
        d["jugador"]["stats"].pop("tiempo", None)
    assert r.j.dinero == 77 and ahora == antes, _distintas(ahora, antes)
    assert r.j.suenos_noche.ultima == r.dia


def test_morir_o_que_te_detengan_sonando_te_despierta(robot):
    for ident, que in (("tiroteo_plaza", "morir"), ("persecucion", "detener")):
        p = partida(robot, dinero=50)
        app = robot.app
        salud, completadas = p.j.salud, list(p.completadas)
        assert p.sis.suenos_noche.sonar(ident, modo="jugar")
        s = app.partida
        assert s is not p
        if que == "morir":
            s.j.salud = 0
            s.morir()
        else:
            assert s.j.puntos_busqueda > 0                          # en la persecución te busca la policía
            s.detener()
        assert s.transicion
        robot.frames(3)
        r = app.partida
        assert r is not s and r.j.salud == salud and r.j.dinero == 50 and r.completadas == completadas
        assert r.j.puntos_busqueda == 0 and not r.jus_preso()
        app.volver_al_menu()


def test_con_la_policia_detras_el_sueno_se_cuenta(robot):
    p = partida(robot)
    p.j.estrellas = 2
    assert not p.sis.suenos_noche.puede_mundo()
    assert p.sis.suenos_noche.sonar("persecucion", modo="jugar")
    assert isinstance(robot.app.pila[-1], PantallaSueno) and robot.app.partida is p


def test_en_un_servidor_no_se_suena(robot):
    p = partida(robot)
    p.en_servidor = True
    assert not p.sis.suenos_noche.activo() and not p.sis.suenos_noche.sonar("vuelo_tranquilo")
    p.en_servidor = False
    p.cfg["suenos_noche"] = "no"
    assert not p.sis.suenos_noche.activo()
    p.pasar_horas(8, dormir=True)
    assert not p.sis.suenos_noche.pendiente()


def test_al_dormir_cada_noche_se_suena(robot):
    p = partida(robot, suenos_noche="cada_noche", suenos_modo="jugar", suenos_mundo=False)
    SN.AJ.n["espera_inicio"] = 0
    p.pasar_horas(8, dormir=True)
    assert p.sis.suenos_noche.pendiente()
    robot.frames(2)
    assert isinstance(robot.app.pila[-1], PantallaSueno)
    _hasta_cerrar(robot)
    p.pasar_horas(8, dormir=True)                                  # otro día
    p.j.suenos_noche.ultima = p.dia                                # ya soñaste hoy
    assert p.sis.suenos_noche.tirar(8) is None


def test_los_eroticos_solo_con_el_contenido_para_adultos(robot):
    p = partida(robot)
    sis = p.sis.suenos_noche
    rng = random.Random(1)
    for adultos, eroticos in ((False, "a_menudo"), (True, "no")):
        p.cfg["adultos"], p.cfg["suenos_eroticos"] = adultos, eroticos
        assert all(sis.elegir(rng=rng)["tono"] != "erotico" for _ in range(200))
        assert not sis.sonar("playa_noche")
        assert sis.pesos_tono()["erotico"] == 0
    p.cfg["adultos"], p.cfg["suenos_eroticos"] = True, "a_veces"
    assert any(sis.elegir(rng=rng)["tono"] == "erotico" for _ in range(300))
    p.cfg["adultos"] = False
    assert not sis.adultos_permite({"tono": "raro", "adultos": True})


def test_el_sueno_humedo_igual_con_protagonista_hombre_o_mujer(robot):
    for genero in ("h", "m"):
        p = robot.nueva_partida(genero=genero)
        p.cfg["adultos"], p.cfg["suenos_humedos"], p.cfg["suenos_eroticos"], p.cfg["suenos_ruidos"] = True, True, "a_veces", False
        SN.AJ.n["humedo_pct"] = 100
        assert p.sis.suenos_noche.final_de("humedo") == "humedo"
        p.cfg["suenos_humedos"] = False
        assert p.sis.suenos_noche.final_de("humedo") == "suave"
        p.cfg["suenos_humedos"] = True
        ficha = next(s for s in SN.catalogo(p) if s["id"] == "tormenta_hotel")
        p.sis.suenos_noche.contar_despertar(ficha, "humedo", {"donde": "casa"})
        dicho = robot.app.voz.registro[-1]
        assert ("acalorada" if genero == "m" else "acalorado") in dicho or ("sábanas" in dicho), dicho
        robot.app.volver_al_menu()


def test_cortes_ruidos_y_pesadillas_se_apagan(robot):
    p = partida(robot, suenos_cortes="no", suenos_ruidos=False, suenos_pesadillas="no")
    sis = p.sis.suenos_noche
    SN.AJ.n["ruido_pct"] = 100
    assert sis.corte_pct() == 0 and sis.final_de("corte") == "suave" and sis.final_de("ruido") == "suave"
    rng = random.Random(5)
    assert all(sis.elegir(rng=rng)["tono"] != "pesadilla" for _ in range(200))
    p.cfg["suenos_ruidos"] = True
    assert sis.final_de("suave") == "ruido"


def test_con_la_huella_una_pesadilla_baja_el_animo(robot):
    p = partida(robot, suenos_huella="animo", suenos_ruidos=False)
    ficha = next(s for s in SN.catalogo(p) if s["id"] == "avion_cae")
    antes = p.j.animo
    p.sis.suenos_noche.contar_despertar(ficha, "muerte", {"donde": "casa"})
    assert p.j.animo < antes
    p.cfg["suenos_huella"] = "nada"
    antes = p.j.animo
    p.sis.suenos_noche.contar_despertar(ficha, "muerte", {"donde": "casa"})
    assert p.j.animo == antes


def test_el_diario_de_suenos_en_el_movil_y_su_opcion(robot):
    p = partida(robot, suenos_ruidos=False)
    ficha = next(s for s in SN.catalogo(p) if s["id"] == "dientes")
    p.sis.suenos_noche.contar_despertar(ficha, "corte", {"donde": "casa"})
    assert "dientes" in p.sis.suenos_noche.diario_txt().lower()
    p.cfg["suenos_diario"] = False
    n = len(p.j.suenos_noche.diario)
    p.sis.suenos_noche.contar_despertar(ficha, "corte", {"donde": "casa"})
    assert len(p.j.suenos_noche.diario) == n


def test_las_opciones_tienen_su_valor_de_serie_ayuda_y_foto(robot):
    from juego import menus_opciones
    serie = {"suenos_noche": "normal", "suenos_modo": "jugar", "suenos_mundo": True, "suenos_pesadillas": "normal", "suenos_sin_logica": True,
             "suenos_cortes": "normal", "suenos_ruidos": True, "suenos_huella": "nada", "suenos_diario": True, "suenos_eroticos": "a_veces",
             "suenos_humedos": True, "drogas_voluntad": "suave", "reloj_sistema": True, "viajes_reales": False}
    for k, v in serie.items():
        assert config.POR_DEFECTO[k] == v, k
        assert k in opciones_dep.FOTO, k
    assert "tiempo_real" in config.OPCIONES["duracion_dia"]
    secciones = menus_opciones.opciones(robot.app, abrir=False, construir=True)
    vistas = {}

    def recorrer(ops):
        for o in ops:
            if getattr(o, "clave", None):
                vistas[o.clave] = o
            recorrer(getattr(o, "hijas", None) or [])
    recorrer(secciones)
    for k in OPCIONES:
        assert k in vistas, k
        assert vistas[k].ayuda and len(vistas[k].ayuda) > 80, k


def test_la_voluntad_se_pierde_y_vuelve(robot):
    p = partida(robot, adultos=True, drogas_voluntad="suave")
    s = p.sustancia("niebla")
    assert s and s.get("voluntad") and s.get("sonido") == "tomar_pastillas"
    p.j.efectos.append({"id": "niebla", "t": 60.0, "total": 120.0, "fase": "pico"})
    robot.frames(1)
    v = p.sis.voluntad
    assert v.trance is not None and "F1 dice cuánto queda" in robot.dicho()
    assert all(a in ("vagar", "correr", "quieto", "reir", "tumbarse") for a in v.trance["acciones"])
    v.t_aviso = -99
    x, y = p.pos()
    robot.tecla(pygame.K_e)                                        # tu cuerpo no te obedece
    assert "Tu cuerpo no te obedece" in robot.dicho() or "no responde" in robot.dicho()
    robot.tecla(pygame.K_F1)
    assert "Quedan unos" in robot.app.voz.registro[-1]
    v.trance["accion"], v.trance["t_accion"] = "vagar", 99
    robot.frames(10)
    assert pygame.K_UP in robot.app.teclas or (x, y) != p.pos()    # el cuerpo anda solo
    v.trance["queda"] = 0.01
    robot.frames(2)
    assert v.trance is None and "Mientras no mandabas" in robot.dicho()
    assert any(e.get("voluntad_hecha") for e in p.j.efectos)       # la misma toma no vuelve a quitártela


def test_sin_la_opcion_o_al_volante_no_se_pierde_la_voluntad(robot):
    p = partida(robot, adultos=True, drogas_voluntad="no")
    p.j.efectos.append({"id": "niebla", "t": 60.0, "total": 120.0, "fase": "pico"})
    robot.frames(2)
    assert p.sis.voluntad.trance is None
    p.cfg["drogas_voluntad"], p.cfg["adultos"] = "completa", False
    robot.frames(2)
    assert p.sis.voluntad.trance is None


def test_el_tiempo_real(robot):
    cfg = {"duracion_dia": "tiempo_real", "duracion_dia_minutos": 60, "viajes_reales": True}
    assert duracion_dia.minutos_dia(cfg) == 1440 and duracion_dia.minutos_dia(cfg, en_servidor=True) == duracion_dia.NORMAL_SERVIDOR
    assert tiempo_real.compresion(cfg, 8) == 1.0 and tiempo_real.segundos_viaje(cfg, 10) == 10 * tiempo_real.AJ("viaje_factor")
    assert tiempo_real.compresion(dict(cfg, duracion_dia="normal"), 8) == 8
    p = partida(robot, duracion_dia="tiempo_real", reloj_sistema=True)
    tr_ = p.sis.tiempo_real
    import time
    ahora = time.mktime((2026, 12, 11, 17, 30, 0, 0, 0, -1))
    p.j.stats["tiempo"] = 0
    tr_.poner_hora(ahora)
    assert abs(p.reloj - (17 * 60 + 30)) < 0.01                    # una partida nueva toma la hora del ordenador
    p.j.stats["tiempo"] = 999
    p.reloj, dia = 16 * 60.0, p.dia
    assert abs(tr_.poner_hora(ahora) - 90) < 0.01 and abs(p.reloj - (17 * 60 + 30)) < 0.01 and p.dia == dia
    p.reloj = 18 * 60.0                                            # nunca hacia atrás, ni un día entero de más: se queda
    assert abs(tr_.poner_hora(ahora) + 30) < 0.01 and p.dia == dia and p.reloj == 18 * 60.0
    tr_.momento = ahora - 23.5 * 3600                              # guardada hace casi un día: hasta la misma hora del día siguiente
    tr_.poner_hora(ahora)
    assert p.dia == dia + 1 and abs(p.reloj - (17 * 60 + 30)) < 0.01
    p.cfg["reloj_sistema"] = False
    assert not tr_.activo()


def test_el_sueno_no_empieza_encima_de_otro_menu(robot):
    """Te acuestas desde un menú y, antes de que empiece el sueño, abres otro (la lotería de un bar): el sueño no se abre
    encima de ese, que dejaría el menú sin salida; sobre el menú desde el que te acostaste, sí (GitHub, ronda en inglés)."""
    from juego.menus import Menu, Opcion
    p = partida(robot, suenos_noche="cada_noche", suenos_modo="jugar", suenos_mundo=False)
    app = robot.app
    cama = Menu(app, "Dormir", [Opcion("Volver", lambda: app.cerrar())])
    app.abrir(cama)
    p.pasar_horas(8, dormir=True)
    tarea = next(t for t in app.tareas_fondo if isinstance(t, SN.TareaSueno))
    assert tarea.origen is cama
    otro = Menu(app, "Lotería", [Opcion("Comprar un billete", lambda: None)])
    app.abrir(otro)
    robot.frames(int(SN.TareaSueno.FPS * (SN.AJ("espera_max") + 1)))
    assert not any(isinstance(x, PantallaSueno) for x in app.pila) and app.pila[-1] is otro
    assert tarea not in getattr(app, "tareas_fondo", [])               # pasado el tiempo, se descarta
    app.cerrar(otro)
    p.pasar_horas(8, dormir=True)                                      # otro día, desde el mismo menú: ahí sí
    robot.frames(int(SN.TareaSueno.FPS * (SN.AJ("espera_inicio") + 1)))
    assert any(isinstance(x, PantallaSueno) for x in app.pila)
