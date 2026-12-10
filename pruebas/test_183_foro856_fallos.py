"""1.8.3, diez fallos que contaron en el foro, arreglados de raíz:

1. La IA local: «Probar ahora» decía que no contestaba mientras el modelo aún cargaba, y si el programa se cerraba solo
   (puerto ocupado, memoria, archivo roto) no se sabía por qué y se relanzaba sin fin.
2. El editor de vehículos llamaba «Motores de esta clase» a una lista de sonidos de motor.
3. El actualizador no borraba los archivos que una versión deja de repartir.
4. De policía, el conductor que se baja y huye a pie no se podía seguir: ni GPS, ni Q, ni hacia dónde iba.
5. La heladería no daba la furgoneta de los helados para trabajar.
6. De policía, al tercer apercibimiento te echaban siempre, y los apercibimientos no caducaban nunca.
7. Los guardaespaldas y la banda disparaban a los rivales de un deporte o de una pelea a puñetazos.
8. La ambulancia del móvil solo subía la salud: la pierna rota seguía rota.
9. El desodorante y los demás productos de aseo se anunciaban «para comer tal cual».
10. La música propia y la radio sonaban a volúmenes muy distintos.
"""
import os

import numpy as np
import pygame
import pytest

from pruebas.test_actualizador import _edicion_oficial  # noqa: F401

from juego import actualizador as A, agente as AG, compra as C, config, ia, mundo as M, musica, opciones_dep, rutas
from juego.entidades import Persona
from juego.menus import Menu

from pruebas.test_171_tanda5 import _a, _agente, _aviso, _empezar, _hasta, _persona, _solo_avisos, _texto, _todo
from ayudas.menus import cambiar_opcion, cambiar_opciones

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


@pytest.fixture
def datos_de_serie():
    yield
    M.cargar_datos()


# ====================================================================== 1. la IA local
class Proceso:
    """Un llama-server de pega: vive hasta que se le dice que muera, con el código que sea."""

    def __init__(self, codigo=None):
        self.codigo = codigo
        self.returncode = codigo

    def poll(self):
        self.returncode = self.codigo
        return self.codigo

    def terminate(self):
        self.codigo = self.returncode = 0

    def wait(self, t=None):
        return self.codigo

    def kill(self):
        self.terminate()


@pytest.fixture
def local(monkeypatch, tmp_path):
    """El modelo local de pega: programa y modelo «instalados», el arranque no abre nada y las peticiones las contesta quien diga la prueba."""
    estado = {"listo_en": 3, "pedidos": 0, "lanzados": [], "proceso": None, "salida": b"", "muere": None}

    def pedir(metodo, url, cabeceras, cuerpo=None, espera=0):
        if url.startswith(ia.base_propia()) and ia.local_en_marcha():
            estado["pedidos"] += 1
            if estado["pedidos"] < estado["listo_en"]:
                raise ia.ErrorIA(503, "Loading model")
            if metodo == "GET":
                return {"data": [{"id": "qwen-pequeno"}]}
            return {"choices": [{"message": {"content": "Aquí andamos, tirando."}}]}
        raise ia.ErrorIA(0, "ConnectionRefusedError")

    def popen(orden, **kw):
        estado["lanzados"].append(orden)
        if kw.get("stdout") not in (None, ia.subprocess.DEVNULL):
            kw["stdout"].write(estado["salida"])
            kw["stdout"].flush()
        estado["proceso"] = Proceso(estado["muere"])
        return estado["proceso"]
    monkeypatch.setattr(ia, "_pedir", pedir)
    monkeypatch.setattr(ia, "_archivos_locales", lambda: (str(tmp_path / "llama-server.exe"), str(tmp_path / "modelo.gguf")))
    monkeypatch.setattr(ia, "_atar_al_juego", lambda p: False)
    monkeypatch.setattr(ia, "ruta_salida_local", lambda: str(tmp_path / "ia_local.txt"))
    monkeypatch.setattr(ia, "_ruta_modelos", lambda: str(tmp_path / "ia_modelos.json"))
    monkeypatch.setattr(ia.subprocess, "Popen", popen)
    monkeypatch.setattr(ia.threading, "Thread", lambda **kw: type("H", (), {"start": lambda self: None})())
    monkeypatch.setattr(ia.atexit, "register", lambda f: None)
    monkeypatch.setattr(ia, "_puerto_ocupado", lambda q: False)
    ia._proceso[0] = None
    ia._puerto[0] = ia.PUERTO_PROPIO
    ia._arranque.update(t=0.0, salida=None, ruta="", motivo="", fallos=0)
    ia._local.update(base="", t=0.0)
    ia._pausa.clear()
    yield estado
    ia._proceso[0] = None
    ia._cerrar_salida()
    ia._puerto[0] = ia.PUERTO_PROPIO
    ia._arranque.update(t=0.0, salida=None, ruta="", motivo="", fallos=0)
    ia._local.update(base="", t=0.0)
    ia._pausa.clear()


def _reloj(monkeypatch):
    """Un reloj de pega solo para ia.py: dormir un segundo es sumar un segundo."""
    from types import SimpleNamespace
    reloj = [1000.0]
    monkeypatch.setattr(ia, "time", SimpleNamespace(time=lambda: reloj[0], sleep=lambda s: reloj.__setitem__(0, reloj[0] + s)))
    return reloj


def _cfg_local():
    cfg = dict(config.POR_DEFECTO)
    cfg.update(ia_activa=True, ia_servicio="local")
    return cfg


def test_probar_espera_a_que_cargue_y_va_diciendo_como_va(local, monkeypatch):
    local["listo_en"] = 12                                 # tarda once sondeos en cargar
    reloj = _reloj(monkeypatch)
    dicho = []
    frase = ia.probar(_cfg_local(), progreso=dicho.append)
    assert frase.startswith("Funciona"), frase
    assert dicho[0].startswith("Arrancando el modelo local")
    assert any("sigue cargando: 5 segundos" in d for d in dicho) and any("sigue cargando: 10 segundos" in d for d in dicho)
    assert dicho[-1].startswith("El modelo local está listo")
    assert len(local["lanzados"]) == 1


def test_si_se_acaba_el_tiempo_o_se_cancela_lo_dice(local, monkeypatch):
    local["listo_en"] = 10 ** 6
    _reloj(monkeypatch)
    monkeypatch.setattr(ia, "segundos_carga", lambda: 60)
    frase = ia.probar(_cfg_local())
    assert "no ha terminado de cargar en 60 segundos" in frase
    ia.parar_local()
    ia._local.update(base="", t=0.0)
    assert "Prueba cancelada" in ia.probar(_cfg_local(), cancelado=lambda: True)


def test_si_el_programa_se_cierra_solo_se_sabe_por_que_y_no_se_relanza_sin_fin(local):
    local["salida"] = b"llama_model_load: error loading model: tensor data is not within the file bounds\n"
    assert ia.arrancar_local()
    local["proceso"].codigo = 1                            # se cierra solo al cargar
    motivo = ia.vigilar_local()
    assert "incompleto o dañado" in motivo and ia.motivo_local() == motivo and ia._arranque["fallos"] == 1
    assert ia.vigilar_local() == ""                       # se apunta una sola vez
    assert ia.arrancar_local()
    local["proceso"].codigo = 1
    ia.vigilar_local()
    assert ia._arranque["fallos"] == ia.REINTENTOS_LOCAL
    assert not ia.arrancar_local() and len(local["lanzados"]) == 2         # ya no se relanza solo...
    local["muere"] = 1
    frase = ia.probar(_cfg_local())                                         # ...pero «Probar ahora» sí lo intenta
    assert len(local["lanzados"]) == 3 and "incompleto o dañado" in frase
    # al hablar con alguien, el error es el motivo, no un «no contesta» sin más
    assert ia.ultimo_error[0] == motivo
    # cambiar las opciones es una ocasión nueva
    ia.ajustar_local(_cfg_local())
    assert len(local["lanzados"]) == 4


def test_los_motivos_de_cierre_se_dicen_claros():
    assert "otro programa" in ia.motivo_cierre("couldn't bind HTTP server socket", 1)
    assert "memoria" in ia.motivo_cierre("ggml_backend_cpu_buffer_type_alloc_buffer: failed to allocate buffer", 1)
    assert "incompleto o dañado" in ia.motivo_cierre("gguf_init_from_file: invalid magic characters", 1)
    assert "Visual C++" in ia.motivo_cierre("", 3221225781)
    assert "procesador" in ia.motivo_cierre("", 3221225501)
    assert "ia_local.txt" in ia.motivo_cierre("algo raro", 7)


def test_con_el_puerto_ocupado_usa_otro_libre(local, monkeypatch):
    monkeypatch.setattr(ia, "_puerto_ocupado", lambda q: q == ia.PUERTO_PROPIO)
    assert ia.arrancar_local()
    orden = local["lanzados"][-1]
    puerto = int(orden[orden.index("--port") + 1])
    assert puerto == ia.PUERTO_PROPIO + 1 and ia.base_propia() == f"http://127.0.0.1:{puerto}/v1"
    assert ia._locales()[0] == ia.base_propia()


def test_mientras_carga_no_se_recuerda_que_no_hay_nadie(local):
    local["listo_en"] = 3
    assert ia.arrancar_local()
    assert ia._buscar_local() == ""                       # primer sondeo: aún cargando
    assert ia._local["t"] == 0.0                          # no se recuerda el vacío medio minuto
    ia._buscar_local()
    assert ia._buscar_local() == ia.base_propia()         # al tercer intento ya contesta


def test_el_menu_prueba_en_una_pantalla_de_espera(robot, monkeypatch):
    """«Probar ahora» abre una pantalla de espera que va diciendo cómo va y se puede cancelar; el servicio se sustituye."""
    from juego import menus_charla
    from juego.menus_actualizar import Tarea
    from ayudas.menus import elegir
    cancelada = []

    def probar(cfg, progreso, cancelado):
        progreso("Arrancando el modelo")
        cancelada.append(cancelado())
        return "Funciona: contesta la prueba."
    monkeypatch.setattr(ia, "disponible", lambda cfg: True)
    monkeypatch.setattr(ia, "probar", probar)
    menus_charla.opciones_ia(robot.app)
    elegir(robot, "Probar ahora")
    assert isinstance(robot.app.pila[-1], Tarea)
    for _ in range(300):
        robot.frames(1)
        if not any(isinstance(x, Tarea) for x in robot.app.pila):
            break
    assert cancelada == [False]
    assert "Arrancando el modelo" in robot.dicho() and "Funciona: contesta la prueba." in robot.dicho()


# ====================================================================== 2. el editor de vehículos
def test_el_editor_dice_que_son_sonidos_de_motor():
    from editor import esquema
    campos = {c["k"]: c for c in esquema.ESQUEMAS["masa_vehiculo"]["campos"]}
    assert campos["motores"]["e"] == "Sonidos de motor de esta clase" and campos["motores"]["ref"] == "sonido"
    assert "no de vehículos" in campos["motores"]["ayuda"]
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_vehiculos_calle"]["campos"]}
    assert {"frases_ambulancia", "frases_ambulancia_sitio", "frases_ambulancia_mision"} <= campos


# ====================================================================== 3. el actualizador
def test_se_borran_los_obsoletos_y_nunca_lo_del_jugador(tmp_path):
    prog = tmp_path / "juego"
    for rel in A.OBSOLETOS:
        r = prog.joinpath(*rel.split("/"))
        if rel.endswith("voces_serie"):
            r.mkdir(parents=True)
            (r / "hola.ogg").write_bytes(b"x")
        else:
            r.parent.mkdir(parents=True, exist_ok=True)
            r.write_text("viejo", encoding="utf-8")
    (prog / "data" / "partidas").mkdir(parents=True)
    (prog / "data" / "partidas" / "1.json").write_text("{}", encoding="utf-8")
    borrados = A.borrar_obsoletos(str(prog))
    assert sorted(borrados) == sorted(r.replace("/", "\\") for r in A.OBSOLETOS)
    assert not any(prog.joinpath(*rel.split("/")).exists() for rel in A.OBSOLETOS)
    assert (prog / "data" / "partidas" / "1.json").exists()
    assert A.borrar_obsoletos(str(prog)) == []            # la segunda vez no hay nada que borrar
    # lo del jugador, lo vivo y lo que se sale de la carpeta nunca se puede borrar
    for rel in ("data/partidas", "data/config/opciones.json", "data/mods/x", "data/voces", "data/musica/a.mp3", "data/sonidos",
                "data/datos/vida.json", "../fuera", "C:/Windows", "data", "lib/python.dll", "data/componentes.json"):
        assert not A.obsoleto_borrable(rel), rel
    # ni lo que un componente apunta como suyo
    (prog / "data" / "componentes.json").write_text('{"archivos": {"idioma-pt": ["data/docs/novedades_pt.html"]}}', encoding="utf-8")
    assert not A.obsoleto_borrable("data/docs/novedades_pt.html", str(prog))
    assert "data\\docs\\novedades_pt.html" not in A.obsoletos_a_borrar(str(prog))


def test_el_instalador_borra_los_obsoletos_y_se_llama_al_arrancar(tmp_path, app, monkeypatch, _edicion_oficial):
    from herramientas import preparar_carpeta_servidor as PCS
    assert {f"servidor/{n}" for n in PCS.VIEJO} <= set(A.OBSOLETOS)
    nueva = tmp_path / "act" / "nueva"
    nueva.mkdir(parents=True)
    bat = open(A.escribir_instalador(str(nueva), programa=str(tmp_path / "juego"), pid=4321, version="9.9.9"), encoding="utf-8").read()
    assert "PASO borrar_obsoletos" in bat
    assert 'if exist "%APP%\\data\\docs\\crear_mods.html\\" (rmdir /s /q "%APP%\\data\\docs\\crear_mods.html") else if exist "%APP%\\data\\docs\\crear_mods.html" del /f /q' in bat
    assert bat.index("PASO borrar_obsoletos") > bat.index("copiar_datos")
    # la primera vez que arranca la versión nueva, el juego compilado borra lo obsoleto él mismo
    import sys
    from juego import menus_actualizar as MA
    llamadas = []
    for nombre in ("limpiar", "limpiar_registro_instalador"):
        monkeypatch.setattr(A, nombre, lambda *a, **k: None)
    monkeypatch.setattr(A, "leer_registro_instalador", lambda *a, **k: {})
    monkeypatch.setattr(A, "borrar_obsoletos", lambda *a, **k: llamadas.append("borrar"))
    monkeypatch.setattr(sys, "argv", [sys.argv[0], A.ARG_TRAS_ACTUALIZAR])
    app.cfg["act_auto"] = app.cfg["comp_auto"] = False
    monkeypatch.setattr(A, "puede_instalar", lambda: False)          # sin compilar (jugando desde el código), no se toca nada
    MA.al_arrancar(app)
    assert llamadas == []
    monkeypatch.setattr(A, "puede_instalar", lambda: True)
    MA.al_arrancar(app)
    assert llamadas == ["borrar"]


# ====================================================================== 4. el conductor que huye a pie
def _fugado(robot, monkeypatch):
    p = _agente(robot)
    assert p.ingresar_policia() and p.empezar_turno(p.lugares["comisaria"])
    p._subir(p.trabajo["patrulla"], False, callar=True)
    _solo_avisos(p, "persecucion")
    a = _aviso(robot, p)
    v = a["veh"]
    p.j.x, p.j.y = v.x - 20, v.y
    p.j.veh.x, p.j.veh.y = p.j.x, p.j.y
    monkeypatch.setattr(AG.random, "random", lambda: 0.99)           # no se rinde: se baja y corre
    p.danar_vehiculo(v, v.salud_max * 0.8)
    assert _hasta(robot, lambda: a["fase"] == "actuar", 5)
    monkeypatch.undo()
    return p, a, a["sospechosos"][0]


def test_el_conductor_que_huye_se_puede_seguir_y_reducir(robot, datos_de_serie, monkeypatch):
    p, a, s = _fugado(robot, monkeypatch)
    assert s.estado == "huye" and s in p.huidos()
    # se dice hacia dónde va, y el GPS le sigue
    frases = [f.split("{")[0] for f in AG.AJ.lista("frases_conductor_corre")]
    assert any(f in _todo(robot) for f in frases)
    assert any(d in _todo(robot) for d in ("norte", "sur", "este", "oeste"))
    assert p.gps is not None and p.gps.get("sigue") is s
    # la Q le fija, aunque no ataque
    p.salir_vehiculo(forzado=True)
    assert s in p._objetivos()
    robot.tecla(pygame.K_q)
    assert p.objetivo is s
    # la O dice cómo va
    robot.frames(2)
    assert s.nombre in p.trabajo["texto"]
    # a más de los 42 metros de antes, no se ha perdido
    s.x, s.y = p.mundo.punto_libre(p.j.x + 120, p.j.y)
    robot.frames(2)
    assert s in a["sospechosos"]
    # le alcanzas e Intro le reduce y le esposa
    p.j.x, p.j.y = s.x - 1.5, s.y
    robot.frames(1)
    assert s in a["sospechosos"]
    robot.tecla(pygame.K_RETURN)
    assert s not in a["sospechosos"] and a["detenidos"] == 1
    assert any(f.split("{")[0] in _todo(robot) for f in AG.AJ.lista("frases_reducido"))


# ====================================================================== 6. suspensión y apercibimientos que caducan
def test_al_tope_suspension_con_o_sin_curso(robot, datos_de_serie):
    assert config.POR_DEFECTO["policia_tope"] == "suspension"
    p = _agente(robot)
    j = p.j
    com = p.lugares["comisaria"]
    assert p.ingresar_policia() and p.empezar_turno(com)
    for _ in range(AG.AJ.entero("apercibimientos")):
        p.delito(1.2, "robo de vehículo", siempre=True)
        p.t += AG.AJ("falta_cada") + 1                              # 1.8.4: cada falta, en un lance distinto
    pol = j.policia
    dias = p.cfg["policia_suspension_dias"]
    assert p.es_agente() and not p.de_servicio() and j.puntos_busqueda == 0       # sigues siendo agente, sin servicio y sin delito
    assert pol["suspendido_hasta"] == p.dia + dias and pol["apercibimientos"] == 0 and not pol["curso_pendiente"]
    assert any(f.split("{")[0] in _todo(robot) for f in AG.AJ.lista("frases_suspension"))
    assert not p.empezar_turno(com) and p.suspension_motivo()
    p.dia += dias + 1
    assert p.suspension_motivo() == "" and p.empezar_turno(com)
    # con curso: la mitad de días y un curso en la comisaría
    p.cfg["policia_tope"] = "curso"
    for _ in range(AG.AJ.entero("apercibimientos")):
        p.delito(1.2, "robo de vehículo", siempre=True)
        p.t += AG.AJ("falta_cada") + 1                              # 1.8.4: cada falta, en un lance distinto
    assert pol["suspendido_hasta"] == p.dia + (dias + 1) // 2 and pol["curso_pendiente"]
    p.dia += dias
    assert "curso" in p.suspension_motivo() and not p.empezar_turno(com)
    from juego.menus import Opcion
    ops = AG.opciones_comisaria(p, com, Menu, Opcion)
    curso = next(o for o in ops if _texto(o).startswith("Hacer el curso de reciclaje"))
    hora = p.hora_txt()
    curso.accion()
    assert not pol["curso_pendiente"] and p.hora_txt() != hora and p.empezar_turno(com)
    assert any(f.split("{")[0] in _todo(robot) for f in AG.AJ.lista("frases_curso_hecho"))


def test_los_apercibimientos_caducan(robot, datos_de_serie):
    p = _agente(robot)
    assert p.ingresar_policia()
    pol = p.j.policia
    p.cfg["policia_caducan"] = "normal"
    pol["apercibimientos"], pol["ultima_falta"], pol["limpios"] = 2, p.dia, 0
    for _ in range(AG.AJ.entero("caduca_servicios_normal")):
        p.caducar_apercibimientos(servicio_limpio=True)
    assert pol["apercibimientos"] == 1
    assert any(f.split("{")[0] in _todo(robot) for f in AG.AJ.lista("frases_caduca"))
    p.dia += AG.AJ.entero("caduca_dias_normal")
    p.caducar_apercibimientos()
    assert pol["apercibimientos"] == 0
    # con «nunca», como antes
    p.cfg["policia_caducan"] = "nunca"
    pol["apercibimientos"], pol["ultima_falta"] = 2, p.dia
    p.dia += 100
    for _ in range(20):
        p.caducar_apercibimientos(servicio_limpio=True)
    assert pol["apercibimientos"] == 2


def test_opciones_de_la_policia_y_su_menu(robot):
    assert config.OPCIONES["policia_tope"] == ["expulsion", "suspension", "curso"]
    assert config.POR_DEFECTO["policia_suspension_dias"] in config.OPCIONES["policia_suspension_dias"]
    assert config.OPCIONES["policia_caducan"] == ["nunca", "lento", "normal", "rapido"] and config.POR_DEFECTO["policia_caducan"] == "normal"
    assert {"policia_tope", "policia_suspension_dias", "policia_caducan"} <= set(opciones_dep.FOTO)
    cambiar_opciones(robot, ("policia_tope", "policia_suspension_dias", "policia_caducan", "musica_igualar"), con={"oficio_policia": True})
    d = M._leer_json(rutas.data("datos", "vida.json"))["policia_oficio"][0]
    for k in ("huida_perder_metros", "alcance_metros", "curso_reciclaje_horas", "caduca_servicios_normal", "caduca_dias_lento", "frases_alcanzado",
              "frases_reducido", "frases_suspension", "frases_curso_pendiente", "frases_suspendido", "frases_falta_curso", "frases_curso_hecho", "frases_caduca"):
        assert k in d, k
    assert all("{direccion}" in f for f in d["frases_conductor_corre"])
    from editor import esquema
    campos = {c["k"] for c in esquema.ESQUEMAS["ajuste_policia"]["campos"]}
    assert {"huida_perder_metros", "alcance_metros", "curso_reciclaje_horas", "caduca_servicios_rapido", "caduca_dias_rapido", "frases_suspension",
            "frases_curso_hecho", "frases_caduca", "frases_alcanzado", "frases_reducido"} <= campos


# ====================================================================== 5. la furgoneta de los helados
def test_la_heladeria_da_la_furgoneta_y_se_vende_de_principio_a_fin(robot, datos_de_serie):
    p = _empezar(robot)
    l = p.lugares["heladeria"]
    assert l.get("vehiculo") == "heladero"
    # el menú de la heladería la ofrece: se elige como lo haría el jugador, en la puerta
    from juego import menus_juego
    from ayudas.menus import elegir
    _a(p, l)
    dinero = p.j.dinero
    menus_juego.lugar(p, l)
    elegir(robot, "Coger la furgoneta de los helados y empezar a vender")
    assert robot.app.pila[-1] is p                           # el menú se cierra
    v = p.j.veh
    assert v is not None and v.modelo["id"] == "heladero" and p.trabajo and p.trabajo["tipo"] == "helados"
    assert not p.j.estrellas                                 # te la prestan: no es robarla
    # de parada en parada hasta cobrar
    for _ in range(2):
        parada = p.trabajo["lugar"]
        v.x, v.y = p.mundo.punto_libre(parada.x, parada.y)
        p.j.x, p.j.y = v.x, v.y
        v.vel = 0.0
        n = p.trabajo["n"]
        assert _hasta(robot, lambda: p.trabajo["n"] != n, 5), robot.dicho()
    assert p.j.dinero > dinero
    sl = M._leer_json(rutas.data("datos", "mapas", "san_lucero.json"))
    assert any(x.get("vehiculo") == "heladero" and x.get("vehiculo_texto") for x in sl["lugares"])
    from editor import esquema
    assert "vehiculo_texto" in {c["k"] for c in esquema.ESQUEMAS["lugar"]["campos"]}


# ====================================================================== 7. los aliados y el deporte
def test_los_aliados_no_disparan_a_los_rivales_de_deporte(robot):
    from juego import foro_183c as F
    p = _empezar(robot)
    rival = _persona(p, "civil", 5, nombre="Rival")
    rival.hostil = True
    rival.activo = True
    aliado = _persona(p, "aliado", 2, nombre="Escolta")
    assert F.vale_como_blanco(p, aliado, rival, 60)
    for marca in ("deportivo", "inofensivo", "intimidar"):
        setattr(rival, marca, True)
        assert not F.vale_como_blanco(p, aliado, rival, 60) and F.es_deporte(p, rival), marca
        setattr(rival, marca, False)
    # el rival de una pelea a puñetazos de una misión (un torneo, la pelea clandestina)
    rival.tipo = "enemigo"
    p.mision = {"def": {"solo_punos": True, "pasos": []}, "paso": 0, "enemigos": [rival]}
    assert not F.vale_como_blanco(p, aliado, rival, 60)
    p.mision = None
    assert F.vale_como_blanco(p, aliado, rival, 60)
    # el perro tampoco le gruñe al rival de deporte; a uno de verdad, sí
    p.j.perro = "Canela"
    p.crear_perro()
    rival.tipo, rival.deportivo = "civil", True
    robot.frames(40)
    assert "Canela gruñe" not in robot.dicho()
    rival.deportivo = False
    robot.frames(40)
    assert "Canela gruñe" in robot.dicho()


# ====================================================================== 8. la ambulancia del móvil
def test_la_ambulancia_del_movil_cura_la_lesion_en_el_hospital(robot, datos_de_serie):
    from juego import vehiculos_calle as VC
    p = _empezar(robot)
    j = p.j
    j.dinero = 5000
    p.vc_lesionar("pierna")
    j.salud = j.salud_max                                   # sin heridas, pero con la pierna rota: antes decía «no tienes heridas»
    x = p.vc_lesion()
    hora = p.hora_txt()
    assert p.vc_ambulancia_movil()
    assert p.vc_lesion() is None and j.salud == j.salud_max
    assert j.dinero == 5000 - p.precio("ambulancia", 200) - int(x["precio"])
    assert p.hora_txt() != hora
    assert any(f.split("{")[0] in _todo(robot) for f in VC.AJ.lista("frases_ambulancia"))
    # sin heridas ni lesión, no viene
    assert not p.vc_ambulancia_movil() and "No tienes heridas ni ninguna lesión" in _todo(robot)
    # herido sin lesión: te curan en el sitio
    j.salud = j.salud_max / 3
    assert p.vc_ambulancia_movil() and j.salud == j.salud_max


# ====================================================================== 9. el aseo no es comida
def test_el_aseo_no_se_anuncia_como_comida(robot):
    p = _empezar(robot)
    prods = {x["id"]: x for x in C.productos(p)}
    deso = prods["desodorante"]
    assert C.clase(deso) == "aseo" and C.uso_txt(deso) == "para asearte" and C.verbo_txt(deso) == "usar"
    assert "comer" not in p.producto_ayuda(deso) and "asea" in p.producto_ayuda(deso)
    comida = next(x for x in prods.values() if C.comestible(x) and not x.get("bebida") and C.clase(x) == "comida")
    assert C.uso_txt(comida) == "para comer tal cual" and C.verbo_txt(comida) == "comer"
    bebida = next(x for x in prods.values() if x.get("bebida") and C.comestible(x))
    assert C.verbo_txt(bebida) == "beber"
    # y lo dice el menú de lo que llevas encima: el desodorante se usa, la comida se come
    from juego import menus_cocina
    p.j.encima = []
    p._meter(p.j.encima, p._lote_de(deso, 1))
    p._meter(p.j.encima, p._lote_de(comida, 1))
    menus_cocina.menu_encima(p)
    textos = [o.texto for o in robot.app.pila[-1].opciones]
    assert any(t.startswith(deso["nombre"]) and t.endswith(". Intro para usar") for t in textos), textos
    assert any(t.startswith(comida["nombre"]) and t.endswith(". Intro para comer") for t in textos), textos


# ====================================================================== 10. el volumen de la música
def _cancion(nivel, segundos=30, golpe=False, semilla=0):
    rng = np.random.default_rng(semilla)
    t = np.arange(int(segundos * musica.SR)) / musica.SR
    x = (np.sin(2 * np.pi * 220 * t) * 0.6 + rng.normal(0, 0.2, len(t))) * nivel
    if golpe:
        x[len(x) // 2:len(x) // 2 + 200] = 0.99
    return np.stack([x, x], axis=1).astype(np.float32)


def test_la_musica_queda_a_un_volumen_parecido():
    objetivo = musica.NIVEL_RADIO
    try:
        for modo in ("suave", "normal", "fuerte"):
            musica.poner_igualar(modo)
            flojas = musica.normalizar_musica(_cancion(0.02, golpe=True), objetivo)
            fuertes = musica.normalizar_musica(_cancion(0.7), objetivo)
            a, b = musica.sonoridad(flojas), musica.sonoridad(fuertes)
            assert max(np.abs(flojas).max(), np.abs(fuertes).max()) <= musica.LIMITE_TECHO + 1e-6, modo
            assert abs(20 * np.log10(a / b)) < 3.5, (modo, a, b)          # unos 3 dB como mucho entre una y otra
        # sin igualar, la canción flojita con un golpe se queda muy baja (como antes)
        musica.poner_igualar("no")
        floja = musica.normalizar_musica(_cancion(0.02, golpe=True), objetivo)
        fuerte = musica.normalizar_musica(_cancion(0.7), objetivo)
        assert 20 * np.log10(musica.sonoridad(fuerte) / musica.sonoridad(floja)) > 15
        musica.poner_igualar("raro")
        assert musica.IGUALAR["modo"] == "normal"
    finally:
        musica.poner_igualar("normal")


def test_el_limitador_no_toca_lo_flojo_y_no_pasa_del_techo(mas_juegos):
    y = np.array([0.1, -0.5, 0.69, 0.9, -1.5, 3.0], dtype=np.float32)
    musica.limitar(y)
    assert list(y[:3]) == pytest.approx([0.1, -0.5, 0.69])
    assert 0.7 < y[3] < musica.LIMITE_TECHO and -musica.LIMITE_TECHO <= y[4] < -0.7 and y[5] <= musica.LIMITE_TECHO
    assert config.OPCIONES["musica_igualar"] == ["no", "suave", "normal", "fuerte"] and config.POR_DEFECTO["musica_igualar"] == "normal"
    # el juego, al abrirse, pone la igualación de sus opciones; y la opción del menú la cambia al momento
    try:
        musica.poner_igualar("no")
        robot = mas_juegos()
        assert musica.IGUALAR["modo"] == robot.app.cfg["musica_igualar"] == "normal"
        r = cambiar_opcion(robot, "musica_igualar", deshacer=False)
        assert r.despues == "fuerte" and musica.IGUALAR["modo"] == "fuerte"
    finally:
        musica.poner_igualar("normal")
